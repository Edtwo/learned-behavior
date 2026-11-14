"""Checks for Challenge 05 (skipped until you start). Compares your gradients with numerical ones."""
import numpy as np
import pytest

from learning.challenges.challenge_05_backprop import backward, loss


def _setup(seed=0):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(6, 5))
    y = rng.integers(0, 4, 6)
    params = {"W1": rng.normal(size=(5, 7)) * 0.5, "b1": rng.normal(size=7) * 0.1,
              "W2": rng.normal(size=(7, 4)) * 0.5, "b2": rng.normal(size=4) * 0.1}
    return x, y, params


def _grads(x, y, p):
    try:
        return backward(x, y, p["W1"], p["b1"], p["W2"], p["b2"])
    except NotImplementedError:
        pytest.skip("Challenge 05 not attempted yet")


def _numerical(x, y, p, name, eps=1e-6):
    g = np.zeros_like(p[name])
    it = np.nditer(p[name], flags=["multi_index"])
    for _ in it:
        i = it.multi_index
        old = p[name][i]
        p[name][i] = old + eps
        up = loss(x, y, p["W1"], p["b1"], p["W2"], p["b2"])
        p[name][i] = old - eps
        down = loss(x, y, p["W1"], p["b1"], p["W2"], p["b2"])
        p[name][i] = old
        g[i] = (up - down) / (2 * eps)
    return g


@pytest.mark.parametrize("name", ["W2", "b2", "W1", "b1"])
def test_gradient_matches_finite_differences(name):
    x, y, p = _setup()
    g = _grads(x, y, p)
    assert set(g) == {"W1", "b1", "W2", "b2"}
    assert g[name].shape == p[name].shape
    assert np.allclose(g[name], _numerical(x, y, p, name), atol=1e-5)


def test_dead_neurons_get_zero_gradient():
    x, y, p = _setup(1)
    p["b1"][0] = -1e6                     # neuron 0 can never be active
    g = _grads(x, y, p)
    assert np.allclose(g["W1"][:, 0], 0) and g["b1"][0] == 0
