# Learning Notes — Neural Networks & Reinforcement Learning

Evidence for the ISP rubric: **"Neural network understanding."**
Each entry: the concept, a plain-words explanation using *Learned Behavior* as the example, and where it appears in the code. Updated every session.

| # | Concept | First met | Where in the code |
|---|---|---|---|
| 1 | Policy | 2026-11-07 (Phase C) | `engine/mnemos.py` (`ScriptedPolicy`, `FixedPolicy`) |
| 2 | Prediction + confidence (a non-neural baseline model) | 2026-11-07 (Phase C) | `engine/memory.py` (`Memory.predict`) |
| 3 | Observation | 2026-11-08 (Phase E) | `ai/gym_env.py` (`MnemosEnv._obs`), `ai/features.py` |
| 4 | Action | 2026-11-08 (Phase E) | `ai/gym_env.py` (`ACTIONS`, `step`) |
| 5 | Reward | 2026-11-08 (Phase E) | `ai/gym_env.py` (`step`, `reward_shaping`) |
| 6 | Episode | 2026-11-08 (Phase E) | `ai/gym_env.py` (`reset`) |
| 7 | Action masking | 2026-11-08 (Phase E) | `ai/gym_env.py` (`action_masks`) |
| 8 | Features (vs IDs) | 2026-11-08 (Phase E) | `ai/features.py` (`card_features`) |

---

## 1. Policy

A **policy** is the rule an agent uses to pick an action from what it sees. For Mnemos, "what it sees" is the fight (HP, statuses, what you did before) and "the action" is which intent to show: Strike, Ward, Kairos and so on. Right now Mnemos's policy is *hand-written*: a few if-statements (use Kairos if confident enough) plus weighted dice (Strike 22, Crush 15...). In Checkpoint 2 the policy becomes a **neural network**: a function with thousands of adjustable numbers that takes the fight state in and gives back a probability for each intent. Reinforcement learning (PPO) is the process of adjusting those numbers so that intents leading to wins become more likely. The important design trick is that both versions have the **same interface**, `choose_intent(fight)`, so the game can't tell whether a hand-written script or a trained network is behind it. That is why `FixedPolicy` (used in tests) and `ScriptedPolicy` can be swapped freely.

**In the code:** `engine/mnemos.py`, where `ScriptedPolicy.choose_intent` is the CP1 policy. `engine/combat.py` calls `self.policy.choose_intent(self)` at the start of every player turn.

## 2. Prediction and confidence (baseline model)

Before building the Ghost network, Mnemos predicts your next move with a **frequency counter**: "in situations like this (same intent type and HP band), what did the player do most often?" The share of the most common answer is its **confidence**. If you healed in 4 of your last 5 low-HP turns, it predicts "heal" with confidence 0.8. When there isn't enough data for the exact situation, it *backs off* to a broader one (just the HP band, then all turns) and lowers its confidence, because the evidence is less specific. This is a **baseline**: a simple model the neural network has to beat. In CP3, if the Ghost can't predict better than this counter, it isn't learning anything useful, so this gives you a fair yardstick for your results.

**In the code:** `engine/memory.py` (`Memory.predict`, `Prediction.confidence`). Kairos only fires when confidence ≥ 0.55 (`engine/data/mnemos.json`). Per-fight accuracy is logged in `engine/run.py` (`fight_accuracies`).

## 3. Observation

An **observation** is everything the agent is allowed to "see" at the moment it decides, written as a list of numbers. When Mnemos picks its intent, its observation is 223 numbers. It includes:
- your HP, Block, energy and statuses
- your class (as three 0/1 switches)
- each of your equipped cards, described by what it does
- its own HP, statuses and phase
- the turn, round and tier
- what its memory predicts you'll do, and how sure it is

Every number is scaled to between 0 and 1, because networks learn faster when all inputs are a similar size. What we *leave out* matters just as much: Mnemos can't see which card you're about to play, because a human boss couldn't either. If the observation is missing something important (for example, how much Block you have), the network can never learn to use it, however long it trains.

**In the code:** `ai/gym_env.py` (`MnemosEnv._obs`, `observation_space`).

## 4. Action

An **action** is one choice the agent makes. Mnemos has **11 possible actions**, one per intent: Strike, Crush, Barrage, Ward, Guarded Strike, Gather, Unravel, Drain, Blight, Kairos, Recall. Each time it's Mnemos's turn to commit, the network outputs a probability for each of the 11 and one is picked. Kairos is the interesting one. The network decides *whether to gamble*, but *what it guesses* comes from its memory (later, from the Ghost). This split is a design decision: it means the network has to learn *when* a read is reliable enough to bet on, which is exactly the "learns when to gamble" idea from the design.

**In the code:** `ai/gym_env.py` (`ACTIONS`, `step`, `_make_intent`).

## 5. Reward

A **reward** is the score the environment hands back after each action. It's the *only* thing that tells the agent what "good" means. Right now Mnemos gets **+1 for winning a fight, −1 for losing, and 0 otherwise**. The network never sees the rules of the game; it just notices which choices tend to come before +1 and which before −1, and slowly shifts its probabilities toward the winners. A reward that only arrives at the end is called **sparse**, and it makes learning slow, because the agent must work out which of its ~8 choices deserved the credit. That's why there is an optional **shaping** bonus: a small reward each turn for damage dealt minus damage taken. Shaping is dangerous, though. Reward the wrong thing and the agent "games" it. For example, if we rewarded only damage dealt, Mnemos might learn to stall long fights to rack up points instead of winning. This is called **reward hacking**, and your balance-analyst agent watches for it.

**In the code:** `ai/gym_env.py` (`step`; the `reward_shaping` setting, 0 by default).

## 6. Episode

An **episode** is one complete attempt, from `reset()` to the end, after which the score is tallied and a fresh attempt begins. In our environment one episode is **one fight**. Each episode picks a random class, deck, round, HP and opponent bot, so Mnemos must learn to fight *everyone*, not memorize one matchup. Training in CP2 will run tens of thousands of episodes. That's possible because the engine is pure Python with no graphics: a fight takes milliseconds.

**In the code:** `ai/gym_env.py` (`reset`).

## 7. Action masking

Some intents are against the rules at some moments: Kairos is on cooldown, and Recall only exists in phase 2. **Action masking** gives the agent a list of True/False switches, one per action, and the network's probability for every "False" action is forced to zero before it picks. Without masking, the network would waste thousands of tries learning "don't pick Recall in phase 1" from punishments, and it might still occasionally try. With masking it simply can't, so all its learning goes into the choices that actually matter. We only mask *real rules*, not *style rules*: the scripted Mnemos's "never Crush twice in a row" is not masked, because maybe the network will discover that a double Crush is sometimes right.

**In the code:** `ai/gym_env.py` (`action_masks`), used by `MaskablePPO` from sb3-contrib.

## 8. Features (instead of IDs)

A network can't read "Sharp Recall"; it needs numbers. One lazy option is an **ID**: "card number 5". The better option is **features**: describe what the card *does* (cost 0.67, damage 0.6, block 0, type = strike, tag = attack...). With IDs, a card the network has never seen is a total mystery. With features, a brand-new card that deals big damage *looks like* other big-damage cards, so the network already knows roughly how to respond. That's how Mnemos (and later the Ghost) can handle cards you draft mid-run.

**In the code:** `ai/features.py` (`card_features`, `slot_features`).

---

## Session log

### 2026-11-07 — Project setup, design, text prototype
- Set up the repo, `CLAUDE.md`, virtual environment and dependencies.
- Wrote and approved `design/GDD.md`.
- Built the headless engine, scripted Mnemos, the run loop, six bots, the batch simulator and the terminal player.
- Concepts: **policy**, **prediction/confidence (baseline model)**.

### 2026-11-08 — Fun-testing, v0.1, Gymnasium environment
- Three fun-testing rounds (design/FUN_REPORT.md); tagged **v0.1**.
- Built the Gymnasium environment skeleton (`ai/gym_env.py`); no training yet.
- Concepts: **observation, action, reward (and reward hacking), episode, action masking, features vs IDs**.
- Your-turn challenge 01 offered: `learning/challenges/challenge_01_reward.py`.
