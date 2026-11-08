# Learning Notes — Neural Networks & Reinforcement Learning

Evidence for the ISP rubric: **"Neural network understanding."**
Each entry: the concept, a plain-words explanation using *Learned Behavior* as the example, and where it appears in the code. Updated every session.

| # | Concept | First met | Where in the code |
|---|---|---|---|
| 1 | Policy | 2026-11-07 (Phase C) | `engine/mnemos.py` (`ScriptedPolicy`, `FixedPolicy`) |
| 2 | Prediction + confidence (a non-neural baseline model) | 2026-11-07 (Phase C) | `engine/memory.py` (`Memory.predict`) |

---

## 1. Policy

A **policy** is the rule an agent uses to pick an action from what it sees. For Mnemos, "what it sees" is the fight (HP, statuses, what you did before) and "the action" is which intent to show: Strike, Ward, Kairos and so on. Right now Mnemos's policy is *hand-written*: a few if-statements (use Kairos if confident enough) plus weighted dice (Strike 22, Crush 15...). In Checkpoint 2 the policy becomes a **neural network**: a function with thousands of adjustable numbers that takes the fight state in and gives back a probability for each intent. Reinforcement learning (PPO) is the process of adjusting those numbers so that intents leading to wins become more likely. The important design trick is that both versions have the **same interface**, `choose_intent(fight)`, so the game can't tell whether a hand-written script or a trained network is behind it. That is why `FixedPolicy` (used in tests) and `ScriptedPolicy` can be swapped freely.

**In the code:** `engine/mnemos.py`, where `ScriptedPolicy.choose_intent` is the CP1 policy. `engine/combat.py` calls `self.policy.choose_intent(self)` at the start of every player turn.

## 2. Prediction and confidence (baseline model)

Before building the Ghost network, Mnemos predicts your next move with a **frequency counter**: "in situations like this (same intent type and HP band), what did the player do most often?" The share of the most common answer is its **confidence**. If you healed in 4 of your last 5 low-HP turns, it predicts "heal" with confidence 0.8. When there isn't enough data for the exact situation, it *backs off* to a broader one (just the HP band, then all turns) and lowers its confidence, because the evidence is less specific. This is a **baseline**: a simple model the neural network has to beat. In CP3, if the Ghost can't predict better than this counter, it isn't learning anything useful, so this gives you a fair yardstick for your results.

**In the code:** `engine/memory.py` (`Memory.predict`, `Prediction.confidence`). Kairos only fires when confidence ≥ 0.55 (`engine/data/mnemos.json`). Per-fight accuracy is logged in `engine/run.py` (`fight_accuracies`).

---

## Session log

### 2026-11-07 — Project setup, design, text prototype
- Set up the repo, `CLAUDE.md`, virtual environment and dependencies.
- Wrote and approved `design/GDD.md`.
- Built the headless engine, scripted Mnemos, the run loop, six bots, the batch simulator and the terminal player.
- Concepts: **policy**, **prediction/confidence (baseline model)**. Next up in Phase E: **observation, action, reward**.
