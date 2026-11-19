"""The Wolf learns from every fight (A-019): in act mode the Ghost watches beasts, elites and rivals too. After each
of those fights it does a LIGHT study (no screen); before every Wolf fight the FULL study and the intel screen."""
import random

import pytest

from engine.memory import Prediction
from engine.content import TAGS
from engine.run import Run
from sim.bots import BOTS
from tests.act_helpers import make_act_run, play_until, put_on


class SpyGhost:
    """A stand-in player model: records every study and every snapshot, predicts 'attack'."""

    def __init__(self):
        self.studies = []          # (number of records, steps)
        self.opened = []           # enemy of each turn snapshot
        self.predicted = []        # enemy of each prediction

    def on_turn_open(self, fight, rec):
        rec["ghost_x"] = [0.0]
        self.opened.append(fight.mnemos.enemy)

    def predict(self, fight, intent_cat):
        self.predicted.append(fight.mnemos.enemy)
        return Prediction({t: (0.9 if t == "attack" else 0.1 / 3) for t in TAGS}, samples=5)

    def adapt(self, records, steps=None):
        self.studies.append((len(records), steps))
        return {"turns_studied": len(records), "seconds": 0.0}


def _run(seed=3, bot="healer"):
    spy = SpyGhost()
    run = Run("hexweaver", seed=seed, map=True, predictor=spy)
    return run, BOTS[bot](random.Random(seed)), spy


def test_a_beast_fight_goes_into_the_wolfs_memory_and_gets_a_light_study():
    run, bot, spy = _run()
    put_on(run, "fight", row=1)
    assert run.fight.memory is run.memory and run.fight.predictor is spy
    while run.phase == "fight":
        run.step(bot.act(run))
    beast_turns = [r for r in run.memory.records if r["enemy"] == "beast"]
    assert beast_turns and all("ghost_x" in r for r in beast_turns)
    assert spy.studies == [(len(run.memory.records), 3)]           # the light study (acts.json study.light_steps)
    ev = [e for e in run.pop_events() if e["type"] in ("watched", "study", "intel")]
    assert [e["type"] for e in ev] == ["watched"] and ev[0]["light"] is True   # no study/intel screen


def test_the_ghost_guesses_in_beast_fights_but_the_beast_never_uses_it():
    run, bot, spy = _run()
    put_on(run, "fight", row=1)
    assert run.public_state()["fight"]["mnemos"]["certainty"] == 0
    while run.phase == "fight":
        assert run.fight.eye_confidence == 0.0
        run.step(bot.act(run))
    assert "beast" in spy.predicted                                 # logged shadow guesses...
    recs = [r for r in run.turn_log if r["enemy"] == "beast"]
    assert all(r["prediction"] == "attack" for r in recs)
    assert run.fight_log[-1]["prediction_accuracy"] is not None     # ...measured per fight for the experiment
    assert not run.fight_accuracies                                 # but not counted as the Wolf's own reads


def test_every_wolf_fight_gets_the_full_study_and_intel_after_earlier_fights():
    run, bot, spy = _run(seed=5)
    assert play_until(run, bot, lambda r: r.phase == "fight" and r.enemy_kind == "wolf")
    ev = run.pop_events()
    kinds = [e["type"] for e in ev if e["type"] in ("study", "intel", "watched")]
    assert "study" in kinds and "intel" in kinds and kinds.index("study") < kinds.index("intel")
    assert spy.studies[-1][1] is None                               # full study (no step limit)
    n_light = sum(1 for _, s in spy.studies if s == 3)
    n_other = sum(1 for f in run.fight_log if f["enemy"] in ("beast", "elite", "rival"))
    assert n_light == n_other                                       # one light study after EVERY non-Wolf fight


def test_wolf_fight_turns_are_numbered_for_the_analysis():
    for seed in range(20):
        run, bot, _ = _run(seed=seed)
        play_until(run, bot, lambda r: sum(1 for f in r.fight_log if f["enemy"] == "wolf") >= 2)
        wolf = [f for f in run.fight_log if f["enemy"] == "wolf"]
        if len(wolf) < 2:
            continue
        assert [f["wolf_fight"] for f in wolf[:2]] == [1, 2]
        assert {r["wolf_fight"] for r in run.turn_log if r["enemy"] == "wolf"} >= {1, 2}
        return
    pytest.fail("no run reached two Wolf fights")


def test_the_real_ghost_takes_a_steps_option():
    pytest.importorskip("numpy")
    from ai.ghost import GhostPredictor
    g = GhostPredictor(path="models/ghost_draw.npz", seed=1)
    run, bot = make_act_run(seed=2, bot="healer", predictor=g)
    put_on(run, "fight", row=1)
    while run.phase == "fight":
        run.step(bot.act(run))
    ev = [e for e in run.pop_events() if e["type"] == "watched"]
    assert ev and ev[0]["turns_studied"] >= 0


def test_the_stretch_map_still_keeps_beasts_away_from_the_wolf():
    spy = SpyGhost()
    run = Run("hexweaver", seed=3, map="stretch", predictor=spy)
    assert run.acts_on is False
    assert run._watch()["memory"] is not run.memory
