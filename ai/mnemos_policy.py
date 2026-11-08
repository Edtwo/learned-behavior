"""NeuralPolicy: the trained network behind the same `choose_intent(fight)` interface as ScriptedPolicy.

The engine doesn't know (or care) whether a script or a network picks Mnemos's intent. This class:
  1. turns the fight into the SAME 223-number observation the network saw during training,
  2. asks the network for its most likely LEGAL intent (action masking, as in training),
  3. builds the intent dict exactly like the training env does (Kairos guess sampled from memory).

It reuses MnemosEnv's own observation/mask/intent code so training and play can never drift apart.
This is a FROZEN policy: it never learns during play. Between-round fine-tuning is CP4.
"""
from __future__ import annotations

import random

from ai.gym_env import ACTIONS, MnemosEnv

DEFAULT_MODEL = "models/mnemos_cp2.zip"

_MODEL_CACHE: dict[str, object] = {}


def load_model(path: str = DEFAULT_MODEL):
    """Load (once per process) a saved MaskablePPO model."""
    if path not in _MODEL_CACHE:
        import torch
        from sb3_contrib import MaskablePPO
        torch.set_num_threads(1)
        _MODEL_CACHE[path] = MaskablePPO.load(path, device="cpu")
    return _MODEL_CACHE[path]


class NeuralPolicy:
    def __init__(self, rng: random.Random, model=None, model_path: str = DEFAULT_MODEL,
                 deterministic: bool = True):
        """rng: seeded randomness for the Kairos guess (never the global random state).
        model: an already-loaded model (tests), else it is loaded from model_path."""
        self.model = model if model is not None else load_model(model_path)
        self.deterministic = deterministic
        self._view = MnemosEnv()            # used only for its _obs/action_masks/_make_intent helpers
        self._view.rng = rng
        self.last_action: int | None = None

    def choose_intent(self, fight) -> dict:
        v = self._view
        v.fight = fight
        obs = v._obs()                      # read BEFORE the Obscure scale is consumed (same order as training)
        mask = v.action_masks()
        action, _ = self.model.predict(obs, action_masks=mask, deterministic=self.deterministic)
        action = int(action)
        if not mask[action]:                # safety net for models that ignore masks (same fallback as MnemosEnv.step)
            action = ACTIONS.index("strike")
        self.last_action = action
        return v._make_intent(self.last_action)   # consumes memory.take_scale(), like every policy
