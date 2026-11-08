"""YOUR TURN - Challenge 02: turn the network's scores into Mnemos's intent probabilities (optional, ~20 min)

Background (learning/NOTES.md: "Neural network", "Policy", "Action masking", "Entropy"):
The trained Mnemos network does NOT output an intent directly. Its last layer outputs 11 raw scores
called LOGITS, one per intent (Strike, Crush, ..., Kairos, Recall). Bigger logit = "I like this more".
MaskablePPO then does exactly two things you will now write yourself:
  a) MASK: an illegal intent (Kairos on cooldown, Recall in phase 1) must get probability EXACTLY 0.
  b) SOFTMAX: turn the remaining logits into probabilities that add up to 1:
         p_i = exp(logit_i) / sum over LEGAL j of exp(logit_j)

Part 1  `masked_probabilities(logits, mask)`  -> list of 11 floats.
  1. Masked-out actions get exactly 0.0.  Legal ones are > 0 and all probabilities sum to 1.
  2. Adding the same number to every logit must not change the answer (softmax only cares about differences).
  3. It must not crash or return nan for huge logits like 1000. (Hint: subtract the biggest LEGAL logit
     before calling exp. Why does rule 2 make that allowed?)
  4. If no action is legal, raise ValueError.

Part 2  `entropy(probs)`  -> float.   Entropy = - sum of p * ln(p), skipping p == 0.
  It measures how UNSURE the policy is: 0 when it always picks one intent, ln(n) when it picks n intents
  equally. PPO adds a small entropy bonus (ent_coef=0.01 in ai/train_boss.py) so Mnemos keeps exploring.

Then think about it (answer in your own words in NOTES.md):
  - Why is masking (probability 0) better than giving illegal intents a -1 reward and letting PPO learn?
  - The trained Mnemos's entropy goes DOWN during training. What does that tell you about it?

Run the test:   .\\.venv\\Scripts\\python.exe -m pytest learning/challenges -q
(It is skipped until you replace the NotImplementedError lines.)
Use only `math` (no numpy/torch): the point is to see every step.
"""
import math  # noqa: F401  (you will need it)


def masked_probabilities(logits: list[float], mask: list[bool]) -> list[float]:
    """Masked softmax: probabilities for each intent, 0 for illegal ones."""
    # TODO: your code here (delete the next line when you start)
    raise NotImplementedError("Challenge 02 not attempted yet")


def entropy(probs: list[float]) -> float:
    """How unsure the policy is (natural log). 0 = certain."""
    # TODO: your code here (delete the next line when you start)
    raise NotImplementedError("Challenge 02 not attempted yet")
