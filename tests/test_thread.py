"""Thread, the run's money (A-026), and the keepsakes that touch it (A-028). Act mode only."""
import random

import pytest

from engine import keepsakes as ks
from engine.acts import acts_cfg
from engine.content import relics
from engine.run import Run
from sim.bots import BOTS
from sim.invariants import check_run
from tests.act_helpers import make_act_run, put_on

THREAD_KEEPSAKES = ("magpie_feather", "spool_of_thread", "peddlers_favour")


def _win(run, bot):
    """Finish the current fight as a win: the enemy is left with 1 HP, then the bot plays on."""
    run.fight.mnemos.hp = 1
    run.fight.mnemos.block = 0
    for _ in range(500):
        if run.phase != "fight":
            return
        run.step(bot.act(run))
    raise AssertionError("fight did not end")


def test_red_starts_with_99_thread_in_act_mode_only():
    assert acts_cfg()["thread"]["start"] == 99
    run = Run("bastion", seed=1, map=True)
    assert run.thread == 99 and run.public_state()["thread"] == 99
    for mode in (False, "stretch"):
        old = Run("bastion", seed=1, map=mode)
        assert old.thread == 0 and "thread" not in old.public_state()


@pytest.mark.parametrize("kind, extra, lo, hi", [
    ("fight", {}, 10, 20),
    ("elite", {}, 25, 35),
    ("wolf", {"boss": False, "act": 1, "round": 2}, 25, 35),
])
def test_won_fights_drop_thread_in_the_slay_the_spire_ranges(kind, extra, lo, hi):
    for seed in range(5):
        run, bot = make_act_run(seed=seed, bot="greedy")
        put_on(run, kind, row=6, **extra)
        before = run.thread
        _win(run, bot)
        got = run.thread - before
        assert lo <= got <= hi
        assert run.fight_log[-1]["thread"] == got and run.thread_earned == got
        assert any(e["type"] == "thread" and e["gained"] == got for e in run.pop_events())


def test_an_act_boss_drops_about_a_hundred():
    run, bot = make_act_run(seed=3, bot="greedy")
    put_on(run, "wolf", row=13, boss=True, act=1, round=3)
    before = run.thread
    _win(run, bot)
    assert 95 <= run.thread - before <= 105


def test_a_lost_fight_drops_nothing():
    run, bot = make_act_run(seed=1, bot="greedy")
    run.hp = 1
    put_on(run, "fight", row=6)
    while run.phase == "fight":
        run.step({"type": "end_turn"})
    assert run.thread == 99 and "thread" not in run.fight_log[-1]


def test_drops_use_their_own_dice_and_replay_exactly():
    a, b, c = (make_act_run(seed=8, bot="greedy") for _ in range(3))
    c[0]._gain_thread = lambda kind: 0             # a run where nothing drops
    for run, bot in (a, b, c):
        put_on(run, "fight", row=4)
        _win(run, bot)
    assert a[0].thread == b[0].thread
    # the drop never moves the draft's dice: the card reward offered is the same with and without thread
    assert a[0].offers == c[0].offers and a[0].thread > c[0].thread


def test_magpie_feather_stacks_on_drops():
    plain, bot = make_act_run(seed=2, bot="greedy")
    feather, bot2 = make_act_run(seed=2, bot="greedy")
    feather._gain_keepsake("magpie_feather")
    feather._gain_keepsake("magpie_feather")
    for run, b in ((plain, bot), (feather, bot2)):
        put_on(run, "fight", row=4)
        _win(run, b)
    base = plain.thread - 99
    assert feather.thread - 99 == round(base * 1.5)


def test_spool_of_thread_pays_on_pickup_each_copy():
    run = Run("bastion", seed=4, map=True)
    run._gain_keepsake("spool_of_thread")
    run._gain_keepsake("spool_of_thread")
    assert run.thread == 99 + 120 and run.thread_earned == 120


def test_peddlers_favour_discounts_prices():
    run = Run("bastion", seed=4, map=True)
    assert run._price(100) == 100 and run._remove_price() == 75
    run._gain_keepsake("peddlers_favour")
    assert run._price(100) == 75 and run._remove_price() == 56


def test_thread_keepsakes_are_data_in_the_pool_and_not_in_old_modes():
    for rid in THREAD_KEEPSAKES:
        d = relics()[rid]
        assert not d.classic and d.effects and all(e["hook"] in ks.HOOKS for e in d.effects)
    assert relics()["magpie_feather"].stacks and relics()["spool_of_thread"].stacks
    assert not relics()["peddlers_favour"].stacks
    assert "peddlers_favour" in ks.pool("uncommon", []) and "peddlers_favour" not in ks.pool("uncommon", ["peddlers_favour"])


def test_act_mode_path_log_entries_carry_the_thread():
    run, bot = make_act_run(seed=5, bot="healer")
    for _ in range(3000):
        if run.over or len(run.path_log) >= 6:
            break
        run.step(bot.act(run))
    assert run.path_log and all("thread" in e for e in run.path_log)


def test_summary_reports_thread_earned_and_spent():
    run, bot = make_act_run(seed=6, bot="healer")
    while not run.over:
        run.step(bot.act(run))
        check_run(run)                              # thread never goes below zero
    t = run.summary()["acts"]["thread"]
    assert t["end"] == 99 + t["earned"] - t["spent"] and t["end"] >= 0


def test_random_bot_runs_never_overspend():
    for seed in range(4):
        run = Run("trickster", seed=seed, map=True)
        bot = BOTS["random"](random.Random(seed))
        while not run.over:
            run.step(bot.act(run))
            assert run.thread >= 0
