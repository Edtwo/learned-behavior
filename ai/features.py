"""Turning game objects into numbers a neural network can read.

A neural network only understands lists of numbers. So a card like "Sharp Recall: cost 2, deal 12"
becomes something like [0.67, 0.6, 0.0, ...]. We describe cards by their FEATURES (what they do)
rather than their ID ("card #5"), so a network that learned "big-damage cards are scary" can apply
that to a card it has never seen before. The Ghost player model (CP3) reuses these same features.

Every value is scaled to roughly 0..1, because networks learn best when inputs are similar in size.
"""
from __future__ import annotations

from engine.content import TAGS

# (name, divisor) pairs: value / divisor, clipped to [0, 1]
_NUMERIC = (("cost", 3), ("damage", 20), ("block", 20), ("heal", 20),
            ("exposed", 4), ("sapped", 4), ("venom", 8), ("might", 3), ("energy", 2))
_TYPES = ("strike", "technique", "ritual")
_SPECIAL_OPS = {"damage_equal_block", "double_venom", "cleanse", "ritual", "reveal_kairos",
                "obscure", "forget", "kairos_reset"}

CARD_FEATURE_NAMES = (
    [n for n, _ in _NUMERIC]
    + [f"type_{t}" for t in _TYPES]
    + [f"tag_{t}" for t in TAGS]
    + ["echo", "consume", "conditional", "upgraded"]
)
SLOT_FEATURE_NAMES = ["present", "cooldown_left", "used_up", "playable"] + CARD_FEATURE_NAMES
N_CARD = len(CARD_FEATURE_NAMES)
N_SLOT = len(SLOT_FEATURE_NAMES)


def _clip(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else float(x)


def card_features(card, stats, upgraded: bool) -> list[float]:
    """Describe one card version by what it does."""
    raw = {n: 0.0 for n, _ in _NUMERIC}
    conditional = 0.0
    raw["cost"] = stats.cost
    for e in stats.effects:
        op = e["op"]
        if op == "damage":
            raw["damage"] += e["amount"] * e.get("hits", 1)
            if any(k in e for k in ("bonus_if_block", "bonus_if_enemy_status", "plus_hp_lost",
                                    "per_enemy_status", "per_kairos_miss", "staggered_mult")):
                conditional = 1.0
        elif op == "block":
            raw["block"] += e["amount"]
            if "bonus_if_attack_intent" in e:
                conditional = 1.0
        elif op == "heal":
            raw["heal"] += e["amount"]
        elif op == "apply":
            raw[e["status"]] += e["amount"]
        elif op == "might":
            raw["might"] += e["amount"]
        elif op == "energy":
            raw["energy"] += e["amount"]
        if op in _SPECIAL_OPS:
            conditional = 1.0
    out = [_clip(raw[n] / d) for n, d in _NUMERIC]
    out += [1.0 if card.type == t else 0.0 for t in _TYPES]
    out += [1.0 if card.tag == t else 0.0 for t in TAGS]
    out += [float(card.is_echo), float(card.is_consume), conditional, float(upgraded)]
    return out


def slot_features(fight, slot_idx: int | None) -> list[float]:
    """One equipped-card slot in a fight (all zeros if the slot is empty)."""
    if slot_idx is None or slot_idx >= len(fight.player.slots):
        return [0.0] * N_SLOT
    s = fight.player.slots[slot_idx]
    head = [1.0, _clip(s.cooldown_left / 3), float(s.used_up), float(fight.can_play(slot_idx))]
    return head + card_features(s.card, s.stats, s.owned.upgraded)
