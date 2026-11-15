"""Checks for Challenge 06. Skipped until you start the challenge."""
import pytest

from learning.challenges.challenge_06_choice_rate import choice_rate


def _call(*args, **kw):
    try:
        return choice_rate(*args, **kw)
    except NotImplementedError:
        pytest.skip("Challenge 06 not attempted yet")


def T(cat, possible, hp=0.3, forced=None):
    return {"category": cat, "possible": possible, "hp_pct": hp,
            "forced": (len(possible) == 1) if forced is None else forced}


def test_turns_without_the_option_do_not_count():
    recs = [T("heal", ["attack", "defend", "heal"])] * 3 + [T("attack", ["attack", "defend", "heal"])] \
        + [T("attack", ["attack", "defend"])] * 6
    assert _call(recs, "heal", below=0.4) == (pytest.approx(0.75), 4)


def test_forced_turns_never_count():
    recs = [T("defend", ["defend"]), T("defend", ["defend"]), T("attack", ["attack", "defend"])]
    rate, n = _call(recs, "defend")
    assert n == 1 and rate == pytest.approx(0.0)


def test_hp_filter_and_empty():
    recs = [T("heal", ["heal", "defend"], hp=0.9), T("heal", ["heal", "defend"], hp=0.2)]
    assert _call(recs, "heal", below=0.4) == (pytest.approx(1.0), 1)
    assert _call([], "heal") == (0.0, 0)
    assert _call(recs, "setup") == (0.0, 0)
