"""Checks for Challenge 01. Skipped until you start the challenge."""
import pytest

from learning.challenges.challenge_01_reward import shaped_reward


def _call(*args, **kw):
    try:
        return shaped_reward(*args, **kw)
    except NotImplementedError:
        pytest.skip("Challenge 01 not attempted yet")


def test_win_loss_timeout_are_exact():
    assert _call("loss", 10, 0, 80, 60, 60, 60) == 1.0
    assert _call("win", 50, 50, 80, 5, 0, 60) == -1.0
    assert _call("timeout", 50, 40, 80, 30, 20, 60) == 0.0


def test_equal_trade_is_zero():
    assert _call(None, 80, 72, 80, 60, 54, 60, weight=0.1) == pytest.approx(0.0)


def test_mnemos_hurting_player_is_positive():
    assert _call(None, 80, 60, 80, 60, 60, 60, weight=0.1) == pytest.approx(0.1 * 20 / 80)


def test_player_hurting_mnemos_is_negative():
    assert _call(None, 80, 80, 80, 60, 45, 60, weight=0.1) == pytest.approx(-0.1 * 15 / 60)


def test_player_healing_lowers_reward():
    assert _call(None, 40, 49, 80, 60, 60, 60, weight=0.1) < 0


def test_never_exceeds_weight():
    for args in [(None, 999, 0, 80, 60, 60, 60), (None, 80, 80, 80, 999, 0, 60),
                 (None, 0, 999, 80, 0, 999, 60)]:
        r = _call(*args, weight=0.2)
        assert -0.2 <= r <= 0.2
