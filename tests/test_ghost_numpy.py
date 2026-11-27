"""The NumPy Ghost (ai/ghost_numpy.py) must match the PyTorch Ghost: same predictions, same backprop, same Adam."""
import random

import numpy as np
import pytest

from ai.ghost import GhostPredictor, build_net, fine_tune, load_ghost, numpy_forward, numpy_layers
from ai.ghost_numpy import export_ghost_npz, fine_tune_numpy, load_ghost_npz, loss_and_grads
from engine.content import TAGS
from engine.run import Run
from sim.bots import BOTS

torch = pytest.importorskip("torch")


def _data(n=24, d=None, seed=0):
    rng = np.random.default_rng(seed)
    d = d or load_ghost()[1]["n_features"]
    return rng.random((n, d), dtype=np.float32), rng.integers(0, len(TAGS), n)


def test_gradients_match_pytorch_autograd():
    """Backprop by hand == PyTorch autograd (no dropout, so both see the same network)."""
    torch.manual_seed(0)
    net = build_net(dropout=0.0)
    X, y = _data()
    loss_np, grads = loss_and_grads(numpy_layers(net), X, y, dropout=0.0)
    loss_t = torch.nn.CrossEntropyLoss()(net(torch.as_tensor(X)), torch.as_tensor(y))
    loss_t.backward()
    assert loss_np == pytest.approx(loss_t.item(), rel=1e-5)
    linears = [m for m in net if isinstance(m, torch.nn.Linear)]
    for (gW, gb), lin in zip(grads, linears):
        assert np.allclose(gW, lin.weight.grad.numpy().T, atol=1e-6)
        assert np.allclose(gb, lin.bias.grad.numpy(), atol=1e-6)


def test_fine_tune_matches_pytorch_adam_without_dropout():
    torch.manual_seed(1)
    net = build_net(dropout=0.0)
    X, y = _data(seed=1)
    tuned_t = numpy_layers(fine_tune(net, X, y, steps=10, lr=1e-3, seed=0))
    tuned_np = fine_tune_numpy(numpy_layers(net), X, y, steps=10, lr=1e-3, seed=0, dropout=0.0)
    for (Wt, bt), (Wn, bn) in zip(tuned_t, tuned_np):
        # A-054: 3e-5 (was 1e-5): the 278-input first layer sums more float32 terms, so rounding grows a little
        assert np.allclose(Wt, Wn, atol=3e-5) and np.allclose(bt, bn, atol=3e-5)


def test_fine_tune_lowers_the_loss_and_never_touches_the_base():
    layers = numpy_layers(load_ghost()[0])
    before = [W.copy() for W, _ in layers]
    X, y = _data(seed=2)
    tuned = fine_tune_numpy(layers, X, y, steps=10, seed=0)
    assert loss_and_grads(tuned, X, y)[0] < loss_and_grads(layers, X, y)[0]
    assert all(np.array_equal(W, b) for (W, _), b in zip(layers, before))


def test_npz_roundtrip_predicts_the_same(tmp_path):
    net, meta = load_ghost()
    path = str(tmp_path / "g.npz")
    export_ghost_npz(numpy_layers(net), {"n_features": meta["n_features"], "dropout": 0.1}, path)
    layers, meta2 = load_ghost_npz(path)
    X, _ = _data(seed=3)
    assert np.allclose(numpy_forward(layers, X), numpy_forward(numpy_layers(net), X), atol=1e-6)
    assert meta2["dropout"] == 0.1


def _run_with(predictor, seed=4):
    r = Run("hexweaver", seed=seed, predictor=predictor)
    bot = BOTS["healer"](random.Random(seed))
    while not r.over:
        r.step(bot.act(r))
    return r.summary()


def test_numpy_ghost_plays_and_studies_a_whole_run(tmp_path):
    # draw pile (A-015): the old ghost_cp3.npz no longer fits the new inputs, so export the current Ghost to a temp .npz
    net, meta = load_ghost()
    npz = str(tmp_path / "g.npz")
    export_ghost_npz(numpy_layers(net), meta, npz)
    g = GhostPredictor(path=npz, seed=4)
    s = _run_with(g)
    assert isinstance(g.base, list)
    assert s == _run_with(GhostPredictor(path=npz, seed=4))   # deterministic
    if len(s["fights"]) > 1:
        assert g.net is not g.base                     # it studied the player between rounds
