"""Fog in the Hollow (Obscure) must be TRUE against the neural wolf too (decision A-002).

The card says: "Next turn, the Wolf is too unsure of you to Pounce (its confidence is halved)."
The scripted wolf obeys through its confidence bar. The network has no bar, so the rule is enforced by its
action mask, and the confidence it SEES is the dimmed one (a defined hook, never hidden sabotage).
"""
import numpy as np

from ai.gym_env import A_KAIROS, MnemosEnv


def _env_with_pounce_allowed(seed_from=0):
    """An env paused at a decision where the Pounce is legal (turn 3+, the counter has data)."""
    env = MnemosEnv(tier=0, opponents=["greedy"], classes=["trickster"])
    for seed in range(seed_from, seed_from + 50):
        env.reset(seed=seed)
        for _ in range(6):
            if env.action_masks()[A_KAIROS]:
                return env
            _, _, term, trunc, _ = env.step(0)           # Claw
            if term or trunc:
                break
    raise AssertionError("no decision with a legal Pounce found")


def test_peek_scale_does_not_consume():
    env = _env_with_pounce_allowed()
    mem = env.fight.memory
    mem.scale_next(0.5)
    assert mem.peek_scale() == 0.5 and mem.peek_scale() == 0.5
    assert mem.take_scale() == 0.5 and mem.peek_scale() == 1.0


def test_pending_fog_masks_the_pounce_for_exactly_one_decision():
    env = _env_with_pounce_allowed()
    assert env.action_masks()[A_KAIROS]
    env.fight.memory.scale_next(0.5)                     # what the card does
    assert not env.action_masks()[A_KAIROS]              # too unsure to Pounce
    assert env.action_masks().sum() >= 9                 # everything else is still allowed
    env.step(0)                                          # the decision is made; the fog is used up
    assert env.fight.memory.peek_scale() == 1.0


def test_the_network_sees_the_dimmed_confidence():
    env = _env_with_pounce_allowed()
    clear = env._obs()
    env.fight.memory.scale_next(0.5)
    fogged = env._obs()
    changed = np.flatnonzero(clear != fogged)
    assert len(changed) == 1                             # only the confidence number changes
    assert fogged[changed[0]] == np.float32(clear[changed[0]] * 0.5)


def test_forcing_a_fogged_pounce_falls_back_to_a_legal_intent():
    env = _env_with_pounce_allowed()
    env.fight.memory.scale_next(0.5)
    _, _, _, _, info = env.step(A_KAIROS)
    assert info["illegal_action"] is True
    assert env.fight.mnemos.intent_history[-1] == "strike"      # the intent that was actually committed
