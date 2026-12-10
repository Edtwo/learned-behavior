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
                "obscure", "forget", "kairos_reset",
                "heal_by_poison", "block_per_card", "draw_next_turn",    # A-047
                "lose_hp", "add_card", "upgrade_hand", "power", "block_next_turn", "energy_next_turn",
                "discard_draw", "consume_hand", "remove_enemy_block", "self_status", "poison_burst", "chip",    # A-049
                "grit", "fletch", "aim"}                                                                        # A-054

CARD_FEATURE_NAMES = (
    [n for n, _ in _NUMERIC]
    + [f"type_{t}" for t in _TYPES]
    + [f"tag_{t}" for t in TAGS]
    + ["echo", "consume", "conditional", "upgraded"]
    + ["shot", "brew", "grit"]          # A-054 class mechanics: Arrows spent, a Brew (happens next turn), Grit gained/spent
)
# One card in the HAND (draw pile, A-015): is there a card here, can she afford it, and what it does.
HAND_FEATURE_NAMES = ["present", "playable"] + CARD_FEATURE_NAMES
HAND_MAX = 7               # = engine.combat.HAND_MAX
N_CARD = len(CARD_FEATURE_NAMES)
N_HAND = len(HAND_FEATURE_NAMES)


def _clip(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else float(x)


def card_features(card, stats, upgraded: bool) -> list[float]:
    """Describe one card version by what it does."""
    raw = {n: 0.0 for n, _ in _NUMERIC}
    conditional = 0.0
    raw["cost"] = stats.cost if stats.cost >= 0 else 3      # A-049: an X card counts as costly
    grit = 0
    effects = []
    for e in stats.effects:                                 # A-054: a Grit spender's bonus counts (as conditional)
        if e["op"] == "spend_grit":
            grit += e.get("amount", 1)
            conditional = 1.0
            effects += list(e.get("effects", ()))
        elif e["op"] == "grit":
            grit += e.get("amount", 0)
            effects.append(e)
        else:
            effects.append(e)
    for e in effects:
        op = e["op"]
        if "if" in e or "scale" in e or "x" in e:
            conditional = 1.0
        if op == "damage":
            raw["damage"] += e["amount"] * e.get("hits", 1)
            if any(k in e for k in ("bonus_if_block", "bonus_if_enemy_status", "plus_hp_lost",
                                    "per_enemy_status", "per_kairos_miss", "staggered_mult", "hits_if_block")):
                conditional = 1.0
        elif op == "block":
            raw["block"] += e["amount"]
            if "bonus_if_attack_intent" in e:
                conditional = 1.0
        elif op == "heal":
            raw["heal"] += e["amount"]
        elif op == "apply":
            if e["status"] in raw:
                raw[e["status"]] += e.get("amount", 0)
            else:                                   # Startled (A-049 cards): no column of its own
                conditional = 1.0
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
    out += [_clip(card.arrows / 2), float(card.is_brew), _clip(grit / 5)]
    return out


N_CLASS_RES = 4


def class_resource_features(fight) -> list[float]:
    """A-054: each class's own resource (public: the screen shows them to both sides)."""
    p = fight.player
    return [_clip(p.grit / 10), _clip(p.arrows / 10), _clip(p.aim / 10), _clip(len(p.cauldron) / 3)]


def hand_features(fight, pos: int) -> list[float]:
    """The card at position `pos` of her hand (all zeros if the hand has fewer cards)."""
    p = fight.player
    if pos >= len(p.hand):
        return [0.0] * N_HAND
    i = p.hand[pos]
    s = p.slots[i]
    return [1.0, float(fight.can_play(i))] + card_features(s.card, s.stats, s.owned.upgraded)


DECK_FEATURE_NAMES = (["deck_size", "draw_pile", "discard_pile", "spent"]
                      + [f"unseen_{t}" for t in TAGS] + [f"deck_{t}" for t in TAGS]
                      + [f"mean_{n}" for n in CARD_FEATURE_NAMES])
N_DECK = len(DECK_FEATURE_NAMES)


def deck_features(fight) -> list[float]:
    """What ANYONE watching the fight knows about her deck, without seeing her hand.

    The Wolf has seen every card she played, so it knows the discard and spent piles; the cards it has NOT seen
    since the last shuffle are the draw pile plus her hand together ("unseen"). Their mix of tags says what she
    COULD be holding, which is all the Wolf may know (decision A-015: the Wolf never sees the hand)."""
    p = fight.player
    n = max(1, len(p.slots))
    unseen = p.draw_pile + p.hand
    u = max(1, len(unseen))
    out = [_clip(len(p.slots) / 20), _clip(len(p.draw_pile) / 20), _clip(len(p.discard) / 20), _clip(len(p.spent) / 10)]
    out += [sum(1 for i in unseen if p.slots[i].card.tag == t) / u for t in TAGS]
    out += [sum(1 for s in p.slots if s.card.tag == t) / n for t in TAGS]
    mean = [0.0] * N_CARD
    for s in p.slots:
        for k, v in enumerate(card_features(s.card, s.stats, s.owned.upgraded)):
            mean[k] += v / n
    return out + mean
