"""A full run: class select -> 8 fights against Mnemos with path choices in between.

The Run is a small state machine. `phase` says what decision is pending:
    "fight"   -> fight actions: {"type": "play", "slot": i} / {"type": "end_turn"}
    "path"    -> {"type": "path", "choice": "draft" | "forge" | "sanctum" | "clearing" | "hunt"}
    "draft"   -> {"type": "draft", "pick": i, "replace": None} / {"type": "draft", "skip": True}
                 (no deck cap since the draw pile, A-015: a pick is always ADDED; "replace" stays None for old clients.
                  A run starts with an OPENING draft of 3 picks, no skip, before the first fight.)
    "forge"   -> {"type": "forge", "slot": i}
    "relic"   -> {"type": "relic", "pick": i} / {"type": "relic", "skip": True}
    "campfire"-> {"type": "campfire", "choice": "rest" | "forge"}      (act mode only)
    "peddler" -> {"type": "buy", "item": "card" | "keepsake", "index": i} / {"type": "remove", "slot": i} /
                 {"type": "leave"}   (act mode only: the shop, A-027; Red stays until she leaves)
    "mystery" -> {"type": "mystery", "choice": i} (an event's choice), then, if that choice asks Red to pick one of
                 her cards, {"type": "mystery", "slot": i}   (act mode only: the ? stops, A-031)
    "won" / "lost" -> run is over
In map mode the "path" phase is the map: {"type": "map", "node": id}. Run(map=True) is the ACT mode (A-019): three
acts, each one map of 12 rows ending in the Wolf (engine/acts.py); Run(map="stretch") is the older A-016 map of short
stretches between 8 Wolf fights; Run(map=False) is the original one-choice path.
Bots, the CLI and (later) the AI all drive it the same way: look at legal_actions(), call step().

Seeding: one seed makes the whole run reproducible. Mnemos and the draft each get their own
random generator derived from that seed, so a different player choice never changes Mnemos's dice.
"""
from __future__ import annotations

import math
import random

from engine import keepsakes as ks
from engine import mysteries as mys
from engine import statuses as st
from engine.acts import act_level, acts_cfg, generate_act
from engine.beasts import beast_defs, begin_beast_fight, pick_beast, pick_elite
from engine.combat import Fight, tier_cfg
from engine import unlocks as unl
from engine.content import blessings_cfg, remedies_cfg, remedy_defs, cards, classes, draft_pool, curse_ids, mnemos_cfg, relics
from engine.habits import IntelTracker
from engine.map import generate_stretch, map_cfg, wolf_id
from engine.memory import Memory
from engine.mnemos import ScriptedPolicy, mnemos_max_hp
from engine.npcs import Folk, npc_defs, npcs_cfg
from engine.rivals import OUTCOME_LOST, OUTCOME_WON, RivalBook, hunt_rounds, rivals_cfg
from engine.state import Mnemos, OwnedCard, PlayerFighter

RARITY_WEIGHTS = {"common": 60, "uncommon": 30, "rare": 10}
RELIC_ROUNDS = (3, 6)          # after these rounds, a Relic replaces the path choice
SKIP_MAX_HP = 5
OPENING_PICKS = 3              # the opening draft: core 5 + 2 basics + 3 picks = a 10-card starting deck (A-015)
# Default for Run(opening_draft=None). The game, sims and training use True. tests/conftest.py sets it to False so
# the many tests written before the draw pile still start at the first fight; new tests pass opening_draft=True.
OPENING_DRAFT_DEFAULT = True
NOT_WOLF = ("rival", "beast", "elite")     # fight/turn log labels that are not the Wolf (analysis leaves them out)


class Run:
    def __init__(self, class_id: str, tier: int = 0, seed: int = 0, policy_factory=None, predictor=None,
                 npcs: bool = False, rivals: dict | None = None, opening_draft: bool | None = None,
                 map: bool | str = False, unlocks: dict | None = None, blessing: bool = False,
                 remedies: bool = False):
        """predictor: optional player model (e.g. ai.ghost.GhostPredictor). None = frequency counter.
        If it has adapt(records), it is called between rounds: 'Mnemos is studying you...'
        npcs: True = friendly folk can be met in a Clearing (design/NPCS.md). Off by default, so every
        older seed, test and baseline plays out exactly as before.
        rivals: None = no rivals (default). A profile dict (engine.rivals.new_profile(), or one saved from an
        earlier run) = rivals on: a "Hunt" is offered after rounds 2, 4, 5 and 7 (design/RIVALS.md). After the
        run, `rival_profile()` returns the updated profile to save.
        opening_draft: True = pick 3 cards before the first fight. False = start fighting at once with the 7-card
        starting deck (tests and quick experiments). Act mode ignores it (A-044): no draft, a 10-card basic deck.
        map: True = the roguelike node map (engine/map.py, A-016): after every won Wolf fight a stretch of stops
        (draft, forge, sanctum, clearing, hunt, beast fight, keepsake) leads to the next Wolf, and every won fight
        pays a card reward. False (default) = the old one-choice path, so older seeds, tests and sims are unchanged.
        Since A-019 map=True means the ACT mode (three acts, engine/acts.py); map="stretch" keeps the A-016 map.
        unlocks: None (default) = every card and keepsake can be offered (sims, tests, the experiment). A profile
        (engine.unlocks, kept on the player's device) = the items of milestones not reached yet are held back (A-035).
        blessing: True (the web game, act mode only) = Mother's Parting Gift before anything else: pick 1 of 4 gifts
        (A-041, like Slay the Spire's Neow). False (default) = no gift, so sims and older seeds are unchanged.
        remedies: True (the web game, act mode only) = one-use pocket items that drop after won fights and are sold
        by the Peddler (A-042, like Slay the Spire's potions). False (default) = none, older seeds unchanged."""
        cdef = classes()[class_id]
        self.class_id = class_id
        self.tier = tier
        self.seed = seed
        self.rounds = mnemos_cfg()["rounds_per_run"]
        self.max_hp = cdef.hp
        self.hp = cdef.hp
        self.deck = [OwnedCard(cid) for cid in cdef.starting_deck]
        self.relics: list[str] = []
        self.unlocks = unl.clean(unlocks) if unlocks is not None else None
        self.locked_cards, self.locked_keeps = unl.locked(unlocks)

        self.rng_mnemos = random.Random(f"{seed}-mnemos")
        self.rng_draft = random.Random(f"{seed}-draft")
        self.rng_deck = random.Random(f"{seed}-deck")     # shuffles the draw pile; its own stream (A-015)
        self.policy = (policy_factory or (lambda rng: ScriptedPolicy(rng)))(self.rng_mnemos)
        self.memory = Memory()          # Mnemos remembers the player across the whole run
        self.predictor = predictor
        self.intel = IntelTracker()
        self.folk = Folk(seed) if npcs else None     # friendly folk and rapport (own random stream)
        self.clearing: list[str] = []                # who is in the Clearing at the current path choice
        self.rivals = RivalBook(seed, rivals) if rivals is not None else None    # own random streams
        self.hunt: dict | None = None                # the rival waiting at the current path choice
        self.enemy_kind = "wolf"                     # who the current fight is against: "wolf" | "rival" | "beast"
        self.map_on = bool(map)
        self.acts_on = map is True or map == "acts"     # the three acts (A-019); map="stretch" = the A-016 map
        self.act = 0                                 # act mode: 1-3 (0 before the first act starts)
        self.acts = acts_cfg()["acts"] if self.acts_on else 0
        self.acts_cleared = 0
        self._pending: list[tuple] = []              # act mode: reward steps still to show after a fight
        self._relic_source: str | None = None        # act mode: "treasure" | "elite" | "wolf" | "boss"
        self.wolf_node: dict | None = None           # act mode: the Wolf node being fought (stalk or act boss)
        self.keepsake_log: list[dict] = []           # act mode: every keepsake offer and what was taken
        self.rng_keepsake = random.Random(f"{seed}-keepsake")   # its own stream: never moves the draft's dice
        # Thread, the run's money (A-026, Slay the Spire's gold). Act mode only; its own random stream for the drops.
        self.thread = acts_cfg()["thread"]["start"] if self.acts_on else 0
        if self.acts_on:                    # A-049: act mode only, per-playstyle HP to even out the bigger card pool
            bonus = acts_cfg().get("class_hp_bonus", {}).get(class_id, 0)
            self.max_hp += bonus
            self.hp += bonus
        self.thread_earned = 0
        self.thread_spent = 0
        self.rng_thread = random.Random(f"{seed}-thread")
        self.removals = 0                            # cards removed at the Peddler this run (each one costs more)
        self.peddler: dict | None = None             # the Peddler's stock while Red is at its stall
        self.shop_log: list[dict] = []               # every Peddler visit: what was for sale, bought, removed
        # Mysteries, the ? stops (A-031). Act mode only.
        self.mystery: dict | None = None             # the event being resolved right now
        self._mystery_as: str | None = None          # what the current ? stop turned out to be (event/fight/...)
        self._event_card_rarity: str | None = None   # rarity of a pending card reward from an event
        self.events_seen: list[str] = []             # events met this run (each one only once)
        self.event_log: list[dict] = []              # every event: the choice and what happened
        self.next_fight_debuffs: list[list] = []     # [status, amount] Red starts her next fight with (events)
        # The night (A-032, Risk of Rain's timer). Act mode only: rises with every stop and every 2 fight turns.
        self.night = 0
        self.night_log: list[dict] = []              # per act: the night when Red reached the act boss
        self._fight_night: tuple = (0, 0)            # (night, stage) when the current fight began
        self.stretch: dict | None = None             # the map between the last and the next Wolf (map mode only)
        self.pos: str | None = None                  # id of the node Red stands on
        self.visited: set[str] = set()
        self._node: dict | None = None               # the node being resolved right now
        self._reward_entry: dict | None = None
        self.beast_now: str | None = None
        self.rival_now: dict | None = None           # the rival being fought right now
        self._hunt_draft = False                     # the pending Draft is the prize for a won hunt
        self._draft_source: str | None = None        # map mode: "reward" (a won fight) | "node" (a Draft stop) | None
        self._hunt_entry: dict | None = None         # this hunt's path_log entry (filled in when it ends)

        self.round = 0
        self.phase = "fight"
        self.fight: Fight | None = None
        self.next_draft_size = 3
        self.offers: list[str] = []     # current draft or relic offers
        self.last_intel: dict | None = None

        # Logs (complete; never erased by Forget). Used for metrics and the experiment.
        self.turn_log: list[dict] = []
        self.path_log: list[dict] = []
        self.fight_log: list[dict] = []
        self.draft_log: list[dict] = []
        self.fight_accuracies: list[float] = []
        self.events: list[dict] = []

        if opening_draft is None:
            opening_draft = OPENING_DRAFT_DEFAULT
        if self.acts_on:
            # A-044 (Slay the Spire 2 flow): act mode never drafts before the first fight. Red starts with a plain
            # 10-card deck (starting cards + acts.json starter_extra basics) and every later card is earned.
            opening_draft = False
            extra = acts_cfg().get("starter_extra", [])
            if isinstance(extra, dict):                 # A-049: per playstyle
                extra = extra.get(class_id, extra.get("default", []))
            self.deck += [OwnedCard(cid) for cid in extra]
        self.blessing_log: dict | None = None
        self.gifts: list[dict] = []                     # A-053: Mother's rolled gifts (blessing phase only)
        self._gift_draft = False                        # A-053: the 1-of-3 card pick a gift gives
        # Remedies (A-042): Red's pocket (ids), their own random stream, and a log of every one found and used
        self.remedies_on = bool(remedies) and self.acts_on
        self.remedies: list[str] = []
        self.rng_remedy = random.Random(f"{seed}-remedy")
        self.remedy_chance = remedies_cfg()["drop_chance"]
        self.remedy_log: list[dict] = []
        # A-046: Slay the Spire card rewards (act mode): the rare pity offset and which offers come upgraded
        self.rare_offset = acts_cfg().get("card_rewards", {}).get("rare_offset", {}).get("start", 0) if self.acts_on else 0
        self.offer_upgraded: list[bool] = []
        self.rng_upgrade = random.Random(f"{seed}-upgrade")
        if blessing and self.acts_on:
            # Mother's Parting Gift (A-041): its own random stream, so no other dice move
            self.rng_blessing = random.Random(f"{seed}-blessing")
            self._opening_after_gift = bool(opening_draft)
            self.opening_left = 0
            self.gifts = self._roll_gifts()                     # A-053: rolled fresh each run, down to the named card
            self.offers = [gf["id"] for gf in self.gifts]
            self.gift_greeting = self.rng_blessing.choice(blessings_cfg()["greetings"])
            self.phase = "blessing"
            self._event("phase", phase="blessing")
            return
        self._begin_opening(bool(opening_draft))

    def _begin_opening(self, opening_draft: bool) -> None:
        self.opening_left = OPENING_PICKS if opening_draft else 0
        if self.opening_left:
            self.offers = self._draft_offers()
            self.phase = "draft"
            self._event("phase", phase="draft", opening=True)
        else:
            self._first_stop()

    # ---- Mother's Parting Gift (A-041, reworked A-053: rolled gifts, like Slay the Spire's Neow) ----
    def _roll_gifts(self) -> list[dict]:
        """One gift per slot of blessings.json: two different small gifts, a trade and a gamble, each rolled down to
        concrete things (the named card, keepsake, remedy or curse and the exact numbers) so the screen can show them."""
        cfg, rng = blessings_cfg(), self.rng_blessing
        used, out = set(), []
        for slot in cfg["slots"]:
            kind = slot["kind"]
            options = [b for b in cfg["boons"][kind] if b["id"] not in used]
            rng.shuffle(options)
            boon = gain = None
            for b in options:
                gain = self._roll_gift_effects(b["effects"], rng)
                if gain is not None:
                    boon = b
                    break
            if boon is None:
                continue
            used.add(boon["id"])
            price, cost = None, []
            if cfg["prices"].get(kind):
                price = rng.choice(cfg["prices"][kind])
                cost = self._roll_gift_effects(price["effects"], rng) or []
            out.append({"id": boon["id"] + ("/" + price["id"] if price else ""), "kind": kind, "label": slot["label"],
                        "name": boon["name"], "say": boon["say"],
                        "gain": gain, "cost": cost})
        return out

    def _roll_gift_effects(self, effects: list[dict], rng: random.Random) -> list[dict] | None:
        """Concrete effects for one gift or price; None when it cannot be offered in this run."""
        out = []
        for e in effects:
            e = {k: (rng.randint(*v) if isinstance(v, list) else v) for k, v in e.items()}
            op = e["op"]
            if op == "card":
                pool = [c for c in self._card_pool() if c.rarity == e["rarity"] and all(x.get("id") != c.id for x in out)]
                if not pool:
                    return None
                e = {"op": "card", "id": self._pick_card(rng, pool).id}
            elif op == "choose_card":
                if len([c for c in self._card_pool() if c.rarity == e["rarity"]]) < 2:
                    return None
            elif op == "keepsake":
                pool = [r for r in self._ks_pool(e["tier"]) if all(x.get("id") != r for x in out)]
                if not pool:
                    return None
                e = {"op": "keepsake", "id": rng.choice(pool)}
            elif op == "remedy":
                if not self.remedies_on:
                    return None
                e = {"op": "remedy", "ids": [self._random_remedy(rng) for _ in range(e["count"])]}
            elif op == "curse" and not e.get("hidden"):
                e = {"op": "curse", "id": rng.choice(curse_ids())}
            elif op == "max_hp_pct":                       # shown as a number: Red's max HP can't move before she picks
                e = {"op": "max_hp", "amount": -int(round(self.max_hp * e["amount"]))}
            elif op == "hurt_pct":
                e = {"op": "hurt", "amount": int(round(self.max_hp * e["amount"]))}
            out.append(e)
        return out

    @staticmethod
    def _gift_lines(effects: list[dict], long: bool = False) -> list[str]:
        """Plain words for each rolled effect (what the gift screen lists; long=True names the basic cards)."""
        basic = " (" + " or ".join(cards()[c].name for c in blessings_cfg()["basics"]) + ")" if long else ""
        lines = []
        for e in effects:
            op, n = e["op"], e.get("amount", e.get("n", 0))
            plural = "s" if n != 1 else ""
            if op == "max_hp":
                lines.append(f"+{n} max HP" if n > 0 else f"Lose {-n} max HP")
            elif op == "hurt":
                lines.append(f"Lose {n} HP")
            elif op == "thread":
                lines.append(f"+{n} thread")
            elif op == "upgrade":
                lines.append(f"Upgrade {n} random card{plural}")
            elif op == "remove_basic":
                lines.append(f"Remove {n} basic card{plural}{basic}")
            elif op == "transform":
                lines.append(f"Change {n} basic card{plural}{basic} into random new card{plural}")
            elif op == "card":
                c = cards()[e["id"]]
                lines.append(f"{c.name} ({c.rarity} card)")
            elif op == "choose_card":
                lines.append(f"Choose 1 of {e['n']} {e['rarity']} cards")
            elif op == "keepsake":
                d = relics()[e["id"]]
                lines.append(f"{d.name} ({d.tier} keepsake)")
            elif op == "remedy":
                lines.append("Remedies: " + " and ".join(remedy_defs()[r]["name"] for r in e["ids"]))
            elif op == "curse":
                lines.append(f"{e['count']} random curses" if e.get("hidden") else f"Curse: {cards()[e['id']].name}")
            elif op == "weary":
                lines.append(f"Start your first fight Weary for {n} turns")
        return lines

    def _gift_public(self, i: int, gf: dict) -> dict:
        """One gift as the screen sees it: plain-word lines plus the named things it can draw (cards, keepsakes...)."""
        rem = remedy_defs()
        return {"index": i, "id": gf["id"], "kind": gf["kind"], "label": gf["label"], "name": gf["name"],
                "say": gf["say"], "gain": self._gift_lines(gf["gain"]), "cost": self._gift_lines(gf["cost"]),
                "text": ". ".join(self._gift_lines(gf["gain"] + gf["cost"], long=True)) + ".",
                "cards": [e["id"] for e in gf["gain"] if e["op"] == "card"],
                "keepsakes": [{"id": e["id"], "name": relics()[e["id"]].name, "text": relics()[e["id"]].text,
                               "tier": relics()[e["id"]].tier} for e in gf["gain"] if e["op"] == "keepsake"],
                "remedies": [{"name": rem[r]["name"], "text": rem[r]["text"]}
                             for e in gf["gain"] if e["op"] == "remedy" for r in e["ids"]],
                "curses": [e["id"] for e in gf["cost"] if e["op"] == "curse" and e.get("id")]}

    def _take_blessing(self, gid: str) -> None:
        """Apply the picked gift (gain, then price), then its card choice if it gives one, else the first stop."""
        gf, rng = next(x for x in self.gifts if x["id"] == gid), self.rng_blessing
        got, choose = [], None
        for e in gf["gain"] + gf["cost"]:
            op = e["op"]
            if op == "max_hp":
                self.max_hp = max(1, self.max_hp + e["amount"])
                self.hp = max(1, min(self.max_hp, self.hp + max(0, e["amount"])))
            elif op == "hurt":
                self.hp = max(1, self.hp - e["amount"])
            elif op == "thread":
                self._add_thread(e["amount"], "blessing")
            elif op == "upgrade":
                todo = [c for c in self.deck if not c.upgraded and not c.card.is_curse]
                for c in rng.sample(todo, k=min(e["n"], len(todo))):
                    c.upgraded = True
                    got.append(c.card_id + "+")
            elif op in ("remove_basic", "transform"):
                for _ in range(e["n"]):
                    basics = [i for i, c in enumerate(self.deck) if c.card_id in blessings_cfg()["basics"]]
                    if not basics:
                        break
                    got.append("-" + self.deck.pop(rng.choice(basics)).card_id)
                    if op == "transform":
                        pool = [c for c in self._card_pool() if c.rarity in ("common", "uncommon")]
                        cid = self._pick_card(rng, pool).id
                        self.deck.append(OwnedCard(cid))
                        got.append(cid)
            elif op == "card":
                self.deck.append(OwnedCard(e["id"]))
                got.append(e["id"])
            elif op == "choose_card":
                choose = e
            elif op == "keepsake":
                self._gain_keepsake(e["id"])
                got.append(e["id"])
            elif op == "remedy":
                for rid in e["ids"]:
                    if len(self.remedies) < remedies_cfg()["slots"]:
                        self.remedies.append(rid)
                        got.append(rid)
            elif op == "curse":
                for _ in range(e.get("count", 1)):
                    cid = e.get("id") or rng.choice(curse_ids())
                    self.deck.append(OwnedCard(cid))
                    got.append(cid)
            elif op == "weary":
                self.next_fight_debuffs.append(["sapped", e["amount"]])
        self.blessing_log = {"offers": list(self.offers), "picked": gid, "got": got}
        self._event("blessing", id=gid, name=gf["name"], got=got)
        self.offers, self.gifts = [], []
        if choose:                                         # The Recipe Book / Grandmother's Pages: pick 1 of n, no Skip
            pool = [c for c in self._card_pool() if c.rarity == choose["rarity"]]
            self.offers = [c.id for c in rng.sample(pool, k=min(choose["n"], len(pool)))]
            self.offer_upgraded = []
            self.opening_left, self._gift_draft = 1, True
            self.phase = "draft"
            self._event("phase", phase="draft", opening=True)
            return
        self._begin_opening(self._opening_after_gift)

    def _first_stop(self) -> None:
        """After the opening draft: the first Wolf fight (old path, stretch map) or act 1's map (act mode)."""
        if self.acts_on:
            self._begin_act(1)
        else:
            self._start_next_fight()

    # ------------------------------------------------------------------
    @property
    def max_slots(self) -> None:
        """No deck cap since the draw pile (A-015). Kept (always None) so older callers keep working."""
        return None

    @property
    def over(self) -> bool:
        return self.phase in ("won", "lost")

    # ------------------------------------------------------------------
    def _start_next_fight(self) -> None:
        self.round += 1
        self.enemy_kind = "wolf"
        self.rival_now = None
        self.hunt = None                  # a hunt not taken is gone (rules audit v0.3: no stale rival on the Run)
        if self.round > 1:
            self._study_and_intel()
        self._begin_wolf_fight(self.round, mnemos_max_hp(self.round, self.tier))

    def _study_and_intel(self) -> None:
        """Before a Wolf fight: the full STUDY (the Ghost learns from this player's turns so far) and the intel."""
        if self.predictor is not None and hasattr(self.predictor, "adapt"):
            # The STUDY step of the core loop: the player model learns from this player's turns so far.
            # It reads memory.records, so turns erased by Forget are never studied (Trickster hook).
            study = self.predictor.adapt(self.memory.records)
            self._event("study", **(study or {}))
        self.last_intel = self.intel.update(self.memory.records, self.path_log, self.fight_accuracies)
        # F5: show the player how Mnemos labelled their most recent turns
        self.last_intel["recent_turns"] = [r["category"] for r in self.memory.records[-3:]]
        if self.folk is not None:
            # "The Wolf notices" lines and what your friends tell you: all measured from this run's logs
            self.last_intel["notices"] = self.folk.notices()
            self.last_intel["tells"] = self.folk.tells(self)
        self._event("intel", **self.last_intel)

    def _begin_wolf_fight(self, round_no: int, hp: int, night_dmg_mult: float = 1.0) -> None:
        player = PlayerFighter(self.class_id, self.max_hp, self.hp, self.deck, tuple(self.relics))
        boss = Mnemos(hp)
        boss.night_dmg_mult = night_dmg_mult      # A-034 (act mode); set before the first intent is made
        self.fight = Fight(player, boss, self.policy, memory=self.memory, tier=self.tier,
                           round_no=round_no, fight_index=self.round - 1,
                           habits=self.intel.active_habits(), predictor=self.predictor,
                           helps=self.folk.fight_helps() if self.folk is not None else None, rng=self.rng_deck, remedies=self._remedy_pocket())
        self.phase = "fight"
        self._apply_fight_debuffs()
        self.fight.start()
        self._drain_fight_events()
        if self.fight.over:                  # A-049: a keepsake or curse can end a fight before the first move
            self._end_fight()

    def _end_fight(self) -> None:
        f = self.fight
        if self.acts_on:                          # fighting takes time too: 1 hour per 2 turns (A-032)
            self._advance_night(f.turn // acts_cfg()["night"]["turns_per_hour"])
        if self.enemy_kind == "rival":
            self._end_rival_fight()
            return
        if self.enemy_kind in ("beast", "elite"):
            self._end_beast_fight()
            return
        if self.acts_on:
            self._end_act_wolf()
            return
        self.hp = f.player.hp
        # Catching your breath: after a WON fight Red recovers a share of her max HP (tiers.N.rest_heal in
        # engine/data/mnemos.json; 0 or missing = no rest). It softens the round-to-round attrition that made
        # round 2 a cliff against the CP4 wolf (design/AUTONOMOUS_DECISIONS.md A-005).
        rest = tier_cfg(self.tier).get("rest_heal", 0)
        rested = 0
        if rest and f.result == "win" and self.round < self.rounds:
            rested = min(self.max_hp, self.hp + int(self.max_hp * rest)) - self.hp
            self.hp += rested
            self._event("rest", healed=rested)
        self._log_wolf_fight(f)
        self.clearing = []
        self.hunt = None
        if f.result != "win":
            self.phase = "lost"
        elif self.round >= self.rounds:
            self.phase = "won"
        elif self.map_on:
            self._begin_stretch()
            self._offer_reward("reward")             # every won fight pays a card (or +max HP for a skip)
        elif self.round in RELIC_ROUNDS and self._relic_offers():
            self.phase = "relic"
        else:
            self.phase = "path"
            if self.folk is not None:
                self.clearing = self.folk.draw_clearing(self)
            if self.rivals is not None and self.round in hunt_rounds():
                self.hunt = self.rivals.draw_hunt(self.round)       # a rival waits by the path
        self._event("phase", phase=self.phase)

    def _log_wolf_fight(self, f) -> None:
        """Accuracy, turn log and one fight_log entry for a Wolf fight (all modes)."""
        recs = f.turn_log
        # forced turns (one possible category) are left out: reading them proves nothing (A-015)
        predicted = [r for r in recs if r["prediction"] is not None and not r.get("forced")]
        acc = sum(r["prediction"] == r["category"] for r in predicted) / len(predicted) if predicted else None
        if acc is not None:
            self.fight_accuracies.append(acc)
        self.turn_log.extend(recs)
        self.fight_log.append({
            "enemy": "wolf", "round": self.round, "result": f.result, "turns": f.turn,
            "player_hp_pct": round(f.player.hp_pct, 4), "player_min_hp_pct": round(f.player_min_hp_pct, 4),
            "mnemos_hp_pct": round(f.mnemos.hp_pct, 4), "mnemos_min_hp_pct": round(f.mnemos_min_hp_pct, 4),
            "kairos_attempts": f.kairos_attempts, "kairos_hits": f.kairos_hits,
            "prediction_accuracy": acc, "damage_by_card": dict(f.damage_by_card),
            "plays_by_card": _plays_by_card(f), "kairos_forced": f.kairos_forced,
            "eyes": self.last_intel["eyes"] if self.last_intel else 0,
        })
        if self.acts_on and self.wolf_node is not None:
            # wolf_fight = 1, 2, 3 ... the Wolf fights in order (the analysis plots by this, analysis/cp6_report.py)
            n = sum(1 for x in self.fight_log if x.get("enemy") == "wolf")
            self.fight_log[-1].update(act=self.act, boss=bool(self.wolf_node.get("boss")),
                                      wolf_round=self.wolf_node["round"], wolf_fight=n,
                                      # A-034: how far the night had made the Wolf grow (the experiment controls for it)
                                      night=self._fight_night[0], night_stage=self._fight_night[1],
                                      night_hp_bonus=self._night_bonus_at(self._fight_night[1], "boss_hp"),
                                      night_dmg_bonus=self._night_bonus_at(self._fight_night[1], "boss_dmg"))
            for r in recs:
                r["wolf_fight"] = n
        if self.folk is not None:
            for npc_id, turn in f.helps_used:
                self.folk.record_help(npc_id, self.round, turn)
            self.fight_log[-1]["helps_used"] = [n for n, _ in f.helps_used]

    # ------------------------------------------------------------------
    # Rivals: a Hunt is one fight against a rival, then the run goes on to the next Wolf fight
    # ------------------------------------------------------------------
    def _start_hunt(self) -> None:
        rv = self.hunt
        if self.acts_on:
            self.round += 1                          # act mode: round counts every fight
        fighter, policy, intro = self.rivals.begin_fight(rv, self._enemy_round(), self.tier, self.class_id)
        self.rival_now = rv
        self.enemy_kind = "rival"
        self.hunt = None
        self._hunt_entry = {"round": self.round, "choice": "hunt", "hp_pct": round(self.hp / self.max_hp, 4),
                            "rival": rv["rival_id"], "archetype": rv["archetype"]}
        self._plog(self._hunt_entry)
        player = PlayerFighter(self.class_id, self.max_hp, self.hp, self.deck, tuple(self.relics))
        # Old modes: a throw-away Memory and NO Ghost: nothing a rival sees or does reaches the Wolf's memory, the
        # Ghost's study or the intel habits. Act mode (A-019): the Wolf watches every fight, so the run's own.
        self.fight = Fight(player, fighter, policy, **self._watch(), tier=self.tier,
                           round_no=self._enemy_round(), fight_index=self.round - 1, rng=self.rng_deck, remedies=self._remedy_pocket())
        self.phase = "fight"
        self._event("rival_intro", **intro)
        self._apply_fight_debuffs()
        self.fight.start()
        self._drain_fight_events()
        if self.fight.over:                  # A-049: a keepsake or curse can end a fight before the first move
            self._end_fight()

    def _end_rival_fight(self) -> None:
        f = self.fight
        rv = self.rival_now
        won = f.result == "win"
        finisher = f.last_blow_enemy if won else f.last_blow_player
        rec = self.rivals.record(rv, outcome=OUTCOME_WON if won else OUTCOME_LOST, finisher=finisher,
                                 round_no=self.round, current_class=self.class_id, turns=f.turn,
                                 player_hp_pct=f.player.hp_pct, rival_hp_pct=f.mnemos.hp_pct)
        self.turn_log.extend(f.turn_log)          # logged, but marked "enemy": "rival" (analysis leaves them out)
        self.fight_log.append({
            "enemy": "rival", "round": self.round, "rival": rv["rival_id"], "archetype": rv["archetype"],
            "result": f.result, "turns": f.turn, "player_hp_pct": round(f.player.hp_pct, 4),
            "player_min_hp_pct": round(f.player_min_hp_pct, 4), "rival_hp_pct": round(f.mnemos.hp_pct, 4),
            "close_call": rec["close_call"], "finisher": finisher, "damage_by_card": dict(f.damage_by_card),
            "plays_by_card": _plays_by_card(f),
        })
        self._hunt_entry["result"] = "win" if won else "loss"
        texts = rivals_cfg()["texts"]
        name = self.rivals.display_name(rv)
        if self.acts_on:
            self._light_study()
        if won and self.acts_on:
            self.hp = f.player.hp                     # act mode: no catch-your-breath heal (A-020)
            self._keepsakes_fight_won()
            self.fight_log[-1]["thread"] = self._gain_thread("rival")
            self._event("rival_result", won=True, rival=rv["rival_id"], name=name, finisher=finisher,
                        text=texts["victory"].format(name=name))
            self.offers = self._draft_offers(size=self._reward_size())
            self._hunt_draft = True
            self.phase = "draft"
        elif won:
            # Catch your breath after a won hunt too (decision A-011): without it every hunt was pure attrition and
            # rivals ON cut bot run wins from 11.8% to 3.6%.
            rest = int(self.max_hp * tier_cfg(self.tier).get("rest_heal", 0))
            self.hp = min(self.max_hp, f.player.hp + rest)
            if self.hp > f.player.hp:
                self._event("rest", healed=self.hp - f.player.hp)
            self._event("rival_result", won=True, rival=rv["rival_id"], name=name, finisher=finisher,
                        text=texts["victory"].format(name=name))
            self.offers = self._draft_offers()      # the prize: a normal Draft
            self._hunt_draft = True
            self.phase = "draft"
        else:
            # Losing a rival fight does NOT end the run: Red escapes with 25% of max HP (or what she has left).
            floor = math.ceil(rivals_cfg()["escape_hp_pct"] * self.max_hp)
            self.hp = max(floor, f.player.hp)
            self._event("rival_result", won=False, rival=rv["rival_id"], name=name, finisher=finisher,
                        ascendant="ascendant" in rv["traits"], text=texts["defeat"].format(name=name))
            if self.acts_on:
                self.enemy_kind = "wolf"
                if acts_cfg()["lose_ends_run"]["rival"]:
                    self.hp = f.player.hp
                    self.phase = "lost"
                    self._event("phase", phase="lost")
                    return
                self._continue()
            else:
                self._start_next_fight()
            return
        self._event("phase", phase=self.phase)

    # ------------------------------------------------------------------
    # The node map (A-016). Everything below only runs when Run(map=True).
    # ------------------------------------------------------------------
    def _begin_stretch(self) -> None:
        """The Wolf is beaten: build the stops leading to the next Wolf (from the run's own map stream)."""
        self.stretch = generate_stretch(self.seed, self.round, folk_on=self.folk is not None,
                                        rivals_on=self.rivals is not None, hunt_rounds=hunt_rounds())
        self.pos = self.stretch["from"]
        self.visited = {self.pos}
        self._node = None
        self.clearing = []
        self.hunt = None

    def _offer_reward(self, source: str) -> None:
        """A card reward after a won fight: pick 1 of the offers, or Skip for +max HP (the normal Draft).
        Act mode: an act boss pays RARE cards only (Slay the Spire)."""
        if self.acts_on:
            rare = acts_cfg()["rewards"]["boss_card_rarity"] if source == "boss" else None
            if source == "event":                   # a card reward from a ? event (A-031)
                rare, self._event_card_rarity = self._event_card_rarity, None
            self.offers = self._draft_offers(size=self._reward_size(), min_rarity=rare,
                                             odds="elite" if source in ("elite", "boss") else "normal")
            # A-046: later acts, a fight's card reward may come already upgraded (Slay the Spire)
            chance = acts_cfg().get("card_rewards", {}).get("upgrade_chance", {}).get(str(self.act), 0)
            self.offer_upgraded = [self.rng_upgrade.random() < chance for _ in self.offers]
        else:
            self.offers = self._draft_offers()
        self._draft_source = source
        self.phase = "draft"

    def _continue(self) -> None:
        """A stop is finished: back to the map (map mode), or straight to the next Wolf fight (old path).
        Act mode first shows any rewards still waiting (card, keepsake, next act)."""
        if self.acts_on:
            self._next_step()
        elif self.map_on:
            self.phase = "path"
            self._event("phase", phase="path")
        else:
            self._start_next_fight()

    def _plog(self, entry: dict) -> None:
        """One path_log entry per node visited. In map mode it also says where on the map it happened."""
        if self.map_on and self._node is not None:
            entry.update(row=self._node["row"], kind=self._node["kind"], node=self._node["id"])
            if self.acts_on:
                entry["act"] = self.act
                entry["thread"] = self.thread         # how much thread Red has as this entry is logged (A-026)
                entry["night"] = self.night           # the night when this entry is logged (A-032)
                if self._node["kind"] == "mystery":
                    entry["mystery"] = self._mystery_as   # what this ? stop turned out to be (A-031)
        self.path_log.append(entry)

    def _reachable(self) -> list[str]:
        return [b for a, b in self.stretch["edges"] if a == self.pos]

    def _visit_node(self, node: dict) -> None:
        self._node = node
        self.pos = node["id"]
        self.visited.add(node["id"])
        kind = node["kind"]
        hp_pct = round(self.hp / self.max_hp, 4)
        mcfg = map_cfg()
        self._mystery_as = None
        if self.acts_on:
            self._advance_night(acts_cfg()["night"]["per_stop"])     # walking to a stop takes time (A-032)
        if kind == "wolf":
            if self.acts_on:
                self._start_act_wolf(node)
            else:
                self._start_next_fight()
        elif kind == "elite":
            self._start_beast(elite=True)
        elif kind == "treasure":
            self._pending = [("keepsake", "treasure")]
            self._next_step()
        elif kind == "campfire":
            if self._campfire_actions():
                self.phase = "campfire"
                self._event("phase", phase="campfire")
            else:                                           # no rest allowed and nothing to upgrade
                self._plog({"round": self.round, "choice": "rest", "hp_pct": hp_pct, "healed": 0})
                self._continue()
        elif kind == "draft":
            dn = mcfg["draft_node"]
            self.offers = self._draft_offers(size=max(dn["size"], self.next_draft_size), min_rarity=dn["min_rarity"])
            self._draft_source = "node"
            self.phase = "draft"
        elif kind == "forge":
            if any(not c.upgraded for c in self.deck):
                self.phase = "forge"
            else:                                           # nothing left to upgrade: the stop is just a rest by the fire
                self._plog({"round": self.round, "choice": "forge", "hp_pct": hp_pct, "card": None})
                self._continue()
        elif kind == "sanctum":
            self._sanctum(hp_pct)
        elif kind == "clearing":
            self.clearing = self.folk.draw_clearing(self) if self.folk is not None else []
            if self.clearing:
                self.phase = "clearing"
            else:
                self._plog({"round": self.round, "choice": "clearing", "hp_pct": hp_pct, "present": [], "npc": None,
                            "gift": False, "rapport": None})
                self._continue()
        elif kind == "hunt":
            self.hunt = self.rivals.draw_hunt(self.round + (1 if self.acts_on else 0))
            self._start_hunt()
        elif kind == "fight":
            self._start_beast()
        elif kind == "peddler":
            self._open_peddler()
        elif kind == "mystery":
            self._open_mystery()
        else:                                               # keepsake
            if self._relic_offers():
                self.phase = "relic"
            else:
                self.offers = []
                self._relic_done(hp_pct, None)

    def _relic_done(self, hp_pct: float, rid) -> None:
        # Relic stops have no Sanctum, so they include a small rest (FUN_REPORT D4).
        before = self.hp
        self.hp = min(self.max_hp, self.hp + int(self.max_hp * mnemos_cfg()["relic_round_heal"]))
        self._plog({"round": self.round, "choice": "relic", "hp_pct": hp_pct, "offers": list(self.offers),
                    "picked": rid, "healed": self.hp - before})
        self._event("relic", picked=rid, healed=self.hp - before)
        self._continue()

    def _sanctum(self, hp_pct: float) -> None:
        heal = int(self.max_hp * tier_cfg(self.tier)["sanctum_heal"])
        if self.folk is not None:
            heal += self.folk.sanctum_bonus()      # the Beekeeper's jar
        before = self.hp
        self.hp = min(self.max_hp, self.hp + heal)
        self._plog({"round": self.round, "choice": "sanctum", "hp_pct": hp_pct, "healed": self.hp - before})
        self._event("sanctum", healed=self.hp - before)
        self._continue()

    # Lesser beasts: one fight, a card for the win. Like a Hunt, but a loss ends the run.
    def _start_beast(self, elite: bool = False) -> None:
        pick_rng = random.Random(f"{self.seed}-beast-pick-{self._node['id']}")
        beast_id = pick_elite(pick_rng, self.act) if elite else pick_beast(pick_rng, self.act if self.acts_on else None)
        if self.acts_on:
            self.round += 1                          # act mode: round counts every fight
        scale = {}
        if self.acts_on:
            sc = acts_cfg()["elites" if elite else "beasts"]
            # the night makes beasts and elites stronger (A-032), on top of the act's own multipliers
            scale = {"salt": f"-{self._node['id']}",
                     "hp_scale": sc["hp_mult"][self.act - 1] * (1 + self._night_bonus("hp")),
                     "dmg_scale": sc["dmg_mult"][self.act - 1] * (1 + self._night_bonus("dmg"))}
            self._fight_night = (self.night, self._night_stage())
        fighter, policy, intro = begin_beast_fight(beast_id, self.seed, self._enemy_round(), self.tier, **scale)
        self.enemy_kind = "elite" if elite else "beast"
        self.beast_now = beast_id
        self._hunt_entry = {"round": self.round, "choice": "elite" if elite else "fight",
                            "hp_pct": round(self.hp / self.max_hp, 4), "beast": beast_id}
        self._plog(self._hunt_entry)
        player = PlayerFighter(self.class_id, self.max_hp, self.hp, self.deck, tuple(self.relics))
        # Stretch map: same isolation as a Hunt (a throw-away Memory and NO Ghost). Act mode: the Wolf watches.
        self.fight = Fight(player, fighter, policy, **self._watch(), tier=self.tier,
                           round_no=self._enemy_round(), fight_index=self.round - 1, rng=self.rng_deck, remedies=self._remedy_pocket())
        self.phase = "fight"
        if self.acts_on:
            intro.update(night=self.night, night_stage=self._night_stage(),
                         night_name=acts_cfg()["night"]["stages"][self._night_stage()]["name"])
        self._event("beast_intro", **intro)
        self._apply_fight_debuffs()
        self.fight.start()
        self._drain_fight_events()
        if self.fight.over:                  # A-049: a keepsake or curse can end a fight before the first move
            self._end_fight()

    def _end_beast_fight(self) -> None:
        f = self.fight
        won = f.result == "win"
        kind = self.enemy_kind                    # "beast" | "elite"
        self.turn_log.extend(f.turn_log)          # logged, but marked "enemy": "beast"/"elite" (analysis leaves them out)
        self.fight_log.append({
            "enemy": kind, "round": self.round, **({"act": self.act} if self.acts_on else {}), "beast": self.beast_now, "result": f.result, "turns": f.turn,
            "player_hp_pct": round(f.player.hp_pct, 4), "player_min_hp_pct": round(f.player_min_hp_pct, 4),
            "beast_hp_pct": round(f.mnemos.hp_pct, 4), "damage_by_card": dict(f.damage_by_card),
            "plays_by_card": _plays_by_card(f),
        })
        if self.acts_on:                          # the Ghost watched this fight too: how well did it read her?
            self.fight_log[-1]["prediction_accuracy"] = _accuracy(f.turn_log)
            self.fight_log[-1].update(night=self._fight_night[0], night_stage=self._fight_night[1])
        self._hunt_entry["result"] = "win" if won else "loss"
        self.hp = f.player.hp
        self.enemy_kind = "wolf"
        self.beast_now = None
        if self.acts_on:
            self._end_act_beast(kind, won)
            return
        if not won:
            # Like a lost Hunt (A-018): Red escapes with 25% of max HP (or what she has), no reward, and walks on.
            # A small fight should threaten, not end the run before the Wolf has learned much (the experiment).
            from engine.rivals import rivals_cfg
            self.hp = max(self.hp, math.ceil(rivals_cfg()["escape_hp_pct"] * self.max_hp))
            self._event("beast_escape", hp=self.hp)
            self._continue()
            return
        rest = int(self.max_hp * map_cfg()["beast_rest_heal"])
        if rest and self.hp < self.max_hp:
            healed = min(self.max_hp, self.hp + rest) - self.hp
            self.hp += healed
            self._event("rest", healed=healed)
        self._offer_reward("beast")
        self._event("phase", phase="draft")

    # ------------------------------------------------------------------
    # The three acts (A-019). Everything below only runs when Run(map=True) (act mode).
    # ------------------------------------------------------------------
    def _watch(self) -> dict:
        """Memory and player model for a non-Wolf fight. Act mode: the Wolf watches every fight from the trees, so
        the run's own Memory and the Ghost (it snapshots each turn; beasts never PREDICT, they have no Pounce).
        Old modes: a throw-away Memory and no Ghost, as before."""
        if self.acts_on:
            return {"memory": self.memory, "predictor": self.predictor, "shadow_predict": True}
        return {"memory": Memory()}

    def _enemy_round(self) -> int:
        """The round number a beast, elite or rival is built for. Act mode: from the act and the row."""
        if self.acts_on and self._node is not None:
            return act_level(self.act, self._node["row"])
        return self.round

    def _begin_act(self, act: int) -> None:
        """A new act: its whole map (all of it visible), Red at the start node."""
        self.act = act
        self.stretch = generate_act(self.seed, act, folk_on=self.folk is not None, rivals_on=self.rivals is not None)
        self.pos = self.stretch["from"]
        self.visited = {self.pos}
        self._node = None
        self.clearing = []
        self.hunt = None
        self.phase = "path"
        self._event("act", act=act, name=acts_cfg()["act_names"][act - 1], age=self._wolf_age())
        self._event("phase", phase="path")

    def _wolf_age(self) -> str:
        return acts_cfg()["wolf"]["ages"][max(0, self.act - 1)]

    def _next_step(self) -> None:
        """Show the next waiting reward (card, keepsake, next act); with nothing waiting, back to the map."""
        while self._pending:
            kind, arg = self._pending.pop(0)
            if kind == "card":
                self._offer_reward(arg)
                if self.offers:
                    self._event("phase", phase="draft")
                    return
                self._draft_source = None
            elif kind == "keepsake":
                if self._offer_keepsakes(arg):
                    self._event("phase", phase="relic")
                    return
            elif kind == "act":
                self._begin_act(self.act + 1)
                return
        self.phase = "path"
        self._event("phase", phase="path")

    def _light_study(self) -> None:
        """After a beast, elite or rival fight: the Ghost's light study (a few training steps, no screen)."""
        if self.predictor is None or not hasattr(self.predictor, "adapt"):
            return
        steps = acts_cfg()["study"]["light_steps"]
        try:
            study = self.predictor.adapt(self.memory.records, steps=steps)
        except TypeError:                      # a player model without the steps option: its normal study
            study = self.predictor.adapt(self.memory.records)
        self._event("watched", light=True, **(study or {}))

    def _start_act_wolf(self, node: dict) -> None:
        """The Wolf: the act boss, or the stalk node mid-act. Full study + intel first (if Red has fought before)."""
        self.round += 1
        self.enemy_kind = "wolf"
        self.wolf_node = node
        self.hunt = None
        self._hunt_entry = {"round": self.round, "choice": "wolf", "hp_pct": round(self.hp / self.max_hp, 4),
                            "boss": bool(node.get("boss"))}
        self._plog(self._hunt_entry)
        if node.get("boss"):                     # how dark it got on the way to this act's boss (A-032)
            self.night_log.append({"act": self.act, "night": self.night, "stage": self._night_stage()})
        if self.memory.records:
            self._study_and_intel()
        w = acts_cfg()["wolf"]
        mult = (w["boss_hp_mult"] if node.get("boss") else w["stalk_hp_mult"])[self.act - 1]
        # A-034: the night reaches the Wolf. The later Red arrives, the stronger it is (+boss_hp / +boss_dmg of the
        # stage). This is a new difference BETWEEN players, so the fight log records the stage (_log_wolf_fight).
        self._fight_night = (self.night, self._night_stage())
        mult *= 1 + self._night_bonus("boss_hp")
        self._begin_wolf_fight(node["round"], int(round(mnemos_max_hp(node["round"], self.tier) * mult)),
                               night_dmg_mult=1 + self._night_bonus("boss_dmg"))   # read by engine.mnemos.make_intent

    def _end_act_wolf(self) -> None:
        f = self.fight
        node = self.wolf_node
        self.hp = f.player.hp                    # no catch-your-breath heal in act mode (A-020)
        self._log_wolf_fight(f)
        self._hunt_entry["result"] = "win" if f.result == "win" else "loss"
        self.clearing = []
        self.hunt = None
        self.wolf_node = None
        if f.result != "win":
            self.phase = "lost"
            self._event("phase", phase="lost")
            return
        self._keepsakes_fight_won()
        if node.get("boss"):
            self.acts_cleared += 1
            if self.act >= self.acts:
                self.phase = "won"
                self._event("phase", phase="won")
                return
            self.fight_log[-1]["thread"] = self._gain_thread("boss")
            self._dawn()
            # After an act boss: heal (all missing HP at tiers 0-1, 75% at 2-3), a rare card, 1 of 3 boss keepsakes
            share = acts_cfg()["boss_heal"][str(self.tier)]
            healed = int(math.ceil((self.max_hp - self.hp) * share))
            self.hp += healed
            self._event("rest", healed=healed)
            self._pending = [("card", "boss"), ("keepsake", "boss"), ("act", None)]
        else:
            self.fight_log[-1]["thread"] = self._gain_thread("wolf")
            self._pending = [("card", "wolf"), ("keepsake", "wolf")]   # the stalk pays like an elite
        self._next_step()

    def _end_act_beast(self, kind: str, won: bool) -> None:
        """Act mode: after a beast or elite fight. The Ghost studies it (light), then rewards or an escape."""
        self._light_study()
        if not won:
            if acts_cfg()["lose_ends_run"][kind]:
                self.phase = "lost"
                self._event("phase", phase="lost")
                return
            self.hp = max(self.hp, math.ceil(acts_cfg()["escape_hp_pct"] * self.max_hp))
            self._event("beast_escape", hp=self.hp)
            self._continue()
            return
        self._keepsakes_fight_won()
        self.fight_log[-1]["thread"] = self._gain_thread(kind)
        self._pending = [("card", kind)] + ([("keepsake", "elite")] if kind == "elite" else [])
        self._next_step()

    def _reward_size(self) -> int:
        """Cards in a card reward: 3 (4 after a Skip), minus the Spinning Wheel's 1."""
        size = max(self.next_draft_size, acts_cfg()["rewards"]["card_size"])
        return max(1, size + int(ks.passive(ks.counts(self.relics), "reward_size")))

    def _keepsakes_fight_won(self) -> None:
        """'After each won fight' keepsakes (Heel of Bread, Rowan Berries)."""
        healed = 0
        for _, e, n in ks.effects_for(ks.counts(self.relics), "fight_won"):
            amt = e["amount"] * n if e["op"] == "heal" else int(self.max_hp * e["amount"] * n)
            before = self.hp
            self.hp = min(self.max_hp, self.hp + amt)
            healed += self.hp - before
        if healed:
            self._event("rest", healed=healed)

    def _gain_keepsake(self, rid: str) -> None:
        self.relics.append(rid)
        for _, e, _n in ks.effects_for(ks.counts([rid]), "pickup"):
            if e["op"] == "max_hp":          # Rosemary Sprig (+6, heals 6), Game Bag (-10)
                self.max_hp = max(1, self.max_hp + e["amount"])
                self.hp = max(1, min(self.max_hp, self.hp + max(0, e["amount"])))
            elif e["op"] == "thread":        # Spool of Red Thread (A-028)
                self._add_thread(e["amount"], "keepsake")
            elif e["op"] == "curse":         # A-049: a boss keepsake's price (a named curse, or random ones)
                for _ in range(e.get("count", 1)):
                    self.deck.append(OwnedCard(e.get("id") or self.rng_keepsake.choice(curse_ids())))
            elif e["op"] == "remove_curses":  # A-049: Silver Bell
                self.deck = [c for c in self.deck if not c.card.is_curse]
            elif e["op"] == "upgrade_random":  # A-049
                options = [c for c in self.deck if not c.upgraded and not c.card.is_curse]
                for c in self.rng_keepsake.sample(options, k=min(e["amount"], len(options))):
                    c.upgraded = True

    def _offer_keepsakes(self, source: str) -> bool:
        """treasure / elite / wolf: one keepsake, tier rolled 50/33/17. boss: choose 1 of 3 boss keepsakes."""
        r = acts_cfg()["rewards"]
        if source == "boss":
            pool = self._ks_pool("boss")
            offers = self.rng_keepsake.sample(pool, k=min(r["boss_keepsake_choices"], len(pool)))
        else:
            tiers = r["keepsake_tiers"]
            names = sorted(tiers)
            tier = self.rng_keepsake.choices(names, weights=[tiers[t] for t in names])[0]
            order = [tier] + [t for t in ("common", "uncommon", "rare") if t != tier]   # empty tier: try the others
            offers = []
            for t in order:
                pool = self._ks_pool(t)
                if pool:
                    offers = [self.rng_keepsake.choice(pool)]
                    break
        self.offers = offers
        self._relic_source = source
        if offers:
            self.phase = "relic"
        elif source == "treasure":
            # an empty chest is still a map stop the player chose: log it so the experiment's path_log is complete
            self._plog({"round": self.round, "choice": "relic", "hp_pct": round(self.hp / self.max_hp, 4),
                        "offers": [], "picked": None, "source": "treasure"})
            self._relic_source = None
        return bool(offers)

    def _keepsake_done(self, hp_pct: float, rid) -> None:
        entry = {"round": self.round, "choice": "relic", "hp_pct": hp_pct, "offers": list(self.offers),
                 "picked": rid, "source": self._relic_source}
        self.keepsake_log.append({**entry, "act": self.act})
        if self._relic_source == "treasure":
            self._plog(entry)                     # a treasure is a map stop; elite/boss keepsakes are rewards
        self._event("relic", picked=rid, healed=0, source=self._relic_source)
        self._relic_source = None
        self._continue()

    # ------------------------------------------------------------------
    # Thread and the Peddler (A-026 to A-028). Act mode only.
    # ------------------------------------------------------------------
    def _add_thread(self, amount: int, source: str) -> None:
        self.thread += amount
        self.thread_earned += amount
        self._event("thread", gained=amount, source=source, thread=self.thread)

    def _gain_thread(self, kind: str) -> int:
        """A won fight drops thread: a random amount from acts.json thread.drops[kind] (beast, rival, elite, wolf =
        the stalk, boss), plus the Magpie Feather's share. Its own random stream, so it never moves other dice."""
        lo, hi = acts_cfg()["thread"]["drops"][kind]
        amount = self.rng_thread.randint(lo, hi)
        bonus = ks.passive(ks.counts(self.relics), "thread_mult")
        if kind in ("beast", "elite"):
            bonus += self._night_bonus("thread")     # the night: beasts drop more thread (A-032)
        amount = max(0, int(round(amount * (1 + bonus))))     # A-049: the Witch's Bargain can bring it to 0
        self._add_thread(amount, kind)
        self._roll_remedy(kind)
        return amount

    # ------------------------------------------------------------------
    # Remedies (A-042, Slay the Spire's potions). Act mode with remedies=True only.
    # ------------------------------------------------------------------
    def _remedy_pocket(self) -> list | None:
        return self.remedies if self.remedies_on else None

    def _random_remedy(self, rng: random.Random) -> str:
        w = remedies_cfg()["rarity_weights"]
        rarity = rng.choices(sorted(w), weights=[w[r] for r in sorted(w)])[0]
        return rng.choice([r["id"] for r in remedies_cfg()["remedies"] if r["rarity"] == rarity])

    def _roll_remedy(self, kind: str) -> None:
        """After a won fight: maybe a remedy. Each miss makes the next one likelier, each find less (like the Spire)."""
        if not self.remedies_on:
            return
        cfg = remedies_cfg()
        hit = self.rng_remedy.random() < self.remedy_chance
        self.remedy_chance = min(1.0, max(0.0, self.remedy_chance + (-cfg["drop_step"] if hit else cfg["drop_step"])))
        if not hit:
            return
        rid = self._random_remedy(self.rng_remedy)
        if len(self.remedies) >= cfg["slots"]:
            self.remedy_log.append({"act": self.act, "round": self.round, "event": "full", "id": rid, "source": kind})
            self._event("remedy_full", id=rid, name=remedy_defs()[rid]["name"])
            return
        self.remedies.append(rid)
        self.remedy_log.append({"act": self.act, "round": self.round, "event": "found", "id": rid, "source": kind})
        self._event("remedy_found", id=rid, name=remedy_defs()[rid]["name"])

    def _price(self, base: int) -> int:
        """What the Peddler asks today: the stock price minus the Peddler's Favour discount (never below 1)."""
        discount = min(0.9, ks.passive(ks.counts(self.relics), "discount"))
        return max(1, int(round(base * (1 - discount))))

    def _remove_price(self) -> int:
        r = acts_cfg()["peddler"]["remove"]
        return self._price(r["base"] + r["step"] * self.removals)

    def _open_peddler(self) -> None:
        """Red reaches the Peddler's stall. The stock comes from the node's own seeded generator (so it does not
        depend on what she did before, and it never moves the draft's, chests' or Wolf's dice)."""
        cfg = acts_cfg()["peddler"]
        rng = random.Random(f"{self.seed}-peddler-{self._node['id']}")
        # Cards: like a Draft (class + shared pool, rarity-weighted, no two the same), price by rarity
        pool = list(self._card_pool())
        stock_cards: list[dict] = []
        for _ in range(cfg["cards"]):
            taken = {it["id"] for it in stock_cards}
            by_rarity = {r: [c for c in pool if c.rarity == r and c.id not in taken] for r in RARITY_WEIGHTS}
            rarities = [r for r in RARITY_WEIGHTS if by_rarity[r]]
            if not rarities:
                break
            r = rng.choices(rarities, weights=[RARITY_WEIGHTS[x] for x in rarities])[0]
            c = self._pick_card(rng, by_rarity[r])
            stock_cards.append({"id": c.id, "price": rng.randint(*cfg["card_price"][r]), "sale": False, "sold": False})
        if stock_cards:                                      # one card is on sale (half price)
            it = stock_cards[rng.randrange(len(stock_cards))]
            it.update(price=int(it["price"] * cfg["sale_mult"]), sale=True)
        # Keepsakes: tier rolled like a chest's, no two the same
        tiers = acts_cfg()["rewards"]["keepsake_tiers"]
        names = sorted(tiers)
        stock_keep: list[dict] = []
        for _ in range(cfg["keepsakes"]):
            tier = rng.choices(names, weights=[tiers[t] for t in names])[0]
            taken = {it["id"] for it in stock_keep}
            for t in [tier] + [x for x in ("common", "uncommon", "rare") if x != tier]:   # empty tier: try the others
                options = [rid for rid in self._ks_pool(t) if rid not in taken]
                if options:
                    rid = rng.choice(options)
                    stock_keep.append({"id": rid, "tier": t, "price": rng.randint(*cfg["keepsake_price"][t]),
                                       "sold": False})
                    break
        stock_rem: list[dict] = []
        if self.remedies_on:                                 # remedies: their own generator, so card/keepsake stock is unchanged
            rrng = random.Random(f"{self.seed}-peddler-remedy-{self._node['id']}")
            for _ in range(remedies_cfg()["peddler"]):
                rid = self._random_remedy(rrng)
                stock_rem.append({"id": rid, "price": rrng.randint(*remedies_cfg()["price"][remedy_defs()[rid]["rarity"]]),
                                  "sold": False})
        self.peddler = {"node": self._node["id"], "cards": stock_cards, "keepsakes": stock_keep, "removed": None,
                        "bought": [], "thread_in": self.thread, "remedys": stock_rem}
        self.phase = "peddler"
        self._event("phase", phase="peddler")

    def _peddler_actions(self) -> list[dict]:
        p, cfg = self.peddler, acts_cfg()["peddler"]
        acts = [{"type": "leave"}]
        for item in ("card", "keepsake", "remedy"):
            for i, it in enumerate(p.get(item + "s", [])):
                if item == "remedy" and len(self.remedies) >= remedies_cfg()["slots"]:
                    break                                    # pockets full
                if not it["sold"] and self._price(it["price"]) <= self.thread:
                    acts.append({"type": "buy", "item": item, "index": i})
        if (p["removed"] is None and len(self.deck) > cfg["remove"]["min_deck"]
                and self._remove_price() <= self.thread):
            acts += [{"type": "remove", "slot": i} for i in range(len(self.deck))]
        return acts

    def _peddler_step(self, action: dict, hp_pct: float) -> None:
        p = self.peddler
        t = action["type"]
        if t == "buy":
            it = p[action["item"] + "s"][action["index"]]
            price = self._price(it["price"])
            self.thread -= price
            self.thread_spent += price
            it["sold"] = True
            p["bought"].append({"item": action["item"], "id": it["id"], "price": price})
            if action["item"] == "card":
                self.deck.append(OwnedCard(it["id"]))
            elif action["item"] == "remedy":
                self.remedies.append(it["id"])
                self.remedy_log.append({"act": self.act, "round": self.round, "event": "bought", "id": it["id"],
                                        "source": "peddler", "price": price})
            else:
                self._gain_keepsake(it["id"])
                self.keepsake_log.append({"round": self.round, "choice": "relic", "hp_pct": hp_pct,
                                          "offers": [k["id"] for k in p["keepsakes"]], "picked": it["id"],
                                          "source": "peddler", "act": self.act})
            self._event("buy", item=action["item"], id=it["id"], price=price, thread=self.thread)
        elif t == "remove":
            price = self._remove_price()
            card = self.deck.pop(action["slot"])
            self.thread -= price
            self.thread_spent += price
            self.removals += 1
            p["removed"] = card.card_id + ("+" if card.upgraded else "")
            self._event("remove", card=card.card_id, name=card.stats.name, price=price, thread=self.thread)
        else:                                                # leave: one path_log entry for the whole visit
            entry = {"round": self.round, "choice": "peddler", "hp_pct": hp_pct, "thread_in": p["thread_in"],
                     "spent": p["thread_in"] - self.thread, "bought": list(p["bought"]), "removed": p["removed"],
                     "stock": {"cards": [c["id"] for c in p["cards"]], "keepsakes": [k["id"] for k in p["keepsakes"]]}}
            self._plog(entry)
            self.shop_log.append({**entry, "act": self.act})
            self.peddler = None
            self._event("leave")
            self._continue()

    # ------------------------------------------------------------------
    # Mysteries, the ? stops (A-031; content in engine/data/events.json, helpers in engine/mysteries.py).
    # Act mode only. A ? turns out to be an event (usually), a beast fight, the Peddler or a chest.
    # ------------------------------------------------------------------
    def _open_mystery(self) -> None:
        """Red reaches a ? stop. Its own seeded generator decides what it is, picks the event and rolls every
        gamble in it, so it never moves the draft's, chests' or Wolf's dice."""
        rng = random.Random(f"{self.seed}-mystery-{self._node['id']}")
        odds = acts_cfg()["mystery"]["turns_into"]
        kinds = sorted(odds)
        kind = rng.choices(kinds, weights=[odds[k] for k in kinds])[0]
        ev_id = mys.pick_event(rng, self.act, self.events_seen) if kind == "event" else None
        if kind == "event" and ev_id is None:          # every event already met this run: a beast instead
            kind = "fight"
        self._mystery_as = kind
        self._event("mystery_roll", became=kind)
        if kind == "fight":
            self._start_beast()
        elif kind == "peddler":
            self._open_peddler()
        elif kind == "treasure":
            self._pending = [("keepsake", "treasure")]
            self._next_step()
        else:
            self._begin_event(ev_id, rng)

    def _begin_event(self, ev_id: str, rng: random.Random) -> None:
        """Show an event (tests call this directly to pick one)."""
        self.events_seen.append(ev_id)
        self.mystery = {"id": ev_id, "rng": rng, "hp_pct": round(self.hp / self.max_hp, 4), "choice": None,
                        "ops": [], "card_op": None, "fight": None, "outcome": [], "texts": [], "rewards": []}
        self.phase = "mystery"
        self._event("phase", phase="mystery", event=ev_id)

    def _mystery_actions(self) -> list[dict]:
        m = self.mystery
        if m["card_op"]:
            return [{"type": "mystery", "slot": i} for i in mys.card_slots(m["card_op"], self)]
        choices = mys.event_defs()[m["id"]]["choices"]
        return [{"type": "mystery", "choice": i} for i, c in enumerate(choices) if mys.choice_ok(c, self)]

    def _mystery_step(self, action: dict) -> None:
        m = self.mystery
        if "choice" in action:
            ch = mys.event_defs()[m["id"]]["choices"][action["choice"]]
            m["choice"] = ch["id"]
            m["texts"].append(ch["result"])
            self._run_event_ops(list(ch["outcome"]))
            return
        op, m["card_op"] = m["card_op"], None              # Red picked the card for remove / upgrade / transform
        card = self.deck[action["slot"]]
        if op == "remove":
            self.deck.pop(action["slot"])
            m["outcome"].append(f"removed:{card.card_id}")
        elif op == "upgrade":
            card.upgraded = True
            m["outcome"].append(f"upgraded:{card.card_id}")
        else:                                               # transform: a random other card of the pool
            options = [c for c in self._card_pool() if c.id != card.card_id]
            r = m["rng"].choices(list(RARITY_WEIGHTS), weights=list(RARITY_WEIGHTS.values()))[0]
            new = self._pick_card(m["rng"], [c for c in options if c.rarity == r] or options)
            self.deck[action["slot"]] = OwnedCard(new.id)
            m["outcome"].append(f"transformed:{card.card_id}>{new.id}")
            self._event("transform", old=card.stats.name, new=new.name)
        self._run_event_ops(m.pop("ops"))

    def _run_event_ops(self, ops: list[dict]) -> None:
        """Do an event choice's ops in order. A card op (remove/upgrade/transform) pauses until Red picks the card."""
        m = self.mystery
        rng = m["rng"]
        while ops:
            e = ops.pop(0)
            op = e["op"]
            if op in mys.CARD_OPS:
                if mys.card_slots(op, self):
                    m["card_op"], m["ops"] = op, ops
                    self._event("phase", phase="mystery", card_op=op)
                    return
                m["outcome"].append(f"{op}:none")
            elif op == "chance":
                won = rng.random() < e["p"]
                m["outcome"].append("chance:" + ("pass" if won else "fail"))
                m["texts"].append(e["pass_text"] if won else e["fail_text"])
                ops = list(e["pass"] if won else e["fail"]) + ops
            elif op == "heal":
                amt = int(self.max_hp * e["pct"]) if "pct" in e else e["amount"]
                before = self.hp
                self.hp = min(self.max_hp, self.hp + amt)
                m["outcome"].append(f"heal:{self.hp - before}")
            elif op == "lose_hp":                           # an event never kills: at least 1 HP is left
                before = self.hp
                self.hp = max(1, self.hp - e["amount"])
                m["outcome"].append(f"hp:-{before - self.hp}")
            elif op == "max_hp":
                self.max_hp = max(1, self.max_hp + e["amount"])
                self.hp = max(1, min(self.max_hp, self.hp + max(0, e["amount"])))
                m["outcome"].append(f"max_hp:{e['amount']:+d}")
            elif op == "thread":
                if e["amount"] >= 0:
                    self._add_thread(e["amount"], "event")
                else:
                    self.thread -= -e["amount"]
                    self.thread_spent += -e["amount"]
                    self._event("thread", gained=e["amount"], source="event", thread=self.thread)
                m["outcome"].append(f"thread:{e['amount']:+d}")
            elif op == "card":                              # a random card of this rarity, straight into the basket
                pool = [c for c in self._card_pool() if c.rarity == e["rarity"]]
                c = self._pick_card(rng, pool)
                self.deck.append(OwnedCard(c.id))
                m["outcome"].append(f"card:{c.id}")
                self._event("mystery_card", id=c.id, name=c.name)
            elif op == "card_reward":                       # choose 1 of 3, shown after the event
                self._event_card_rarity = e.get("rarity")
                m["rewards"].append(("card", "event"))
                m["outcome"].append("card_reward")
            elif op == "upgrade_random":
                options = [c for c in self.deck if not c.upgraded]
                for c in rng.sample(options, k=min(e["count"], len(options))):
                    c.upgraded = True
                    m["outcome"].append(f"upgraded:{c.card_id}")
            elif op == "keepsake":
                rid = self._event_keepsake(rng, e.get("tier"))
                m["outcome"].append(f"keepsake:{rid}")
            elif op == "curse":                             # A-049: a curse joins the deck (a named one, or random)
                cid = e.get("id") or rng.choice(curse_ids())
                self.deck.append(OwnedCard(cid))
                m["outcome"].append(f"curse:{cid}")
                self._event("mystery_card", id=cid, name=cards()[cid].name)
            elif op == "debuff":                            # Red starts her NEXT fight with it
                self.next_fight_debuffs.append([e["status"], e["amount"]])
                m["outcome"].append(f"debuff:{e['status']}:{e['amount']}")
            elif op == "fight":                             # always the last op: the fight starts after the log
                m["fight"] = e["kind"]
                m["outcome"].append(f"fight:{e['kind']}")
            else:
                raise ValueError(f"unknown event op {op!r}")
        self._finish_mystery()

    def _event_keepsake(self, rng: random.Random, tier: str | None) -> str | None:
        """A keepsake straight from an event: this tier (or rolled 50/33/17 like a chest), any tier if it is empty."""
        tiers = acts_cfg()["rewards"]["keepsake_tiers"]
        if tier is None:
            names = sorted(tiers)
            tier = rng.choices(names, weights=[tiers[t] for t in names])[0]
        for t in [tier] + [x for x in ("common", "uncommon", "rare") if x != tier]:
            pool = self._ks_pool(t)
            if pool:
                rid = rng.choice(pool)
                self._gain_keepsake(rid)
                self.keepsake_log.append({"round": self.round, "choice": "relic", "hp_pct": round(self.hp / self.max_hp, 4),
                                          "offers": [rid], "picked": rid, "source": "event", "act": self.act})
                self._event("relic", picked=rid, healed=0, source="event")
                return rid
        return None

    def _finish_mystery(self) -> None:
        """The event is over: one path_log entry (event id, choice, outcome), then a fight or rewards or the map."""
        m = self.mystery
        entry = {"round": self.round, "choice": "event", "hp_pct": m["hp_pct"], "event": m["id"],
                 "option": m["choice"], "outcome": list(m["outcome"])}
        self._plog(entry)
        self.event_log.append({**entry, "act": self.act})
        self._event("mystery_result", event=m["id"], option=m["choice"], text=" ".join(m["texts"]),
                    outcome=list(m["outcome"]))
        self.mystery = None
        if m["fight"]:
            self._start_beast(elite=m["fight"] == "elite")
            return
        self._pending = list(m["rewards"]) + self._pending
        self._continue()

    def _public_mystery(self) -> dict:
        m = self.mystery
        d = mys.event_defs()[m["id"]]
        out = {"id": m["id"], "title": d["title"], "text": d["text"], "card_op": m["card_op"],
               "choices": [{"index": i, "id": c["id"], "label": c["label"], "hint": c.get("hint", ""),
                            "available": mys.choice_ok(c, self)} for i, c in enumerate(d["choices"])]}
        if m["card_op"]:
            out["card_slots"] = mys.card_slots(m["card_op"], self)
            out["so_far"] = " ".join(m["texts"])
        return out

    # ------------------------------------------------------------------
    # The night (A-032; numbers in acts.json "night"). Act mode only.
    # ------------------------------------------------------------------
    def _night_stage(self) -> int:
        """0 dusk, 1 dark, 2 deep night, 3 witching hour: the last stage whose 'from' the night has reached."""
        stages = acts_cfg()["night"]["stages"]
        return max(i for i, s in enumerate(stages) if self.night >= s["from"])

    def _night_bonus(self, key: str) -> float:
        """hp / dmg / thread / boss_hp / boss_dmg bonus (a share) of the current night stage. 0 outside act mode."""
        if not self.acts_on:
            return 0.0
        return self._night_bonus_at(self._night_stage(), key)

    @staticmethod
    def _night_bonus_at(stage: int, key: str) -> float:
        """The bonus of one stage (0 when the data file has no such key, e.g. an old acts.json)."""
        return acts_cfg()["night"]["stages"][stage].get(key, 0.0)

    def _advance_night(self, hours: int) -> None:
        if hours <= 0:
            return
        before = self._night_stage()
        self.night += hours
        after = self._night_stage()
        if after != before:
            s = acts_cfg()["night"]["stages"][after]
            self._event("night", night=self.night, stage=after, name=s["name"], text=s["text"])

    def _dawn(self) -> None:
        """After an act boss: the night (mostly) lifts. carry_over 0 = a fresh dusk for the next act."""
        before = self.night
        self.night = int(self.night * acts_cfg()["night"]["carry_over"])
        self._event("dawn", night_before=before, night=self.night)

    def _public_night(self) -> dict:
        cfg = acts_cfg()["night"]
        i = self._night_stage()
        s = cfg["stages"][i]
        nxt = cfg["stages"][i + 1]["from"] if i + 1 < len(cfg["stages"]) else None
        return {"value": self.night, "stage": i, "id": s["id"], "name": s["name"], "text": s["text"],
                "next_at": nxt, "stages": len(cfg["stages"]), "hp_bonus": s["hp"], "dmg_bonus": s["dmg"],
                "thread_bonus": s["thread"],
                # A-034: what the night does to the Wolf and to a campfire rest at this stage
                "boss_hp_bonus": s.get("boss_hp", 0.0), "boss_dmg_bonus": s.get("boss_dmg", 0.0),
                "rest_share": self._rest_share()}

    def _apply_fight_debuffs(self) -> None:
        """An event's debuff (Torn, Weary, ...): Red starts this fight with it, like an elite's Curse."""
        for status, amount in self.next_fight_debuffs:
            st.add(self.fight.player, status, amount, fresh=True)
            self._event("status", target="player", status=status, amount=amount, source="event")
        self.next_fight_debuffs = []

    def _pick_card(self, rng: random.Random, options: list):
        """One card from options (all the same rarity). Act mode (A-033): heal cards are offered less often, like
        Slay the Spire keeps healing rare. Other modes: a plain uniform pick, exactly as before."""
        if not self.acts_on:
            return rng.choice(options)
        w = acts_cfg()["heal_offer_weight"]
        return rng.choices(options, weights=[w if c.tag == "heal" else 1.0 for c in options])[0]

    def _campfire_actions(self) -> list[dict]:
        acts = []
        if not ks.passive(ks.counts(self.relics), "no_rest"):
            acts.append({"type": "campfire", "choice": "rest"})
        if any(not c.upgraded for c in self.deck):
            acts.append({"type": "campfire", "choice": "forge"})
        return acts

    def _rest_share(self) -> float:
        """A-034: campfires burn low at night. The share of max HP a rest heals at the current night stage."""
        return acts_cfg()["night"]["stages"][self._night_stage()].get("rest", acts_cfg()["campfire"]["rest"])

    def _campfire_heal(self) -> int:
        heal = int(self.max_hp * self._rest_share())
        if self.folk is not None:
            heal += self.folk.sanctum_bonus()      # the Beekeeper's jar works at the fire too
        return heal

    def _relic_offers(self) -> bool:
        available = [r for r in sorted(relics()) if r not in self.relics and relics()[r].classic and r not in self.locked_keeps]
        self.offers = self.rng_draft.sample(available, k=min(2, len(available)))
        return bool(self.offers)

    def _card_pool(self) -> list:
        """Cards this class can be offered, minus the ones still held back by unlocks (A-035)."""
        act_only = () if self.acts_on else set(acts_cfg().get("act_only_cards", ()))     # A-047
        return [c for c in draft_pool(self.class_id, act=self.acts_on)                         # A-049: act-only flag
                if c.id not in self.locked_cards and c.id not in act_only]

    def _ks_pool(self, tier: str) -> list[str]:
        """Keepsakes of a tier that can be offered, minus the ones still held back by unlocks (A-035)."""
        return [r for r in ks.pool(tier, self.relics) if r not in self.locked_keeps]

    def _draft_offers(self, size: int | None = None, min_rarity: str | None = None,
                      odds: str | None = None) -> list[str]:
        # Copies are allowed since the draw pile (A-015): a card you own can be offered again.
        # min_rarity="uncommon": a Draft stop on the map offers only uncommon or rare cards (A-016).
        # odds="normal" | "elite" (act mode, A-046): Slay the Spire's reward odds plus the rare pity offset.
        self.offer_upgraded = []
        cr = acts_cfg().get("card_rewards") if (self.acts_on and odds) else None
        pool = list(self._card_pool())
        allowed = list(RARITY_WEIGHTS)
        if min_rarity:
            allowed = allowed[allowed.index(min_rarity):]
        offers = []
        for _ in range(size or self.next_draft_size):
            by_rarity = {r: [c for c in pool if c.rarity == r and c.id not in offers] for r in allowed}
            rarities = [r for r in allowed if by_rarity[r]]
            if not rarities:
                break
            if cr:
                base = dict(cr["rarity"][odds])
                base["rare"] = max(0, base["rare"] + self.rare_offset)
                weights = [base[x] for x in rarities]
            else:
                weights = [RARITY_WEIGHTS[x] for x in rarities]
            r = self.rng_draft.choices(rarities, weights=weights)[0]
            offers.append(self._pick_card(self.rng_draft, by_rarity[r]).id)
            if cr:                                          # every common shown makes a rare likelier; a rare resets it
                ro = cr["rare_offset"]
                self.rare_offset = ro["start"] if r == "rare" else min(ro["max"], self.rare_offset + (ro["step"] if r == "common" else 0))
        self.next_draft_size = 3
        return offers

    # ------------------------------------------------------------------
    def legal_actions(self) -> list[dict]:
        if self.phase == "fight":
            return self.fight.legal_actions()
        if self.phase == "blessing":
            return [{"type": "blessing", "pick": i} for i in range(len(self.offers))]
        if self.phase == "path" and self.map_on:
            return [{"type": "map", "node": n} for n in self._reachable()]
        if self.phase == "path":
            acts = [{"type": "path", "choice": "draft"}]
            if any(not c.upgraded for c in self.deck):
                acts.append({"type": "path", "choice": "forge"})
            acts.append({"type": "path", "choice": "sanctum"})
            if self.clearing:
                acts.append({"type": "path", "choice": "clearing"})
            if self.hunt is not None:
                acts.append({"type": "path", "choice": "hunt"})
            return acts
        if self.phase == "clearing":
            acts = []
            for n in self.clearing:
                acts.append({"type": "visit", "npc": n, "gift": False})
                if self.folk.can_gift(n, self):
                    acts.append({"type": "visit", "npc": n, "gift": True})
            return acts
        if self.phase == "draft":
            acts = [] if self.opening_left else [{"type": "draft", "skip": True}]   # the opening draft has no skip
            acts += [{"type": "draft", "pick": i, "replace": None} for i in range(len(self.offers))]
            return acts
        if self.phase == "forge":
            return [{"type": "forge", "slot": i} for i, c in enumerate(self.deck) if not c.upgraded]
        if self.phase == "relic":
            return [{"type": "relic", "skip": True}] + [{"type": "relic", "pick": i} for i in range(len(self.offers))]
        if self.phase == "campfire":
            return self._campfire_actions()
        if self.phase == "peddler":
            return self._peddler_actions()
        if self.phase == "mystery":
            return self._mystery_actions()
        return []

    def step(self, action: dict) -> None:
        if action not in self.legal_actions():
            raise ValueError(f"illegal action in phase {self.phase}: {action!r}")
        t = action["type"]
        if self.phase == "fight":
            if action.get("type") == "remedy":           # log it before it leaves the pocket
                self.remedy_log.append({"act": self.act, "round": self.round, "event": "used", "turn": self.fight.turn,
                                        "id": self.remedies[action["index"]], "enemy": self.enemy_kind})
            self.fight.step(action)
            self._drain_fight_events()
            if self.fight.over:
                self._end_fight()
            return

        hp_pct = round(self.hp / self.max_hp, 4)
        if self.phase == "blessing":
            self._take_blessing(self.offers[action["pick"]])
            return
        if self.phase == "peddler":
            self._peddler_step(action, hp_pct)
            return
        if self.phase == "mystery":
            self._mystery_step(action)
            return
        if t == "map":
            node = next(n for n in self.stretch["nodes"] if n["id"] == action["node"])
            self._visit_node(node)
            return
        if t == "path":
            choice = action["choice"]
            if choice == "draft":
                self.offers = self._draft_offers()
                self.phase = "draft"
            elif choice == "forge":
                self.phase = "forge"
            elif choice == "clearing":
                self.phase = "clearing"
            elif choice == "hunt":
                self._start_hunt()
            else:
                self._sanctum(hp_pct)
            return

        if t == "visit":
            # The Clearing: this round's path choice is spent with one of the folk (design/NPCS.md).
            present = list(self.clearing)
            res = self.folk.visit(action["npc"], action["gift"], self)
            self.clearing = []
            self._plog({"round": self.round, "choice": "clearing", "hp_pct": hp_pct,
                        "present": present, "npc": res["npc"], "gift": res["gift"],
                        "rapport": res["rapport"]})
            self._event("visit", **res)
            self._continue()
            return

        if t == "draft" and self.opening_left:
            # The opening draft: not a path choice, so it goes to draft_log only (source "opening")
            cid = self.offers[action["pick"]]
            self.deck.append(OwnedCard(cid))
            entry = {"round": 0, "choice": "draft", "source": "gift" if self._gift_draft else "opening", "hp_pct": hp_pct,
                     "offers": list(self.offers), "skipped": False, "picked": cid, "replaced": None}
            self.draft_log.append(entry)
            self._event("draft", **{k: v for k, v in entry.items() if k != "round"})
            self.opening_left -= 1
            self._gift_draft = False
            if self.opening_left:
                self.offers = self._draft_offers()
                self._event("phase", phase="draft", opening=True)
            else:
                self._first_stop()
            return

        if t == "draft":
            entry = {"round": self.round, "choice": "draft", "hp_pct": hp_pct, "offers": list(self.offers)}
            hunt_prize = self._hunt_draft
            self._hunt_draft = False
            source, self._draft_source = self._draft_source, None
            if hunt_prize:
                entry["source"] = "hunt"        # the prize for a won Hunt: not one of the player's path choices
            elif source in ("reward", "beast", "elite", "wolf", "boss", "event"):
                entry["source"] = source        # the prize for a won fight on the map: not a path choice either
                hunt_prize = True
            if action.get("skip"):
                self.max_hp += SKIP_MAX_HP
                self.hp += SKIP_MAX_HP
                self.next_draft_size = 4
                entry.update(skipped=True, picked=None)
            else:
                cid = self.offers[action["pick"]]
                card = OwnedCard(cid)
                up = action["pick"] < len(self.offer_upgraded) and self.offer_upgraded[action["pick"]]
                if up:
                    card.upgraded = True                    # A-046: an upgraded reward
                self.deck.append(card)
                entry.update(skipped=False, picked=cid, replaced=None, **({"upgraded": True} if up else {}))
            self.offer_upgraded = []
            if not hunt_prize:
                self._plog(entry)
            self.draft_log.append(entry)
            self._event("draft", **{k: v for k, v in entry.items() if k not in ("round", "row", "kind", "node")})
            self._continue()
            return

        if t == "forge":
            c = self.deck[action["slot"]]
            c.upgraded = True
            self._plog({"round": self.round, "choice": "forge", "hp_pct": hp_pct, "card": c.card_id})
            self._event("forge", card=c.stats.name)
            self._continue()
            return

        if t == "relic":
            if action.get("skip"):
                rid = None
            else:
                rid = self.offers[action["pick"]]
                if self.acts_on:
                    self._gain_keepsake(rid)
                else:
                    self.relics.append(rid)
            if self.acts_on:
                self._keepsake_done(hp_pct, rid)
            else:
                self._relic_done(hp_pct, rid)
            return

        if t == "campfire":
            if action["choice"] == "forge":
                self.phase = "forge"
                self._event("phase", phase="forge")
            else:
                heal = self._campfire_heal()
                before = self.hp
                self.hp = min(self.max_hp, self.hp + heal)
                self._plog({"round": self.round, "choice": "rest", "hp_pct": hp_pct, "healed": self.hp - before})
                self._event("sanctum", healed=self.hp - before)
                self._continue()
            return

    # ------------------------------------------------------------------
    def _drain_fight_events(self) -> None:
        self.events.extend(self.fight.pop_events())

    def _event(self, kind: str, **data) -> None:
        data["type"] = kind
        self.events.append(data)

    def pop_events(self) -> list[dict]:
        ev, self.events = self.events, []
        return ev

    def public_state(self) -> dict:
        out = {
            "phase": self.phase, "round": self.round, "rounds": self.rounds, "tier": self.tier,
            "class": self.class_id, "hp": self.hp, "max_hp": self.max_hp,
            "deck": [{"id": c.card_id, "name": c.stats.name, "upgraded": c.upgraded, "text": c.stats.text}
                     for c in self.deck],
            "relics": list(self.relics), "max_slots": self.max_slots,
            # one entry per keepsake with its count (stacking keepsakes: the number on the icon)
            "keepsakes": ks.public(self.relics),
        }
        if self.remedies_on:                              # A-042: the pocket, with what each remedy does
            out["remedies"] = [{"index": i, "id": rid, "name": remedy_defs()[rid]["name"], "text": remedy_defs()[rid]["text"]}
                               for i, rid in enumerate(self.remedies)]
            out["remedy_slots"] = remedies_cfg()["slots"]
        if self.phase == "blessing":
            out["gifts"] = [self._gift_public(i, gf) for i, gf in enumerate(self.gifts)]
            out["greeting"] = self.gift_greeting
        if self.rivals is not None or self.map_on:
            out["enemy"] = self.enemy_kind
        if self.acts_on:
            cfg = acts_cfg()
            out.update(act=self.act, acts=self.acts, act_name=cfg["act_names"][max(0, self.act - 1)],
                       wolf_age=self._wolf_age(), wolf_age_index=max(0, self.act - 1), acts_cleared=self.acts_cleared,
                       thread=self.thread, night=self._public_night())
            if self.next_fight_debuffs:                   # an event's debuff waiting for the next fight (A-031)
                out["next_fight_debuffs"] = [{"status": s, "amount": a} for s, a in self.next_fight_debuffs]
        if self.phase == "fight":
            out["hp"] = self.fight.player.hp           # live HP during a fight (run HP is synced after it)
            out["fight"] = self.fight.public_state()
            if self.enemy_kind == "rival":
                # no Gaze and no Pounce against a rival; the Wolf's intel does not apply
                out["fight"]["mnemos"].update(certainty=0, kairos_ready_in=99)
                out["rival"] = self.rivals.describe(self.rival_now) | {"hp": self.fight.mnemos.hp}
            elif self.enemy_kind in ("beast", "elite"):
                d = beast_defs()[self.beast_now]
                out["fight"]["mnemos"].update(certainty=0, kairos_ready_in=99)
                out["beast"] = {"id": self.beast_now, "name": d["name"], "blurb": d["blurb"],
                                "gimmick": d["gimmick"]["text"], "hp": self.fight.mnemos.hp,
                                "elite": bool(d.get("elite"))}
            else:
                if self.last_intel:
                    out["intel"] = {"lines": [l["text"] for l in self.last_intel["lines"]],
                                    "eyes": self.last_intel["eyes"], "relearn": self.last_intel["relearn"]}
                if self.acts_on and self.wolf_node is not None:
                    # which Wolf this is: the act boss or the stalk, and its age (the art draws act 1 young ...)
                    st = self._fight_night[1]
                    out["wolf"] = {"boss": bool(self.wolf_node.get("boss")), "act": self.act,
                                   "age": self._wolf_age(), "age_index": self.act - 1,
                                   "round": self.wolf_node["round"],
                                   # A-034: the stage the Wolf was met at and what it added
                                   "night_stage": st, "night_name": acts_cfg()["night"]["stages"][st]["name"],
                                   "night_hp_bonus": self._night_bonus_at(st, "boss_hp"),
                                   "night_dmg_bonus": self._night_bonus_at(st, "boss_dmg")}
        if self.phase == "draft":
            out["opening_picks_left"] = self.opening_left       # > 0 = the opening draft (no Skip)
            out["gift_pick"] = self._gift_draft                # A-053: Mother's Recipe Book / Grandmother's Pages
            if self.map_on:
                # where this offer comes from: "opening" | "reward" (won Wolf fight) | "beast" | "hunt" | "node"
                # act mode adds "elite", "wolf" (the stalk) and "boss" (rare cards after an act boss)
                out["draft_source"] = ("opening" if self.opening_left else "hunt" if self._hunt_draft
                                       else self._draft_source or "node")
            ups = self.offer_upgraded
            out["offers"] = [{"index": i, "id": cid, "rarity": cards()[cid].rarity,
                              **({"name": cards()[cid].name + "+", "text": cards()[cid].plus.text, "cost": cards()[cid].plus.cost,
                                  "upgraded": True} if i < len(ups) and ups[i] else
                                 {"name": cards()[cid].name, "text": cards()[cid].base.text, "cost": cards()[cid].base.cost})}
                             for i, cid in enumerate(self.offers)]
        if self.phase == "relic":
            owned = ks.counts(self.relics)
            out["offers"] = [{"index": i, "id": r, "name": relics()[r].name, "text": relics()[r].text,
                              "tier": relics()[r].tier, "stacks": relics()[r].stacks, "owned": owned[r]}
                             for i, r in enumerate(self.offers)]
            if self.acts_on:
                out["relic_source"] = self._relic_source      # "treasure" | "elite" | "wolf" | "boss"
        if self.phase == "campfire":
            can = {a["choice"] for a in self._campfire_actions()}
            out["campfire"] = {"rest_heal": min(self._campfire_heal(), self.max_hp - self.hp),
                               "can_rest": "rest" in can, "can_forge": "forge" in can,
                               # A-034: the fire burns low at night (the screen names the stage and the share)
                               "rest_share": self._rest_share(), "night_name": self._public_night()["name"]}
        if self.phase == "peddler":
            out["peddler"] = self._public_peddler()
        if self.phase == "mystery":
            out["mystery"] = self._public_mystery()
        if self.phase == "path" and self.map_on and self.stretch is not None:
            out["map"] = self._public_map()
        if self.phase == "path" and self.hunt is not None:
            out["hunt"] = {**self.rivals.describe(self.hunt), "text": rivals_cfg()["texts"]["hunt_option"]}
        if self.folk is not None:
            out["folk"] = {"rapport": dict(self.folk.rapport)}
            if self.phase in ("path", "clearing") and self.clearing:
                top = npcs_cfg()["max_rapport"]
                out["clearing"] = {"name": npcs_cfg()["clearing_name"], "text": npcs_cfg()["clearing_text"],
                                   "folk": [self._public_npc(n, top) for n in self.clearing]}
        return out

    def _public_map(self) -> dict:
        """The stretch to the next Wolf, in the shape web/src/trail.js draws (prompts/opus_roguelike_map.md section 3)."""
        nodes = []
        for n in self.stretch["nodes"]:
            q = {k: n[k] for k in ("id", "row", "col", "kind") if k in n}
            for k in ("round", "boss", "act"):
                if k in n:
                    q[k] = n[k]
            q["state"] = "done" if n["id"] in self.visited else "future"
            nodes.append(q)
        out = {"rounds": self.rounds, "here": self.pos, "nodes": nodes,
               "edges": [list(e) for e in self.stretch["edges"]]}
        if self.acts_on:
            out.update(act=self.act, acts=self.acts, act_name=acts_cfg()["act_names"][self.act - 1],
                       boss=self.stretch["boss"])
        return out

    def _public_peddler(self) -> dict:
        """The Peddler's stall: every item with today's price, whether it is sold, and whether Red can afford it."""
        p, owned = self.peddler, ks.counts(self.relics)
        min_deck = acts_cfg()["peddler"]["remove"]["min_deck"]
        cards_out = []
        for i, it in enumerate(p["cards"]):
            c = cards()[it["id"]]
            price = self._price(it["price"])
            cards_out.append({"index": i, "id": c.id, "name": c.name, "rarity": c.rarity, "type": c.type,
                              "text": c.base.text, "cost": c.base.cost, "price": price, "sale": it["sale"],
                              "sold": it["sold"], "can_buy": not it["sold"] and price <= self.thread})
        keep_out = []
        for i, it in enumerate(p["keepsakes"]):
            d = relics()[it["id"]]
            price = self._price(it["price"])
            keep_out.append({"index": i, "id": it["id"], "name": d.name, "text": d.text, "tier": d.tier,
                             "stacks": d.stacks, "owned": owned[it["id"]], "price": price, "sold": it["sold"],
                             "can_buy": not it["sold"] and price <= self.thread})
        rem_out, full = [], len(self.remedies) >= remedies_cfg()["slots"]
        for i, it in enumerate(p.get("remedys", [])):
            d, price = remedy_defs()[it["id"]], self._price(it["price"])
            rem_out.append({"index": i, "id": it["id"], "name": d["name"], "text": d["text"], "price": price,
                            "sold": it["sold"], "can_buy": not it["sold"] and not full and price <= self.thread})
        rp = self._remove_price()
        return {"thread": self.thread, "cards": cards_out, "keepsakes": keep_out, "remedies": rem_out,
                "remove": {"price": rp, "used": p["removed"] is not None, "min_deck": min_deck,
                           "can_remove": p["removed"] is None and len(self.deck) > min_deck and rp <= self.thread},
                "bought": list(p["bought"])}

    def _public_npc(self, npc_id: str, top: int) -> dict:
        """Everything the screen needs to show one of the folk in the Clearing (text comes from the data file)."""
        d = npc_defs()[npc_id]
        lvl = self.folk.level(npc_id)
        return {"id": npc_id, "name": d["name"], "title": d["title"], "rapport": lvl, "max_rapport": top,
                "met": npc_id in self.folk.rapport,
                "greeting": d["lines"]["meet"] if npc_id not in self.folk.rapport else d["lines"]["rapport"][lvl - 1],
                "perk": {"name": d["perk"]["name"], "text": d["perk"]["text"]},
                "help": {"name": d["help"]["name"], "text": d["help"]["text"]},
                "gift": {"ask": d["gift"]["ask"], "text": d["gift"]["text"],
                         "can_give": self.folk.can_gift(npc_id, self)}}

    def summary(self) -> dict:
        """Everything metrics need about this finished (or abandoned) run."""
        wolf_fights = [f for f in self.fight_log if f.get("enemy") not in NOT_WOLF]
        return {
            "class": self.class_id, "tier": self.tier, "seed": self.seed,
            "won": self.phase == "won", "rounds_cleared": sum(1 for f in wolf_fights if f["result"] == "win"),
            "fights": wolf_fights, "paths": self.path_log, "drafts": self.draft_log,
            "final_deck": [c.card_id + ("+" if c.upgraded else "") for c in self.deck],
            "relics": list(self.relics),
            "turns": [{k: r.get(k) for k in ("round", "turn", "category", "meaningful", "intent_kind", "prediction",
                                             "possible", "forced")}
                      for r in self.turn_log if r.get("enemy") not in NOT_WOLF],
            "eyes": self.last_intel["eyes"] if self.last_intel else 0,
            "intel_lines": [l["id"] for l in self.last_intel["lines"]] if self.last_intel else [],
            **({"acts": self._acts_summary()} if self.acts_on else {}),
            **({"folk": self.folk.summary()} if self.folk is not None else {}),
            **({"rivals": self._rivals_summary()} if self.rivals is not None else {}),
            **({"blessing": dict(self.blessing_log)} if self.blessing_log else {}),     # A-041: Mother's gift
            **({"remedies": {"log": list(self.remedy_log), "held": list(self.remedies)}} if self.remedies_on else {}),
            # A-035: which items were still held back this run (absent = everything unlocked)
            **({"unlocks": {"milestones": list(self.unlocks["unlocked"]), "locked_cards": sorted(self.locked_cards),
                            "locked_keepsakes": sorted(self.locked_keeps)}} if self.unlocks is not None else {}),
        }

    def _acts_summary(self) -> dict:
        """Act mode: how far the run got, fights by kind, keepsakes with counts (for sim/metrics.py)."""
        by: dict[str, list] = {}
        for f in self.fight_log:
            by.setdefault(f.get("enemy", "wolf"), []).append(f["result"] == "win")
        return {"act_reached": self.act, "acts_cleared": self.acts_cleared,
                "fights": {k: {"n": len(v), "won": sum(v)} for k, v in by.items()},
                "keepsakes": dict(ks.counts(self.relics)), "keepsake_log": list(self.keepsake_log),
                "max_hp": self.max_hp,
                "thread": {"end": self.thread, "earned": self.thread_earned, "spent": self.thread_spent,
                           "removals": self.removals},
                "shop_log": list(self.shop_log),
                "events": list(self.event_log), "night": self.night, "nights": list(self.night_log),
                # beast and elite fights with the night they were fought at (A-032: route analysis)
                "beast_fights": [{k: f.get(k) for k in ("act", "enemy", "beast", "result", "turns", "player_hp_pct",
                                                        "night", "night_stage")}
                                 for f in self.fight_log if f.get("enemy") in ("beast", "elite")]}

    def rival_profile(self) -> dict | None:
        """The updated rival profile (a plain dict) to save after the run. None when rivals are off."""
        return self.rivals.export() if self.rivals is not None else None

    def _rivals_summary(self) -> dict:
        fights = [f for f in self.fight_log if f.get("enemy") == "rival"]
        return {"hunts_offered": sum(1 for e in self.rivals.log if e["event"] == "offered"),
                "hunts_taken": len(fights), "fights": fights, "log": list(self.rivals.log),
                "profile": self.rivals.export()}


def _accuracy(recs: list[dict]) -> float | None:
    """Share of turns the player model read right (forced turns left out, A-015)."""
    predicted = [r for r in recs if r.get("prediction") is not None and not r.get("forced")]
    return sum(r["prediction"] == r["category"] for r in predicted) / len(predicted) if predicted else None


def _plays_by_card(f) -> dict[str, int]:
    """Plays per card id this fight (copies of the same card are added together)."""
    out: dict[str, int] = {}
    for s in f.player.slots:
        if s.plays:
            out[s.card.id] = out.get(s.card.id, 0) + s.plays
    return out
