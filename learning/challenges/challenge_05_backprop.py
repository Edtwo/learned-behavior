"""YOUR TURN — Challenge 05: write the backward pass of a tiny network (optional, about 30-40 minutes).

Background: learning/NOTES.md concept 39, and ai/ghost_numpy.py (the real version; try it yourself first!).

The network:   x  --(W1, b1)-->  z1  --ReLU-->  a1  --(W2, b2)-->  scores  --softmax-->  probabilities
Loss: cross-entropy, averaged over the batch:  loss = -mean( log( probabilities[i, y[i]] ) )

Your job: given the forward values, return the GRADIENT of the loss for each parameter:
    {"W2": dW2, "b2": db2, "W1": dW1, "b1": db1}     (each the same shape as the parameter)

The three facts you need (all in concept 39):
  1. softmax + cross-entropy:   d_scores = (probabilities - one_hot(y)) / batch_size
  2. a Linear layer  out = h @ W + b:   dW = h.T @ d_out,   db = d_out summed over the batch,   d_h = d_out @ W.T
  3. ReLU:   d_z1 = d_a1 * (z1 > 0)

Rules (test_challenge_05.py checks them):
  - NumPy only (no PyTorch). Shapes: x (n, d_in), W1 (d_in, h), W2 (h, 4), y (n,) integers 0..3.
  - The test compares your gradients with numerical ones ("finite differences": nudge one weight a tiny bit
    and see how much the loss changes). That is how people checked backprop before autograd existed.

Then think about it (answer in NOTES.md):
  - Why does the gradient stop at neurons where z1 <= 0? What happens if a neuron is NEVER active ("dead ReLU")?
  - The finite-difference check needs 2 forward passes PER WEIGHT. The Ghost has about 38,000 weights. Why is
    backprop (one backward pass for all of them) such a big deal?

Run the test:   python -m pytest learning/challenges -q     (from the repo, with the .venv active)
(It is skipped until you replace the NotImplementedError.)
"""
import numpy as np


def forward(x, W1, b1, W2, b2):
    """Given: returns everything the backward pass needs."""
    z1 = x @ W1 + b1
    a1 = np.maximum(z1, 0.0)
    scores = a1 @ W2 + b2
    s = scores - scores.max(axis=1, keepdims=True)
    probs = np.exp(s) / np.exp(s).sum(axis=1, keepdims=True)
    return {"z1": z1, "a1": a1, "scores": scores, "probs": probs}


def loss(x, y, W1, b1, W2, b2) -> float:
    p = forward(x, W1, b1, W2, b2)["probs"]
    return float(-np.log(p[np.arange(len(y)), y] + 1e-12).mean())


def backward(x, y, W1, b1, W2, b2) -> dict:
    """Return {"W2": dW2, "b2": db2, "W1": dW1, "b1": db1}."""
    f = forward(x, W1, b1, W2, b2)
    # TODO: your code here (delete the next line when you start)
    raise NotImplementedError("Challenge 05 not attempted yet")
