"""What a playtest export may contain, and the checks that keep data/human/ clean and anonymous.

An export is what the browser's "Send / save my data" button produces for ONE anonymous player:
    {"format": "wolf-playtest-1", "player_id": "<random id>", "consent": true, "created": "YYYY-MM-DD",
     "runs": [ {session log + "survey": {...}} , ... ]}
Anything else (names, emails, free text, unknown keys) is rejected, not silently dropped, so a mistake in the
pipeline is noticed instead of leaking data.

Draw pile (A-015): every logged turn must carry the HAND she held ("hand": card ids, "available": the ones she could
afford, "possible": the turn categories she could choose, "forced": True when only one was possible). Without it the
experiment cannot tell "chose not to heal" from "had no heal", so a draw-pile run (version "v0.4..." or later) without
it is rejected. Runs from the older all-cards builds (v0.2/v0.3) had no hand to log and stay valid, but they are a
different game: the analysis must never pool them with draw-pile runs.
"""
from __future__ import annotations

import re

from webgame.session import CONDITIONS
from webgame.survey import SURVEY, valid_answer

FORMAT = "wolf-playtest-1"
EXPORT_KEYS = {"format", "player_id", "consent", "created", "runs"}
RUN_KEYS = {"version", "class", "seed", "tier", "condition", "npcs", "over", "summary", "turn_log", "path_log",
            "fight_log", "npc_log", "survey", "started"}
TURN_HAND_KEYS = ("hand", "available", "possible", "forced")      # A-015: the hand is logged every turn
TAGS = ("attack", "defend", "heal", "setup")
PLAYER_ID = re.compile(r"^[a-z0-9]{8,32}$")          # random, generated in the browser; never a name
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")             # day only, no time of day


def validate_export(d: dict) -> list[str]:
    """Return a list of problems (empty = OK to store in data/human/)."""
    errs: list[str] = []
    if not isinstance(d, dict):
        return ["export is not a JSON object"]
    extra = set(d) - EXPORT_KEYS
    if extra:
        errs.append(f"unexpected top-level keys {sorted(extra)}")
    if d.get("format") != FORMAT:
        errs.append(f"format must be {FORMAT!r}")
    if d.get("consent") is not True:
        errs.append("no consent: this export must not be stored")
    if d.get("synthetic"):
        errs.append("synthetic data never goes into data/human/")
    if not PLAYER_ID.match(str(d.get("player_id", ""))):
        errs.append("player_id must be a random lowercase id (8-32 letters/digits)")
    if not DATE.match(str(d.get("created", ""))):
        errs.append("created must be a date YYYY-MM-DD")
    runs = d.get("runs")
    if not isinstance(runs, list) or not runs:
        errs.append("runs must be a non-empty list")
        return errs
    for i, r in enumerate(runs):
        extra = set(r) - RUN_KEYS
        if extra:
            errs.append(f"run {i}: unexpected keys {sorted(extra)}")
        if r.get("condition") not in CONDITIONS:
            errs.append(f"run {i}: condition must be one of {CONDITIONS}")
        if not isinstance(r.get("turn_log"), list) or not isinstance(r.get("fight_log"), list):
            errs.append(f"run {i}: missing turn_log / fight_log")
        elif str(r.get("version", "")) >= "v0.4":
            for k, t in enumerate(r["turn_log"]):
                miss = [key for key in TURN_HAND_KEYS if key not in t]
                if miss:
                    errs.append(f"run {i} turn {k}: the hand is not logged (missing {miss})")
                    break
                if (not isinstance(t["hand"], list) or not isinstance(t["available"], list)
                        or not set(t["available"]) <= set(t["hand"]) or not set(t["possible"]) <= set(TAGS)
                        or t["forced"] is not (len(t["possible"]) == 1)):
                    errs.append(f"run {i} turn {k}: hand fields are inconsistent")
                    break
        s = r.get("survey")
        if s is not None:
            qs = {q["id"]: q for q in SURVEY}
            for k, a in s.items():
                if k not in qs:
                    errs.append(f"run {i}: unknown survey question {k!r}")
                elif not valid_answer(qs[k], a):
                    errs.append(f"run {i}: invalid answer for {k!r}")
    return errs
