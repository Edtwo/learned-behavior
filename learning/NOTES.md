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
| 9 | Neural network | 2026-11-08 (CP2) | `ai/train_boss.py` (`"MlpPolicy"`), `ai/mnemos_policy.py` |
| 10 | Weights | 2026-11-08 (CP2) | inside `models/mnemos_cp2.zip` |
| 11 | Loss | 2026-11-08 (CP2) | sb3-contrib `MaskablePPO.train()` (called by `ai/train_boss.py`) |
| 12 | Gradient descent | 2026-11-08 (CP2) | `learning_rate` in `ai/train_boss.py` |
| 13 | Backpropagation | 2026-11-08 (CP2) | PyTorch `loss.backward()` inside MaskablePPO |
| 14 | PPO (and MaskablePPO) | 2026-11-08 (CP2) | `ai/train_boss.py` (`train`) |
| 15 | Value function | 2026-11-08 (CP2) | the "critic" half of `MlpPolicy` |
| 16 | Advantage | 2026-11-08 (CP2) | MaskablePPO rollout buffer (`gamma`, `gae_lambda`) |
| 17 | Entropy | 2026-11-08 (CP2) | `ent_coef` in `ai/train_boss.py`; Challenge 02 |
| 18 | Learning curve | 2026-11-08 (CP2) | `reports/training/*_eval.csv`, `ai/plot_training.py`, `reports/plots/` |
| 19 | Overfitting (and evaluation on unseen fights) | 2026-11-08 (CP2) | `ai/evaluate_boss.py` (`eval_seed`, deterministic eval) |
| 20 | Vectorized environments | 2026-11-08 (CP2) | `ai/train_boss.py` (`n_envs`, `SubprocVecEnv`) |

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

## 9. Neural network

A **neural network** is a function built from layers of simple maths: multiply the inputs by numbers, add them up, squash the result, and repeat. Mnemos's network takes the 223-number observation in, passes it through two hidden layers of 64 "neurons" each, and outputs 11 scores, one per intent. Each neuron is a tiny weighted vote: one might learn to fire when "player HP is low and they hold a heal card". The layers let the network combine simple patterns into more complex ones. Nobody writes those patterns by hand. They appear during training. It's the same "policy" idea as `ScriptedPolicy`, but the if-statements are replaced by about 20,000 adjustable numbers. Our network is deliberately small (sb3's default 2×64 MLP, "multi-layer perceptron") so it trains on a laptop CPU in minutes.

**In the code:** `ai/train_boss.py` builds it with `MaskablePPO("MlpPolicy", ...)`. `ai/mnemos_policy.py` (`NeuralPolicy`) runs it during play.

## 10. Weights

The **weights** are those adjustable numbers inside the network: every connection between two neurons has one. At the start they're random, which is why the untrained Mnemos plays like a coin-flipper (it won 60% vs the Random bot at timestep 0, roughly what random intents get). Training changes only the weights, never the code. So "Mnemos learned to Blight the turtle" really means "a few thousand weights shifted so the Blight score goes up when the observation looks turtle-ish". When we save a model (`models/mnemos_cp2.zip`), we're saving the weights. That's why the file is only ~0.5 MB, and why `NeuralPolicy` can load it and play without retraining.

**In the code:** saved by `model.save(...)` in `ai/train_boss.py` and loaded by `load_model` in `ai/mnemos_policy.py`.

## 11. Loss

A **loss** is a single number that says how wrong the network currently is. Training means "make the loss smaller". In PPO the loss has three parts:
- **Policy loss**: make intents that turned out better than expected more likely.
- **Value loss**: make the critic's win/lose guesses closer to what really happened.
- **Entropy bonus**: don't become 100% certain too early.

For Mnemos, a big policy loss on a batch means "you chose Ward a lot in fights you went on to lose, and the critic didn't see it coming". Note that the loss is not the score: reward is what we want more of, loss is the maths that gets us there.

**In the code:** computed inside sb3-contrib's `MaskablePPO.train()`, which `model.learn()` in `ai/train_boss.py` calls once per rollout.

## 12. Gradient descent

**Gradient descent** is how the weights get changed. For each weight, work out "if I nudge this weight up a tiny bit, does the loss go up or down?". That slope is the **gradient**. Then move every weight a small step downhill. The size of the step is the **learning rate** (we use 0.0003). Too big and Mnemos overshoots: it might go from "never Blight" to "always Blight" in one update. Too small and training takes forever. Imagine walking down a foggy hill by always stepping in the steepest downhill direction you can feel under your feet. Each PPO update does this for 10 passes ("epochs") over the latest 2,048 decisions, in mini-batches of 256.

**In the code:** `learning_rate`, `n_epochs` and `batch_size` in `ai/train_boss.py` (`train`). PyTorch's Adam optimizer does the stepping.

## 13. Backpropagation

To do gradient descent you need the gradient for *every* weight, about 20,000 of them. Testing each one separately would be far too slow. **Backpropagation** is the trick that gets them all at once. It starts from the loss at the output and works **backwards** layer by layer, using the chain rule from calculus: "how much did this weight affect the next layer, and how much did that affect the loss?". It's like tracing blame backwards: Mnemos lost, the Ward score was too high, which neuron pushed Ward up, and which input weights made that neuron fire. PyTorch does it automatically with one call, `loss.backward()`. We never write it ourselves, but it's what makes training networks practical.

**In the code:** inside MaskablePPO (PyTorch autograd); triggered every update by `model.learn()` in `ai/train_boss.py`.

## 14. PPO (Proximal Policy Optimization) and MaskablePPO

**PPO** is the reinforcement-learning recipe we use. It repeats one loop:
1. Play: 4 games × 512 decisions with the current network.
2. Score: work out how much better or worse each decision went than expected (the advantage).
3. Update: change the weights so good decisions become more likely.

The "**proximal**" part means each update is **clipped**: a decision's probability can't change by more than about 20% per update. So one lucky fight where Crush happened to win can't suddenly turn Mnemos into a Crush-spammer. That safety makes PPO stable and popular. **MaskablePPO** (from sb3-contrib) is PPO plus action masking: illegal intents get probability 0 *before* sampling and during the update. For Mnemos, that means it never wastes practice on Recall in phase 1.

**In the code:** `ai/train_boss.py` (`train`): `MaskablePPO("MlpPolicy", venv, ...)` then `model.learn(...)`.

## 15. Value function (the critic)

The network actually has two "heads". The **actor** picks intents. The **critic**, or **value function**, predicts "from this situation, how much reward will I end up with?", which here means roughly "how likely is Mnemos to win from here?" (−1 to +1). Example: turn 2, player at full HP with a strong Hexweaver deck, Mnemos at 40%. The critic might say −0.6, "I'm probably losing this". The critic never chooses anything. Its job is to give the actor a fair baseline, so that a win in an easy fight counts for less than a win in a hard one. That's what makes the next idea, advantage, possible.

**In the code:** part of `MlpPolicy`; trained by the value loss inside MaskablePPO. Training stats in `reports/training/mnemos_cp2_train.csv`.

## 16. Advantage

The **advantage** of a decision is "how much better did this turn out than the critic expected?". If the critic said −0.6 (probably losing), Mnemos chose Blight, and Mnemos then *won*, the advantage is big and positive, so Blight in that situation gets more likely. If the critic said +0.8 (easy win) and Mnemos won, the advantage is small: winning was expected, so the choice gets little credit. This solves the **credit-assignment** problem from sparse rewards. The +1 arrives only at the end of a ~8-turn fight, and the advantage spreads it fairly over the decisions that actually mattered. PPO uses a smoothed version called GAE, with settings `gamma=0.99` and `gae_lambda=0.95` (the sb3 defaults).

**In the code:** computed in MaskablePPO's rollout buffer before each update (`ai/train_boss.py` keeps the default `gamma`/`gae_lambda`).

## 17. Entropy

**Entropy** measures how spread out the policy's choices are. It's 0 when Mnemos always picks the same intent, and highest when all legal intents are equally likely. Early in training, high entropy is good: Mnemos needs to *try* Ward, Gather and Unravel to find out whether they work (**exploration**). If entropy collapses too early, Mnemos might lock into "always Crush" without ever discovering that Blight beats turtles. So PPO adds a small **entropy bonus** to the loss (`ent_coef=0.01`), a gentle "stay curious" push. As training goes on, entropy naturally drops: Mnemos becomes confident about what works. Challenge 02 has you compute entropy yourself.

**In the code:** `ent_coef` in `ai/train_boss.py`; `learning/challenges/challenge_02_masked_policy.py` (`entropy`).

## 18. Learning curve

A **learning curve** is a graph of performance (y) against practice (x, timesteps). Ours plots Mnemos's win rate against each bot at every 50,000 training decisions. It is measured on the **same fixed set of 200 unseen fights** each time, so the points are comparable. A healthy curve climbs fast at first (the easy lessons: "Ward and Gather alone don't win fights"), then flattens (the hard lessons). A curve that drops after rising can mean instability (learning rate too high) or overfitting. Separately we plot **episode reward** during training. It's noisier, because it includes the exploration dice, but it is the number PPO is actually maximizing. These graphs are your CP2 slide evidence.

**In the code:** `ai/train_boss.py` (`EvalLogger`) writes `reports/training/mnemos_cp2_eval.csv` and `_train.csv`. `ai/plot_training.py` draws `reports/plots/mnemos_cp2_*.png`.

## 19. Overfitting (and why we evaluate on unseen fights)

**Overfitting** is when a network memorizes its practice material instead of learning the general skill, like a student who memorized last year's test answers. For Mnemos, it would mean winning the exact fights it trained on but not new decks, classes or bots. Two things protect us. First, every training episode is a freshly randomized fight, so there's little to memorize. Second, evaluation uses seeds (1,000,000+ during training, 10,000+ in `evaluate_boss.py`) that training never touched, and plays **deterministically** (always the top intent, no dice). A third, harder check is **full runs** in `sim.run --boss neural`: 8 rounds, memory carried across fights and later rounds than in training. If the network had overfit to single fights, that's where it would show.

**In the code:** `ai/evaluate_boss.py` (`run_episode(..., deterministic=True)`, `--seed`); `ai/compare_bosses.py`.

## 20. Vectorized environments

Training needs hundreds of thousands of fights. A **vectorized environment** runs several copies of the game side by side: 4 here, one per CPU core. The network chooses intents for all 4 at once, which is faster than doing them one by one. Each copy gets its own seed (seed, seed+1, ...), so the whole run is still reproducible: same command, same model. On this machine that's about 1,300 Mnemos decisions per second, including the evaluation pauses.

**In the code:** `ai/train_boss.py` (`make_vec_env(..., n_envs, seed, vec_env_cls=SubprocVecEnv)`).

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

### 2026-11-08 — Checkpoint 2: training the base Mnemos
- Trained Mnemos with **MaskablePPO** for 3,000,000 decisions (~40 min on 4 CPU cores): `python -m ai.train_boss --timesteps 3000000 --seed 0 --name mnemos_cp2`.
- **Result:** Mnemos wins **91.3%** of 2,400 never-seen fights vs the Random bot (CP2 target: 90%). It crossed 90% after only ~150,000 decisions. The rest of training mostly improved the harder bots (Turtle 41% → 90%).
- Untrained (random weights) it won 60% vs Random. Scripted CP1 Mnemos wins 45% on the same fights.
- What it learned (measured, not guessed): Blight is its favourite intent (~35%), then Crush, Ward, Barrage and Unravel. It almost never uses Kairos, because with fresh memory each fight the gamble rarely pays (see `design/AI_DECISIONS.md` P1).
- Concepts: **neural network, weights, loss, gradient descent, backpropagation, PPO/MaskablePPO, value function, advantage, entropy, learning curve, overfitting, vectorized environments**.
- Your-turn challenge 02 offered: `learning/challenges/challenge_02_masked_policy.py` (masked softmax + entropy).
