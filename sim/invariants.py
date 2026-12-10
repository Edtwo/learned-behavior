"""Invariant checks that run inside EVERY simulated game.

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
import engine.combat

MAX_ENERGY = 20      # draw pile (A-015): chains of Catch Your Breath copies can legitimately pass 10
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
                expected = int(e["before"] * engine.combat.BULWARK_KEEP) if p.class_id == "bastion" else 0   # the engine's own number
                if any(pw["hook"] == "keep_block" for pw in p.powers.values()):   # A-049 Stacked Cordwood
                    expected = e["before"]
            else:
                expected = 0
            if e["after"] != expected:
                _fail(f"{e['who']} block reset {e['before']} -> {e['after']}, expected {expected}")
        elif t == "status_tick":
            if e["after"] != e["before"] - 1:
                _fail(f"status {e['status']} ticked {e['before']} -> {e['after']}")
        elif t == "venom" and e["amount"] <= 0:
            _fail("venom event with no damage")

    # A-054 class resources stay in range
    if not (0 <= p.grit <= 10 and 0 <= p.arrows <= 10 and p.aim >= 0 and len(p.cauldron) <= 3):
        _fail(f"class resource out of range: grit {p.grit}, arrows {p.arrows}, aim {p.aim}, brewing {len(p.cauldron)}")

    # masking: legal list == truly playable cards
    if not fight.over:
        listed = {a["slot"] for a in fight.legal_actions() if a["type"] == "play"}
        for i, s in enumerate(p.slots):
            truly = i in p.hand and (not s.used_up) and s.stats.cost <= p.energy and not s.card.unplayable
            truly = truly and s.card.arrows <= p.arrows and not (s.card.is_brew and len(p.cauldron) >= 3)   # A-054
            if truly != (i in listed):
                _fail(f"mask wrong for slot {i} ({s.card.id}): playable={truly}, listed={i in listed}")
        # draw pile (A-015): every card is in exactly one pile, spent cards are used up, the hand is not too big
        piles = p.draw_pile + p.hand + p.discard + p.spent
        if sorted(piles) != list(range(len(p.slots))):
            _fail(f"cards lost or duplicated between piles: {sorted(piles)}")
        if len(p.hand) > 7:
            _fail(f"hand too big: {len(p.hand)}")
        if any(not p.slots[i].used_up for i in p.spent) or any(p.slots[i].used_up for i in p.hand):
            _fail("spent pile and used_up disagree")


def check_run(run) -> None:
    if not (0 <= run.hp <= run.max_hp):
        _fail(f"run HP out of range {run.hp}/{run.max_hp}")
    if not getattr(run, "acts_on", False) and run.round > run.rounds:   # act mode: round counts every fight
        _fail(f"round {run.round} > {run.rounds}")
    if getattr(run, "thread", 0) < 0:                                    # thread can never be overspent (A-026)
        _fail(f"thread below zero: {run.thread}")
    if run.phase == "fight":
        check_fight(run.fight, [])
