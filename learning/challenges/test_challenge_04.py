"""Checks for Challenge 04. Skipped until you start the challenge."""
import math

import pytest

from learning.challenges.challenge_04_noise import compare_rates


def _call(*args):
    try:
        return compare_rates(*args)
    except NotImplementedError:
        pytest.skip("Challenge 04 not attempted yet")


def test_keys_and_rates():
    r = _call(312, 500, 290, 500)
    assert set(r) == {"rate_a", "rate_b", "difference", "std_error", "z", "likely_real"}
    assert r["rate_a"] == pytest.approx(0.624) and r["rate_b"] == pytest.approx(0.58)
    assert r["difference"] == pytest.approx(0.044)


def test_standard_error_formula():
    r = _call(312, 500, 290, 500)
    expected = math.sqrt(0.624 * 0.376 / 500 + 0.58 * 0.42 / 500)
    assert r["std_error"] == pytest.approx(expected)
    assert r["z"] == pytest.approx(0.044 / expected)
    assert r["likely_real"] is False          # about 1.4 standard errors: could be luck


def test_big_samples_make_small_gaps_real():
    r = _call(6240, 10000, 5800, 10000)       # same rates, 20x more fights
    assert r["likely_real"] is True


def test_identical_rates():
    r = _call(50, 100, 50, 100)
    assert r["difference"] == 0 and r["z"] == 0 and r["likely_real"] is False


def test_zero_fights_is_an_error():
    try:
        compare_rates(0, 0, 5, 10)
    except NotImplementedError:
        pytest.skip("Challenge 04 not attempted yet")
    except ValueError:
        return
    pytest.fail("expected ValueError when a condition has no fights")
