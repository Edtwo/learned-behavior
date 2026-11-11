"""The Ghost without PyTorch: load, predict AND fine-tune (study the player) in plain NumPy.

Why this exists: the web build runs the game in a browser through Pyodide, where PyTorch is not available.
Predicting was already NumPy (ai/ghost.py, numpy_forward). This file adds the part that is usually hidden
inside PyTorch: TRAINING. It is backpropagation and the Adam optimizer written out by hand, one line per idea:

  forward pass   x -> Linear -> ReLU -> Dropout -> Linear -> ReLU -> Dropout -> Linear -> 4 scores
  loss           cross-entropy between softmax(scores) and the category the player really chose
  backward pass  the chain rule, layer by layer from the output back to the input, giving dLoss/dW and dLoss/db
  Adam step      move each weight a little against its gradient, scaled by running averages of the gradient
                 (momentum) and of its square (so every weight gets a sensible step size)

tests/test_ghost_numpy.py checks it against PyTorch: with dropout off, the two give the same weights after
10 study steps (up to float32 rounding). Explained in learning/NOTES.md (concept 39).
"""
from __future__ import annotations

import json

import numpy as np

Layers = list[tuple[np.ndarray, np.ndarray]]      # [(W, b), ...]; W has shape (inputs, outputs)


# ---------------------------------------------------------------------------
# Saving and loading (.npz: just named NumPy arrays, readable in the browser)
# ---------------------------------------------------------------------------
def export_ghost_npz(layers: Layers, meta: dict, path: str) -> None:
    arrays = {f"W{i}": W.astype(np.float32) for i, (W, _) in enumerate(layers)}
    arrays |= {f"b{i}": b.astype(np.float32) for i, (_, b) in enumerate(layers)}
    arrays["meta"] = np.array(json.dumps(meta))
    np.savez(path, **arrays)


def load_ghost_npz(path: str) -> tuple[Layers, dict]:
    d = np.load(path)
    n = sum(1 for k in d.files if k.startswith("W"))
    layers = [(d[f"W{i}"].astype(np.float32), d[f"b{i}"].astype(np.float32)) for i in range(n)]
    return layers, json.loads(str(d["meta"]))


# ---------------------------------------------------------------------------
# Training by hand
# ---------------------------------------------------------------------------
def _forward_train(layers: Layers, X: np.ndarray, dropout: float, rng: np.random.Generator):
    """Forward pass that REMEMBERS what backprop needs: each layer's input, its pre-ReLU value z,
    and the dropout mask that was used."""
    cache = []
    h = X
    for i, (W, b) in enumerate(layers):
        z = h @ W + b
        if i == len(layers) - 1:                     # output layer: raw scores, no ReLU
            cache.append((h, z, None))
            return z, cache
        a = np.maximum(z, 0.0)                       # ReLU
        if dropout > 0:
            # "inverted" dropout, like PyTorch: zero 10% of neurons and scale the rest up so the average stays the same
            mask = (rng.random(a.shape) >= dropout).astype(np.float32) / (1.0 - dropout)
        else:
            mask = None
        cache.append((h, z, mask))
        h = a * mask if mask is not None else a
    raise ValueError("network has no layers")


def _softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def loss_and_grads(layers: Layers, X: np.ndarray, y: np.ndarray, dropout: float = 0.0,
                   rng: np.random.Generator | None = None) -> tuple[float, list[tuple[np.ndarray, np.ndarray]]]:
    """Cross-entropy loss and its gradient for every weight and bias (backpropagation)."""
    rng = rng if rng is not None else np.random.default_rng(0)
    scores, cache = _forward_train(layers, X, dropout, rng)
    probs = _softmax(scores)
    n = X.shape[0]
    loss = float(-np.log(probs[np.arange(n), y] + 1e-12).mean())
    # d(loss)/d(scores) for softmax + cross-entropy is simply (probabilities - one_hot) / batch size
    dz = probs.copy()
    dz[np.arange(n), y] -= 1.0
    dz /= n
    grads: list = [None] * len(layers)
    for i in range(len(layers) - 1, -1, -1):
        h_in, z, _ = cache[i]
        W, _ = layers[i]
        grads[i] = (h_in.T @ dz, dz.sum(axis=0))     # dLoss/dW, dLoss/db
        if i == 0:
            break
        dh = dz @ W.T                                # gradient flowing back into the previous layer's output
        _, z_prev, mask_prev = cache[i - 1]
        if mask_prev is not None:
            dh = dh * mask_prev                      # through dropout: only neurons that were kept
        dz = dh * (z_prev > 0)                       # through ReLU: gradient passes only where z > 0
    return loss, grads


def fine_tune_numpy(base: Layers, X: np.ndarray, y: np.ndarray, steps: int = 10, lr: float = 1e-3, seed: int = 0,
                    weight_decay: float = 1e-3, dropout: float = 0.1) -> Layers:
    """Copy the pretrained Ghost and take `steps` Adam steps on this player's turns.
    Mirrors ai/ghost.py fine_tune (PyTorch Adam with L2 weight decay, betas 0.9/0.999, eps 1e-8)."""
    b1, b2, eps = 0.9, 0.999, 1e-8
    params = [(W.astype(np.float32).copy(), b.astype(np.float32).copy()) for W, b in base]
    m = [(np.zeros_like(W), np.zeros_like(b)) for W, b in params]
    v = [(np.zeros_like(W), np.zeros_like(b)) for W, b in params]
    rng = np.random.default_rng(seed)
    X = np.asarray(X, dtype=np.float32)
    y = np.asarray(y, dtype=np.int64)
    for t in range(1, steps + 1):
        _, grads = loss_and_grads(params, X, y, dropout, rng)
        new_params, new_m, new_v = [], [], []
        for (W, b), (gW, gb), (mW, mb), (vW, vb) in zip(params, grads, m, v):
            out = []
            for p, g, mp, vp in ((W, gW, mW, vW), (b, gb, mb, vb)):
                g = g + weight_decay * p                     # PyTorch Adam's weight_decay = L2 added to the gradient
                mp = b1 * mp + (1 - b1) * g                  # momentum: running average of the gradient
                vp = b2 * vp + (1 - b2) * g * g              # running average of the squared gradient
                m_hat = mp / (1 - b1 ** t)                   # bias correction (both start at 0)
                v_hat = vp / (1 - b2 ** t)
                p = p - lr * m_hat / (np.sqrt(v_hat) + eps)
                out.append((p.astype(np.float32), mp, vp))
            (W2, mW2, vW2), (b2_, mb2, vb2) = out
            new_params.append((W2, b2_))
            new_m.append((mW2, mb2))
            new_v.append((vW2, vb2))
        params, m, v = new_params, new_m, new_v
    return params
