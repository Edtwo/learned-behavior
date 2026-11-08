"""Scripted bot players. They produce SYNTHETIC data only (never used in experiment results).

A bot looks at the Run's pending decision and returns one legal action.
Fight decisions use `fight.preview(slot)` to score each playable card with the bot's style weights,
then play the best card until nothing scores above zero, then end the turn.
"""
from __future__ import annotations

import random

from engine.content import cards


def card_static_value(card_id: str, w: dict) -> float:
    """Rough value of a card from its base effects, for drafting."""
    c = cards()[card_id]
    v = 0.0
    for e in c.base.effects:
        op = e["op"]
        if op == "damage":
            v += w["damage"] * (e["amount"] + e.get("bonus_if_block", 0) / 2 + e.get("bonus_if_enemy_status", 0) / 2
                                + e.get("per_enemy_status", 0) + e.get("per_kairos_miss", 0) * 0.5) * e.get("hits", 1)
        elif op == "damage_equal_block":
            v += w["damage"] * 8
        elif op == "block":
            v += w["block"] * (e["amount"] + e.get("bonus_if_attack_intent", 0) / 2)
        elif op == "heal":
            v += w["heal"] * e["amount"]
        elif op == "apply":
            v += w["setup"] * e["amount"] * 2
        else:
            v += w["setup"] * 4
    if c.is_echo:
        v *= 1.5
    if c.is_ritual:
        v *= 2.0           # lasts the whole fight
    if c.is_consume:
        v *= 0.8
    return v / max(c.base.cost, 0.5)


class Bot:
    name = "base"
    weights = {"damage": 1.0, "block": 0.3, "heal": 0.3, "setup": 0.3}
    intent_aware = True        # only values Block up to the incoming damage
    sanctum_below = 0.35       # path: go to Sanctum when HP% below this

    def __init__(self, rng: random.Random):
        self.rng = rng

    # ---------------- dispatch ----------------
    def act(self, run) -> dict:
        phase = run.phase
        if phase == "fight":
            return self.fight_action(run, run.fight)
        return getattr(self, f"{phase}_action")(run)

    # ---------------- fight ----------------
    def style_weights(self, run, fight) -> dict:
        return self.weights

    def score(self, fight, slot: int, w: dict) -> float:
        pv = fight.preview(slot)
        p = fight.player
        block = pv["block"]
        if self.intent_aware:
            incoming = max(0, fight.intent_total_damage() - p.block)
            if fight.mnemos.intent and fight.mnemos.intent["kind"] == "kairos":
                incoming = 10
            block = min(block, incoming) + 0.1 * max(0, block - incoming)
        s = (w["damage"] * pv["damage"] + w["block"] * block + w["heal"] * pv["heal"] + w["setup"] * pv["setup"])
        cost = p.slots[slot].stats.cost
        return s / (cost if cost > 0 else 0.5)

    def fight_action(self, run, fight) -> dict:
        w = self.style_weights(run, fight)
        best, best_s = None, 0.0
        for a in fight.legal_actions():
            if a["type"] != "play":
                continue
            s = self.score(fight, a["slot"], w)
            if s > best_s:
                best, best_s = a, s
        return best or {"type": "end_turn"}

    # ---------------- between fights ----------------
    def path_action(self, run) -> dict:
        legal = {a["choice"] for a in run.legal_actions()}
        if run.hp / run.max_hp < self.sanctum_below:
            return {"type": "path", "choice": "sanctum"}
        if len(run.deck) < run.max_slots:
            return {"type": "path", "choice": "draft"}
        if "forge" in legal and self.rng.random() < 0.5:
            return {"type": "path", "choice": "forge"}
        return {"type": "path", "choice": "draft"}

    def draft_action(self, run) -> dict:
        vals = [card_static_value(cid, self.weights) for cid in run.offers]
        best = max(range(len(vals)), key=lambda i: vals[i])
        if len(run.deck) < run.max_slots:
            return {"type": "draft", "pick": best, "replace": None}
        deck_vals = [card_static_value(c.card_id, self.weights) for c in run.deck]
        worst = min(range(len(deck_vals)), key=lambda i: deck_vals[i])
        if vals[best] > deck_vals[worst] * 1.1:
            return {"type": "draft", "pick": best, "replace": worst}
        return {"type": "draft", "skip": True}

    def forge_action(self, run) -> dict:
        options = run.legal_actions()
        return max(options, key=lambda a: card_static_value(run.deck[a["slot"]].card_id, self.weights))

    def relic_action(self, run) -> dict:
        return {"type": "relic", "pick": 0}
