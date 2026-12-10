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
| 21 | Supervised learning, labels and behavior cloning | 2026-11-08 (CP3) | `ai/train_ghost.py` (`collect`, `train`) |
| 22 | Cross-entropy loss (and softmax) | 2026-11-08 (CP3) | `ai/train_ghost.py` (`CrossEntropyLoss`), `ai/ghost.py` (`numpy_forward`) |
| 23 | Train / validation split and data leakage | 2026-11-08 (CP3) | `ai/train_ghost.py` (`split_by_run`); Challenge 03 |
| 24 | Early stopping | 2026-11-08 (CP3) | `ai/train_ghost.py` (`patience`), `reports/plots/ghost_cp3_learning_curve.png` |
| 25 | Regularization: dropout and weight decay | 2026-11-08 (CP3) | `ai/ghost.py` (`build_net`, `fine_tune`) |
| 26 | Fine-tuning (adapting a pretrained model) | 2026-11-08 (CP3) | `ai/ghost.py` (`GhostPredictor.adapt`, `fine_tune`) |
| 27 | Generalization to unseen players (held-out test) | 2026-11-08 (CP3) | `reports/ghost_cp3_study_experiment.json` |
| 28 | Calibration (confidence vs real accuracy) | 2026-11-08 (CP3) | `ai/ghost.py` (`Prediction.confidence`); open issue |
| 29 | Inference vs training | 2026-11-08 (CP3) | `ai/ghost.py` (`numpy_forward` vs `fine_tune`) |
| 30 | Class imbalance and the majority baseline (recall) | 2026-11-08 (CP3) | `ai/evaluate_ghost.py` (`always_attack`, `recall_by_category`) |
| 31 | Transfer learning (a warm start) | 2026-11-08 (CP4) | `ai/train_boss.py` (`--init-from`) |
| 32 | Distribution shift | 2026-11-08 (CP4) | `ai/gym_env.py` (`player_model`, `fights_per_episode`) |
| 33 | Making training look like the real game (multi-fight episodes) | 2026-11-08 (CP4) | `ai/gym_env.py` (`_next_fight`, `step`) |
| 34 | The agent optimizes the reward you built (expected value) | 2026-11-08 (CP4) | `engine/data/mnemos.json` (`kairos`), `engine/combat.py` (`_resolve_kairos`) |
| 35 | Deterministic vs stochastic policy, temperature | 2026-11-08 (CP4) | `ai/mnemos_policy.py` (`masked_probs`, `NeuralPolicy`) |
| 36 | Controlled experiments and the ceiling effect | 2026-11-08 (CP4) | `ai/experiment_cp4.py` |
| 37 | Noise and standard error | 2026-11-08 (CP4) | `learning/challenges/challenge_04_noise.py` |
| 38 | Exploration vs exploitation (the move it never tried) | 2026-11-11 (CP4) | `ai/cp4_report.py`, `reports/balance_cp4/traj.py`, `--init-from` in `ai/train_boss.py` |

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

## 21. Supervised learning, labels and behavior cloning

PPO (CP2) learned from a **reward**: try something, see if you won. The Ghost learns a different way, called **supervised learning**: we show it examples where the right answer is already known. Every recorded turn is one example: the *input* is what the player saw (Mnemos's intent, HPs, their cards, their last 3 turns: 231 numbers), and the **label** is what they actually did (attack, defend, heal or setup). The network's job is just to copy the mapping from situation to action. Copying a player's behavior this way is called **behavior cloning**. For pretraining we cloned about 150,000 turns played by the scripted bots. That data is synthetic, which is fine for teaching the Ghost "how card players act in general", but never counts as experiment results.

**In the code:** `ai/train_ghost.py` (`collect` records the examples; `train` learns from them).

## 22. Cross-entropy loss (and softmax)

The Ghost outputs 4 raw scores, and **softmax** turns them into 4 probabilities that add up to 1 (attack 0.62, defend 0.21, ...). **Cross-entropy loss** grades those probabilities. If the player really attacked, the loss is −log(probability it gave to "attack"). If it said 0.9 the loss is small (0.1); if it said 0.05 the loss is huge (3.0). So the network is punished most for being *confidently wrong*, which is exactly what we want for Kairos, since a confident wrong guess is the expensive kind. Training is just gradient descent (concept 12) pushing this loss down, example by example.

**In the code:** `torch.nn.CrossEntropyLoss` in `ai/train_ghost.py`; softmax written by hand in `numpy_forward` in `ai/ghost.py`.

## 23. Train / validation split, and data leakage

To know whether the Ghost really learned, we test it on turns it was **not** trained on: the **validation set**. The catch: we split by **run**, not by turn. Turns from the same run are very similar (same deck, same boss, same habits), so if turn 5 is in training and turn 6 in validation, the network gets graded on a near-copy of its homework. Its score would look great and mean nothing. That mistake is called **data leakage**. With a per-run split, the validation score (90.1%) is an honest estimate for *new* games. The final evaluation goes one step further and uses brand-new seeds the Ghost never touched.

**In the code:** `split_by_run` in `ai/train_ghost.py`; your Challenge 03 is about exactly this.

## 24. Early stopping

Training goes in rounds called **epochs** (one pass over all the training data). After each epoch we check the validation loss. At first both training and validation loss fall. Later the training loss keeps falling while the validation loss stalls or rises: the network has started memorizing quirks of its training games instead of real patterns (overfitting, concept 19). **Early stopping** keeps the weights from the *best* validation epoch and stops after 5 epochs without improvement. Our Ghost peaked at epoch 26 and stopped at 31, after only 18 seconds of training.

**In the code:** the `patience` setting in `ai/train_ghost.py`; the curve is in `reports/plots/ghost_cp3_learning_curve.png`.

## 25. Regularization: dropout and weight decay

**Regularization** is any trick that makes overfitting harder. **Dropout** switches off a random 10% of the neurons on every training step. The network can't rely on any single neuron "remembering" a particular game, so it has to learn patterns that survive missing pieces. During play dropout is turned off, so all neurons work. **Weight decay** gently pulls every weight toward zero on each step, so the network prefers simple explanations over extreme weights. We use it when the Ghost studies one player, where there are only a few dozen examples and overfitting is most likely.

**In the code:** `build_net(dropout=0.1)` and `fine_tune(weight_decay=1e-3)` in `ai/ghost.py`.

## 26. Fine-tuning: "Mnemos is studying you"

Pretraining teaches the Ghost how *players in general* behave. **Fine-tuning** takes that pretrained network and trains it a little more on new, specific data, here one player's own turns, between rounds of a run. It always starts from a fresh copy of the pretrained weights, so one player's habits never leak into the next player's game. How *much* to fine-tune is the key choice. With 40 steps the Ghost over-trusted a handful of turns and got *worse* (overfitting again). With 10 small steps it kept nearly all the benefit. This is the "Study" step of the core loop, and it takes about 0.03 seconds.

**In the code:** `GhostPredictor.adapt` and `fine_tune` in `ai/ghost.py`; called from `Run._start_next_fight` in `engine/run.py`.

## 27. Generalization: testing on players the Ghost has never met

A model **generalizes** if it works on data unlike its training data. Our first test was flawed: the test players were the *same bot styles* the Ghost trained on, so studying them had nothing new to teach. The fair test is **leave-one-out**: pretrain the Ghost *without* one bot style, then test on that style, the way a real human is a style it has never seen. Result: on an unseen "turtle" player the pretrained Ghost scored only 66%, *worse* than the simple counter (70%). After studying the player for 10 steps per round it reached 77%. Studying matters most exactly when the player is new, which is the whole point of the game.

**In the code:** `reports/ghost_cp3_study_experiment.json` (the experiment).

## 28. Calibration

A model is **calibrated** if, when it says "70% sure", it's right about 70% of the time. We checked this by grouping 40,000 test predictions by confidence and comparing against how often they were right. **Overall the Ghost is well calibrated**: its 90%-sure guesses were right about 94% of the time, and its 55%-sure guesses about 54%. But it's **overconfident on unpredictable players**. On the random bot it averaged 68% confidence but was right only 55% of the time; on the noisy bot, 87% confidence against 84% right. A human is probably closer to the noisy bot than to the tidy scripted ones, so the Ghost will sometimes be surer about you than it should be. That matters because Kairos gambles on confidence. Fixes for later: "temperature scaling" (dividing the scores before softmax, tuned on noisy players), or training on noisier data.

**In the code:** `Prediction.confidence` (from the Ghost's softmax), used by Kairos in `engine/mnemos.py`. The reliability table came from the independent ai-evaluator check.
## 29. Inference vs training

**Training** changes the weights (forward pass, loss, backpropagation, update). **Inference** just *uses* them: a forward pass only, multiplying the input by each layer's weights, adding the bias, applying ReLU, and finishing with softmax. Inference is so simple we wrote it by hand in NumPy, which is about 15× faster per turn than PyTorch, a library built for big training batches. That same simplicity is why the trained networks could run inside a phone or a web page later.

**In the code:** `numpy_forward` vs `fine_tune` in `ai/ghost.py`.
## 30. Class imbalance and the "dumbest possible" baseline

About **80% of all recorded turns are attacks**. So a "model" that *always* says "attack" is already right 80% of the time without learning anything. That's the **majority-class baseline**, and every real model must beat it, or its accuracy is just the imbalance talking. The Ghost does beat it overall (90.7% vs 80.4%). The old frequency counter (76.9%) did **not**. But on the noisy bot, our human stand-in, "always attack" scores 85.3% and the Ghost 83.7%: there it is slightly *worse* than the dumb guess. That's why accuracy alone is misleading, and why we also measure **recall** per category: of all the turns that really were *heal*, what fraction did it predict? The Ghost catches 17% of heal turns and 16% of setup turns (the counter caught 7% and 4%). Those rare turns are the ones the heal-habit intel line and the Unmend/Unweave counters depend on, so they matter more than their 1% share. The lesson: always ask **"compared to what?"**

**In the code:** `always_attack`, `share_of_turns` and `recall_by_category` in `ai/evaluate_ghost.py`; results in `reports/eval_ghost_cp3.json`.
## 31. Transfer learning (a "warm start")

Instead of training the CP4 Greymaw from random weights, we started from the CP2 network's weights and kept training it in the new setup. That's **transfer learning**: what it already knows (block before big hits, Poison is strong, don't waste turns) carries over, and training only has to learn what's *new*. It's the same idea as fine-tuning the Ghost (concept 26), but for the boss and with far more training. The payoff shows in the learning curve: at step 0 it already beat Random 97% of the time, and in 1.5M steps (about 16 minutes) it improved against the bots it used to lose to (Greedy 38% → 51%, Healer 38% → 51%). Starting from scratch would have needed the full 3M steps just to get back to CP2's level.

**In the code:** `--init-from models/mnemos_cp2.zip` in `ai/train_boss.py` (`MaskablePPO.load(..., env=...)`).

## 32. Distribution shift

A network only knows the situations it was trained on (its *training distribution*). CP2 Greymaw was trained with the simple frequency counter feeding it predictions, and always with fresh memory in fight 1. When we plugged in the Ghost, its inputs suddenly looked different: more confident predictions, memory that carries over between fights. That's a **distribution shift**, and a network can act strangely when it happens, because nothing ever taught it what those new inputs mean. The fix is simple: retrain in the *same* conditions it will be used in (the Ghost plugged in, several fights in a row). Real players are another distribution shift (humans aren't scripted bots), which is why human playtesting matters so much.

**In the code:** `player_model="ghost"` and `fights_per_episode=3` in `MnemosEnv` (`ai/gym_env.py`).

## 33. Make training look like the real game (multi-fight episodes)

In a real run, Greymaw fights you round after round, and its memory and the Ghost's studying build up between fights. In CP2, every training episode was a single fight with empty memory, so the Pounce never had anything to read. In CP4 one **episode** is up to 3 fights in a row with shared memory. The Ghost studies the player between fights, the player heals 30%, and the round number goes up. Greymaw gets +1 or −1 at the end of *each* fight, and the episode ends when the player dies or after the third fight. Now the network finally sees situations where it knows the player well, the only situations where gambling on a Pounce could make sense.

**In the code:** `_next_fight` and `step` in `ai/gym_env.py`; tests in `tests/test_cp4.py`.

## 34. The agent optimizes the reward you BUILT, not the one you meant

After CP4's first training run, Greymaw used the Pounce **0% of the time**, even though the Ghost reads players right about 87% of the time on Pounce turns. RL agents are ruthless calculators of **expected value** (what a move gets you on average), so we measured the payoff. **Round 1:** a plain Maul deals 11, but a *landed* Pounce dealt only 6–8, and a miss leaves Greymaw Startled (+50% damage taken). We doubled the counters (8 → 16 and so on) and retrained, and it *still* almost never Pounced. **Round 2:** we split the damage of a single turn. When the Ghost was ≥90% sure, a Pounce dealt about 14 damage against ~23 for Snapping Frenzy (3 hits, and Fury adds to every hit). The network was right again. (A mistake along the way: I first claimed the Pounce got no Fury. Reading `_mnemos_attack` showed it already did, so "Fury ×2" would have added only about +1. Always check the code before trusting an explanation.) The fix: **a landed Pounce is a critical hit, ×2 damage**. Before retraining we tested it cheaply by *forcing* confident Pounces, and Greymaw's win rate rose against 5 of 7 bots. **Round 3, overshooting:** with both buffs stacked (doubled counters *and* ×2) a landed Pounce was about 4× the original. Greymaw finally gambled (once per fight, 89% landed, and far more often when the Ghost was confident), but it won 73% of fights and the bots won 0 of 3,360 runs. So we toned the counters back to the middle (12 / 9 + 2 per heal / reflect 75%, min 9) and kept the ×2. Tuning is a loop: change one thing, measure, adjust. Lesson: when an AI "won't do" something, measure the payoff before blaming the AI, and test a change cheaply before spending a long training run on it.

**In the code:** `kairos.counters` and `kairos.hit_mult` in `engine/data/mnemos.json`; `_resolve_kairos` in `engine/combat.py`; GDD §6.3. Evidence: `reports/training/mnemos_cp4_nobuff_eval.csv` and `mnemos_cp4_buff1_eval.csv` (`kairos_per_fight` stuck near 0), `mnemos_cp4_x4_eval.csv` and `reports/experiment_cp4_x4.json` (too strong).

## 35. Deterministic vs stochastic policy, and temperature

The network's output is a probability for each intent ("Maul 60%, Bristle 25%, Pounce 15%"). A **deterministic** policy always takes the most likely one (argmax). That's best for measuring it, because the same fight always plays out the same way. A **stochastic** policy *samples*: it picks Maul 60% of the time, Bristle 25%, and so on. For human players we chose "a little random", so the wolf isn't perfectly predictable and you can't memorize it. **Temperature** controls how random: probabilities are made from `softmax(logits / T)`, so a low T (like 0.1) is almost greedy and a high T (like 2) is close to uniform. The randomness is still *seeded*, so a recorded game can be replayed exactly.

**In the code:** `masked_probs(logits, mask, temperature)` and `NeuralPolicy(deterministic=..., temperature=...)` in `ai/mnemos_policy.py`; `sample=True` in `sim/play_cli.py`.

## 36. Controlled experiments (and the ceiling effect)

To know if the Ghost studying you *helps*, we compare two conditions that differ in **one thing only**: adaptive (it fine-tunes between rounds) vs frozen (it never studies). Everything else is identical: the same Greymaw weights and the same seeds, so the same classes, decks, bots and dice. Any difference must come from the studying. Against the scripted bots there was **no difference** (93% read accuracy either way). That's a **ceiling effect**: a scripted bot does the same thing every round, so the pretrained Ghost already knows it perfectly and studying can't add anything. It isn't a failure. It tells us the real test needs players who are new and who change: humans (and maybe a "shifting" bot).

**In the code:** `ai/experiment_cp4.py`; results in `reports/experiment_cp4.json` and `reports/plots/experiment_cp4_adaptive_vs_frozen.png`.

## 37. Noise and standard error ("is that difference real?")

If adaptive Greymaw wins 62% of fights and frozen wins 58%, is adaptive better, or did it get lucky? Any win rate measured on a limited number of fights has **noise**, like flipping a coin 100 times and getting 54 heads. The **standard error** estimates how big that noise is: for a rate p measured on n fights it's √(p(1−p)/n). It shrinks like 1/√n, so to halve the noise you need **4×** as many fights. A rule of thumb: a difference bigger than about 2 standard errors is probably real; a smaller one could be luck. This matters a lot for the human experiment, where you'll have tens of players, not thousands of bot games.

**In the code:** Challenge 04 (`learning/challenges/challenge_04_noise.py`): you write `compare_rates`.
## 38. Exploration vs exploitation (the move it never tried)

An RL agent can only learn that a move is good by **trying** it (**exploration**). But it also wants to keep doing what already works (**exploitation**). If a move starts out looking bad, the agent tries it less, so it learns less about it, so it keeps looking bad: a trap called a **local optimum**. That is what happened to the Pounce. The CP4 retrain started from the CP2 network, which almost never Pounced. Two earlier training runs only "discovered" the Pounce after 600,000 to 900,000 decisions (you can see the jump in the learning curves: Pounce use goes 0.02, 0.05, 0.45, 0.77 per fight, and the win rate jumps 7 to 12 points with it). The third run just never got lucky within its 1.5M decisions, so it ended up never Pouncing. It looked like "the Pounce stopped paying", but the measurements said otherwise: under exactly the same rules, the older network that *did* know how to Pounce won more fights (48.7% against 45.8%), and a confident Pounce turn cost Red about 16 to 20 HP against 13 to 14 for the best safe attack. The earlier "forced Pounce" test had fooled us for a related reason: a network that never Pounces has no idea how to play the turns *after* a Pounce, so forcing one made it play badly afterwards. The fix was not a rule change. We **warm-started** training from the network that already Pounced (concept 31), so the skill never had to be rediscovered by luck. Other standard fixes are a bigger entropy bonus (concept 17) or more training time. Lesson: before deciding "the AI found that X is bad", check whether it ever really **tried** X.

**In the code:** `python -m ai.cp4_report --model ...` (Pounce share by Ghost confidence, and what each kind of turn is worth); `python reports/balance_cp4/traj.py mnemos_cp4_cap mnemos_cp4_nopounce mnemos_cp4_mid` (when each run discovered the Pounce); `--init-from` in `ai/train_boss.py`. Decision A-001 in `design/AUTONOMOUS_DECISIONS.md`.

## 39. Backpropagation by hand (the Ghost studies you in the browser)

Until now PyTorch did the "learning" part for us: we wrote `loss.backward()` and it filled in every gradient. A browser can't run PyTorch, so for the web game we wrote that step ourselves in NumPy. Training is three steps. **Forward:** push the player's turns through the layers (multiply by weights, add bias, ReLU) and get 4 scores. **Loss:** compare the softmax of those scores with what the player really did (cross-entropy). **Backward:** use the chain rule to find how much each weight was to blame. Three facts make the backward pass short. For softmax plus cross-entropy, the gradient of the scores is just *(predicted probabilities − the one-hot answer)*. Through a Linear layer, the weight gradient is *input-transposed × gradient-out*. Through ReLU, the gradient passes only where the neuron was active (z > 0). Then **Adam** moves each weight a small step against its gradient, using running averages so the steps are smooth. To check it, we compared against PyTorch with dropout off: same loss, same gradients, and the same weights after 10 study steps. In the browser, 40 whole runs, with the Ghost studying the player 146 times, took 3 seconds.

**In the code:** `loss_and_grads` and `fine_tune_numpy` in `ai/ghost_numpy.py`; the check against PyTorch is in `tests/test_ghost_numpy.py`; challenge 05 has you write the backward pass yourself.

## 40. What she COULD do is part of the data (the draw pile)

Until now every card was in Red's hand every turn, so whatever she did was a pure **choice**. With the draw pile (your decision, 2026-11-15) she holds 5 random cards. That breaks a hidden assumption in behavior cloning (the Ghost copies what players do): a label like "she didn't heal" now has two possible causes, "she chose not to" or "she had no heal card". If the Ghost only saw what she did, it would learn a blurry mix of her *habits* and her *luck*. This is called **confounding**: something you didn't measure (the hand) changes both what she can do and what she does. The fix is to **measure it**: every turn now logs the hand, and the Ghost gets the hand as **input** (each card by its features). The same idea fixes intel: "You heal below 40% HP" is now measured only over turns where a heal was in her hand, otherwise the **denominator** is wrong and the Wolf would under-estimate how often she heals when she can. Turns with no choice at all (**forced** turns, only one possible category) are left out of intel and accuracy, and a Pounce on one is only a plain hit. One twist: the Wolf must NOT see her hand (that would be cheating). So the Ghost is trained on every turn twice, once with the hand shown and once hidden (a bit like dropout, but on a whole group of inputs). "Hand shown" answers "what does she choose from these cards?" (80.9% on unseen synthetic runs), "hand hidden" answers "what will she do, cards unseen?" (75.5%), which is what the Wolf bets on. The gap between them is the luck of the draw. The Wolf's own network got a new input too (pile sizes and the mix of cards it has not seen since the shuffle), so it had to be retrained; we kept its old skills with **weight surgery**: copy every weight whose input still means the same thing, start the new inputs at zero.

**In the code:** the hand in each turn record and `possible_categories` in `engine/combat.py`; `_can` in `engine/habits.py`; `hide_hand` / `with_hidden_copies` in `ai/ghost.py`; `deck_features` in `ai/features.py`; `transplant` in `ai/train_boss.py`; challenge 06 (`learning/challenges/challenge_06_choice_rate.py`).

## 41. More data, but from a different situation (the Wolf watches every fight)

You decided the Wolf should learn from **every** fight, not only its own. For the Ghost (the network that copies
Red's choices, behavior cloning) that is a trade. **More data:** a run now has 10-30 beast fights, so the Ghost sees
many more of her turns, and more examples usually means a better model and less **overfitting** (memorising a few
turns). **But noisier for the job it does:** the Ghost is used to predict her turns *against the Wolf*, and against a
beast she may play differently (no Pounce to fear, other intents). Training on one situation and using the model in
another is the **distribution shift** of concept 32. The network gets a hint (the intent it sees is an input), so it
can learn "against a Pounce-less enemy she attacks more", but the hint is only partial. Two small design choices
handle the cost: after a beast fight the Ghost does a **light study** (3 gradient steps instead of 10, so beast data
nudges it less), and before every Wolf fight the **full study** runs on everything. And because it also makes a
logged "shadow" guess in beast fights, we can now MEASURE whether learning from beasts helps: Ghost accuracy per fight,
adaptive vs frozen, starting from the very first beast fight (where both are still identical).

**In the code:** `_light_study` and `_watch` in `engine/run.py`; `shadow_predict` in `engine/combat.py`; the `steps`
option of `GhostPredictor.adapt` in `ai/ghost.py`; `study.light_steps` in `engine/data/acts.json`.

---

## 42. Survivor bias (why act 3 looked easy)

The simulations said players beat the Wolf boss 30% of the time in act 1 but 70% in act 3, as if the oldest Wolf
were the weakest. It wasn't: only the runs that **survived** acts 1 and 2 ever fight the act-3 boss, and those are the
runs with the best decks, the most keepsakes and the luckiest draws. A number measured only on survivors describes the
survivors, not the game. This is **survivor bias** (a kind of **selection bias**: the data you get depends on a filter
you didn't choose to apply). It matters for your experiment too: if you compare "round 8 win rate" between the adaptive
and the frozen Wolf, the players who reach round 8 may be different people in the two groups. That is why the
analysis compares fights with the same starting point (the first beast fight, A-025) and looks at whole runs, not
just the late fights. For balance we simply made the act-3 Wolf much tougher (HP x1.6 -> x2.6, decision A-029) until
even the strong survivors win only about half the time.

**In the code:** `boss_win_rate_by_act` in `sim/metrics.py`; the probe in `reports/balance_shop/probe.py`;
`wolf.boss_hp_mult` in `engine/data/acts.json`.

## 43. A control condition (is it really the night?)

The night timer makes late beasts stronger. Long routes (many fights) reach the Wolf with less HP than short ones,
so it is tempting to say "the night costs the long routes HP". But long routes cost HP even WITHOUT the night (more
fights = more damage). To see the night's own effect, the probe runs the same seeds twice: once with the night on and
once with every stage's bonus set to 0 (`night_off`). Only the **difference** between the two runs is the night's
effect; everything else (the seeds, the bots, the Wolf) is the same. That second run is a **control condition**, and
it is exactly what your experiment does with the adaptive vs the frozen Wolf: same game, one thing changed. Result
(tier 0): at the witching hour, bots beat 50% of beasts with the night on vs 72% with it off (a big effect), but the
long routes' HP at the act boss only drops from 58% to 57% (a small one), because the campfire before the boss and
the escape rule soak most of it up.

**In the code:** `reports/balance_events/probe.py` (`night_off`), `r3_t0.json` vs `r3_t0_nightoff.json`; the night
in `engine/run.py` ("The night") and `engine/data/acts.json` `night`.

## Session log

### 2026-11-07 — Project setup, design, text prototype
- Set up the repo, virtual environment and dependencies.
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

### 2026-11-08 — Checkpoint 3: the Ghost
- Built and pretrained the Ghost (behavior cloning on synthetic bot games); it predicts players' turns at 90.7% vs the counter's 76.9% and the trivial "always attack" guess's 80.4% on fresh games. On the noisy bot (human stand-in) it is slightly below "always attack" (83.7% vs 85.3%): the class-imbalance lesson.
- Experiment: studying the player helps most on styles the Ghost never saw (+2.5 points on average, turtle +11); too much studying overfits.
- Concepts: **supervised learning / behavior cloning, cross-entropy, validation split and data leakage, early stopping, regularization, fine-tuning, generalization, calibration, inference vs training**.
- Challenge 03 offered: `learning/challenges/challenge_03_split.py`.

### 2026-11-11 — CP4 shipped (v0.2) and the game reaches the browser
- CP4 finished: an autonomous session found that the missing Pounce was an **exploration** failure (concept 38). Independent testers verified it, and it was merged as v0.2 (PR #5).
- The wolf and the Ghost now run without PyTorch: the boss in NumPy, and the Ghost's *study* step via **backpropagation and Adam written by hand** (concept 39). The whole game runs in a browser through Pyodide.
- Challenge 05 offered: `learning/challenges/challenge_05_backprop.py`.

### 2026-11-15 — The draw pile
- You chose a real draw pile (combat felt like one repeated combo). The cost you were warned about is real: random hands add noise to the Ghost's data. Fixed by measuring the hand (concept 40): logged every turn, an input to the Ghost, and honest intel denominators. The Wolf never sees the hand.
- New models: `models/ghost_draw.pt` and `models/mnemos_draw.zip` (the old cp3/cp4 ones need the old 223-number observation).
- Challenge 06 offered: `learning/challenges/challenge_06_choice_rate.py`.

### 2026-11-17 — The game becomes a roguelike, Phase 1
- Three acts with elites, campfires and 27 keepsakes that stack (design/GDD.md 9b). The Wolf now learns from every
  fight (concept 41): more data, from a slightly different situation, so beast fights get a lighter study.
- Balance by simulation again (three tuning rounds, `reports/balance_acts/`): a reminder that bots are not people,
  the greedy bot that never blocks almost never wins.

### 2026-11-17 — Roguelike Phase 2: thread and the Peddler
- Thread (money) and the Peddler's shop: buy cards and keepsakes, pay to remove a card (design/GDD.md 9c). Not an AI
  concept, but a big one for deckbuilders: removing weak cards makes your good cards come up more often.
- The act difficulty was backwards because of **survivor bias** (concept 42).

### 2026-11-17 — Roguelike Phases 3-4: ? events and the night
- ? stops with 12 storybook events whose choices are pure data (design/GDD.md 9d), and the night timer that makes
  slow routes riskier (9e). Heal cards are offered less often in act mode (A-033).
- Measuring an effect needs a **control condition** (concept 43): the night was compared with itself switched off.

### 2026-11-18 — The night reaches the Wolf (A-034)
- The Wolf now grows at the witching hour and campfires heal less at night, so slow routes really cost more
  (`engine/run.py` `_start_act_wolf`, `_rest_share`; numbers in `engine/data/acts.json` "night").
- Experiment note (**confounding variable**, builds on concept 43): two players may now meet a stronger or weaker
  Wolf depending on how late they arrive. If we compared "did the Wolf beat them" across players without noticing,
  a slow player's losses could look like the Wolf learning better. So every Wolf fight logs `night_stage` and the
  analysis must compare players at the same stage (or include the stage as a variable).

### 2026-11-26 — Classes v2: Woodcutter, Hedge Witch, Huntsman (A-054)
- You asked for fighter / mage / archer classes. Each now has its own resource: **Grit** (Woodcutter, earned by
  taking hits, spent on big swings), **Brews** (Hedge Witch, spells that go off next turn) and **Arrows + Aim**
  (Huntsman). Code: `engine/combat.py` (search A-054), `design/CLASSES_V2.md`.
- AI lesson, **adding new inputs to a trained network** (builds on transfer learning / weight surgery): the Wolf and
  the Ghost need to SEE Grit, Arrows, Aim and the Cauldron, so their input grew from 87 to 94 numbers. A network's
  first layer has one column of weights per input. We copied every old column to where its number now sits and
  started the 7 new columns at zero (`transplant_v2` in `ai/train_boss.py`), so on day one the new Wolf plays
  exactly like the old one and training only has to learn what the new numbers are worth. The Ghost was small
  enough to retrain from scratch in about a minute (`models/ghost_v2.pt`).
- Why each class has a learnable habit: the experiment needs players the Wolf CAN read (spending Grit when it is
  high, brewing on quiet turns, shooting at full Aim) and one class with tools to resist being read (the Huntsman).
- **More exploration is not always better** (builds on concept 38): the new Wolf's learning curve was flat, so a
  second run turned up the entropy bonus (how much PPO is rewarded for trying different moves) and the step size.
  It did change the Wolf, it Pounced twice as often, but its Pounces landed less often and it won less. Exploring
  helps when the good move has never been tried (CP4's missing Pounce); here the Wolf already knew the moves, and
  extra randomness only made it gamble more. We kept the first model. Lesson: change one thing, measure on fresh
  seeds, keep the better one.
