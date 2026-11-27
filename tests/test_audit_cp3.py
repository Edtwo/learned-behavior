"""Rules audit of the CP3 engine changes: predictor plug-in, study step, Trickster hooks, hash-seed independence."""
import json
import os
import random
import subprocess
import sys

import numpy as np
from ai.features import N_CLASS_RES      # A-054: the class-resource inputs now sit after the 3-turn history
import pytest

from ai.ghost import N_FEATURES, GhostPredictor, build_net, ghost_features
from engine.combat import Fight
from engine.content import TAGS
from engine.habits import measure_all  # noqa: F401  (imported so a syntax/import break shows up here)
from engine.memory import hp_band
from engine.mnemos import FixedPolicy, ScriptedPolicy, mnemos_cfg
from engine.run import Run
from sim.bots import BOTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _net(seed=0, bias_to=None):
    import torch
    torch.manual_seed(seed)
    net = build_net(N_FEATURES, (16,), 0.0)
    if bias_to is not None:                      # force a very confident Ghost
        with torch.no_grad():
            net[-1].bias[:] = 0.0
            net[-1].bias[TAGS.index(bias_to)] = 30.0
    return net


def _params(net):
    return [p.detach().clone() for p in net.parameters()]


def _same(a, b):
    return all((x == y).all() for x, y in zip(a, b))


def _play_run(class_id, seed, predictor, bot="noisy"):
    r = Run(class_id, seed=seed, predictor=predictor)
    b = BOTS[bot](random.Random(f"{seed}-bot"))
    events = []
    while not r.over:
        r.step(b.act(r))
        events += r.pop_events()
    return r, events


def _strip(rec):
    return {k: v for k, v in rec.items() if k != "ghost_x"}


def _play_any_but(f, skip_id):
    for i, s in enumerate(f.player.slots):
        if s.card.id != skip_id and f.can_play(i):
            f.play(i)
            return


# ---------------------------------------------------------------------------
# predictor=None  /  record_only  ==  the old frequency counter
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("class_id", ["bastion", "hexweaver", "trickster"])
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_record_only_run_is_identical_to_no_predictor(class_id, seed):
    a, _ = _play_run(class_id, seed, None)
    b, _ = _play_run(class_id, seed, GhostPredictor(record_only=True))
    assert a.summary() == b.summary()
    assert [_strip(r) for r in a.turn_log] == [_strip(r) for r in b.turn_log]
    assert all("ghost_x" not in r for r in a.turn_log)       # no predictor -> no snapshot


def test_no_predictor_predict_next_is_the_counter():
    f = Fight.quick("bastion", ["flicker", "hold_fast"], policy=FixedPolicy(["strike"]), mnemos_hp=999)
    f.start()
    for _ in range(5):
        if f.can_play(0):
            f.play(0)
        f.end_turn()
    assert len(f.memory.records) >= 3
    for cat in ("attack", "defend", "kairos"):
        got = f.predict_next(cat)
        ref = f.memory.predict(cat, hp_band(f.player.hp_pct))
        assert got.probs == ref.probs and got.samples == ref.samples


def test_no_predictor_run_emits_no_study_event():
    _, ev = _play_run("bastion", 3, None)
    assert not [e for e in ev if e["type"] == "study"]


def test_record_only_does_not_change_kairos_outcomes():
    a, _ = _play_run("hexweaver", 5, None, bot="greedy")
    b, _ = _play_run("hexweaver", 5, GhostPredictor(record_only=True), bot="greedy")
    assert [f["kairos_attempts"] for f in a.fight_log] == [f["kairos_attempts"] for f in b.fight_log]
    assert [f["kairos_hits"] for f in a.fight_log] == [f["kairos_hits"] for f in b.fight_log]


# ---------------------------------------------------------------------------
# study step
# ---------------------------------------------------------------------------
class SpyGhost(GhostPredictor):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.adapt_calls = []

    def adapt(self, records):
        self.adapt_calls.append(list(records))
        return super().adapt(records)


@pytest.mark.parametrize("class_id", ["bastion", "trickster"])
def test_study_exactly_once_per_round_from_round_2(class_id):
    g = SpyGhost(net=_net())
    r, ev = _play_run(class_id, 2, g)
    studies = [e for e in ev if e["type"] == "study"]
    assert len(r.fight_log) >= 2, "bot should clear round 1 for this test to mean anything"
    # one study before every fight except the first; a fight that was started always had its study
    assert len(studies) == len(g.adapt_calls) == len(r.fight_log) - 1
    # study i happens after fight i is over: it sees exactly the records of the first i fights
    per_fight = [sum(1 for t in r.turn_log if t["round"] <= i) for i in range(1, len(r.fight_log))]
    assert [len(c) for c in g.adapt_calls] == per_fight


def test_no_study_in_round_one():
    g = SpyGhost(net=_net())
    r = Run("bastion", seed=0, predictor=g)
    assert g.adapt_calls == [] and r.round == 1
    assert not [e for e in r.pop_events() if e["type"] == "study"]


def test_record_only_study_event_is_empty():
    _, ev = _play_run("bastion", 3, GhostPredictor(record_only=True))
    studies = [e for e in ev if e["type"] == "study"]
    assert all(e.get("turns_studied") == 0 for e in studies)


def test_study_never_sees_forgotten_turns():
    g = SpyGhost(net=_net(), min_study_turns=1)
    r = Run("trickster", seed=1, predictor=g)
    bot = BOTS["noisy"](random.Random(1))
    while r.phase == "fight":
        r.step(bot.act(r))
    assert r.phase in ("path", "relic")
    n_before = len(r.memory.records)
    assert n_before >= 3
    erased = list(r.memory.records[-3:])
    r.memory.forget_recent(3)                                   # what the Forget card does
    while r.round == 1 and not r.over:
        r.step(bot.act(r))
    seen = g.adapt_calls[0]
    assert len(seen) == n_before - 3
    assert not any(any(s is e for s in seen) for e in erased)
    # the Run's own log still has them (true history), but the Ghost never studied them
    assert len([t for t in r.turn_log if t["round"] == 1]) == n_before


def test_forget_blanks_ghost_history_input_on_next_turn():
    f = Fight.quick("trickster", ["flicker", "hold_fast", "forget"], policy=FixedPolicy(["gather"]), mnemos_hp=999)
    f.predictor = GhostPredictor(net=_net())
    f.start()
    for _ in range(3):
        _play_any_but(f, "forget")
        f.end_turn()
    assert len(f.memory.records) == 3
    assert np.asarray(f.turn_rec["ghost_x"][-12 - N_CLASS_RES:-N_CLASS_RES]).sum() == 3     # turn 4 sees 3 remembered turns
    f.play([s.card.id for s in f.player.slots].index("forget"))
    f.end_turn()
    assert len(f.memory.records) == 1                             # 3 erased, then this turn's record added
    tail = np.asarray(f.turn_rec["ghost_x"][-12 - N_CLASS_RES:-N_CLASS_RES])
    assert tail.sum() == 1 and tail[:8].sum() == 0                # the 3 erased turns are blank padding
    assert f.turn_rec["ghost_x"] == ghost_features(f).tolist()


def test_studied_rows_never_reference_erased_or_future_turns():
    f = Fight.quick("trickster", ["flicker", "hold_fast", "forget"], policy=FixedPolicy(["gather"]), mnemos_hp=999)
    f.predictor = GhostPredictor(net=_net())
    f.start()
    for _ in range(4):
        _play_any_but(f, "forget")
        f.end_turn()
    f.memory.forget_recent(2)
    for k, rec in enumerate(f.memory.records):
        hist = np.asarray(rec["ghost_x"][-12 - N_CLASS_RES:-N_CLASS_RES]).reshape(3, 4)
        assert hist.sum() == min(k, 3)


def test_adapt_never_mutates_pretrained_net_and_restarts_from_it_each_round():
    net = _net()
    before = _params(net)
    g = GhostPredictor(net=net, min_study_turns=2)
    rng = np.random.default_rng(0)

    def mk(n, cat):
        return [{"ghost_x": rng.random(N_FEATURES).tolist(), "category": cat} for _ in range(n)]

    a, b = mk(8, "attack"), mk(8, "heal")
    g.adapt(a)
    net_a = g.net
    g.adapt(b)
    assert g.base is net and _same(before, _params(net)) and net_a is not g.net
    fresh = GhostPredictor(net=net, min_study_turns=2)
    fresh.adapt(b)
    X = np.asarray([r["ghost_x"] for r in b], dtype=np.float32)
    assert np.allclose(g.predict_proba(X), fresh.predict_proba(X), atol=1e-6)   # round A left no trace
    g.adapt(mk(1, "attack"))
    assert g.net is net                                                         # too little data -> pretrained


def test_adapt_refreshes_numpy_cache_for_new_net():
    net = _net()
    g = GhostPredictor(net=net, min_study_turns=2)
    X = np.random.default_rng(3).random((6, N_FEATURES)).astype(np.float32)
    p0 = g.predict_proba(X)
    recs = [{"ghost_x": X[i].tolist(), "category": "heal"} for i in range(6)] * 2
    g.adapt(recs)
    assert not np.allclose(p0, g.predict_proba(X))
    g.adapt([])
    assert np.allclose(g.predict_proba(X), p0)


def test_full_run_leaves_pretrained_net_untouched_and_is_deterministic():
    net = _net()
    before = _params(net)
    r1, _ = _play_run("hexweaver", 7, GhostPredictor(net=net, seed=7))
    r2, _ = _play_run("hexweaver", 7, GhostPredictor(net=net, seed=7))
    assert _same(before, _params(net))
    assert r1.summary() == r2.summary()


def test_two_runs_sharing_one_net_do_not_leak_into_each_other():
    net = _net()
    solo, _ = _play_run("bastion", 11, GhostPredictor(net=net, seed=11))
    _play_run("bastion", 12, GhostPredictor(net=net, seed=12))     # a different player in between
    again, _ = _play_run("bastion", 11, GhostPredictor(net=net, seed=11))
    assert solo.summary() == again.summary()


# ---------------------------------------------------------------------------
# Obscure / Kairos with the Ghost plugged in
# ---------------------------------------------------------------------------
def _kairos_ready_fight(predictor):
    k = mnemos_cfg()["kairos"]
    f = Fight.quick("trickster", ["flicker", "hold_fast", "obscure"], policy=FixedPolicy(["gather"]), mnemos_hp=999)
    f.predictor = predictor
    f.start()
    while f.turn < k["min_turn"] + 1 and not f.over:
        f.end_turn()
    assert not f.over
    f.mnemos.last_kairos_turn = -99
    return f


def test_obscure_halves_ghost_kairos_confidence():
    f = _kairos_ready_fight(GhostPredictor(net=_net(bias_to="attack")))
    pred = f.predict_next("kairos")
    assert pred.confidence > 0.95
    plain = ScriptedPolicy(random.Random(0)).choose_intent(f)
    assert plain["kind"] == "kairos"
    f.memory.scale_next(0.5)                                      # what the Obscure card does
    scaled = ScriptedPolicy(random.Random(0)).choose_intent(f)
    thr = mnemos_cfg()["kairos"]["confidence_threshold"]
    if scaled["kind"] == "kairos":
        assert scaled["confidence"] == pytest.approx(plain["confidence"] * 0.5, rel=1e-6)
    else:
        assert plain["confidence"] * 0.5 < thr                    # fell below the gamble threshold
    assert f.memory.take_scale() == 1.0                           # consumed exactly once


def test_obscure_card_with_ghost_consumes_scale_on_next_intent():
    f = Fight.quick("trickster", ["obscure", "flicker"], policy=ScriptedPolicy(random.Random(4)), mnemos_hp=999)
    f.predictor = GhostPredictor(net=_net(bias_to="attack"))
    f.start()
    f.play([s.card.id for s in f.player.slots].index("obscure"))
    assert f.memory._scale_next == 0.5
    f.end_turn()
    assert f.memory._scale_next == 1.0


# ---------------------------------------------------------------------------
# MnemosEnv with a Ghost
# ---------------------------------------------------------------------------
def _env(predictor_factory, seed=3):
    from ai.gym_env import MnemosEnv
    env = MnemosEnv(tier=0)
    env.reset(seed=seed)
    if predictor_factory:
        env.fight.predictor = predictor_factory()
    return env


def test_env_mask_with_record_only_equals_counter_mask():
    from ai.gym_env import ACTIONS
    e1, e2 = _env(None), _env(lambda: GhostPredictor(record_only=True))
    strike = ACTIONS.index("strike")
    for _ in range(40):
        assert (e1.action_masks() == e2.action_masks()).all()
        _, _, t1, tr1, _ = e1.step(strike)
        _, _, t2, tr2, _ = e2.step(strike)
        assert (t1, tr1) == (t2, tr2)
        if t1 or tr1:
            break


def test_env_kairos_mask_with_ghost_depends_only_on_cooldown_and_min_turn():
    from ai.gym_env import A_KAIROS, ACTIONS
    env = _env(lambda: GhostPredictor(net=_net()))
    k = mnemos_cfg()["kairos"]
    for _ in range(30):
        f = env.fight
        cd = k["cooldown_phase2"] if f.mnemos.phase == 2 else k["cooldown"]
        ready = f.turn >= k["min_turn"] and f.turn - f.mnemos.last_kairos_turn >= cd
        assert bool(env.action_masks()[A_KAIROS]) == ready
        obs, _, term, trunc, _ = env.step(ACTIONS.index("strike"))
        assert obs.shape == env.observation_space.shape and (obs >= 0).all() and (obs <= 1).all()
        if term or trunc:
            break


def test_env_kairos_with_ghost_commits_the_ghosts_category_and_ghost_confidence():
    from ai.gym_env import A_KAIROS, ACTIONS
    env = _env(lambda: GhostPredictor(net=_net(bias_to="defend")), seed=5)
    for _ in range(40):
        if env.action_masks()[A_KAIROS]:
            f = env.fight
            intent = env._make_intent(A_KAIROS)
            assert intent["kind"] == "kairos" and intent["prediction"] == "defend"
            assert 0.9 < intent["confidence"] <= 1.0
            return
        _, _, term, trunc, _ = env.step(ACTIONS.index("strike"))
        if term or trunc:
            break
    pytest.skip("Kairos never became available in this episode")


def test_env_obs_contains_ghost_prediction():
    env = _env(lambda: GhostPredictor(net=_net(bias_to="heal")))
    obs = env._obs().tolist()
    pred = env.fight.predict_next("kairos")
    assert pred.best == "heal"
    probs = [pred.probs[t] for t in TAGS]
    assert any(all(abs(obs[i + j] - probs[j]) < 1e-5 for j in range(4)) and abs(obs[i + 4] - pred.confidence) < 1e-5
               for i in range(len(obs) - 4))


# ---------------------------------------------------------------------------
# hash-seed independence of habits
# ---------------------------------------------------------------------------
HABIT_CODE = """
import json
from engine.combat import Fight
from engine.mnemos import FixedPolicy
from engine.habits import measure_all
ids = ["flicker", "hold_fast", "rampart", "answer_in_kind", "shield_bash"]
f = Fight.quick("bastion", ids, policy=FixedPolicy(["strike"]), mnemos_hp=999)
f.start()
for _ in range(8):
    f.end_turn()
recs = [dict(r) for r in f.turn_log]
for r in recs:
    # every turn plays all five cards in the same order: every card ties for favorite, every pair ties
    r["cards"] = [{"id": i, "tag": "attack", "type": "strike", "cost": 1} for i in ids]
    r["available"] = list(ids)
out = measure_all(recs, [])
print(json.dumps({k: out[k] for k in ("favorite_card", "card_pair")}, sort_keys=True))
"""


def _habits(hash_seed):
    env = {**os.environ, "PYTHONHASHSEED": hash_seed}
    out = subprocess.run([sys.executable, "-c", HABIT_CODE], env=env, capture_output=True, text=True, cwd=ROOT)
    assert out.returncode == 0, out.stderr
    return out.stdout.strip()


def test_habit_ties_break_the_same_way_under_any_hash_seed():
    results = {s: _habits(s) for s in ("0", "1", "7", "99", "12345")}
    assert len(set(results.values())) == 1, results


def test_habit_tie_breaks_to_first_played_card():
    out = json.loads(_habits("5"))
    from engine.content import cards as _cards
    assert out["favorite_card"]["params"]["card"] == _cards()["flicker"].name
    assert out["card_pair"]["params"]["cardA"] == _cards()["flicker"].name
