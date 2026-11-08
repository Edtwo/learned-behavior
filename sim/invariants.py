"""Invariant checks that run inside EVERY simulated game (CLAUDE.md section 7).

If any of these fail, the engine has a bug - not a balance problem.
  - HP, Block and energy stay in valid ranges
  - Block resets correctly at the start of its owner's turn
  - timed status durations tick down by exactly 1
  - illegal actions are always masked (legal_actions only lists actually-playable cards, and every
    playable card is listed)
  - every fight ends within the turn limit
"""
from __future__ import annotations

from engine import statuses as st

MAX_ENERGY = 10
# Exposed/Sapped are capped by the rules (statuses.MAX_TURNS, v1.1); Staggered is at most 2.
MAX_DURATION = {**st.MAX_TURNS, "staggered": 2}


class InvariantError(AssertionError):
    pass


def _fail(msg):
    raise InvariantError(msg)


def check_unit(u, label):
    if not (0 <= u.hp <= u.max_hp):
        _fail(f"{label} HP out of range: {u.hp}/{u.max_hp}")
    if u.block < 0:
        _fail(f"{label} negative block {u.block}")
    for name, v in u.statuses.items():
        if name not in st.ALL_STATUSES:
            _fail(f"{label} unknown status {name}")
        if not isinstance(v, int) or v <= 0:
            _fail(f"{label} status {name} has bad value {v!r}")
        if name in MAX_DURATION and v > MAX_DURATION[name]:
            _fail(f"{label} status {name} duration {v} too long")


def check_fight(fight, events) -> None:
    p, m = fight.player, fight.mnemos
    check_unit(p, "player")
    check_unit(m, "mnemos")
    if not (0 <= p.energy <= MAX_ENERGY):
        _fail(f"energy out of range: {p.energy}")
    if fight.turn > fight.turn_limit + 1:
        _fail(f"fight exceeded turn limit: {fight.turn}")
    if fight.over and fight.result not in ("win", "loss", "timeout"):
        _fail(f"bad result {fight.result}")

    for e in events:
        t = e["type"]
        if t == "block_reset":
            if e["who"] == "player":
                expected = int(e["before"] * 0.25) if p.class_id == "bastion" else 0
            else:
                expected = 0
            if e["after"] != expected:
                _fail(f"{e['who']} block reset {e['before']} -> {e['after']}, expected {expected}")
        elif t == "status_tick":
            if e["after"] != e["before"] - 1:
                _fail(f"status {e['status']} ticked {e['before']} -> {e['after']}")
        elif t == "venom" and e["amount"] <= 0:
            _fail("venom event with no damage")

    # masking: legal list == truly playable cards
    if not fight.over:
        listed = {a["slot"] for a in fight.legal_actions() if a["type"] == "play"}
        for i, s in enumerate(p.slots):
            truly = (not s.used_up) and s.cooldown_left == 0 and s.stats.cost <= p.energy
            if truly != (i in listed):
                _fail(f"mask wrong for slot {i} ({s.card.id}): playable={truly}, listed={i in listed}")
            if s.cooldown_left < 0:
                _fail(f"negative cooldown on {s.card.id}")


def check_run(run) -> None:
    if not (0 <= run.hp <= run.max_hp):
        _fail(f"run HP out of range {run.hp}/{run.max_hp}")
    if len(run.deck) > run.max_slots:
        _fail(f"deck too big: {len(run.deck)} > {run.max_slots}")
    if run.round > run.rounds:
        _fail(f"round {run.round} > {run.rounds}")
    if run.phase == "fight":
        check_fight(run.fight, [])
