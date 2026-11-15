"""The browser's playtest export (web/src/playtest.js) must match analysis/schema.py exactly.

This builds an export the same way the JavaScript does: format + 12-char random id + date-only + runs, where each
run is GameSession.log() plus "survey" (valid answers from webgame.survey) and "started" ("r<counter>").
"""
import json
import random
import re
import string
from datetime import date

from analysis.schema import validate_export
from webgame.session import GameSession, survey_json
from webgame.survey import SURVEY


def _finished_log(seed: int) -> dict:
    s = GameSession("bastion", seed=seed, condition="adaptive" if seed % 2 else "frozen")
    rng = random.Random(seed)
    view = s.view()
    for _ in range(4000):
        if view["done"]:
            break
        view = s.act(rng.randrange(len(view["legal_actions"])))
    return s.log()


def _survey_answers(rng: random.Random) -> dict:
    return {q["id"]: (rng.randint(1, 5) if q["type"] == "scale" else rng.choice(q["options"])) for q in SURVEY}


def _export(runs: list[dict]) -> dict:
    rng = random.Random(1)
    pid = "".join(rng.choice(string.ascii_lowercase + string.digits) for _ in range(12))
    return {"format": "wolf-playtest-1", "player_id": pid, "consent": True,
            "created": date.today().isoformat(), "runs": runs}


def test_export_built_like_the_browser_validates():
    rng = random.Random(7)
    runs = []
    for k, seed in enumerate((11, 12), start=1):
        runs.append({**_finished_log(seed), "survey": _survey_answers(rng), "started": f"r{k}"})
    exp = json.loads(json.dumps(_export(runs)))      # the JSON round trip the browser does
    assert re.fullmatch(r"[a-z0-9]{12}", exp["player_id"])
    assert set(exp) == {"format", "player_id", "consent", "created", "runs"}
    assert validate_export(exp) == []


def test_skipped_survey_validates_and_bad_data_is_rejected():
    run = {**_finished_log(13), "survey": {}, "started": "r1"}
    assert validate_export(_export([run])) == []
    assert validate_export({**_export([run]), "email": "x@y.z"}) != []
    assert validate_export({**_export([run]), "consent": False}) != []


def test_survey_bridge_json_is_the_survey():
    assert json.loads(survey_json()) == SURVEY


def test_every_logged_turn_carries_the_hand_and_a_missing_hand_is_rejected():
    """Draw pile (A-015): the hand is logged every turn, so the analysis can tell 'chose not to' from 'could not'."""
    run = {**_finished_log(21), "survey": {}, "started": "r1"}
    assert run["version"] >= "v0.4" and run["turn_log"]
    for t in run["turn_log"]:
        assert set(t["available"]) <= set(t["hand"]) and "defend" in t["possible"]
        assert t["forced"] is (len(t["possible"]) == 1)
    assert validate_export(_export([run])) == []
    broken = json.loads(json.dumps(run))
    del broken["turn_log"][0]["hand"]
    assert any("hand is not logged" in e for e in validate_export(_export([broken])))
    old = {**json.loads(json.dumps(broken)), "version": "v0.3"}      # an all-cards build had no hand to log
    assert validate_export(_export([old])) == []
