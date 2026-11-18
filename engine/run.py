"""A full run: class select -> 8 fights against Mnemos with path choices in between.

The Run is a small state machine. `phase` says what decision is pending:
    "fight"   -> fight actions: {"type": "play", "slot": i} / {"type": "end_turn"}
    "path"    -> {"type": "path", "choice": "draft" | "forge" | "sanctum" | "clearing" | "hunt"}
    "draft"   -> {"type": "draft", "pick": i, "replace": None} / {"type": "draft", "skip": True}
                 (no deck cap since the draw pile, A-015: a pick is always ADDED; "replace" stays None for old clients.
                  A run starts with an OPENING draft of 3 picks, no skip, before the first fight.)
    "forge"   -> {"type": "forge", "slot": i}
    "relic"   -> {"type": "relic", "pick": i} / {"type": "relic", "skip": True}
    "won" / "lost" -> run is over
Bots, the CLI and (later) the AI all drive it the same way: look at legal_actions(), call step().

Seeding: one seed makes the whole run reproducible. Mnemos and the draft each get their own
random generator derived from that seed, so a different player choice never changes Mnemos's dice.
"""
from __future__ import annotations

import math
import random

from engine.beasts import beast_defs, begin_beast_fight, pick_beast
from engine.combat import Fight, tier_cfg
from engine.content import cards, classes, draft_pool, mnemos_cfg, relics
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


class Run:
    def __init__(self, class_id: str, tier: int = 0, seed: int = 0, policy_factory=None, predictor=None,
                 npcs: bool = False, rivals: dict | None = None, opening_draft: bool | None = None,
                 map: bool = False):
        """predictor: optional player model (e.g. ai.ghost.GhostPredictor). None = frequency counter.
        If it has adapt(records), it is called between rounds: 'Mnemos is studying you...'
        npcs: True = friendly folk can be met in a Clearing (design/NPCS.md). Off by default, so every
        older seed, test and baseline plays out exactly as before.
        rivals: None = no rivals (default). A profile dict (engine.rivals.new_profile(), or one saved from an
        earlier run) = rivals on: a "Hunt" is offered after rounds 2, 4, 5 and 7 (design/RIVALS.md). After the
        run, `rival_profile()` returns the updated profile to save.
        opening_draft: True (the game) = pick 3 cards before the first fight. False = start fighting at once with
        the 7-card starting deck (tests and quick experiments).
        map: True = the roguelike node map (engine/map.py, A-016): after every won Wolf fight a stretch of stops
        (draft, forge, sanctum, clearing, hunt, beast fight, keepsake) leads to the next Wolf, and every won fight
        pays a card reward. False (default) = the old one-choice path, so older seeds, tests and sims are unchanged."""
        cdef = classes()[class_id]
        self.class_id = class_id
        self.tier = tier
        self.seed = seed
        self.rounds = mnemos_cfg()["rounds_per_run"]
        self.max_hp = cdef.hp
        self.hp = cdef.hp
        self.deck = [OwnedCard(cid) for cid in cdef.starting_deck]
        self.relics: list[str] = []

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
        self.opening_left = OPENING_PICKS if opening_draft else 0
        if self.opening_left:
            self.offers = self._draft_offers()
            self.phase = "draft"
            self._event("phase", phase="draft", opening=True)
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
        if self.round > 1 and self.predictor is not None and hasattr(self.predictor, "adapt"):
            # The STUDY step of the core loop: the player model learns from this player's turns so far.
            # It reads memory.records, so turns erased by Forget are never studied (Trickster hook).
            study = self.predictor.adapt(self.memory.records)
            self._event("study", **(study or {}))
        if self.round > 1:
            self.last_intel = self.intel.update(self.memory.records, self.path_log, self.fight_accuracies)
            # F5: show the player how Mnemos labelled their most recent turns
            self.last_intel["recent_turns"] = [r["category"] for r in self.memory.records[-3:]]
            if self.folk is not None:
                # "The Wolf notices" lines and what your friends tell you: all measured from this run's logs
                self.last_intel["notices"] = self.folk.notices()
                self.last_intel["tells"] = self.folk.tells(self)
            self._event("intel", **self.last_intel)
        player = PlayerFighter(self.class_id, self.max_hp, self.hp, self.deck, tuple(self.relics))
        boss = Mnemos(mnemos_max_hp(self.round, self.tier))
        self.fight = Fight(player, boss, self.policy, memory=self.memory, tier=self.tier,
                           round_no=self.round, fight_index=self.round - 1,
                           habits=self.intel.active_habits(), predictor=self.predictor,
                           helps=self.folk.fight_helps() if self.folk is not None else None, rng=self.rng_deck)
        self.phase = "fight"
        self.fight.start()
        self._drain_fight_events()

    def _end_fight(self) -> None:
        f = self.fight
        if self.enemy_kind == "rival":
            self._end_rival_fight()
            return
        if self.enemy_kind == "beast":
            self._end_beast_fight()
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
        if self.folk is not None:
            for npc_id, turn in f.helps_used:
                self.folk.record_help(npc_id, self.round, turn)
            self.fight_log[-1]["helps_used"] = [n for n, _ in f.helps_used]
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

    # ------------------------------------------------------------------
    # Rivals: a Hunt is one fight against a rival, then the run goes on to the next Wolf fight
    # ------------------------------------------------------------------
    def _start_hunt(self) -> None:
        rv = self.hunt
        fighter, policy, intro = self.rivals.begin_fight(rv, self.round, self.tier, self.class_id)
        self.rival_now = rv
        self.enemy_kind = "rival"
        self.hunt = None
        self._hunt_entry = {"round": self.round, "choice": "hunt", "hp_pct": round(self.hp / self.max_hp, 4),
                            "rival": rv["rival_id"], "archetype": rv["archetype"]}
        self._plog(self._hunt_entry)
        player = PlayerFighter(self.class_id, self.max_hp, self.hp, self.deck, tuple(self.relics))
        # A throw-away Memory and NO Ghost: nothing a rival sees or does ever reaches the Wolf's memory, the
        # Ghost's study or the intel habits (the experiment measures the Wolf only).
        self.fight = Fight(player, fighter, policy, memory=Memory(), tier=self.tier,
                           round_no=self.round, fight_index=self.round - 1, rng=self.rng_deck)
        self.phase = "fight"
        self._event("rival_intro", **intro)
        self.fight.start()
        self._drain_fight_events()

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
        if won:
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
        """A card reward after a won fight: pick 1 of the offers, or Skip for +max HP (the normal Draft)."""
        self.offers = self._draft_offers()
        self._draft_source = source
        self.phase = "draft"

    def _continue(self) -> None:
        """A stop is finished: back to the map (map mode), or straight to the next Wolf fight (old path)."""
        if self.map_on:
            self.phase = "path"
            self._event("phase", phase="path")
        else:
            self._start_next_fight()

    def _plog(self, entry: dict) -> None:
        """One path_log entry per node visited. In map mode it also says where on the map it happened."""
        if self.map_on and self._node is not None:
            entry.update(row=self._node["row"], kind=self._node["kind"], node=self._node["id"])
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
        if kind == "wolf":
            self._start_next_fight()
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
            self.hunt = self.rivals.draw_hunt(self.round)
            self._start_hunt()
        elif kind == "fight":
            self._start_beast()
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
    def _start_beast(self) -> None:
        beast_id = pick_beast(random.Random(f"{self.seed}-beast-pick-{self._node['id']}"))
        fighter, policy, intro = begin_beast_fight(beast_id, self.seed, self.round, self.tier)
        self.enemy_kind = "beast"
        self.beast_now = beast_id
        self._hunt_entry = {"round": self.round, "choice": "fight", "hp_pct": round(self.hp / self.max_hp, 4),
                            "beast": beast_id}
        self._plog(self._hunt_entry)
        player = PlayerFighter(self.class_id, self.max_hp, self.hp, self.deck, tuple(self.relics))
        # Same isolation as a Hunt: a throw-away Memory and NO Ghost.
        self.fight = Fight(player, fighter, policy, memory=Memory(), tier=self.tier,
                           round_no=self.round, fight_index=self.round - 1, rng=self.rng_deck)
        self.phase = "fight"
        self._event("beast_intro", **intro)
        self.fight.start()
        self._drain_fight_events()

    def _end_beast_fight(self) -> None:
        f = self.fight
        won = f.result == "win"
        self.turn_log.extend(f.turn_log)          # logged, but marked "enemy": "beast" (analysis leaves them out)
        self.fight_log.append({
            "enemy": "beast", "round": self.round, "beast": self.beast_now, "result": f.result, "turns": f.turn,
            "player_hp_pct": round(f.player.hp_pct, 4), "player_min_hp_pct": round(f.player_min_hp_pct, 4),
            "beast_hp_pct": round(f.mnemos.hp_pct, 4), "damage_by_card": dict(f.damage_by_card),
            "plays_by_card": _plays_by_card(f),
        })
        self._hunt_entry["result"] = "win" if won else "loss"
        self.hp = f.player.hp
        self.enemy_kind = "wolf"
        self.beast_now = None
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

    def _relic_offers(self) -> bool:
        available = [r for r in sorted(relics()) if r not in self.relics]
        self.offers = self.rng_draft.sample(available, k=min(2, len(available)))
        return bool(self.offers)

    def _draft_offers(self, size: int | None = None, min_rarity: str | None = None) -> list[str]:
        # Copies are allowed since the draw pile (A-015): a card you own can be offered again.
        # min_rarity="uncommon": a Draft stop on the map offers only uncommon or rare cards (A-016).
        pool = list(draft_pool(self.class_id))
        allowed = list(RARITY_WEIGHTS)
        if min_rarity:
            allowed = allowed[allowed.index(min_rarity):]
        offers = []
        for _ in range(size or self.next_draft_size):
            by_rarity = {r: [c for c in pool if c.rarity == r and c.id not in offers] for r in allowed}
            rarities = [r for r in allowed if by_rarity[r]]
            if not rarities:
                break
            r = self.rng_draft.choices(rarities, weights=[RARITY_WEIGHTS[x] for x in rarities])[0]
            offers.append(self.rng_draft.choice(by_rarity[r]).id)
        self.next_draft_size = 3
        return offers

    # ------------------------------------------------------------------
    def legal_actions(self) -> list[dict]:
        if self.phase == "fight":
            return self.fight.legal_actions()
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
        return []

    def step(self, action: dict) -> None:
        if action not in self.legal_actions():
            raise ValueError(f"illegal action in phase {self.phase}: {action!r}")
        t = action["type"]
        if self.phase == "fight":
            self.fight.step(action)
            self._drain_fight_events()
            if self.fight.over:
                self._end_fight()
            return

        hp_pct = round(self.hp / self.max_hp, 4)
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
            entry = {"round": 0, "choice": "draft", "source": "opening", "hp_pct": hp_pct,
                     "offers": list(self.offers), "skipped": False, "picked": cid, "replaced": None}
            self.draft_log.append(entry)
            self._event("draft", **{k: v for k, v in entry.items() if k != "round"})
            self.opening_left -= 1
            if self.opening_left:
                self.offers = self._draft_offers()
                self._event("phase", phase="draft", opening=True)
            else:
                self._start_next_fight()
            return

        if t == "draft":
            entry = {"round": self.round, "choice": "draft", "hp_pct": hp_pct, "offers": list(self.offers)}
            hunt_prize = self._hunt_draft
            self._hunt_draft = False
            source, self._draft_source = self._draft_source, None
            if hunt_prize:
                entry["source"] = "hunt"        # the prize for a won Hunt: not one of the player's path choices
            elif source in ("reward", "beast"):
                entry["source"] = source        # the prize for a won fight on the map: not a path choice either
                hunt_prize = True
            if action.get("skip"):
                self.max_hp += SKIP_MAX_HP
                self.hp += SKIP_MAX_HP
                self.next_draft_size = 4
                entry.update(skipped=True, picked=None)
            else:
                cid = self.offers[action["pick"]]
                self.deck.append(OwnedCard(cid))
                entry.update(skipped=False, picked=cid, replaced=None)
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
                self.relics.append(rid)
            self._relic_done(hp_pct, rid)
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
        }
        if self.rivals is not None or self.map_on:
            out["enemy"] = self.enemy_kind
        if self.phase == "fight":
            out["hp"] = self.fight.player.hp           # live HP during a fight (run HP is synced after it)
            out["fight"] = self.fight.public_state()
            if self.enemy_kind == "rival":
                # no Gaze and no Pounce against a rival; the Wolf's intel does not apply
                out["fight"]["mnemos"].update(certainty=0, kairos_ready_in=99)
                out["rival"] = self.rivals.describe(self.rival_now) | {"hp": self.fight.mnemos.hp}
            elif self.enemy_kind == "beast":
                d = beast_defs()[self.beast_now]
                out["fight"]["mnemos"].update(certainty=0, kairos_ready_in=99)
                out["beast"] = {"id": self.beast_now, "name": d["name"], "blurb": d["blurb"],
                                "gimmick": d["gimmick"]["text"], "hp": self.fight.mnemos.hp}
            elif self.last_intel:
                out["intel"] = {"lines": [l["text"] for l in self.last_intel["lines"]],
                                "eyes": self.last_intel["eyes"], "relearn": self.last_intel["relearn"]}
        if self.phase == "draft":
            out["opening_picks_left"] = self.opening_left       # > 0 = the opening draft (no Skip)
            if self.map_on:
                # where this offer comes from: "opening" | "reward" (won Wolf fight) | "beast" | "hunt" | "node"
                out["draft_source"] = ("opening" if self.opening_left else "hunt" if self._hunt_draft
                                       else self._draft_source or "node")
            out["offers"] = [{"index": i, "id": cid, "name": cards()[cid].name, "rarity": cards()[cid].rarity,
                              "text": cards()[cid].base.text, "cost": cards()[cid].base.cost}
                             for i, cid in enumerate(self.offers)]
        if self.phase == "relic":
            out["offers"] = [{"index": i, "id": r, "name": relics()[r].name, "text": relics()[r].text}
                             for i, r in enumerate(self.offers)]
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
            if "round" in n:
                q["round"] = n["round"]
            q["state"] = "done" if n["id"] in self.visited else "future"
            nodes.append(q)
        return {"rounds": self.rounds, "here": self.pos, "nodes": nodes, "edges": [list(e) for e in self.stretch["edges"]]}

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
        wolf_fights = [f for f in self.fight_log if f.get("enemy") not in ("rival", "beast")]
        return {
            "class": self.class_id, "tier": self.tier, "seed": self.seed,
            "won": self.phase == "won", "rounds_cleared": sum(1 for f in wolf_fights if f["result"] == "win"),
            "fights": wolf_fights, "paths": self.path_log, "drafts": self.draft_log,
            "final_deck": [c.card_id + ("+" if c.upgraded else "") for c in self.deck],
            "relics": list(self.relics),
            "turns": [{k: r.get(k) for k in ("round", "turn", "category", "meaningful", "intent_kind", "prediction",
                                             "possible", "forced")}
                      for r in self.turn_log if r.get("enemy") not in ("rival", "beast")],
            "eyes": self.last_intel["eyes"] if self.last_intel else 0,
            "intel_lines": [l["id"] for l in self.last_intel["lines"]] if self.last_intel else [],
            **({"folk": self.folk.summary()} if self.folk is not None else {}),
            **({"rivals": self._rivals_summary()} if self.rivals is not None else {}),
        }

    def rival_profile(self) -> dict | None:
        """The updated rival profile (a plain dict) to save after the run. None when rivals are off."""
        return self.rivals.export() if self.rivals is not None else None

    def _rivals_summary(self) -> dict:
        fights = [f for f in self.fight_log if f.get("enemy") == "rival"]
        return {"hunts_offered": sum(1 for e in self.rivals.log if e["event"] == "offered"),
                "hunts_taken": len(fights), "fights": fights, "log": list(self.rivals.log),
                "profile": self.rivals.export()}


def _plays_by_card(f) -> dict[str, int]:
    """Plays per card id this fight (copies of the same card are added together)."""
    out: dict[str, int] = {}
    for s in f.player.slots:
        if s.plays:
            out[s.card.id] = out.get(s.card.id, 0) + s.plays
    return out
