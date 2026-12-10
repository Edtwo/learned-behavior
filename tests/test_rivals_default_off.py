"""Rivals are OFF by default: the game plays out exactly as it did before the system existed."""
import json
from pathlib import Path

import pytest

from engine.run import Run
from golden_rivals_off import CONFIGS, compute, digest
from sim.run import play_game

GOLDEN = json.loads((Path(__file__).parent / "data" / "rivals_off_golden.json").read_text())


def test_seeded_runs_match_the_pre_rivals_golden_hashes():
    """The hashes were captured BEFORE the Rivals system was written (only the new "enemy" log key is ignored).
    draw pile (A-015): the draw pile changed every seeded game on purpose, so the hashes were re-captured with
    rivals OFF on the draw-pile engine. They still pin "rivals off = nothing changes" from now on; the
    test_rivals_none_has_no_rival_traces tests below check there are no rival traces.
    2026-11-15: regenerated for A-016 rebalance (rest 0.4 / Consume), via golden_rivals_off.compute() with OPENING_DRAFT_DEFAULT=False as conftest sets it."""
    # A-054: classes v2 changed every run, so the hashes were regenerated the same way (compute() with OPENING_DRAFT_DEFAULT=False).
    assert compute() == GOLDEN


@pytest.mark.parametrize("cfg", CONFIGS)
def test_rivals_none_has_no_rival_traces(cfg):
    cls, tier, bot, seed, npcs = cfg
    r = play_game(cls, tier, bot, seed, npcs=npcs)
    s = r["summary"]
    assert "rivals" not in s
    assert all(p["choice"] != "hunt" for p in s["paths"])
    assert all(f["enemy"] == "wolf" for f in s["fights"])


def test_run_defaults():
    run = Run("bastion", seed=1)
    assert run.rivals is None and run.hunt is None and run.rival_profile() is None
    assert "enemy" not in run.public_state() and "hunt" not in run.public_state()


def test_hunt_is_never_legal_without_rivals():
    from sim.bots import BOTS
    import random
    run = Run("hexweaver", seed=3)
    bot = BOTS["greedy"](random.Random(3))
    while not run.over:
        assert all(a.get("choice") != "hunt" for a in run.legal_actions())
        run.step(bot.act(run))


def test_digest_ignores_only_the_enemy_key():
    assert digest({"a": [{"enemy": "wolf", "x": 1}]}) == digest({"a": [{"x": 1}]})
    assert digest({"a": 1}) != digest({"a": 2})
