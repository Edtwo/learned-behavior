"""A full run: class select -> 8 fights against Mnemos with path choices in between.

The Run is a small state machine. `phase` says what decision is pending:
    "fight"   -> fight actions: {"type": "play", "slot": i} / {"type": "end_turn"}
    "path"    -> {"type": "path", "choice": "draft" | "forge" | "sanctum"}
    "draft"   -> {"type": "draft", "pick": i, "replace": slot_or_None} / {"type": "draft", "skip": True}
    "forge"   -> {"type": "forge", "slot": i}
    "relic"   -> {"type": "relic", "pick": i} / {"type": "relic", "skip": True}
    "won" / "lost" -> run is over
Bots, the CLI and (later) the AI all drive it the same way: look at legal_actions(), call step().

Seeding: one seed makes the whole run reproducible. Mnemos and the draft each get their own
random generator derived from that seed, so a different player choice never changes Mnemos's dice.
"""
from __future__ import annotations

import random

from engine.combat import Fight, tier_cfg
from engine.content import cards, classes, draft_pool, mnemos_cfg, relics
from engine.habits import IntelTracker
from engine.memory import Memory
from engine.mnemos import ScriptedPolicy, mnemos_max_hp
from engine.state import Mnemos, OwnedCard, PlayerFighter

RARITY_WEIGHTS = {"common": 60, "uncommon": 30, "rare": 10}
RELIC_ROUNDS = (3, 6)          # after these rounds, a Relic replaces the path choice
SKIP_MAX_HP = 5
MAX_SLOTS = 6


class Run:
    def __init__(self, class_id: str, tier: int = 0, seed: int = 0, policy_factory=None, predictor=None):
        """predictor: optional player model (e.g. ai.ghost.GhostPredictor). None = frequency counter.
        If it has adapt(records), it is called between rounds: 'Mnemos is studying you...'"""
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
        self.policy = (policy_factory or (lambda rng: ScriptedPolicy(rng)))(self.rng_mnemos)
        self.memory = Memory()          # Mnemos remembers the player across the whole run
        self.predictor = predictor
        self.intel = IntelTracker()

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

        self._start_next_fight()

    # ------------------------------------------------------------------
    @property
    def max_slots(self) -> int:
        return MAX_SLOTS + (1 if "seventh_slot" in self.relics else 0)

    @property
    def over(self) -> bool:
        return self.phase in ("won", "lost")

    # ------------------------------------------------------------------
    def _start_next_fight(self) -> None:
        self.round += 1
        if self.round > 1 and self.predictor is not None and hasattr(self.predictor, "adapt"):
            # The STUDY step of the core loop: the player model learns from this player's turns so far.
            # It reads memory.records, so turns erased by Forget are never studied (Trickster hook).
            study = self.predictor.adapt(self.memory.records)
            self._event("study", **(study or {}))
        if self.round > 1:
            self.last_intel = self.intel.update(self.memory.records, self.path_log, self.fight_accuracies)
            # F5: show the player how Mnemos labelled their most recent turns
            self.last_intel["recent_turns"] = [r["category"] for r in self.memory.records[-3:]]
            self._event("intel", **self.last_intel)
        player = PlayerFighter(self.class_id, self.max_hp, self.hp, self.deck, tuple(self.relics))
        boss = Mnemos(mnemos_max_hp(self.round, self.tier))
        self.fight = Fight(player, boss, self.policy, memory=self.memory, tier=self.tier,
                           round_no=self.round, fight_index=self.round - 1,
                           habits=self.intel.active_habits(), predictor=self.predictor)
        self.phase = "fight"
        self.fight.start()
        self._drain_fight_events()

    def _end_fight(self) -> None:
        f = self.fight
        self.hp = f.player.hp
        recs = f.turn_log
        predicted = [r for r in recs if r["prediction"] is not None]
        acc = sum(r["prediction"] == r["category"] for r in predicted) / len(predicted) if predicted else None
        if acc is not None:
            self.fight_accuracies.append(acc)
        self.turn_log.extend(recs)
        self.fight_log.append({
            "round": self.round, "result": f.result, "turns": f.turn,
            "player_hp_pct": round(f.player.hp_pct, 4), "player_min_hp_pct": round(f.player_min_hp_pct, 4),
            "mnemos_hp_pct": round(f.mnemos.hp_pct, 4), "mnemos_min_hp_pct": round(f.mnemos_min_hp_pct, 4),
            "kairos_attempts": f.kairos_attempts, "kairos_hits": f.kairos_hits,
            "prediction_accuracy": acc, "damage_by_card": dict(f.damage_by_card),
            "plays_by_card": {s.card.id: s.plays for s in f.player.slots if s.plays},
            "eyes": self.last_intel["eyes"] if self.last_intel else 0,
        })
        if f.result != "win":
            self.phase = "lost"
        elif self.round >= self.rounds:
            self.phase = "won"
        elif self.round in RELIC_ROUNDS and self._relic_offers():
            self.phase = "relic"
        else:
            self.phase = "path"
        self._event("phase", phase=self.phase)

    def _relic_offers(self) -> bool:
        available = [r for r in sorted(relics()) if r not in self.relics]
        self.offers = self.rng_draft.sample(available, k=min(2, len(available)))
        return bool(self.offers)

    def _draft_offers(self) -> list[str]:
        owned = {c.card_id for c in self.deck}
        pool = [c for c in draft_pool(self.class_id) if c.id not in owned]
        offers = []
        for _ in range(self.next_draft_size):
            by_rarity = {r: [c for c in pool if c.rarity == r and c.id not in offers] for r in RARITY_WEIGHTS}
            rarities = [r for r in RARITY_WEIGHTS if by_rarity[r]]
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
        if self.phase == "path":
            acts = [{"type": "path", "choice": "draft"}]
            if any(not c.upgraded for c in self.deck):
                acts.append({"type": "path", "choice": "forge"})
            acts.append({"type": "path", "choice": "sanctum"})
            return acts
        if self.phase == "draft":
            acts = [{"type": "draft", "skip": True}]
            for i in range(len(self.offers)):
                if len(self.deck) < self.max_slots:
                    acts.append({"type": "draft", "pick": i, "replace": None})
                else:
                    acts.extend({"type": "draft", "pick": i, "replace": s} for s in range(len(self.deck)))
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
        if t == "path":
            choice = action["choice"]
            if choice == "draft":
                self.offers = self._draft_offers()
                self.phase = "draft"
            elif choice == "forge":
                self.phase = "forge"
            else:
                heal = int(self.max_hp * tier_cfg(self.tier)["sanctum_heal"])
                before = self.hp
                self.hp = min(self.max_hp, self.hp + heal)
                self.path_log.append({"round": self.round, "choice": "sanctum", "hp_pct": hp_pct,
                                      "healed": self.hp - before})
                self._event("sanctum", healed=self.hp - before)
                self._start_next_fight()
            return

        if t == "draft":
            entry = {"round": self.round, "choice": "draft", "hp_pct": hp_pct, "offers": list(self.offers)}
            if action.get("skip"):
                self.max_hp += SKIP_MAX_HP
                self.hp += SKIP_MAX_HP
                self.next_draft_size = 4
                entry.update(skipped=True, picked=None)
            else:
                cid = self.offers[action["pick"]]
                if action["replace"] is None:
                    self.deck.append(OwnedCard(cid))
                    entry.update(skipped=False, picked=cid, replaced=None)
                else:
                    old = self.deck[action["replace"]]
                    self.deck[action["replace"]] = OwnedCard(cid)
                    entry.update(skipped=False, picked=cid, replaced=old.card_id)
            self.path_log.append(entry)
            self.draft_log.append(entry)
            self._event("draft", **{k: v for k, v in entry.items() if k != "round"})
            self._start_next_fight()
            return

        if t == "forge":
            c = self.deck[action["slot"]]
            c.upgraded = True
            self.path_log.append({"round": self.round, "choice": "forge", "hp_pct": hp_pct, "card": c.card_id})
            self._event("forge", card=c.stats.name)
            self._start_next_fight()
            return

        if t == "relic":
            if action.get("skip"):
                rid = None
            else:
                rid = self.offers[action["pick"]]
                self.relics.append(rid)
            # Relic rounds have no Sanctum, so they include a small rest (FUN_REPORT D4).
            before = self.hp
            self.hp = min(self.max_hp, self.hp + int(self.max_hp * mnemos_cfg()["relic_round_heal"]))
            self.path_log.append({"round": self.round, "choice": "relic", "hp_pct": hp_pct,
                                  "offers": list(self.offers), "picked": rid, "healed": self.hp - before})
            self._event("relic", picked=rid, healed=self.hp - before)
            self._start_next_fight()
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
        if self.phase == "fight":
            out["hp"] = self.fight.player.hp           # live HP during a fight (run HP is synced after it)
            out["fight"] = self.fight.public_state()
            if self.last_intel:
                out["intel"] = {"lines": [l["text"] for l in self.last_intel["lines"]],
                                "eyes": self.last_intel["eyes"], "relearn": self.last_intel["relearn"]}
        if self.phase == "draft":
            out["offers"] = [{"index": i, "id": cid, "name": cards()[cid].name, "rarity": cards()[cid].rarity,
                              "text": cards()[cid].base.text, "cost": cards()[cid].base.cost}
                             for i, cid in enumerate(self.offers)]
        if self.phase == "relic":
            out["offers"] = [{"index": i, "id": r, "name": relics()[r].name, "text": relics()[r].text}
                             for i, r in enumerate(self.offers)]
        return out

    def summary(self) -> dict:
        """Everything metrics need about this finished (or abandoned) run."""
        return {
            "class": self.class_id, "tier": self.tier, "seed": self.seed,
            "won": self.phase == "won", "rounds_cleared": sum(1 for f in self.fight_log if f["result"] == "win"),
            "fights": self.fight_log, "paths": self.path_log, "drafts": self.draft_log,
            "final_deck": [c.card_id + ("+" if c.upgraded else "") for c in self.deck],
            "relics": list(self.relics),
            "turns": [{k: r[k] for k in ("round", "turn", "category", "meaningful", "intent_kind", "prediction")}
                      for r in self.turn_log],
            "eyes": self.last_intel["eyes"] if self.last_intel else 0,
            "intel_lines": [l["id"] for l in self.last_intel["lines"]] if self.last_intel else [],
        }
