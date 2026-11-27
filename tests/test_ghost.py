"""CP3: the Ghost player model and how it plugs into the engine."""
import random

import numpy as np
import pytest

from ai.ghost import (KAIROS_VIEW, N_FEATURES, GhostPredictor, build_net, fine_tune, ghost_features,
                      load_ghost, numpy_forward, numpy_layers)
from ai.train_ghost import split_by_run
from engine.content import TAGS
from engine.memory import Prediction
from engine.run import Run
from sim.bots import BOTS
from sim.invariants import check_fight, check_run
from tests.conftest import make_fight, play


def test_features_have_fixed_size_and_range():
    f = make_fight(["flicker", "hold_fast"], intents=["strike"])
    x = ghost_features(f)
    assert x.shape == (N_FEATURES,) and x.dtype == np.float32
    assert (x >= 0).all() and (x <= 1).all()


def test_features_see_the_visible_intent():
    a = ghost_features(make_fight(["flicker"], intents=["crush"]))
    b = ghost_features(make_fight(["flicker"], intents=["ward"]))
    assert not np.array_equal(a, b)


def test_kairos_view_differs_from_actual_intent():
    f = make_fight(["flicker"], intents=["strike"])
    assert not np.array_equal(ghost_features(f), ghost_features(f, KAIROS_VIEW))


def test_history_comes_from_memory_so_forget_erases_it():
    f = make_fight(["flicker", "forget"], intents=["gather"], class_id="trickster")
    for _ in range(3):
        play(f, "flicker")
        f.end_turn()
    with_history = ghost_features(f)
    f.memory.forget_recent(3)                  # what the Forget card does
    assert not np.array_equal(with_history, ghost_features(f))
    from ai.features import N_CLASS_RES        # A-054: the class-resource inputs (Grit, Arrows...) now come last
    assert ghost_features(f)[-12 - N_CLASS_RES:-N_CLASS_RES].sum() == 0  # the "last 3 turns" inputs are now blank


def test_recorder_snapshots_every_turn():
    r = Run("bastion", seed=4, predictor=GhostPredictor(record_only=True))
    bot = BOTS["healer"](random.Random(4))
    while not r.over:
        r.step(bot.act(r))
    assert r.turn_log and all(len(rec["ghost_x"]) == N_FEATURES for rec in r.turn_log)


def test_record_only_predicts_like_the_counter():
    f = make_fight(["flicker"], intents=["strike"])
    g = GhostPredictor(record_only=True)
    p = g.predict(f, "attack")
    assert isinstance(p, Prediction) and p.samples == 0


def _tiny_net(seed=0):
    import torch
    torch.manual_seed(seed)
    return build_net(N_FEATURES, (16,), 0.0)


def test_predictor_returns_probabilities():
    f = make_fight(["flicker"], intents=["strike"])
    g = GhostPredictor(net=_tiny_net())
    p = g.predict(f, "kairos")
    assert set(p.probs) == set(TAGS)
    assert abs(sum(p.probs.values()) - 1) < 1e-5
    assert p.best in TAGS and p.samples >= 1


def test_numpy_forward_matches_torch():
    import torch
    net = _tiny_net(3)
    X = np.random.default_rng(0).random((50, N_FEATURES), dtype=np.float32)
    with torch.no_grad():
        ref = torch.softmax(net(torch.as_tensor(X)), 1).numpy()
    assert np.abs(numpy_forward(numpy_layers(net), X) - ref).max() < 1e-5


def test_fine_tune_never_changes_the_pretrained_net():
    net = _tiny_net()
    before = [p.detach().clone() for p in net.parameters()]
    X = np.random.default_rng(1).random((20, N_FEATURES), dtype=np.float32)
    y = np.zeros(20, dtype=np.int64)
    adapted = fine_tune(net, X, y, steps=10)
    assert all((a == b).all() for a, b in zip(before, net.parameters()))
    assert adapted is not net


def test_fine_tune_learns_a_simple_habit():
    net = _tiny_net()
    X = np.random.default_rng(2).random((30, N_FEATURES), dtype=np.float32)
    y = np.full(30, TAGS.index("heal"), dtype=np.int64)      # this "player" always heals
    g = GhostPredictor(net=net)
    before = (g.predict_proba(X).argmax(1) == y).mean()
    g.net = fine_tune(net, X, y, steps=60, lr=1e-2)
    assert (g.predict_proba(X).argmax(1) == y).mean() > before


def test_adapt_is_deterministic_and_needs_enough_turns():
    net = _tiny_net()
    recs = [{"ghost_x": [0.5] * N_FEATURES, "category": "defend"} for _ in range(3)]
    g = GhostPredictor(net=net)
    assert g.adapt(recs)["turns_studied"] == 3 and g.net is net     # too few: keep the pretrained Ghost
    recs += [{"ghost_x": [0.1] * N_FEATURES, "category": "attack"} for _ in range(5)]
    g1, g2 = GhostPredictor(net=net), GhostPredictor(net=net)
    g1.adapt(recs); g2.adapt(recs)
    X = np.asarray([r["ghost_x"] for r in recs], dtype=np.float32)
    assert np.allclose(g1.predict_proba(X), g2.predict_proba(X))


def test_split_by_run_has_no_leakage():
    runs = np.repeat(np.arange(50), 10)
    tr, va = split_by_run(runs, 0.2, seed=0)
    assert not set(runs[tr]) & set(runs[va])
    assert va.sum() == 100


@pytest.mark.parametrize("class_id", ["bastion", "hexweaver", "trickster"])
def test_full_runs_with_the_ghost_pass_invariants(class_id):
    net = _tiny_net()
    for seed in range(2):
        r = Run(class_id, seed=seed, predictor=GhostPredictor(net=net, seed=seed))
        bot = BOTS["noisy"](random.Random(seed))
        studied = 0
        while not r.over:
            r.step(bot.act(r))
            for e in r.pop_events():
                studied += e["type"] == "study"
            if r.phase == "fight":
                check_fight(r.fight, [])
            check_run(r)
        assert studied == max(0, len(r.fight_log) - 1) or r.round == 1


def test_saved_ghost_loads_and_beats_chance_on_a_real_game():
    try:
        net, meta = load_ghost()
    except FileNotFoundError:
        pytest.skip("models/ghost_cp3.pt not trained yet")
    assert meta["n_features"] == N_FEATURES
    assert meta["val_acc"] > meta["val_baseline_acc_frequency_counter"]
