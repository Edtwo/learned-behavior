"""Unlocks between runs (A-035; Phase 5 of design/PROGRESSION_ROGUELIKE.md, like The Binding of Isaac).

Some cards and keepsakes are held back at first. Finishing runs (any result), reaching deeper acts and slaying
elites reach milestones (engine/data/unlocks.json) that add them to the pools. Winning a run at a difficulty
tier opens the next tier (like Slay the Spire's Ascension).

The profile is a small plain dict kept on the player's device (the web game stores it next to the rivals'
ledger). It holds counts only: no names, no free text.

    profile = None          -> everything unlocked (sims, tests, experiments: older seeds play out unchanged)
    profile = new_profile() -> a first-time player: the milestone items are held back

Pure Python, no randomness: the same profile always locks the same items.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent / "data" / "unlocks.json"
VERSION = 1


@lru_cache(maxsize=None)
def cfg() -> dict:
    return json.loads(DATA.read_text(encoding="utf-8"))


def new_profile() -> dict:
    return {"version": VERSION, "runs": 0, "best_act": 0, "elites": 0, "wins": {}, "unlocked": []}


def clean(profile: dict | None) -> dict:
    """A profile with every field present (an older or hand-edited one is filled in, never trusted blindly)."""
    p = new_profile()
    for k, v in (profile or {}).items():
        if k in p:
            p[k] = v
    p["wins"] = {str(t): int(n) for t, n in dict(p["wins"]).items()}
    p["unlocked"] = [m for m in p["unlocked"] if m in _milestones()]
    return p


def _milestones() -> dict:
    return {m["id"]: m for m in cfg()["milestones"]}


def locked(profile: dict | None) -> tuple[frozenset, frozenset]:
    """(card ids, keepsake ids) still held back for this profile. None = nothing is held back."""
    if profile is None:
        return frozenset(), frozenset()
    have = set(clean(profile)["unlocked"])
    cards, keeps = set(), set()
    for m in cfg()["milestones"]:
        if m["id"] not in have:
            cards.update(m["cards"])
            keeps.update(m["keepsakes"])
    return frozenset(cards), frozenset(keeps)


def tiers_open(profile: dict | None) -> list[int]:
    """Difficulty tiers the player may choose: 0, plus tier N+1 for every tier N they have won a run at."""
    top = cfg()["max_tier"]
    if profile is None:
        return list(range(top + 1))
    wins = clean(profile)["wins"]
    out = 0
    while out < top and wins.get(str(out), 0) > 0:
        out += 1
    return list(range(out + 1))


def _met(need: dict, p: dict) -> bool:
    return all(p.get(k, 0) >= v for k, v in need.items())


def record_run(profile: dict | None, summary: dict) -> tuple[dict, list[dict]]:
    """Add one finished run (Run.summary()) to the profile. Returns (updated profile, milestones reached now).

    Each reached milestone comes back as {"id", "name", "cards": [...], "keepsakes": [...]} so the end screen can
    say what is new in the woods. The input profile is not changed."""
    p = clean(profile)
    p["runs"] += 1
    acts = summary.get("acts") or {}
    p["best_act"] = max(p["best_act"], int(acts.get("act_reached", 0)))
    p["elites"] += int(((acts.get("fights") or {}).get("elite") or {}).get("won", 0))
    if summary.get("won"):
        t = str(summary.get("tier", 0))
        p["wins"][t] = p["wins"].get(t, 0) + 1
    new = []
    for m in cfg()["milestones"]:
        if m["id"] not in p["unlocked"] and _met(m["need"], p):
            p["unlocked"].append(m["id"])
            new.append({k: m[k] for k in ("id", "name", "cards", "keepsakes")})
    return p, new


def next_goal(profile: dict | None) -> dict | None:
    """The first milestone not reached yet, with how far along the player is (for the title/class screen)."""
    p = clean(profile)
    for m in cfg()["milestones"]:
        if m["id"] not in p["unlocked"]:
            (k, v), = m["need"].items()
            return {"id": m["id"], "name": m["name"], "need": k, "goal": v, "have": min(v, p.get(k, 0)),
                    "items": len(m["cards"]) + len(m["keepsakes"])}
    return None
