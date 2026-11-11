"""Eval check: NumPy policy vs PyTorch predict on MnemosEnv decisions (read-only, no model changes)."""
import numpy as np
from ai.gym_env import MnemosEnv
from ai.mnemos_policy import load_model, numpy_policy, policy_logits, masked_probs

model = load_model("models/mnemos_cp4.zip")
pol = numpy_policy(model)
env = MnemosEnv(fights_per_episode=3, player_model="ghost")
match = total = 0
for ep in range(30):
    obs, _ = env.reset(seed=777000 + ep)
    done = False
    while not done:
        mask = env.action_masks()
        a_np = int(np.argmax(masked_probs(policy_logits(pol, obs), mask)))
        a_pt, _ = model.predict(obs, action_masks=mask, deterministic=True)
        total += 1
        match += a_np == int(a_pt)
        obs, r, term, trunc, _ = env.step(int(a_pt))
        done = term or trunc
print(f"matches {match}/{total}")
