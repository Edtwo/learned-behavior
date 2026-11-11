"""Catch your breath: Red recovers a share of her max HP after every WON fight (decision A-005).

The share is data (`tiers.N.rest_heal` in engine/data/mnemos.json). It changes no fight, only how hurt Red is
when the next one starts. Without it, HP carrying over made round 2 a cliff against the CP4 wolf.
"""
import random

import pytest

from engine.combat import tier_cfg
from engine.content import mnemos_cfg
from engine.run import Run
from sim.bots import BOTS


def win_fight(run):
    run.fight.mnemos.hp = 1
    bot = BOTS["greedy"](random.Random(0))
    while run.phase == "fight":
        run.step(bot.act(run))


def test_rest_values_get_smaller_on_harder_tiers():
    rests = [mnemos_cfg()["tiers"][str(t)]["rest_heal"] for t in range(4)]
    assert rests == sorted(rests, reverse=True) and 0 < rests[-1] and rests[0] <= 0.5


@pytest.mark.parametrize("tier", [0, 1, 2, 3])
def test_rest_after_a_won_fight(tier):
    r = Run("hexweaver", tier=tier, seed=3)
    r.fight.player.hp = 5
    win_fight(r)
    expected = int(r.max_hp * tier_cfg(tier)["rest_heal"])
    assert r.hp == 5 + expected
    assert {"type": "rest", "healed": expected} in r.pop_events()


def test_rest_never_goes_above_max_hp_and_reports_the_real_amount():
    r = Run("bastion", seed=3)
    r.fight.player.hp = r.max_hp - 4
    win_fight(r)
    assert r.hp == r.max_hp
    assert {"type": "rest", "healed": 4} in r.pop_events()


def test_no_rest_after_a_lost_fight():
    r = Run("bastion", seed=3)
    r.fight.player.hp = 1
    r.fight.player.block = 0
    while r.phase == "fight":
        r.step({"type": "end_turn"})
    assert r.phase == "lost" and r.hp == 0
    assert not any(e["type"] == "rest" for e in r.pop_events())


def test_missing_rest_heal_means_no_rest(monkeypatch):
    monkeypatch.delitem(mnemos_cfg()["tiers"]["0"], "rest_heal")
    r = Run("bastion", seed=3)
    r.fight.player.hp = 5
    win_fight(r)
    assert r.hp == 5
