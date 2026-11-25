"""Keepsakes that stack (decision A-019 Phase 1, A-022; data in engine/data/relics.json).

A keepsake is a passive item. Most of them are pure DATA: a list of effects, each one says WHEN it fires (a hook) and
WHAT it does (an op), for example {"hook": "turn_start", "op": "block", "amount": 1} = "+1 Block at the start of each
turn". The battle engine and the run only call the small helpers below at the right moments, so a new keepsake needs
no new rules code as long as it uses an existing hook and op.

Stacking (The Binding of Isaac / Risk of Rain): Red can own several copies of a keepsake marked "stacks": true, and
its effect is multiplied by the number of copies (two Acorn Charms = +2 Block a turn). Non-stacking keepsakes leave
the pool once owned.

The five "classic" keepsakes (Pocket Watch, Shawl, Sachet, Mortar and Pestle, Bigger Basket) are still coded by id in
engine/combat.py, exactly as before, so older seeds and tests replay the same.
"""
from __future__ import annotations

from collections import Counter

from engine.content import relics

HOOKS = ("turn_start", "turn_end", "card_played", "consume", "hit", "hp_hit", "heal", "fight_won", "pickup", "passive")
# A-049: keepsakes and remedies may also use these card ops (engine/combat.py runs them like a card would)
SHARED_OPS = ("add_card", "chip", "heal", "lose_hp", "block_next_turn", "energy_next_turn", "upgrade_hand",
              "poison_burst", "self_status")


def counts(owned) -> Counter:
    """How many copies of each keepsake (owned is a list that may hold the same id more than once)."""
    return Counter(owned)


def effects_for(owned_counts: Counter, hook: str):
    """Every (keepsake id, effect, copies) that fires on this hook, in a fixed order (sorted ids) so runs replay."""
    defs = relics()
    out = []
    for rid in sorted(owned_counts):
        d = defs.get(rid)
        if d is None:
            continue
        for e in d.effects:
            if e["hook"] == hook:
                out.append((rid, e, owned_counts[rid]))
    return out


def passive(owned_counts: Counter, op: str) -> float:
    """The summed amount of a passive op (e.g. energy_per_turn, hand_size, reward_size, no_rest), copies included."""
    return sum(e["amount"] * n for _, e, n in effects_for(owned_counts, "passive") if e["op"] == op)


def heal_bonus(owned_counts: Counter) -> int:
    """Extra HP on every card heal ("heal" hook, Drop of Honey: +2 per copy)."""
    return int(sum(e["amount"] * n for _, e, n in effects_for(owned_counts, "heal") if e["op"] == "heal_bonus"))


def heal_mult(owned_counts: Counter) -> float:
    """Multipliers on card healing (Cracked Hand-Mirror: x0.5). 1.0 when none is owned."""
    m = 1.0
    for _, e, n in effects_for(owned_counts, "passive"):
        if e["op"] == "heal_mult":
            m *= e["amount"] ** n
    return m


def pool(tier: str, owned: list[str]) -> list[str]:
    """Keepsakes of this tier that can still be offered: stackable ones always, the others only if not owned."""
    return [rid for rid, d in sorted(relics().items()) if d.tier == tier and (d.stacks or rid not in owned)]


def public(owned: list[str]) -> list[dict]:
    """What the screens show: one entry per keepsake (first-found order) with its count (the number on the icon)."""
    c = counts(owned)
    seen, out = set(), []
    for rid in owned:
        if rid in seen:
            continue
        seen.add(rid)
        d = relics()[rid]
        out.append({"id": rid, "name": d.name, "text": d.text, "tier": d.tier, "stacks": d.stacks, "count": c[rid]})
    return out
