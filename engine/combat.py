"""The battle engine: one fight between the player and Mnemos.

Pure Python, no UI, no AI libraries, so thousands of fights can run headless.

How a fight is driven (by a bot, the CLI, or later the Gymnasium env):
    fight = Fight(...); fight.start()
    while not fight.over:
        action = choose_from(fight.legal_actions())   # {"type": "play", "slot": i} or {"type": "end_turn"}
        fight.step(action)

Turn order (design/GDD.md section 2):
    1. player turn start  (Block reset, Venom, Energy, draw a hand, start-of-turn Rituals)
    2. Mnemos chooses its intent  <- it commits BEFORE the player acts
    3. player plays cards, ends turn (player-side timed statuses tick)
    4. Mnemos turn start  (Block reset, Venom)
    5. intent resolves (Kairos checks its prediction here), Mnemos-side timed statuses tick

The draw pile (decision A-015, 2026-11-15): Red's deck is shuffled with the fight's seeded random generator. Each turn
she draws HAND_SIZE cards (A Bigger Basket: +1); at the end of her turn the rest of her hand is discarded; when the
draw pile is empty the discard pile is shuffled back in. Played cards go to the discard pile, except Echo (it stays
in the hand, so it can be played again by paying again) and Consume / Ritual cards (spent for the rest of the fight).
Every turn record logs the hand, so the Wolf's memory can tell "chose not to heal" from "had no heal in hand".
"""
from __future__ import annotations

import random

from engine import keepsakes as ks
from engine import statuses as st
from engine.content import TAGS, classes, mnemos_cfg, relics
from engine.memory import Memory, hp_band
from engine.state import Mnemos, OwnedCard, PlayerFighter, Slot

BASE_ENERGY = 3
HAND_SIZE = 5           # cards drawn at the start of each turn
HAND_MAX = 7            # the hand never holds more (the web UI lays out up to 7); extra draws stay in the pile
BULWARK_KEEP = 0.15   # A-046: was 0.25 (the Defender led by 11 points once card rewards could come upgraded)
MOURNING_VEIL_BLOCK = 12
MOURNING_VEIL_THRESHOLD = 0.30


def tier_cfg(tier: int) -> dict:
    return mnemos_cfg()["tiers"][str(tier)]


# A-036: the Stray's blocked blows Startle beasts, elites and rivals (False = the old passive, for what-if probes)
STRAY_SLIP = True
# Classes v2 (A-054, design/CLASSES_V2.md)
GRIT_MAX = 10           # Woodcutter's Grit
GRIT_START = 2          # Heartwood: the Woodcutter starts each fight with this much Grit
ARROWS_START = 6        # the Huntsman's quiver at the start of each fight (A-054 tuning: was 5)
ARROWS_MAX = 10
CAULDRON_MAX = 3        # Brews waiting at once

class Fight:
    def __init__(self, player: PlayerFighter, mnemos: Mnemos, policy, *, memory: Memory | None = None,
                 tier: int = 0, round_no: int = 1, fight_index: int = 0, habits: tuple = (),
                 turn_limit: int | None = None, predictor=None, helps: dict | None = None,
                 rng: random.Random | None = None, shadow_predict: bool = False, remedies: list | None = None):
        """rng: the seeded generator that shuffles the draw pile (the Run passes its own deck stream).
        None = a fixed seed, so a fight is still reproducible.
        shadow_predict: act mode (A-019): in a fight against a beast, elite or rival the Wolf's player model still
        makes (and logs) its guess every turn, watching from the trees. It changes nothing in the fight (no Gaze, no
        Pounce); it only lets the experiment measure the Ghost in every fight."""
        self.shadow_predict = shadow_predict
        self.player = player
        self.rng = rng if rng is not None else random.Random(f"deck-{round_no}-{fight_index}")
        # Signature helps from friendly folk (design/NPCS.md): {npc_id: uses left this fight}. Empty = none.
        self.helps: dict[str, int] = dict(helps or {})
        self.helps_used: list[tuple[str, int]] = []    # (npc_id, turn) in the order they were used
        # Remedies (A-042): Red's pocket, the Run's own list (a used one is gone for the run). None = off.
        self.remedies: list[str] = remedies if remedies is not None else []
        self.remedies_used: list[tuple[str, int]] = []
        self.mnemos = mnemos
        self.policy = policy
        self.memory = memory if memory is not None else Memory()
        self.tier = tier
        self.round_no = round_no
        self.fight_index = fight_index
        self.habits = habits                       # unlocked intel habits (used by the scripted policy)
        # The player model. None = the CP1 frequency counter in Memory. From CP3 it can be the Ghost
        # (ai/ghost.py). The engine only calls predictor.predict(fight, intent_cat) and
        # predictor.on_turn_open(fight, rec), so it never needs to import torch.
        self.predictor = predictor
        self.turn_limit = turn_limit or mnemos_cfg()["turn_limit"]

        self.turn = 0
        self.over = False
        self.result: str | None = None             # "win" | "loss" | "timeout" (from the player's view)
        self.events: list[dict] = []               # what happened (for the CLI, logs and invariant checks)
        self.turn_log: list[dict] = []             # every finished player turn record this fight

        self.kairos_attempts = 0
        self.kairos_hits = 0
        self.kairos_misses = 0
        self.kairos_forced = 0                     # Pounces that "read" a turn her hand forced (A-015)
        self.last_kairos_missed = False
        self.kairos_revealed = False               # Feint
        self.lethe_used = False                    # Glass of Lethe relic
        # What dealt the last blow to each side ("venom", a card id, the intent kind...). Rivals' Ledger reads it.
        self.last_blow_enemy: str | None = None
        self.last_blow_player: str | None = None

        self.player_min_hp_pct = player.hp_pct
        self.mnemos_min_hp_pct = 1.0
        self.damage_by_card: dict[str, int] = {}
        self.turn_rec: dict = {}
        self._rec_open = False                     # True while the current player turn is unrecorded
        self.awaiting_intent = False               # True when policy is None and Mnemos must decide
        self.eye_confidence = 0.0                  # Mnemos's prediction confidence this turn
        self.prepared_habits: list[str] = []       # intel lines (text) that shaped this turn's intent
        self._hp_lost_this_enemy_turn = 0
        self._keepsake_counters: dict = {}         # "every Nth card" counters of data keepsakes, this fight

    # ------------------------------------------------------------------
    # Factory for tests and quick experiments
    # ------------------------------------------------------------------
    @classmethod
    def quick(cls, class_id: str = "bastion", deck=None, *, hp=None, mnemos_hp=None, policy=None,
              tier=0, round_no=1, relics=(), seed=0, upgraded=(), memory=None, habits=()):
        """Build a ready-to-start fight with sensible defaults. `deck` is a list of card ids.
        Default deck = the class's 5 CORE cards: with a hand of 5, a deck of 5 or fewer is all in hand every turn,
        which keeps rule tests simple. (A real run starts with 7 + an opening draft, engine/run.py.)"""
        from engine.mnemos import ScriptedPolicy, mnemos_max_hp  # local import avoids a cycle
        cdef = classes()[class_id]
        deck_ids = list(deck if deck is not None else cdef.starting_deck[:HAND_SIZE])
        owned = [OwnedCard(cid, cid in upgraded) for cid in deck_ids]
        player = PlayerFighter(class_id, cdef.hp, cdef.hp if hp is None else hp, owned, tuple(relics))
        boss = Mnemos(mnemos_hp if mnemos_hp is not None else mnemos_max_hp(round_no, tier))
        pol = policy if policy is not None else ScriptedPolicy(random.Random(seed))
        return cls(player, boss, pol, memory=memory, tier=tier, round_no=round_no, habits=habits,
                   rng=random.Random(f"{seed}-deck"))

    # ------------------------------------------------------------------
    # Public driving API
    # ------------------------------------------------------------------
    def start(self) -> None:
        p = self.player
        p.draw_pile = list(range(len(p.slots)))
        self.rng.shuffle(p.draw_pile)
        p.hand, p.discard, p.spent = [], [], []
        p.grit = GRIT_START if p.class_id == "bastion" else 0          # A-054 class resources, fresh each fight
        p.arrows = ARROWS_START if p.class_id == "trickster" else 0
        p.aim, p.cauldron = 0, []
        g = self.mnemos.gimmick
        if g and g["op"] == "curse":               # an elite's Curse: Red starts the fight with a debuff
            st.add(p, g["status"], g["amount"], fresh=True)
            self._event("status", target="player", status=g["status"], amount=g["amount"])
        self._begin_player_turn()

    def legal_actions(self) -> list[dict]:
        if self.over or self.awaiting_intent:
            return []
        acts = [{"type": "play", "slot": i} for i in self.player.hand if self.can_play(i)]
        acts += [{"type": "help", "npc": n} for n in self.helps if self.can_help(n)]
        acts += [{"type": "remedy", "index": i} for i in range(len(self.remedies)) if self.can_use_remedy(i)]
        acts.append({"type": "end_turn"})
        return acts

    # ------------------------------------------------------------------
    # Friendly folk: signature helps (free actions, not cards, so they never change the turn's category)
    # ------------------------------------------------------------------
    def can_help(self, npc_id: str) -> bool:
        """A help is legal only when it has a use left AND would actually do something right now."""
        if self.over or self.awaiting_intent or self.helps.get(npc_id, 0) <= 0:
            return False
        from engine.npcs import npc_defs      # local import: content only, keeps module load order simple
        op = npc_defs()[npc_id]["help"]["op"]
        m = self.mnemos
        if op == "lantern":
            return self.memory.peek_scale() >= 1.0            # not already dazzled
        if op == "salve":
            return st.has(self.player, "venom")
        if op == "caw":
            return bool(m.intent) and m.intent["kind"] == "kairos" and not self.kairos_revealed
        return op == "ally_strike"

    def use_help(self, npc_id: str) -> None:
        if not self.can_help(npc_id):
            raise ValueError(f"illegal help: {npc_id}")
        from engine.npcs import npc_defs
        h = npc_defs()[npc_id]["help"]
        op = h["op"]
        self.helps[npc_id] -= 1
        self.helps_used.append((npc_id, self.turn))
        self.turn_rec.setdefault("helps", []).append(npc_id)
        self._event("help", npc=npc_id, name=h["name"], line=h["line"])
        if op == "lantern":       # the SAME hook as Fog in the Hollow: the next prediction is dimmed
            self.memory.scale_next(h["factor"])
        elif op == "salve":       # the same cleanse as Shake It Off, Poison only
            st.remove(self.player, "venom")
        elif op == "caw":         # the same reveal as Read the Tracks
            self.kairos_revealed = True
            self._event("reveal", prediction=self.mnemos.intent["prediction"])
        elif op == "ally_strike":  # a plain hit by someone else: Block absorbs it, Red's Fury does not apply
            blocked, lost = self._take_damage(self.mnemos, h["amount"])
            self.last_blow_enemy = f"npc:{npc_id}"
            key = f"npc:{npc_id}"
            self.damage_by_card[key] = self.damage_by_card.get(key, 0) + lost
            self._event("damage", target="mnemos", amount=h["amount"], blocked=blocked, hp_lost=lost)
            self._after_mnemos_hp_loss()

    # ------------------------------------------------------------------
    # Remedies (A-042): free actions like the folk's helps, so they never change the turn's category
    # ------------------------------------------------------------------
    def can_use_remedy(self, i: int) -> bool:
        if self.over or self.awaiting_intent or not 0 <= i < len(self.remedies):
            return False
        from engine.content import remedy_defs
        for e in remedy_defs()[self.remedies[i]]["effects"]:
            if e["op"] == "obscure" and self.memory.peek_scale() < 1.0:
                return False                               # already dazzled: Moon Water would do nothing
        return True

    def use_remedy(self, i: int) -> None:
        if not self.can_use_remedy(i):
            raise ValueError(f"illegal remedy: {i}")
        from engine.content import remedy_defs
        rid = self.remedies.pop(i)
        r = remedy_defs()[rid]
        p, m = self.player, self.mnemos
        self.remedies_used.append((rid, self.turn))
        self.turn_rec.setdefault("remedies", []).append(rid)
        self._event("remedy", id=rid, name=r["name"])
        for e in r["effects"]:
            op = e["op"]
            if op == "heal":
                self._heal_player(e["amount"])
            elif op == "damage":                   # a plain hit (like the apprentice's): Block absorbs it, no Fury
                blocked, lost = self._take_damage(m, e["amount"])
                self.last_blow_enemy = f"remedy:{rid}"
                self.damage_by_card[f"remedy:{rid}"] = self.damage_by_card.get(f"remedy:{rid}", 0) + lost
                self._event("damage", target="mnemos", amount=e["amount"], blocked=blocked, hp_lost=lost)
                self._after_mnemos_hp_loss()
            elif op == "block":
                p.block += e["amount"]
                self._event("block", who="player", amount=e["amount"])
            elif op == "energy":
                p.energy += e["amount"]
            elif op == "draw":
                self.draw(e["amount"], reshuffle=False)
            elif op == "apply":
                self._apply_to_mnemos(e["status"], e["amount"])
            elif op == "cleanse":
                for name in ("exposed", "sapped", "venom"):
                    st.remove(p, name)
            elif op == "obscure":                  # the SAME hook as Fog in the Hollow
                self.memory.scale_next(e["factor"])
            elif op == "might":
                st.add(p, "might", e["amount"])
            elif op in ks.SHARED_OPS:              # A-049: the same op a card would run
                self._apply_effect(e, None)
            else:
                raise ValueError(f"unknown remedy op {op!r}")
            if self.over:
                return

    def live_text(self, i: int) -> str:
        """A-046: the card's text with its damage as it would really land now (Fury, Weary, Torn, Startled), like
        Slay the Spire. A changed number is wrapped in markers the screen colours: «N» higher, ‹N› lower."""
        stats, p, m = self.player.slots[i].stats, self.player, self.mnemos
        out = stats.text
        for e in stats.effects:
            if e.get("op") != "damage":
                continue
            base = e["amount"]
            aim = p.aim if self.player.slots[i].card.is_shot else 0          # A-054: Aim shows on a Shot
            live = st.attack_damage(base + aim, p, m)
            if live != base:
                out = out.replace(f"Deal {base}", f"Deal {'«' if live > base else '‹'}{live}{'»' if live > base else '›'}", 1)
        return out

    def can_play(self, slot_idx: int) -> bool:
        if self.over or slot_idx not in self.player.hand:
            return False
        s = self.player.slots[slot_idx]
        if s.card.unplayable:                      # A-049: curses
            return False
        if s.card.arrows > self.player.arrows:     # A-054: a Shot needs Arrows in the quiver
            return False
        if s.card.is_brew and len(self.player.cauldron) >= CAULDRON_MAX:   # A-054: the Cauldron is full
            return False
        return (not s.used_up) and s.stats.cost <= self.player.energy

    # ------------------------------------------------------------------
    # The draw pile (A-015)
    # ------------------------------------------------------------------
    def hand_size(self) -> int:
        extra = int(ks.passive(self.player.relic_counts, "hand_size")) if self.player.relic_counts else 0
        return HAND_SIZE + (1 if "seventh_slot" in self.player.relics else 0) + extra   # A Bigger Basket: +1 card

    def draw(self, n: int, reshuffle: bool = True) -> int:
        """Draw up to n cards (the hand never holds more than HAND_MAX). Returns how many were drawn.
        reshuffle=False (a card's draw effect, e.g. Catch Your Breath): only from the draw pile, never reshuffling
        the discard. Otherwise two 0-cost "gain energy, draw" cards could draw each other back forever."""
        p = self.player
        drawn = 0
        for _ in range(n):
            if len(p.hand) >= HAND_MAX:
                break
            if not p.draw_pile:
                if not p.discard or not reshuffle:
                    break                          # nothing left to draw (or a mid-turn draw: no reshuffle)
                p.draw_pile, p.discard = p.discard, []
                self.rng.shuffle(p.draw_pile)
                self._event("reshuffle", cards=len(p.draw_pile))
            p.hand.append(p.draw_pile.pop())
            drawn += 1
        if drawn:
            self._event("draw", cards=drawn)
        return drawn

    def possible_categories(self) -> list[str]:
        """Which turn categories she could choose right now, from the cards she can afford in her hand.
        'defend' is always possible: ending the turn without playing counts as defend."""
        p = self.player
        tags = {p.slots[i].card.tag for i in p.hand if self.can_play(i)} | {"defend"}
        return [t for t in TAGS if t in tags]

    def step(self, action: dict) -> None:
        if self.over:
            raise ValueError("fight is over")
        kind = action.get("type")
        if kind == "play":
            self.play(action["slot"])
        elif kind == "end_turn":
            self.end_turn()
        elif kind == "help":
            self.use_help(action["npc"])
        elif kind == "remedy":
            self.use_remedy(action["index"])
        else:
            raise ValueError(f"unknown action {action!r}")

    def pop_events(self) -> list[dict]:
        ev, self.events = self.events, []
        return ev

    # ------------------------------------------------------------------
    # Player turn
    # ------------------------------------------------------------------
    def _begin_player_turn(self) -> None:
        self.turn += 1
        if self.turn > self.turn_limit:
            self._finish("timeout")
            return
        p, m = self.player, self.mnemos
        self._event("turn_start", turn=self.turn)

        # 1. Block resets (Bastion's Bulwark keeps 25%)
        kept = int(p.block * BULWARK_KEEP) if p.class_id == "bastion" else 0
        if any(pw["hook"] == "keep_block" for pw in p.powers.values()):     # A-049 Stacked Cordwood: Block stays
            kept = p.block
        self._event("block_reset", who="player", before=p.block, after=kept)
        p.block = kept

        # 2. Venom
        lost = st.venom_tick(p)
        if lost:
            self.last_blow_player = "venom"
            self._event("venom", who="player", amount=lost)
            self._after_player_hp_loss()
            if self.over:
                return

        # 3. Energy and a fresh hand
        p.energy = max(0, BASE_ENERGY + p.bonus_energy_next)     # A-049: Sleepless Night can lower it
        p.bonus_energy_next = 0
        if self.turn == 1 and "cracked_hourglass" in p.relics:
            p.energy += 1
        if p.relic_counts:
            p.energy += int(ks.passive(p.relic_counts, "energy_per_turn"))
        # A-047: Woodsman's Rhythm (one turn) and Red's Courage (a Ritual) draw extra cards
        extra = p.bonus_draw_next + p.rituals.get("red_courage", 0)
        p.bonus_draw_next = 0
        self.draw(self.hand_size() + extra)
        if p.relic_counts:
            self._keepsakes("turn_start")
            if self.over:
                return

        # 3b. The Cauldron (A-054): last turn's Brews go off now, in the order they were brewed
        if p.cauldron:
            brews, p.cauldron = p.cauldron, []
            for s in brews:
                self._event("brew_done", card=s.stats.name)
                for eff in s.stats.effects:
                    self._apply_effect(eff, s)
                    if self.over:
                        return
                if p.powers:
                    self._powers("brew_done", card=s.card)
                    if self.over:
                        return

        # 4. Start-of-turn Rituals
        if "iron_memory" in p.rituals:
            p.block += p.rituals["iron_memory"]
        if "venom_shroud" in p.rituals:
            p.block += st.get(m, "venom")
        if "witchs_garden" in p.rituals:             # A-047: Witch's Garden: Poison and Weary every turn
            self._apply_to_mnemos("venom", p.rituals["witchs_garden"])
            self._apply_to_mnemos("sapped", 1)
        if p.bonus_block_next:                       # A-049: Block promised last turn
            p.block += p.bonus_block_next
            p.bonus_block_next = 0
        if p.powers:
            self._powers("turn_start")               # A-049 data Rituals
            if self.over:
                return

        # 5. Mnemos commits to its intent BEFORE the player acts
        self.kairos_revealed = False
        self.prepared_habits = []                  # filled by the policy when a shown habit shapes its choice
        if self.policy is None:
            # External control (the Gymnasium env): pause here. The env reads the observation,
            # its agent picks an intent, and calls commit_intent() to continue.
            self.awaiting_intent = True
            return
        self.commit_intent(self.policy.choose_intent(self))

    def commit_intent(self, intent: dict) -> None:
        """Lock in Mnemos's intent for this turn and open the player's decision record."""
        p, m = self.player, self.mnemos
        self.awaiting_intent = False
        m.intent = intent
        m.intent_history.append(m.intent["kind"])
        if self.prepared_habits:                   # G4: "It has come prepared" is shown, never hidden
            self._event("prepared", habits=list(self.prepared_habits))
        if m.intent["kind"] == "kairos":
            m.last_kairos_turn = self.turn
        self._event("intent", intent=self.public_intent())

        # 6. Start this turn's decision record (what the player saw, then what they did)
        band = hp_band(p.hp_pct)
        if m.enemy != "wolf" and self.shadow_predict:
            pred = self.predict_next(m.intent["cat"])  # act mode: logged only, the fight itself ignores it
            pred_cat, pred_conf = pred.best, pred.confidence
        elif m.enemy != "wolf":
            pred_cat, pred_conf = None, 0.0          # rivals and beasts do not read the player (no Gaze, no Pounce)
        elif m.intent["kind"] == "kairos":
            pred_cat, pred_conf = m.intent["prediction"], m.intent["confidence"]
        else:
            pred = self.predict_next(m.intent["cat"])
            pred_cat, pred_conf = pred.best, pred.confidence
        self.eye_confidence = pred_conf if m.enemy == "wolf" else 0.0    # what "The Eye" UI glows with
        self.turn_rec = {
            "fight": self.fight_index, "round": self.round_no, "turn": self.turn,
            "enemy": m.enemy, "class": p.class_id,
            "intent_kind": m.intent["kind"], "intent_cat": m.intent["cat"],
            "intent_damage": self.intent_total_damage(),
            "hp": p.hp, "max_hp": p.max_hp, "hp_pct": round(p.hp_pct, 4), "hp_band": band,
            "mnemos_hp_pct": round(m.hp_pct, 4),
            "mnemos_exposed": st.has(m, "exposed"),
            "after_kairos_miss": self.last_kairos_missed,
            "hp_lost_prev": p.hp_lost_last_enemy_turn,
            # The hand (A-015): every card she held, the ones she could afford, and the turn categories she
            # could have chosen. Habits and accuracy only count turns where a choice was really possible.
            "hand": [p.slots[i].card.id for i in p.hand],
            "available": [p.slots[i].card.id for i in p.hand if self.can_play(i)],
            "possible": self.possible_categories(),
            "meaningful": self.count_meaningful_choices(),
            "prediction": pred_cat, "prediction_conf": round(pred_conf, 4),
            "cards": [], "energy_by_tag": {t: 0.0 for t in TAGS}, "first_tag": None,
            "damage_dealt": 0, "healed": 0,
            # A-054 class resources when the turn opened (for the class habits in engine/habits.py)
            "grit": p.grit, "arrows": p.arrows, "aim": p.aim, "brewing": len(p.cauldron),
        }
        self._rec_open = True
        if self.predictor is not None and hasattr(self.predictor, "on_turn_open"):
            self.predictor.on_turn_open(self, self.turn_rec)   # e.g. the Ghost snapshots what the player sees

    def play(self, slot_idx: int) -> None:
        if not self.can_play(slot_idx):
            raise ValueError(f"illegal play: slot {slot_idx}")
        p = self.player
        s = p.slots[slot_idx]
        card, stats = s.card, s.stats
        spent_energy = p.energy if stats.cost < 0 else stats.cost      # A-049: an X card spends all your Energy
        self._x = spent_energy
        p.energy -= spent_energy
        if card.arrows:                            # A-054: a Shot spends Arrows
            p.arrows -= card.arrows
        # Where the card goes: out of the hand now; a normal card joins the discard pile after its effects
        if card.is_ritual or card.is_consume:
            s.used_up = True
            p.hand.remove(slot_idx)
            p.spent.append(slot_idx)
        elif not card.is_echo:                     # Echo stays in the hand: play it again by paying again
            p.hand.remove(slot_idx)                # (it reaches the discard pile only AFTER its effects, below)
        s.plays += 1

        rec = self.turn_rec
        rec["cards"].append({"id": card.id, "tag": card.tag, "cost": spent_energy, "type": card.type})
        rec["energy_by_tag"][card.tag] += spent_energy if spent_energy > 0 else 0.5
        if rec["first_tag"] is None:
            rec["first_tag"] = card.tag
        self._event("play", card=stats.name, slot=slot_idx)

        to_discard = not (card.is_ritual or card.is_consume or card.is_echo)
        if card.is_brew:                           # A-054: into the Cauldron; its effects happen next turn
            p.cauldron.append(s)
            self._event("brew", card=stats.name, brewing=len(p.cauldron))
        else:
            for eff in stats.effects:
                self._apply_effect(eff, s)
                if self.over:
                    break
        if card.is_shot and not card.is_brew and p.aim:
            p.aim = 0                              # Aim is used up by the Shot it boosted
            self._event("aim", total=0)
        if to_discard:
            # After the effects: a card that draws (Catch Your Breath) can never reshuffle and draw itself.
            p.discard.append(slot_idx)
        if p.relic_counts and not self.over:
            self._keepsakes("card_played", card=card)
        if p.powers and not self.over:
            self._powers("card_played", card=card, src=s)
            if card.is_consume and not self.over:
                self._powers("consume", card=card)
        if card.is_consume and p.relic_counts and not self.over:
            self._keepsakes("consume", card=card)

    def _close_turn_record(self) -> None:
        """Finish this turn's decision record and hand it to Mnemos's memory (exactly once per turn)."""
        if not self._rec_open:
            return
        self._rec_open = False
        rec = self.turn_rec
        rec["category"] = self.turn_category(rec)
        rec["energy_left"] = self.player.energy
        # A card drawn mid-turn (Catch Your Breath) can open a new option: whatever she played was possible.
        rec["possible"] = [t for t in TAGS if t in rec["possible"] or any(c["tag"] == t for c in rec["cards"])]
        rec["forced"] = len(rec["possible"]) == 1          # only one kind of turn was possible: no real choice
        # Ended the turn with energy AND an affordable card still in hand (for the "unspent energy" habit)
        p = self.player
        rec["could_spend"] = any(p.slots[i].stats.cost <= p.energy and not p.slots[i].card.unplayable for i in p.hand)
        self.memory.record(rec)
        self.turn_log.append(rec)

    def end_turn(self) -> None:
        if self.over:
            raise ValueError("fight is over")
        p, m = self.player, self.mnemos
        rec = self.turn_rec
        self._close_turn_record()

        # Thousand Faces (Trickster Ritual): 3+ different tags this turn -> +1 energy next turn
        if "thousand_faces" in p.rituals and len({c["tag"] for c in rec["cards"]}) >= 3:
            p.bonus_energy_next += 1

        # A-049: keepsakes and data Rituals at the end of the turn, then curses still in the hand do their harm
        if p.relic_counts:
            self._keepsakes("turn_end")
            if self.over:
                return
        if p.powers:
            self._powers("turn_end")
            if self.over:
                return
        for i in list(p.hand):
            for eff in p.slots[i].card.end_turn:
                self._apply_effect(eff, p.slots[i])
                if self.over:
                    return
        # The rest of the hand is discarded (Keep cards stay, A-049)
        kept = [i for i in p.hand if p.slots[i].card.is_keep]
        p.discard.extend(i for i in p.hand if i not in kept)
        p.hand = kept
        self._end_of_turn_ticks("player")
        self._mnemos_turn()

    @staticmethod
    def turn_category(rec: dict) -> str:
        """The tag the player spent the most energy on (0-cost cards count 0.5).
        Ties go to the tag of the first card played. An empty turn counts as 'defend'."""
        if not rec["cards"]:
            return "defend"
        spent = rec["energy_by_tag"]
        top = max(spent.values())
        tied = [t for t in TAGS if spent[t] == top]
        if len(tied) == 1:
            return tied[0]
        for c in rec["cards"]:
            if c["tag"] in tied:
                return c["tag"]
        return tied[0]

    # ------------------------------------------------------------------
    # Mnemos turn
    # ------------------------------------------------------------------
    def _mnemos_turn(self) -> None:
        p, m = self.player, self.mnemos
        self._event("block_reset", who="mnemos", before=m.block, after=0)
        m.block = 0

        lost = st.venom_tick(m)
        if lost:
            self.last_blow_enemy = "venom"
            self._event("venom", who="mnemos", amount=lost)
            self._after_mnemos_hp_loss()
            if self.over:
                return

        self._gimmick_turn_start()
        # Enrage (FUN_REPORT F2): long fights get dangerous, so stalling never works.
        enrage = mnemos_cfg()["enrage"]
        if self.turn >= enrage["from_turn"]:
            st.add(m, "might", enrage["might_per_turn"])
            self._event("enrage", might=st.get(m, "might"))

        self._hp_lost_this_enemy_turn = 0
        self.last_kairos_missed = False
        self._resolve_intent()
        p.hp_lost_last_enemy_turn = self._hp_lost_this_enemy_turn
        if self.over:
            return

        self._end_of_turn_ticks("mnemos")
        self._begin_player_turn()

    def _gimmick_turn_start(self) -> None:
        """Elite traits that act at the start of the enemy's turn (engine/data/beasts.json, A-021):
        regen = heal N, hide = gain N Block (it lasts through Red's next turn), frenzy = +N Fury (up to max)."""
        m = self.mnemos
        g = m.gimmick
        if not g:
            return
        op = g["op"]
        if op == "regen" and m.hp < m.max_hp:
            healed = min(g["amount"], m.max_hp - m.hp)
            m.hp += healed
            self._event("enemy_heal", amount=healed)
        elif op == "hide":
            m.block += g["amount"]
            self._event("block", who="mnemos", amount=g["amount"])
        elif op == "frenzy" and m.fury_gained < g["max"]:
            m.fury_gained += g["amount"]
            st.add(m, "might", g["amount"])
            self._event("rival_fury", might=st.get(m, "might"))

    def _resolve_intent(self) -> None:
        m, p = self.mnemos, self.player
        it = m.intent
        if it["kind"] == "kairos":
            self._resolve_kairos()
            return
        self._event("mnemos_acts", intent=it["name"])
        for _ in range(it.get("hits", 1) if it.get("damage") else 0):
            self._mnemos_attack(it["damage"])
            if self.over:
                return
        if it.get("block"):
            m.block += it["block"]
        if it.get("might"):
            st.add(m, "might", it["might"])
        if it.get("heal"):
            m.hp = min(m.max_hp, m.hp + it["heal"])
        if it.get("cleanse_self"):                  # the Hedge-Witch's Antidote: her own Poison and Torn
            gone = [n for n in ("venom", "exposed") if st.has(m, n)]
            for n in gone:
                st.remove(m, n)
            self._event("cleanse", who="mnemos", removed=gone)
        for name, amt in it.get("apply", {}).items():
            before = st.get(p, name)
            st.add(p, name, amt, fresh=True)
            self._event("status", target="player", status=name, amount=st.get(p, name) - before)
        for cid, n in it.get("add_cards", {}).items():  # A-052: junk shuffled into Red's draw pile, for this fight
            for _ in range(n):
                self._make_card(cid, "draw")

    def _resolve_kairos(self) -> None:
        m, p = self.mnemos, self.player
        it = m.intent
        rec = self.turn_rec
        actual = rec["category"]
        pred = it["prediction"]
        self.kairos_attempts += 1

        auto_miss = False
        if "glass_of_lethe" in p.relics and not self.lethe_used:
            self.lethe_used = True
            auto_miss = True
        counters = mnemos_cfg()["kairos"]["counters"]
        if rec.get("forced") and pred == actual and not auto_miss:
            # Her hand allowed only this kind of turn (A-015): reading it proves nothing, so the Pounce lands as a
            # plain hit (the counter's base damage, no special effect, no critical) and counts as neither a hit
            # nor a miss. The turn is also left out of intel, the counter's memory and accuracy.
            self.kairos_attempts -= 1
            self.kairos_forced += 1
            rec["kairos"] = {"prediction": pred, "actual": actual, "hit": False, "forced": True}
            self._event("kairos", prediction=pred, actual=actual, hit=False, forced=True,
                        counter=counters[pred]["name"], auto_miss=False)
            c = counters[pred]
            base = c["min_damage"] if pred == "attack" else c["damage"]
            self._mnemos_attack(int(base * tier_cfg(self.tier)["dmg_mult"]))
            return
        hit = (pred == actual) and not auto_miss
        rec["kairos"] = {"prediction": pred, "actual": actual, "hit": hit}
        self._event("kairos", prediction=pred, actual=actual, hit=hit,
                    counter=counters[pred]["name"], auto_miss=auto_miss)

        if not hit:
            # Miss: Mnemos is Staggered (takes +50% damage on the player's next turn)
            self.kairos_misses += 1
            self.last_kairos_missed = True
            trickster = p.class_id == "trickster"
            st.add(m, "staggered", 2 if trickster else 1)
            if trickster:
                p.bonus_energy_next += 1     # Unreadable passive
                p.arrows = min(ARROWS_MAX, p.arrows + 1)     # A-054 Hunter's Patience: and an Arrow back
            return

        self.kairos_hits += 1
        c = counters[pred]
        dmg_mult = tier_cfg(self.tier)["dmg_mult"]
        if pred == "attack":       # Turnabout: reflect a share of what the player dealt (with a minimum)
            base = max(int(c["min_damage"] * dmg_mult), int(rec["damage_dealt"] * c["reflect"]))
        elif pred == "defend":     # Shatter: break all Block, then hit
            p.block = 0
            base = int(c["damage"] * dmg_mult)
        elif pred == "heal":       # Unmend: punish the heal
            base = int(c["damage"] * dmg_mult) + c["per_heal"] * rec["healed"]
        else:                      # Unweave: strip Mnemos's debuffs, HALVE its Venom, then hit
            for name in ("exposed", "sapped", "staggered"):
                st.remove(m, name)
            v = st.get(m, "venom") // 2
            if v:
                m.statuses["venom"] = v
            else:
                st.remove(m, "venom")
            base = int(c["damage"] * dmg_mult)
        # CP4: a correct read is a critical hit. The final damage (after Fury, Torn, Weary) is multiplied by
        # kairos.hit_mult, so a landed Pounce beats a safe attack and gambling on a confident read pays.
        k = mnemos_cfg()["kairos"]
        # ...capped (kairos.max_damage) so a stacked Fury + Torn crit can never one-shot the player.
        self._mnemos_attack(base, mult=k.get("hit_mult", 1), cap=k.get("max_damage"))

    # ------------------------------------------------------------------
    # Damage and healing
    # ------------------------------------------------------------------
    @staticmethod
    def _take_damage(unit, dmg: int) -> tuple[int, int]:
        """Block absorbs first, the rest comes off HP. Returns (blocked, hp_lost)."""
        blocked = min(unit.block, dmg)
        unit.block -= blocked
        lost = min(unit.hp, dmg - blocked)
        unit.hp -= lost
        return blocked, lost

    def _mnemos_attack(self, base: int, mult: int = 1, cap: int | None = None) -> None:
        p, m = self.player, self.mnemos
        dmg = st.attack_damage(base, m, p) * mult
        if cap is not None:
            dmg = min(dmg, cap)
        p.was_hit = m.attacked = True
        if m.gimmick and m.gimmick["op"] == "toll" and p.block > 0:
            # The Toll-Keeper's Toll: each hit takes Block from you and keeps it
            stolen = min(m.gimmick["amount"], p.block)
            p.block -= stolen
            m.block += stolen
            self._event("toll", amount=stolen)
        self.last_blow_player = (m.intent or {}).get("kind")
        blocked, lost = self._take_damage(p, dmg)
        self._hp_lost_this_enemy_turn += lost
        self._event("damage", target="player", amount=dmg, blocked=blocked, hp_lost=lost)
        if p.class_id == "bastion" and dmg > 0:     # A-054 Grit: a blow that hurts her, or one she fully blocks
            self._gain_grit(1)
        self._after_player_hp_loss()
        if self.over:
            return
        if (STRAY_SLIP and p.class_id == "trickster" and m.enemy != "wolf" and dmg > 0 and lost == 0
                and not st.has(m, "staggered")):
            # A-036 Hard to Read, part 2: beasts, elites and rivals never Pounce, so the Road's trick works on their
            # blows instead: an attack that is fully blocked leaves the attacker Startled (1 turn).
            st.add(m, "staggered", 1)
            self._event("status", target="mnemos", status="staggered", amount=1)
        if lost and m.gimmick and m.gimmick["op"] == "venom_bite":     # an elite's Poisoned Bite
            st.add(p, "venom", m.gimmick["amount"])
            self._event("status", target="player", status="venom", amount=m.gimmick["amount"])
        if lost and p.powers and not self.over:
            self._powers("hit_taken")
            if self.over:
                return
        if p.relic_counts:
            self._keepsakes("hit")
            if lost and not self.over:
                self._keepsakes("hp_hit")
            if self.over:
                return
        if "thornwall" in p.rituals:   # Thornwall: every hit deals damage back (Block still absorbs it)
            before = m.block
            b, l = self._take_damage(m, p.rituals["thornwall"])
            self.last_blow_enemy = "thornwall"
            self._event("thorns", amount=p.rituals["thornwall"], blocked=b, hp_lost=l)
            self._rival_block_check(before)
            self._after_mnemos_hp_loss()

    def _player_attack(self, base: int, slot, mult: int = 1) -> None:
        p, m = self.player, self.mnemos
        dmg = st.attack_damage(base, p, m) * mult
        m.was_hit = p.attacked = True
        block_before = m.block
        blocked, lost = self._take_damage(m, dmg)
        self.last_blow_enemy = slot.card.id
        self._rival_block_check(block_before)
        if self._rec_open:                         # (a Brew going off at turn start has no open record yet)
            self.turn_rec["damage_dealt"] += blocked + lost
        cid = slot.card.id
        self.damage_by_card[cid] = self.damage_by_card.get(cid, 0) + lost
        self._event("damage", target="mnemos", amount=dmg, blocked=blocked, hp_lost=lost)
        if "eclipse" in p.rituals and st.has(m, "exposed"):
            self._apply_to_mnemos("venom", 1)
        self._after_mnemos_hp_loss()
        self._beast_thorns()

    def _gain_grit(self, n: int) -> None:
        p = self.player
        before = p.grit
        p.grit = max(0, min(GRIT_MAX, p.grit + n))
        if p.grit != before:
            self._event("grit", amount=p.grit - before, total=p.grit)
            if p.grit > before and p.powers and not self.over:
                self._powers("grit_gain")                      # A-054 Iron Will

    def _heal_player(self, amount: int) -> None:
        p = self.player
        if p.relic_counts:          # Drop of Honey (+N per heal), Cracked Hand-Mirror (half)
            amount = int((amount + ks.heal_bonus(p.relic_counts)) * ks.heal_mult(p.relic_counts))
        healed = max(0, min(amount, p.max_hp - p.hp))
        p.hp += healed
        if self._rec_open:                         # A-052: a turn-start keepsake heal happens before the record opens
            self.turn_rec["healed"] += healed
        self._event("heal", amount=healed)

    def _apply_to_mnemos(self, name: str, amount: int) -> None:
        """Statuses the player applies. Hexweaver's Lingering Hex and the Ink of Ruin relic each add +1."""
        bonus = (1 if self.player.class_id == "hexweaver" else 0) + (1 if "ink_of_ruin" in self.player.relics else 0)
        if name == "staggered":                 # A-049: Startled never stacks; it lasts until the foe's next turn
            if st.has(self.mnemos, "staggered"):
                return
            amount, bonus = 1, 0
        before = st.get(self.mnemos, name)
        st.add(self.mnemos, name, amount + bonus)
        added = st.get(self.mnemos, name) - before          # after the Exposed/Sapped cap
        self._event("status", target="mnemos", status=name, amount=added)

    # ------------------------------------------------------------------
    # Data keepsakes (engine/keepsakes.py, A-022): every effect's amount is multiplied by the copies owned
    # ------------------------------------------------------------------
    def _keepsakes(self, hook: str, card=None) -> None:
        p, m = self.player, self.mnemos
        for i, (rid, e, n) in enumerate(ks.effects_for(p.relic_counts, hook)):
            if self.over:
                return
            if "turn" in e and e["turn"] != self.turn:
                continue
            if hook in ("card_played", "consume"):
                if e.get("card_type") and card.type != e["card_type"]:
                    continue
                if (e.get("tag") and card.tag != e["tag"]) or (e.get("card_id") and card.id != e["card_id"]):
                    continue                              # A-049: e.g. "whenever you play a Pebble"
                if e.get("every"):
                    key = (rid, i)
                    self._keepsake_counters[key] = self._keepsake_counters.get(key, 0) + 1
                    if self._keepsake_counters[key] % e["every"]:
                        continue
            if e.get("once"):                             # A-049: only the first time each fight
                key = (rid, i, "once")
                if self._keepsake_counters.get(key):
                    continue
                self._keepsake_counters[key] = 1
            amt = e.get("amount", 0) * n
            op = e["op"]
            if op in ks.SHARED_OPS:                       # A-049: the same op a card would run, copies multiply it
                self._apply_effect({**{k: v for k, v in e.items() if k not in ("hook", "every", "turn", "once")},
                                    "amount": amt, **({"count": e.get("count", 1) * n} if op == "add_card" else {})}, None)
            elif op == "block":
                p.block += amt
            elif op == "energy":
                p.energy += amt
            elif op == "draw":
                self.draw(amt, reshuffle=hook == "turn_start")
            elif op == "might":
                st.add(p, "might", amt)
            elif op == "apply":
                self._apply_to_mnemos(e["status"], amt)
            elif op == "self_status":
                st.add(p, e["status"], amt)
            elif op == "enemy_block":
                m.block += amt
            elif op == "damage":            # a keepsake's own damage: no Fury, Block still absorbs it
                before = m.block
                blocked, lost = self._take_damage(m, amt)
                self.last_blow_enemy = f"keepsake:{rid}"
                self._rival_block_check(before)
                self._event("damage", target="mnemos", amount=amt, blocked=blocked, hp_lost=lost)
                self._after_mnemos_hp_loss()
            else:
                raise ValueError(f"unknown keepsake op {op!r} ({rid})")
            self._event("keepsake", relic=rid, op=op, amount=amt)

    def _beast_thorns(self) -> None:
        """The Thistle Stag's Thorns: every blow Red lands pricks her back (Block absorbs it first)."""
        g = self.mnemos.gimmick
        if g and g["op"] == "thorns" and not self.over:
            self.last_blow_player = "thorns"
            blocked, lost = self._take_damage(self.player, g["amount"])
            self._event("thorns_back", amount=g["amount"], blocked=blocked, hp_lost=lost)
            self._after_player_hp_loss()

    def _rival_block_check(self, block_before: int) -> None:
        """The Gamekeeper's Stubborn: each time his Block is broken he gains Fury (up to the gimmick's cap)."""
        m = self.mnemos
        g = m.gimmick
        if g and g["op"] == "fury_on_break" and block_before > 0 and m.block == 0 and m.fury_gained < g["max"]:
            m.fury_gained += g["amount"]
            st.add(m, "might", g["amount"])
            self._event("rival_fury", might=st.get(m, "might"))

    def _after_player_hp_loss(self) -> None:
        p = self.player
        self.player_min_hp_pct = min(self.player_min_hp_pct, p.hp_pct)
        if p.hp <= 0:
            self._finish("loss")
            return
        if "mourning_veil" in p.relics and not p.veil_used and p.hp_pct < MOURNING_VEIL_THRESHOLD:
            p.veil_used = True
            p.block += MOURNING_VEIL_BLOCK
            self._event("relic", relic=relics()["mourning_veil"].name, block=MOURNING_VEIL_BLOCK)

    def _after_mnemos_hp_loss(self) -> None:
        m = self.mnemos
        self.mnemos_min_hp_pct = min(self.mnemos_min_hp_pct, m.hp_pct)
        if m.hp <= 0:
            self._finish("win")
            return
        if m.enemy == "wolf" and m.phase == 1 and m.hp_pct < tier_cfg(self.tier)["phase_threshold"]:
            # "The Third Eye Opens"
            m.phase = 2
            st.remove(m, "exposed")
            st.remove(m, "sapped")
            st.add(m, "might", mnemos_cfg()["phase2"]["might"])
            self._event("phase_change", phase=2)

    # ------------------------------------------------------------------
    # Card effects
    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # A-049: conditions ("if") and scaling ("scale", "x") for any card effect, and data Rituals ("power")
    # ------------------------------------------------------------------
    def _measure(self, what: str) -> int:
        p, m = self.player, self.mnemos
        cards_now = (self.turn_rec or {}).get("cards", [])
        if what == "cards_played":       # cards played this turn BEFORE this one
            return max(0, len(cards_now) - 1)
        if what == "attacks_played":
            return sum(1 for c in cards_now[:-1] if c["tag"] == "attack")
        if what == "fury":
            return st.get(p, "might")
        if what == "enemy_poison":
            return st.get(m, "venom")
        if what == "enemy_debuffs":
            return sum(1 for d in st.DEBUFFS if st.has(m, d))
        if what == "block":
            return p.block
        if what == "spent":              # cards Consumed (and Rituals played) this fight
            return len(p.spent)
        if what == "hand":
            return len(p.hand)
        if what == "missing_hp_10":      # every 10 HP Red is missing
            return (p.max_hp - p.hp) // 10
        if what == "grit":               # A-054
            return p.grit
        if what == "grit_spent":         # Grit spent by the spend_grit effect running right now
            return getattr(self, "_grit_spent", 0)
        if what == "arrows":
            return p.arrows
        if what == "aim":
            return p.aim
        if what == "brewing":            # Brews in the Cauldron
            return len(p.cauldron)
        if what == "curses":
            return sum(1 for i in p.hand + p.draw_pile + p.discard if p.slots[i].card.is_curse)
        raise ValueError(f"unknown scale {what!r}")

    def _cond_ok(self, e: dict) -> bool:
        c = e.get("if")
        if not c:
            return True
        p, m = self.player, self.mnemos
        if "hp_below" in c and not p.hp_pct < c["hp_below"]:
            return False
        if "enemy_has" in c and not st.has(m, c["enemy_has"]):
            return False
        if "intent" in c and not (m.intent and m.intent["cat"] == c["intent"]):
            return False
        if "block_at_least" in c and p.block < c["block_at_least"]:
            return False
        if "played_at_least" in c and self._measure("cards_played") < c["played_at_least"]:
            return False
        if "fury_at_least" in c and st.get(p, "might") < c["fury_at_least"]:
            return False
        if "grit_at_least" in c and p.grit < c["grit_at_least"]:          # A-054
            return False
        if "arrows_at_most" in c and p.arrows > c["arrows_at_most"]:
            return False
        if "aim_at_least" in c and p.aim < c["aim_at_least"]:
            return False
        if "brewing_at_least" in c and len(p.cauldron) < c["brewing_at_least"]:
            return False
        if c.get("first_card") and self._measure("cards_played") != 0:
            return False
        if c.get("draw_empty") and p.draw_pile:
            return False
        return True

    def _scaled(self, e: dict, key: str = "amount") -> int:
        amt = e.get(key, 0)
        sc = e.get("scale")
        if sc:
            extra = sc["amount"] * self._measure(sc["per"])
            amt += min(extra, sc["cap"]) if "cap" in sc else extra
        if e.get("x") == "amount":
            amt *= getattr(self, "_x", 0) + e.get("x_plus", 0)
        return amt

    def _powers(self, hook: str, card=None, src=None) -> None:
        """Data Rituals (A-049): each one played is {"hook", "filter", "effects"}; copies stack (effects run n times)."""
        p = self.player
        for pid, pw in list(p.powers.items()):
            if pw["hook"] != hook or self.over or (src is not None and pw["slot"] is src):
                continue                                   # a Ritual never triggers on the card that made it (Spire)
            f = pw.get("filter") or {}
            if card is not None and (("tag" in f and card.tag != f["tag"]) or ("type" in f and card.type != f["type"])
                                     or ("card_id" in f and card.id != f["card_id"])
                                     or (f.get("shot") and not card.is_shot)):        # A-054: "whenever you play a Shot"
                continue
            for _ in range(pw["n"]):
                for eff in pw["effects"]:
                    self._apply_effect(eff, pw["slot"])
                    if self.over:
                        return
            self._event("power", power=pid)

    def _chip(self, amount: int, slot) -> None:
        """A-049: the foe loses HP directly (no Block, no Fury, no Torn), like Poison."""
        m = self.mnemos
        lost = min(m.hp, max(0, amount))
        if not lost:
            return
        m.hp -= lost
        self.last_blow_enemy = slot.card.id if slot is not None else "chip"
        if self.turn_rec:
            self.turn_rec["damage_dealt"] += lost
        self._event("damage", target="mnemos", amount=lost, blocked=0, hp_lost=lost)
        self._after_mnemos_hp_loss()

    def _make_card(self, card_id: str, to: str = "hand", upgraded: bool = False) -> None:
        """A-049: a card made for this fight only (it never joins the deck)."""
        p = self.player
        p.slots.append(Slot(owned=OwnedCard(card_id, upgraded), temp=True))
        i = len(p.slots) - 1
        if to == "hand" and len(p.hand) < HAND_MAX:
            p.hand.append(i)
        elif to == "draw":
            p.draw_pile.insert(self.rng.randrange(len(p.draw_pile) + 1), i)
        else:
            p.discard.append(i)
        self._event("made", card=card_id, to=to)

    def _apply_effect(self, e: dict, slot) -> None:
        p, m = self.player, self.mnemos
        op = e["op"]
        if not self._cond_ok(e):
            return
        if op == "damage":
            base = self._scaled(e)
            if e.get("bonus_if_block") and p.block >= e.get("block_min", 1):     # block_min: A-047 (Old Oak)
                base += e["bonus_if_block"]
            if e.get("bonus_if_enemy_status") and any(st.has(m, d) for d in st.DEBUFFS):
                base += e["bonus_if_enemy_status"]
            if e.get("plus_hp_lost"):
                base += p.hp_lost_last_enemy_turn
            if e.get("per_enemy_status"):
                base += e["per_enemy_status"] * sum(1 for d in st.DEBUFFS if st.has(m, d))
            if e.get("per_kairos_miss"):
                base += e["per_kairos_miss"] * self.kairos_misses
            if slot is not None and slot.card.is_shot and not slot.card.is_brew:
                base += p.aim                              # A-054 Aim: on every hit of a Shot
            mult = e["staggered_mult"] if e.get("staggered_mult") and st.has(m, "staggered") else 1
            hits = e.get("hits", 1)
            hib = e.get("hits_if_block")                   # A-047 Splitting Maul: more hits while holding Block
            if hib and p.block >= hib["min"]:
                hits = hib["hits"]
            if e.get("x") == "hits":                       # A-049: hit once per Energy spent on an X card
                hits = getattr(self, "_x", 0) + e.get("x_plus", 0)
            for _ in range(hits):
                self._player_attack(base, slot, mult)
                if self.over:
                    return
        elif op == "damage_equal_block":                  # Timber!: + an optional flat bonus (its upgrade, A-043)
            self._player_attack(p.block + e.get("bonus", 0), slot)
        elif op == "block":
            amt = self._scaled(e)
            if e.get("bonus_if_attack_intent") and self.mnemos.intent and self.mnemos.intent["cat"] == "attack":
                amt += e["bonus_if_attack_intent"]
            p.block += amt
            self._event("block", who="player", amount=amt)
        elif op == "heal":
            self._heal_player(self._scaled(e))
        elif op == "apply":
            amt = self._scaled(e)
            if amt > 0:
                self._apply_to_mnemos(e["status"], amt)
        elif op == "energy":
            p.energy += self._scaled(e)
        elif op == "draw":
            self.draw(self._scaled(e), reshuffle=False)
        elif op == "might":
            st.add(p, "might", self._scaled(e))
        # --- A-049 ops ---
        elif op == "lose_hp":                              # Red hurts herself (Block does not help)
            lost = min(p.hp, self._scaled(e))
            if lost <= 0:
                return
            p.hp -= lost
            self._event("damage", target="player", amount=lost, blocked=0, hp_lost=lost)
            self.last_blow_player = "self"
            if p.class_id == "bastion":               # A-054: pain feeds the Woodcutter's Grit
                self._gain_grit(1)
            self._after_player_hp_loss()
        elif op == "add_card":
            n = getattr(self, "_x", 0) + e.get("x_plus", 0) if e.get("x") == "count" else e.get("count", 1)
            for _ in range(n):
                self._make_card(e["card"], e.get("to", "hand"), e.get("upgraded", False))
        elif op == "upgrade_hand":                         # for this fight only: the deck card stays as it was
            for i in p.hand:
                s = p.slots[i]
                if not s.owned.upgraded and not s.card.is_curse:
                    s.owned = OwnedCard(s.owned.card_id, True)
        elif op == "power":
            pid = e["id"]
            if pid in p.powers:
                p.powers[pid]["n"] += 1
            else:
                p.powers[pid] = {"hook": e["hook"], "filter": e.get("filter"), "effects": tuple(e.get("effects", ())),
                                 "n": 1, "slot": slot}
        elif op == "block_next_turn":
            p.bonus_block_next += self._scaled(e)
        elif op == "energy_next_turn":
            p.bonus_energy_next += e["amount"]
        elif op == "discard_draw":                         # throw the rest of the hand away, draw that many (+amount)
            others = [i for i in p.hand if p.slots[i] is not slot and not p.slots[i].card.is_keep]
            for i in others:
                p.hand.remove(i)
                p.discard.append(i)
            self.draw(len(others) + e.get("amount", 0), reshuffle=False)
        elif op == "consume_hand":                         # Consume every other card in hand not tagged keep_tag
            for i in [i for i in p.hand if p.slots[i] is not slot and p.slots[i].card.tag != e.get("keep_tag")]:
                p.hand.remove(i)
                p.slots[i].used_up = True
                p.spent.append(i)
                if e.get("block_each"):
                    p.block += e["block_each"]
                    self._event("block", who="player", amount=e["block_each"])
                if p.powers and not self.over:
                    self._powers("consume", card=p.slots[i].card)
        elif op == "self_status":                          # curses: a status on Red herself
            st.add(p, e["status"], e["amount"], fresh=True)     # fresh: it lasts into her next turn, not 0 turns
            self._event("status", target="player", status=e["status"], amount=e["amount"])
        elif op == "poison_burst":                         # Boil Over: the foe loses HP equal to its Poison, now
            self._chip(st.get(m, "venom"), slot)
        elif op == "chip":                                 # HP loss that ignores Block and Fury (Every Pebble Counts)
            self._chip(self._scaled(e), slot)
        elif op == "remove_enemy_block":
            m.block = 0
            self._event("break_block")
        elif op == "cleanse":
            for name in ("exposed", "sapped", "venom"):
                st.remove(p, name)
        elif op == "ritual":
            p.rituals[e["ritual"]] = e.get("amount", 1)
        elif op == "double_venom":
            v = st.get(m, "venom")
            if v:
                m.statuses["venom"] = v * 2
        elif op == "reveal_kairos":
            if m.intent and m.intent["kind"] == "kairos":
                self.kairos_revealed = True
                self._event("reveal", prediction=m.intent["prediction"])
        elif op == "obscure":
            self.memory.scale_next(e["factor"])
        elif op == "forget":
            n = self.memory.forget_recent(e["turns"])
            self._event("forget", turns=n)
        elif op == "heal_by_poison":                       # A-047 Sap and Salve
            self._heal_player(min(e["max"], st.get(m, "venom")))
        elif op == "block_per_card":                       # A-047 Second Wind: cards played before it this turn
            amt = e["amount"] * max(0, len(self.turn_rec["cards"]) - 1)
            p.block += amt
            self._event("block", who="player", amount=amt)
        elif op == "draw_next_turn":                       # A-047 Woodsman's Rhythm
            p.bonus_draw_next += e["amount"]
        # --- A-054 class resources ---
        elif op == "grit":
            self._gain_grit(self._scaled(e))
        elif op == "spend_grit":                           # "Spend N Grit: ..." (all=True: spend it all, at least N)
            need = e.get("amount", 1)
            if p.grit < need:
                return
            spent = p.grit if e.get("all") else need
            p.grit -= spent
            self._grit_spent = spent
            self._event("grit", amount=-spent, total=p.grit)
            for sub_e in e.get("effects", ()):
                self._apply_effect(sub_e, slot)
                if self.over:
                    return
        elif op == "fletch":                               # Arrows into the quiver
            before = p.arrows
            p.arrows = min(ARROWS_MAX, p.arrows + self._scaled(e))
            self._event("arrows", amount=p.arrows - before, total=p.arrows)
        elif op == "aim":
            p.aim += self._scaled(e)
            self._event("aim", total=p.aim)
        elif op == "kairos_reset":
            # Kairos's cooldown restarts from now: no Kairos for the next few turns.
            m.last_kairos_turn = self.turn
            self._event("kairos_reset")
        else:
            raise ValueError(f"unknown effect op {op!r}")

    # ------------------------------------------------------------------
    # Helpers for bots, the CLI and metrics
    # ------------------------------------------------------------------
    def _tick(self, unit, whose: str) -> None:
        mattered = {"exposed": unit.was_hit, "sapped": unit.attacked}
        for name, before, after in st.tick_timed(unit, whose, mattered):
            self._event("status_tick", who=unit.name, status=name, before=before, after=after)

    def _end_of_turn_ticks(self, whose_turn: str) -> None:
        """Tick both units' timed statuses at the end of a turn, then clear the per-turn hit flags."""
        own, opp = (self.player, self.mnemos) if whose_turn == "player" else (self.mnemos, self.player)
        self._tick(own, "own")
        self._tick(opp, "opp")
        for u in (self.player, self.mnemos):
            u.was_hit = False
            u.attacked = False

    def _finish(self, result: str) -> None:
        # If the fight ends mid-player-turn (e.g. the killing blow), still log that turn.
        self._close_turn_record()
        if not self.over:
            self.over = True
            self.result = result
            self._event("fight_over", result=result)

    def _event(self, kind: str, **data) -> None:
        data["type"] = kind
        self.events.append(data)

    def predict_next(self, intent_cat: str):
        """What will the player do this turn, if Mnemos shows an intent of category `intent_cat`?
        Uses the Ghost when one is plugged in, otherwise the frequency counter (both return a Prediction)."""
        if self.predictor is not None:
            return self.predictor.predict(self, intent_cat)
        return self.memory.predict(intent_cat, hp_band(self.player.hp_pct))

    def pending_enrage(self) -> int:
        """Might that enrage will add before this turn's intent resolves (0 before turn 15)."""
        e = mnemos_cfg()["enrage"]
        return e["might_per_turn"] if self.turn >= e["from_turn"] else 0

    def intent_hit_damage(self) -> int:
        """Damage of ONE hit of the current intent as it will actually land: current Might/Sapped/Exposed
        plus the enrage Might that is added before it resolves (FUN_REPORT G1: the telegraph never lies)."""
        it = self.mnemos.intent
        if not it or not it.get("damage"):
            return 0
        return st.attack_damage(it["damage"] + self.pending_enrage(), self.mnemos, self.player)

    def intent_total_damage(self) -> int:
        """Damage Mnemos's current intent would deal, all hits."""
        it = self.mnemos.intent
        if not it or not it.get("damage"):
            return 0
        return self.intent_hit_damage() * it.get("hits", 1)

    def public_intent(self) -> dict:
        it = self.mnemos.intent
        if it is None:
            return {}
        if it["kind"] == "kairos":
            out = {"kind": "kairos", "name": mnemos_cfg()["intents"]["kairos"]["name"], "cat": "kairos", "text": "?"}
            if self.kairos_revealed:
                out["prediction"] = it["prediction"]
                out["counter"] = mnemos_cfg()["kairos"]["counters"][it["prediction"]]["name"]
            return out
        out = {k: v for k, v in it.items() if k not in ("prediction", "confidence")}
        if it.get("damage"):
            out["damage_now"] = self.intent_hit_damage()
        out["text"] = intent_text(it, out.get("damage_now"))
        if self.pending_enrage():
            out["enraged"] = True
            out["text"] += f"  [Starving: +{self.pending_enrage()} {st.STATUS_NAMES['might']}]"
        return out

    def preview(self, slot_idx: int) -> dict:
        """What playing this card would do right now (approximate; used by bots and the CLI)."""
        p, m = self.player, self.mnemos
        s = p.slots[slot_idx]
        out = {"damage": 0, "block": 0, "heal": 0, "applies": {}, "setup": 0}
        # A-054: a Grit spender's bonus counts only if she has the Grit; its effects are previewed inline
        effects, saved_spent = [], getattr(self, "_grit_spent", 0)
        for e in s.stats.effects:
            if e["op"] == "spend_grit":
                if p.grit >= e.get("amount", 1) and self._cond_ok(e):
                    self._grit_spent = p.grit if e.get("all") else e.get("amount", 1)
                    effects += list(e.get("effects", ()))
                    out["setup"] -= 1                      # spending Grit has a small cost
            else:
                effects.append(e)
        for e in effects:
            op = e["op"]
            if not self._cond_ok(e):
                continue
            if op == "damage":
                base = self._scaled(e)
                if e.get("bonus_if_block") and (p.block + out["block"]) >= e.get("block_min", 1):
                    base += e["bonus_if_block"]
                if e.get("bonus_if_enemy_status") and any(st.has(m, d) for d in st.DEBUFFS):
                    base += e["bonus_if_enemy_status"]
                if e.get("plus_hp_lost"):
                    base += p.hp_lost_last_enemy_turn
                if e.get("per_enemy_status"):
                    base += e["per_enemy_status"] * sum(1 for d in st.DEBUFFS if st.has(m, d))
                if e.get("per_kairos_miss"):
                    base += e["per_kairos_miss"] * self.kairos_misses
                if s.card.is_shot and not s.card.is_brew:
                    base += p.aim                              # A-054 Aim
                mult = e["staggered_mult"] if e.get("staggered_mult") and st.has(m, "staggered") else 1
                hits = e.get("hits", 1)
                if e.get("hits_if_block") and p.block + out["block"] >= e["hits_if_block"]["min"]:
                    hits = e["hits_if_block"]["hits"]
                if e.get("x") == "hits":
                    hits = p.energy + e.get("x_plus", 0)
                out["damage"] += st.attack_damage(base, p, m) * mult * hits
            elif op == "damage_equal_block":
                out["damage"] += st.attack_damage(p.block + e.get("bonus", 0), p, m)
            elif op == "block":
                amt = self._scaled(e)
                if e.get("bonus_if_attack_intent") and m.intent and m.intent["cat"] == "attack":
                    amt += e["bonus_if_attack_intent"]
                out["block"] += amt
            elif op == "heal":
                out["heal"] += max(0, min(e["amount"], p.max_hp - p.hp))
            elif op == "apply":
                out["applies"][e["status"]] = out["applies"].get(e["status"], 0) + e["amount"]
                out["setup"] += e["amount"]
            elif op == "double_venom":
                out["setup"] += st.get(m, "venom")
            elif op == "cleanse":
                out["setup"] += sum(st.get(p, d) for d in ("exposed", "sapped", "venom"))
            elif op == "draw":
                out["setup"] += 2 * e["amount"]
            elif op == "heal_by_poison":
                out["heal"] += max(0, min(e["max"], st.get(m, "venom"), p.max_hp - p.hp))
            elif op == "block_per_card":
                out["block"] += e["amount"] * len(self.turn_rec.get("cards", []))
            elif op == "draw_next_turn":
                out["setup"] += 2 * e["amount"]
            elif op == "block_next_turn":
                out["block"] += e["amount"] // 2
            elif op == "lose_hp":
                out["setup"] -= e["amount"]
            elif op == "add_card":
                out["setup"] += 2 * e.get("count", 1)
            elif op == "power":
                out["setup"] += 4
            else:  # energy, might, ritual, reveal, obscure, forget, grit, fletch, aim
                out["setup"] += e.get("amount", 2) if op != "ritual" else 4
        self._grit_spent = saved_spent
        if s.card.is_brew:          # A-054: nothing happens now; it all goes off next turn, so it counts as setup
            later = out["damage"] + out["block"] + out["heal"] + out["setup"]
            out = {"damage": 0, "block": 0, "heal": 0, "applies": {}, "setup": later, "brew": later}
        return out

    def kairos_ready_in(self) -> int:
        """How many more player turns until Mnemos is ALLOWED to use Kairos (0 = next turn).
        Allowed is not the same as will: it also needs to be confident enough."""
        k = mnemos_cfg()["kairos"]
        cd = k["cooldown_phase2"] if self.mnemos.phase == 2 else k["cooldown"]
        next_allowed = max(self.mnemos.last_kairos_turn + cd, k["min_turn"])
        return max(0, next_allowed - (self.turn + 1))

    def count_meaningful_choices(self) -> int:
        """Legal cards this turn that are not obviously wasted (fun metric: 'meaningful choices')."""
        p, m = self.player, self.mnemos
        n = 0
        for i in p.hand:
            s = p.slots[i]
            if not self.can_play(i):
                continue
            ops = {e["op"] for e in s.stats.effects}
            if ops == {"heal"} and p.hp >= 0.9 * p.max_hp:
                continue
            if ops == {"cleanse"} and not any(st.has(p, d) for d in ("exposed", "sapped", "venom")):
                continue
            if ops == {"double_venom"} and not st.has(m, "venom"):
                continue
            if ops == {"damage_equal_block"} and p.block == 0:
                continue
            n += 1
        return n

    def _public_helps(self) -> list[dict]:
        if not self.helps:
            return []
        from engine.npcs import npc_defs
        return [{"npc": n, "from": npc_defs()[n]["name"], "name": npc_defs()[n]["help"]["name"],
                 "text": npc_defs()[n]["help"]["text"], "uses_left": left, "usable": self.can_help(n)}
                for n, left in self.helps.items()]

    def public_state(self) -> dict:
        p, m = self.player, self.mnemos
        return {
            "turn": self.turn, "round": self.round_no, "tier": self.tier,
            "player": {
                "class": p.class_id, "hp": p.hp, "max_hp": p.max_hp, "block": p.block,
                "energy": p.energy, "statuses": dict(p.statuses),
                "rituals": {**p.rituals, **{k: v["n"] for k, v in p.powers.items()}},      # A-049: + data Rituals
                "relics": sorted(p.relics),
                # Only the HAND (A-015). "slot" is the deck card's number, used by {"type": "play", "slot": i}.
                # (cooldown_left stays, always 0, so older front ends keep working.)
                "cards": [
                    {"slot": i, "id": p.slots[i].card.id, "name": p.slots[i].stats.name,
                     "cost": p.slots[i].stats.cost, "type": p.slots[i].card.type, "tag": p.slots[i].card.tag,
                     "text": p.slots[i].stats.text, "live_text": self.live_text(i), "upgraded": p.slots[i].owned.upgraded,
                     "cooldown_left": 0, "used_up": False, "playable": self.can_play(i),
                     "arrows": p.slots[i].card.arrows, "brew": p.slots[i].card.is_brew}
                    for i in p.hand
                ],
                "piles": {"draw": len(p.draw_pile), "discard": len(p.discard), "spent": len(p.spent),
                          "deck": len(p.slots)},
                # A-054 class resources (the screen shows only the ones her class uses, or any that are non-zero)
                "grit": p.grit, "grit_max": GRIT_MAX, "arrows": p.arrows, "aim": p.aim,
                "cauldron": [sl.stats.name for sl in p.cauldron],
                "cauldron_max": CAULDRON_MAX,
            },
            "mnemos": {
                "hp": m.hp, "max_hp": m.max_hp, "block": m.block, "statuses": dict(m.statuses),
                "phase": m.phase, "intent": self.public_intent(),
                "certainty": eye_level(self.eye_confidence),       # The Eye's glow, 0-3 (F6)
                "kairos_ready_in": self.kairos_ready_in(),         # 0 = Kairos possible next turn (F6)
            },
            "turn_counts_as": (self.turn_category(self.turn_rec) if self._rec_open else None),   # F5
            "cards_played_this_turn": len(self.turn_rec.get("cards", [])) if self._rec_open else 0,   # G2
            "helps": self._public_helps(),
            "over": self.over, "result": self.result,
        }


EYE_STEPS = (0.4, 0.55, 0.75)   # confidence cut-offs for The Eye's 4 glow levels (0-3)

STATUS_EXPLAIN = {
    "exposed": "you take +50% damage",
    "sapped": "you deal -25% damage",
    "venom": "lose HP each turn",
}


def eye_level(confidence: float) -> int:
    """The Eye glows in 4 steps: 0 = no idea, 3 = 'I know what you will do' (GDD juice list)."""
    return sum(confidence >= s for s in EYE_STEPS)


def intent_text(it: dict, damage_now: int | None = None) -> str:
    dmg = damage_now if damage_now is not None else it.get("damage")
    parts = []
    if it.get("damage"):
        hits = it.get("hits", 1)
        parts.append(f"Attack {dmg}" + (f"x{hits}" if hits > 1 else ""))
    if it.get("block"):
        parts.append(f"Defend {it['block']}")
    if it.get("might"):
        parts.append(f"Buff +{it['might']} {st.STATUS_NAMES['might']}")
    if it.get("heal"):
        parts.append(f"Heal {it['heal']}")
    if it.get("cleanse_self"):
        parts.append("Cleanse her Poison and Torn")
    for cid, n in it.get("add_cards", {}).items():
        from engine.content import cards as _cards
        parts.append(f"Add {n} {_cards()[cid].name} to your deck")
    for name, amt in it.get("apply", {}).items():
        parts.append(f"{st.STATUS_NAMES.get(name, name.capitalize())} {amt} ({STATUS_EXPLAIN.get(name, 'debuff')})")
    text = " + ".join(parts) or it.get("name", "?")
    if it.get("recall_card"):
        text = f"Mimicry ({it['recall_card']}): {text}"
    return text
