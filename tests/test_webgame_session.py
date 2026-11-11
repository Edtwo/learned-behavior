"""The browser's game session: plays whole runs on NumPy models only, in both experiment conditions."""
import json
import random
import sys

import pytest

from webgame.session import GameSession, new_session_json


def _play(s: GameSession, seed: int) -> dict:
    rng = random.Random(seed)
    v = s.view()
    steps = 0
    while not v["done"]:
        v = s.act(rng.randrange(len(v["legal_actions"])))
        assert "error" not in v
        steps += 1
        assert steps < 5000
    return v


@pytest.mark.parametrize("cls", ["bastion", "hexweaver", "trickster"])
@pytest.mark.parametrize("condition", ["adaptive", "frozen"])
def test_a_whole_run_plays_to_the_end(cls, condition):
    v = _play(GameSession(cls, seed=11, condition=condition), seed=11)
    assert v["done"] and "won" in v["summary"]


def test_views_and_logs_are_json():
    s = GameSession("trickster", seed=3)
    json.loads(s.view_json())
    first = s.run.legal_actions()[0]
    assert "error" not in json.loads(s.act_json(json.dumps(first)))
    log = json.loads(s.log_json())
    assert log["condition"] == "adaptive" and log["class"] == "trickster" and "turn_log" in log


def test_same_seed_same_game():
    a, b = GameSession("hexweaver", seed=21), GameSession("hexweaver", seed=21)
    assert _play(a, 5)["summary"] == _play(b, 5)["summary"]


def test_illegal_actions_are_refused_not_crashing():
    s = GameSession("bastion", seed=2)
    assert "error" in s.act(999)
    assert "error" in s.act({"type": "nonsense"})


def test_experiment_condition_is_assigned_from_the_seed():
    conds = {new_session_json("bastion", seed).condition for seed in range(40)}
    assert conds == {"adaptive", "frozen"}
    assert new_session_json("bastion", 7).condition == new_session_json("bastion", 7).condition


def test_no_pytorch_or_gymnasium_needed():
    """The browser has neither: the session's import path must not pull them in."""
    import subprocess
    code = ("import sys; import webgame.session as s; g = s.GameSession('bastion', 1); g.act(0); "
            "print('torch' in sys.modules, 'gymnasium' in sys.modules, 'sb3_contrib' in sys.modules)")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.split()
    assert out == ["False", "False", "False"]
