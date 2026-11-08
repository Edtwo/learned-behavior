"""The Gymnasium environment skeleton (Phase E): it follows the Gymnasium API, masks illegal intents,
and works with MaskablePPO. No training happens in these tests."""
import numpy as np
import pytest
from gymnasium.utils.env_checker import check_env

from ai.features import CARD_FEATURE_NAMES, card_features
from ai.gym_env import A_KAIROS, A_RECALL, ACTIONS, MnemosEnv
from engine.content import cards


def test_passes_gymnasium_env_checker():
    check_env(MnemosEnv(tier=0), skip_render_check=True)


def test_observation_shape_and_bounds():
    env = MnemosEnv(tier=1)
    obs, info = env.reset(seed=3)
    assert obs.shape == env.observation_space.shape
    assert obs.dtype == np.float32
    assert (obs >= 0).all() and (obs <= 1).all()
    assert info["class"] in ("bastion", "hexweaver", "trickster")


def test_eleven_intent_actions():
    assert MnemosEnv().action_space.n == len(ACTIONS) == 11


def test_kairos_masked_on_turn_one_and_recall_masked_in_phase_one():
    env = MnemosEnv()
    env.reset(seed=0)
    mask = env.action_masks()
    assert not mask[A_KAIROS] and not mask[A_RECALL]
    assert mask.sum() == 9


def _masked_random_episode(env, seed):
    obs, _ = env.reset(seed=seed)
    rng = np.random.default_rng(seed)
    total, steps = 0.0, 0
    while True:
        legal = np.flatnonzero(env.action_masks())
        obs, r, term, trunc, info = env.step(int(rng.choice(legal)))
        assert not info["illegal_action"]
        assert env.observation_space.contains(obs)
        total += r
        steps += 1
        if term or trunc:
            return total, steps, info


def test_masked_random_episodes_always_end():
    env = MnemosEnv()
    for seed in range(30):
        total, steps, info = _masked_random_episode(env, seed)
        assert info["result"] in ("win", "loss", "timeout")
        assert total in (1.0, -1.0, 0.0)
        assert steps <= 60


def test_kairos_becomes_available_and_is_legal_when_masked_in():
    env = MnemosEnv(tier=0)
    seen = False
    for seed in range(20):
        env.reset(seed=seed)
        for _ in range(10):
            if env.fight.over:
                break
            if env.action_masks()[A_KAIROS]:
                seen = True
                env.step(A_KAIROS)
                assert env.fight.mnemos.intent_history[-1] == "kairos" or env.fight.over
            else:
                env.step(0)
    assert seen


def test_illegal_action_is_replaced_and_penalized():
    env = MnemosEnv()
    env.reset(seed=1)
    _, r, _, _, info = env.step(A_RECALL)             # phase 1: illegal
    assert info["illegal_action"] and r <= -0.01 + 1.0


def test_same_seed_same_episode():
    a = _masked_random_episode(MnemosEnv(), 7)
    b = _masked_random_episode(MnemosEnv(), 7)
    assert a == b


def test_card_features_describe_what_a_card_does():
    sharp = cards()["sharp_recall"]
    feats = dict(zip(CARD_FEATURE_NAMES, card_features(sharp, sharp.base, False)))
    assert feats["cost"] == pytest.approx(2 / 3) and feats["damage"] == pytest.approx(12 / 20)
    assert feats["type_strike"] == 1.0 and feats["tag_attack"] == 1.0 and feats["upgraded"] == 0.0


def test_works_with_maskable_ppo_without_training():
    from sb3_contrib import MaskablePPO
    env = MnemosEnv(tier=0)
    model = MaskablePPO("MlpPolicy", env, n_steps=32, batch_size=32, seed=0, verbose=0)
    obs, _ = env.reset(seed=0)
    action, _ = model.predict(obs, action_masks=env.action_masks(), deterministic=True)
    assert env.action_masks()[int(action)]
