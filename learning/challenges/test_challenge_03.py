"""Checks for Challenge 03. Skipped until you start the challenge."""
import pytest

from learning.challenges.challenge_03_split import split_by_run

RUNS = [r for r in range(40) for _ in range(r % 7 + 1)]      # 40 runs with 1-7 turns each


def _call(*args, **kw):
    try:
        return split_by_run(*args, **kw)
    except NotImplementedError:
        pytest.skip("Challenge 03 not attempted yet")


def test_every_turn_in_exactly_one_set():
    train, val = _call(RUNS, 0.2, seed=1)
    assert len(train) == len(val) == len(RUNS)
    assert all(bool(t) != bool(v) for t, v in zip(train, val))


def test_no_run_on_both_sides():
    train, val = _call(RUNS, 0.25, seed=2)
    train_runs = {r for r, t in zip(RUNS, train) if t}
    val_runs = {r for r, v in zip(RUNS, val) if v}
    assert not train_runs & val_runs


def test_number_of_validation_runs():
    _, val = _call(RUNS, 0.2, seed=3)
    assert len({r for r, v in zip(RUNS, val) if v}) == int(40 * 0.2)
    _, val = _call([5, 5, 6], 0.01, seed=0)
    assert len({r for r, v in zip([5, 5, 6], val) if v}) == 1         # at least one run


def test_same_seed_same_split_and_seed_matters():
    a = _call(RUNS, 0.2, seed=7)
    assert a == _call(RUNS, 0.2, seed=7)
    assert any(_call(RUNS, 0.2, seed=s) != a for s in range(8, 14))
