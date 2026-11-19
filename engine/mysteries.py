"""Mysteries: the ? stops on the act map (Phase 3, decision A-031; text and choices in engine/data/events.json).

Like Slay the Spire's ? rooms (mechanics only). When Red walks onto a ? node, the node's own seeded generator
decides what it turns out to be (acts.json "mystery.turns_into"): usually a short storybook EVENT, sometimes a beast
fight, the Peddler or a chest. An event is a few sentences and 2-3 choices; each choice is DATA, a list of small
"ops" (heal, lose HP, gain thread, a card, remove a card, ...) that engine/run.py carries out in order.

This module only knows the content: loading it, picking an event, and whether a choice can be taken right now.
Everything that changes the run (HP, deck, thread) lives in engine/run.py ("Mysteries"), next to the Peddler.
"""
from __future__ import annotations

import random
from functools import lru_cache

from engine.content import _load

CARD_OPS = ("remove", "upgrade", "transform")      # ops where Red picks one of her cards


@lru_cache(maxsize=1)
def events_cfg() -> dict:
    return _load("events.json")


def event_defs() -> dict:
    return events_cfg()["events"]


def pick_event(rng: random.Random, act: int, seen: list[str]) -> str | None:
    """One event for this act that Red has not met yet this run (this act's pool + the shared pool).
    None when every one of them has been met (the ? then becomes a beast fight)."""
    pools = events_cfg()["pools"]
    options = [e for e in pools.get(str(act), []) + pools["shared"] if e not in seen]
    return rng.choice(options) if options else None


def choice_ok(choice: dict, run) -> bool:
    """Can Red take this choice now? ("requires" in events.json: she must be able to pay for it.)"""
    req = choice.get("requires", {})
    if run.thread < req.get("thread", 0):
        return False
    if "hp_above" in req and run.hp <= req["hp_above"]:
        return False
    if req.get("removable") and len(run.deck) <= _min_deck():
        return False
    if req.get("upgradable") and all(c.upgraded for c in run.deck):
        return False
    return True


def card_slots(op: str, run) -> list[int]:
    """Which of Red's cards a card op may be used on."""
    if op == "upgrade":
        return [i for i, c in enumerate(run.deck) if not c.upgraded]
    if op == "remove" and len(run.deck) <= _min_deck():
        return []
    return list(range(len(run.deck)))


def _min_deck() -> int:
    from engine.acts import acts_cfg
    return acts_cfg()["peddler"]["remove"]["min_deck"]
