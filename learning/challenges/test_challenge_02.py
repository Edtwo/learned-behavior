"""Checks for Challenge 02. Skipped until you start the challenge."""
import math

import pytest

from learning.challenges.challenge_02_masked_policy import entropy, masked_probabilities


def _probs(*a):
    try:
        return masked_probabilities(*a)
    except NotImplementedError:
        pytest.skip("Challenge 02 (part 1) not attempted yet")


def _ent(p):
    try:
        return entropy(p)
    except NotImplementedError:
        pytest.skip("Challenge 02 (part 2) not attempted yet")


ALL = [True] * 11
# Phase 1, Kairos on cooldown: Kairos (index 9) and Recall (index 10) are illegal
PHASE1 = [True] * 9 + [False, False]


def test_sums_to_one_and_masked_are_zero():
    p = _probs([0.5, 2.0, -1.0, 0.0, 0.3, 1.1, -0.4, 0.2, 0.9, 5.0, 7.0], PHASE1)
    assert len(p) == 11
    assert sum(p) == pytest.approx(1.0)
    assert p[9] == 0.0 and p[10] == 0.0
    assert all(x > 0 for x in p[:9])


def test_matches_softmax_formula():
    logits = [1.0, 2.0, 3.0] + [0.0] * 8
    mask = [True, True, True] + [False] * 8
    z = sum(math.exp(x) for x in (1.0, 2.0, 3.0))
    assert _probs(logits, mask)[:3] == pytest.approx([math.exp(1) / z, math.exp(2) / z, math.exp(3) / z])


def test_bigger_logit_bigger_probability():
    p = _probs([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], ALL)
    assert p == sorted(p)


def test_shift_does_not_change_answer():
    logits = [0.5, -2.0, 1.0, 0.0, 3.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
    a = _probs(logits, ALL)
    b = _probs([x + 50 for x in logits], ALL)
    assert a == pytest.approx(b)


def test_huge_logits_are_stable():
    p = _probs([1000.0, 999.0] + [0.0] * 9, ALL)
    assert not any(math.isnan(x) for x in p)
    assert p[0] == pytest.approx(1 / (1 + math.exp(-1)), rel=1e-6)


def test_no_legal_action_raises():
    try:
        masked_probabilities([0.0] * 11, [False] * 11)
    except NotImplementedError:
        pytest.skip("Challenge 02 (part 1) not attempted yet")
    except ValueError:
        return
    pytest.fail("expected ValueError when every action is masked")


def test_entropy_certain_is_zero():
    assert _ent([1.0] + [0.0] * 10) == pytest.approx(0.0)


def test_entropy_uniform_is_log_n():
    assert _ent([0.25] * 4 + [0.0] * 7) == pytest.approx(math.log(4))


def test_entropy_between():
    e = _ent([0.7, 0.2, 0.1] + [0.0] * 8)
    assert 0 < e < math.log(3)
