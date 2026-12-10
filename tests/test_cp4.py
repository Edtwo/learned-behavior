"""CP4: multi-fight training episodes, the Ghost studying between fights, NumPy boss inference and sampling."""
import random

import numpy as np
import pytest

from ai.gym_env import A_KAIROS, MnemosEnv
from ai.mnemos_policy import (NeuralPolicy, export_numpy, load_model, load_numpy_policy, masked_probs,
                              numpy_policy, policy_logits)
from engine.run import Run
from sim.bots import BOTS
from sim.run import make_predictor


def _play(env, seed, pick=None):
    rng = np.random.default_rng(seed)
    obs, info = env.reset(seed=seed)
    fights, rewards = [], []
    while True:
        mask = env.action_masks()
        a = pick(obs, mask) if pick else int(rng.choice(np.flatnonzero(mask)))
        obs, r, term, trunc, info = env.step(a)
        rewards.append(r)
        assert env.observation_space.contains(obs)
        if "fight_done" in info:
            fights.append(info["fight_done"])
        if term or trunc:
            return fights, rewards, info


# --- multi-fight episodes -------------------------------------------------------
def test_one_fight_per_episode_is_still_the_default():
    fights, rewards, _ = _play(MnemosEnv(), 3)
    assert len(fights) == 1 and rewards[-1] in (1.0, -1.0, 0.0)


def test_episode_has_up_to_k_fights_and_ends_when_player_dies():
    env = MnemosEnv(tier=0, opponents=["healer"], fights_per_episode=3)
    for seed in range(10):
        fights, rewards, _ = _play(env, seed)
        assert 1 <= len(fights) <= 3
        assert [f["fight_index"] for f in fights] == list(range(len(fights)))
        # every fight except possibly the last was WON by the player (otherwise the episode would have ended)
        assert all(f["result"] == "win" for f in fights[:-1])
        assert sum(1 for r in rewards if r != 0) == len(fights)      # one +-1 per finished fight


def test_rounds_increase_and_memory_carries_over():
    env = MnemosEnv(tier=0, opponents=["turtle"], fights_per_episode=3)
    env.reset(seed=1)
    seen = []
    while True:
        mem = len(env.memory.records)
        _, _, term, trunc, info = env.step(int(np.flatnonzero(env.action_masks())[0]))
        if "fight_done" in info:
            seen.append((info["fight_done"]["round"], mem))
        if term or trunc:
            break
    rounds = [r for r, _ in seen]
    assert rounds == sorted(rounds) and len(set(rounds)) == len(rounds)
    assert all(b >= a for (_, a), (_, b) in zip(seen, seen[1:]))   # memory never resets inside an episode


def test_ghost_studies_only_in_adaptive_mode():
    adaptive = MnemosEnv(tier=0, opponents=["healer"], fights_per_episode=3, player_model="ghost", study=True)
    frozen = MnemosEnv(tier=0, opponents=["healer"], fights_per_episode=3, player_model="ghost", study=False)
    for env in (adaptive, frozen):
        for seed in range(6):
            fights, _, _ = _play(env, seed)
            if len(fights) > 1:
                break
        assert len(fights) > 1
    assert adaptive.predictor.net is not adaptive.predictor.base     # it studied: a fine-tuned copy
    assert frozen.predictor.net is frozen.predictor.base             # never studied


def test_multi_fight_episodes_are_deterministic():
    env = MnemosEnv(tier=1, fights_per_episode=3, player_model="ghost")
    assert _play(env, 11)[:2] == _play(env, 11)[:2]


# --- NumPy inference and sampling -----------------------------------------------
@pytest.fixture(scope="module")
def cp2():
    return load_model("models/mnemos_v2.zip")   # classes v2 (A-054): the current-shape wolf


def test_numpy_policy_matches_pytorch(cp2):
    pol = numpy_policy(cp2)
    env = MnemosEnv()
    for seed in range(15):
        obs, _ = env.reset(seed=seed)
        mask = env.action_masks()
        a_torch, _ = cp2.predict(obs, action_masks=mask, deterministic=True)
        assert int(a_torch) == int(np.argmax(masked_probs(policy_logits(pol, obs), mask)))


def test_masked_probs_never_picks_illegal():
    logits = np.array([5.0, 1.0, 9.0, 0.0])
    mask = np.array([True, True, False, True])
    p = masked_probs(logits, mask)
    assert p[2] == 0.0 and abs(p.sum() - 1) < 1e-9
    assert masked_probs(logits, mask, temperature=0.05).argmax() == 0     # low temperature: nearly greedy


def test_export_roundtrip_needs_no_pytorch(cp2, tmp_path):
    path = tmp_path / "boss.npz"
    export_numpy(cp2, str(path))
    a, b = numpy_policy(cp2), load_numpy_policy(str(path))
    x = np.random.default_rng(0).random((5, cp2.observation_space.shape[0]), dtype=np.float32)   # 87 since A-015
    assert np.allclose(policy_logits(a, x), policy_logits(b, x))


def _run(seed, deterministic, model):
    r = Run("bastion", seed=seed, policy_factory=lambda rng: NeuralPolicy(rng, model=model, deterministic=deterministic))
    bot = BOTS["healer"](random.Random(seed))
    while not r.over:
        r.step(bot.act(r))
    return r.summary()


def test_sampled_play_is_reproducible_but_differs_from_greedy(cp2):
    s1, s2 = _run(5, False, cp2), _run(5, False, cp2)
    assert s1 == s2                                   # seeded: same seed, same game
    assert any(_run(s, False, cp2) != _run(s, True, cp2) for s in range(5, 9))


def test_frozen_ghost_predictor_option():
    g = make_predictor("ghost-frozen", 0)
    assert g is not None and not g.adapt_enabled
    assert make_predictor("ghost", 0).adapt_enabled
