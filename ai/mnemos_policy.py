"""NeuralPolicy: the trained network behind the same `choose_intent(fight)` interface as ScriptedPolicy.

The engine doesn't know (or care) whether a script or a network picks Mnemos's intent. This class:
  1. turns the fight into the SAME 223-number observation the network saw during training,
  2. runs the network's POLICY head in plain NumPy (no PyTorch needed: that's what lets it run in a
     browser or on a phone later) and applies the action mask,
  3. picks an intent: the single best one (deterministic, used for evaluation), or SAMPLED from the
     network's probabilities with a seeded random generator ("a little random", used when people play,
     so Greymaw can't be memorized),
  4. builds the intent dict exactly like the training env does (Kairos guess sampled from the predictor).

It reuses the training env's own observation/mask/intent code (ai/boss_view.py, no Gymnasium) so training
and play can never drift apart, and so it runs in a browser.
"""
from __future__ import annotations

import random

import numpy as np

from ai.boss_view import ACTIONS, BossView

# The CP4 wolf (promoted 2026-11-11, decision A-006). It was trained WITH the Ghost, so play it with
# --player-model ghost. models/mnemos_cp2.zip is kept for comparison.
# Draw pile (A-015, 2026-11-15): the observation changed, so the wolf was retrained (weights carried over from CP4 by
# weight surgery, ai/train_boss.py transplant). mnemos_cp4.zip expects the old 223-number observation and no longer runs.
DEFAULT_MODEL = "models/mnemos_v2.zip"      # A-054 classes v2 (94 inputs); mnemos_draw.zip = the pre-v2 wolf

_MODEL_CACHE: dict[str, object] = {}


def load_model(path: str = DEFAULT_MODEL):
    """Load (once per process) a saved MaskablePPO model (needs PyTorch)."""
    if path not in _MODEL_CACHE:
        import torch
        from sb3_contrib import MaskablePPO
        torch.set_num_threads(1)
        _MODEL_CACHE[path] = MaskablePPO.load(path, device="cpu")
    return _MODEL_CACHE[path]


# ---------------------------------------------------------------------------
# The policy network in NumPy
# ---------------------------------------------------------------------------
def numpy_policy(model) -> dict:
    """Copy the POLICY half of a trained MaskablePPO network into NumPy arrays.

    The sb3 'MlpPolicy' policy is: observation -> Linear(223, 64) -> tanh -> Linear(64, 64) -> tanh
    -> Linear(64, 11) = one score ("logit") per intent. (The VALUE half is only needed for training.)"""
    import torch.nn as nn
    hidden = [(m.weight.detach().numpy().T.copy(), m.bias.detach().numpy().copy())
              for m in model.policy.mlp_extractor.policy_net if isinstance(m, nn.Linear)]
    out = model.policy.action_net
    return {"hidden": hidden, "out": (out.weight.detach().numpy().T.copy(), out.bias.detach().numpy().copy())}


def export_numpy(model, path: str) -> None:
    """Save the policy as a plain .npz file that can be loaded with NumPy alone (browser / phone build)."""
    pol = numpy_policy(model)
    arrays = {f"W{i}": W for i, (W, _) in enumerate(pol["hidden"])}
    arrays |= {f"b{i}": b for i, (_, b) in enumerate(pol["hidden"])}
    arrays |= {"W_out": pol["out"][0], "b_out": pol["out"][1], "actions": np.array(ACTIONS)}
    np.savez(path, **arrays)


def load_numpy_policy(path: str) -> dict:
    d = np.load(path)
    n = sum(1 for k in d.files if k.startswith("W") and k != "W_out")
    return {"hidden": [(d[f"W{i}"], d[f"b{i}"]) for i in range(n)], "out": (d["W_out"], d["b_out"])}


def policy_logits(pol: dict, obs: np.ndarray) -> np.ndarray:
    """Forward pass: tanh hidden layers, then one score per intent."""
    h = np.asarray(obs, dtype=np.float32)
    for W, b in pol["hidden"]:
        h = np.tanh(h @ W + b)
    W, b = pol["out"]
    return h @ W + b


def masked_probs(logits: np.ndarray, mask: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    """Softmax over the LEGAL intents only (illegal ones get probability exactly 0).
    temperature < 1 = more decisive (closer to always the best move), > 1 = more random."""
    z = np.where(mask, logits / max(temperature, 1e-6), -np.inf)
    z = z - z[mask].max()
    e = np.where(mask, np.exp(z), 0.0)
    return e / e.sum()


class NeuralPolicy:
    def __init__(self, rng: random.Random, model=None, model_path: str = DEFAULT_MODEL,
                 deterministic: bool = True, temperature: float = 1.0, numpy_path: str | None = None):
        """rng: seeded randomness for sampling and the Kairos guess (never the global random state).
        model: an already-loaded model (tests), else loaded from model_path. numpy_path: load an exported
        .npz instead (no PyTorch at all). deterministic=True: always the best legal intent (evaluation);
        False: sample from the network's probabilities ("a little random", for human play)."""
        self.model = None
        if numpy_path is not None:
            self.pol = load_numpy_policy(numpy_path)
        else:
            m = model if model is not None else load_model(model_path)
            if hasattr(m, "policy"):
                self.pol = numpy_policy(m)
            else:                           # a stand-in with only .predict() (used by tests): call it directly
                self.pol, self.model = None, m
        self.deterministic = deterministic
        self.temperature = temperature
        self.rng = rng
        self._view = BossView()             # the same _obs/action_masks/_make_intent code as training
        self._view.rng = rng
        self.last_action: int | None = None
        self.last_probs: np.ndarray | None = None

    def choose_intent(self, fight) -> dict:
        v = self._view
        v.fight = fight
        obs = v._obs()                      # read BEFORE the Obscure scale is consumed (same order as training)
        mask = v.action_masks()
        if self.pol is None:
            action, _ = self.model.predict(obs, action_masks=mask, deterministic=self.deterministic)
            action = int(action)
            if not mask[action]:
                action = ACTIONS.index("strike")
            self.last_action, self.last_probs = action, None
            return v._make_intent(action)
        probs = masked_probs(policy_logits(self.pol, obs), mask, self.temperature)
        if self.deterministic:
            action = int(np.argmax(probs))
        else:
            legal = np.flatnonzero(mask)
            action = int(self.rng.choices(legal.tolist(), weights=probs[legal].tolist())[0])
        if not mask[action]:                # safety net (cannot happen with masked_probs, kept for clarity)
            action = ACTIONS.index("strike")
        self.last_action, self.last_probs = action, probs
        return v._make_intent(self.last_action)   # consumes memory.take_scale(), like every policy
