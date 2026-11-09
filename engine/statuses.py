"""Status effects (design/GDD.md section 2).

Kept deliberately small:
  Exposed   - takes 50% more damage            (timed)
  Sapped    - deals 25% less damage             (timed)
  Staggered - takes 50% more damage (Mnemos only, after a Kairos miss)  (timed)
  Might X   - +X damage on each attack hit, rest of the fight   (stacking)
  Venom X   - lose X HP at turn start, then X drops by 1        (stacking)

Duration rule: a timed status only counts down on turns where it *does something*.
  - Exposed / Staggered matter when the owner gets hit -> they tick at the end of the OPPONENT's turn.
  - Sapped matters when the owner attacks             -> it ticks at the end of the OWNER's turn.
A status applied by Mnemos is marked "fresh" so it skips the tick at the end of the turn it was
applied in (Mnemos's turn ends right after it acts, so that turn shouldn't count).
"""
from __future__ import annotations

TIMED = ("exposed", "sapped", "staggered")
STACKING = ("might", "venom")
ALL_STATUSES = TIMED + STACKING

# Debuffs that cards like Hex Bolt and Crescendo count as "a status on Mnemos".
DEBUFFS = ("exposed", "sapped", "venom")

# Whose turn-end makes each timed status tick: "own" = the unit carrying it, "opp" = its opponent.
TICKS_ON = {"exposed": "opp", "staggered": "opp", "sapped": "own"}

# What the player SEES (design/RETHEME.md 2.3). The ids above stay the same everywhere in the code.
STATUS_NAMES = {"exposed": "Torn", "sapped": "Weary", "might": "Fury", "venom": "Poison", "staggered": "Startled"}

MAX_TURNS = {"exposed": 4, "sapped": 4}   # approved 2026-11-07 (FUN_REPORT B3): no endless stacking

EXPOSED_BONUS = 0.5     # +50% damage taken
STAGGERED_BONUS = 0.5   # +50% damage taken
SAPPED_PENALTY = 0.25   # -25% damage dealt


def get(unit, name: str) -> int:
    return unit.statuses.get(name, 0)


def has(unit, name: str) -> bool:
    return unit.statuses.get(name, 0) > 0


def add(unit, name: str, amount: int, fresh: bool = False) -> None:
    """Add stacks/turns of a status. Amounts add up (Exposed 2 + Exposed 1 = Exposed 3),
    but Exposed and Sapped are capped at MAX_TURNS."""
    if amount <= 0:
        return
    unit.statuses[name] = unit.statuses.get(name, 0) + amount
    if name in MAX_TURNS:
        unit.statuses[name] = min(unit.statuses[name], MAX_TURNS[name])
    if fresh and name in TIMED:
        unit.fresh.add(name)


def remove(unit, name: str) -> None:
    unit.statuses.pop(name, None)
    unit.fresh.discard(name)


def tick_timed(unit, whose_turn_ended: str, mattered: dict | None = None) -> list[tuple[str, int, int]]:
    """Count down timed statuses at the end of a turn.

    whose_turn_ended: "own" if the turn that just ended was this unit's turn, "opp" otherwise.
    mattered: {status: bool} - did the status actually do something this turn? Exposed only counts
        down on turns the owner was hit by an attack; Sapped only on turns the owner attacked.
        (Decided 2026-11-07: a status should never run out without having had an effect.)
        Staggered always lasts exactly the next player turn. Missing keys count as True.
    Returns a list of (status, before, after) for every status that ticked (used by invariant checks).
    """
    mattered = mattered or {}
    changes = []
    for name in TIMED:
        if TICKS_ON[name] != whose_turn_ended or name not in unit.statuses:
            continue
        if name in unit.fresh:
            continue  # applied this turn by Mnemos: starts counting next relevant turn
        if not mattered.get(name, True):
            continue  # it had nothing to do this turn, so this turn doesn't use it up
        before = unit.statuses[name]
        after = before - 1
        changes.append((name, before, after))
        if after <= 0:
            del unit.statuses[name]
        else:
            unit.statuses[name] = after
    unit.fresh.clear()  # "fresh" only protects a status during the turn it was applied
    return changes


def venom_tick(unit) -> int:
    """Venom: lose X HP (ignores Block), then X decreases by 1. Returns HP lost."""
    x = get(unit, "venom")
    if x <= 0:
        return 0
    lost = min(unit.hp, x)
    unit.hp -= lost
    if x - 1 <= 0:
        remove(unit, "venom")
    else:
        unit.statuses["venom"] = x - 1
    return lost


def attack_damage(base: int, attacker, defender) -> int:
    """Final damage of one attack hit, before Block.

    (base + attacker's Might) x (0.75 if attacker is Sapped) x (1 + 0.5 per Exposed/Staggered on defender),
    rounded down. Exposed and Staggered ADD together (+100%), they don't multiply.
    """
    dmg = base + get(attacker, "might")
    out_mult = 1.0 - SAPPED_PENALTY if has(attacker, "sapped") else 1.0
    in_mult = 1.0
    if has(defender, "exposed"):
        in_mult += EXPOSED_BONUS
    if has(defender, "staggered"):
        in_mult += STAGGERED_BONUS
    return max(0, int(dmg * out_mult * in_mult))
