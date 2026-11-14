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
