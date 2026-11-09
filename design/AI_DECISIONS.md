# AI design decisions for the neural Mnemos (CP2–CP4)

These are the choices that will matter most once Mnemos becomes a neural network.
**Defaults** are what `ai/gym_env.py` does today. **Each one is yours to confirm before CP2 training starts.**

| # | Decision | Default now | Why it matters | Options |
|---|---|---|---|---|
| 1 | **Reward** | +1 win / −1 loss / 0 timeout; shaping off | The only definition of "good". Sparse = slow learning; shaped = risk of reward hacking (e.g. stalling) | Add small HP-swing shaping (your Challenge 01); add a Kairos-specific bonus? (risky) |
| 2 | **What Kairos guesses** | The network decides *whether* to gamble; the *guess* is sampled from memory (later the Ghost) | Keeps the network's job "learn when to gamble", the core idea | Let the network pick the guess too (4 Kairos actions), which is harder to learn but more expressive |
| 3 | **Action space** | 11 intents, numbers fixed by data | A small space trains fast | Let it choose the *size* of attacks (more actions); add a "Feint-aware" option |
| 4 | **Masking** | Real rules only (Kairos cooldown/data, Recall phase 2) | Masking style rules would bake in our biases | Also mask "Crush twice" (closer to scripted, less to discover) |
| 5 | **Observation** | 223 numbers: both fighters, card *features*, fight info, memory prediction, previous intent | The network can only learn from what it sees | Add the last 3 player turn categories (cheap, likely strong); hide the memory prediction to make it learn its own |
| 6 | **Episode** | One fight, randomized class/deck/round/HP/bot, fresh memory | Fresh memory means Kairos is rare early in an episode | Multi-fight episodes with persistent memory (closer to a real run, slower) |
| 7 | **Opponents** | All 7 bots equally | The 90%+ vs Random target is easy; the real test is noisy/healer/combo | Weight toward noisy and adaptive bots; a curriculum from easy to hard |
| 8 | **What "win" means for the CP2 target** | Fight win rate vs the Random bot | CP2 says "beat a random bot 90%+" | Also report vs noisy (a more honest number) |
| 9 | **Network size and training budget** | sb3 default MLP (2×64), CPU | Must train in reasonable time on a laptop; CP4 between-round fine-tuning must fit in 30–60 s | Smaller net for CP4 speed |
| 10 | **Frozen vs adaptive experiment** | Same starting weights; adaptive fine-tunes between rounds | This is the experiment's independent variable | Decide the exact fine-tune budget per tier (15/30/45/60 s from the GDD) |

## Status (CP2)

The student chose to use the defaults for CP2 training:

| # | Decision | Status |
|---|---|---|
| 1 | Reward: +1 / −1 / 0, `reward_shaping=0` | **confirmed default (2026-11-08)** |
| 2 | The network decides WHETHER to Kairos; memory supplies the guess | **confirmed default (2026-11-08)** |
| 4 | Mask real rules only | **confirmed default (2026-11-08)** |
| 6 | One fight per episode, randomized class/deck/round/HP | **confirmed default (2026-11-08)** |
| 7 | Train against all 7 bots equally | **confirmed default (2026-11-08)** |
| 9 | Default sb3 MLP (2×64), CPU only | **confirmed default (2026-11-08)** |
| 3, 5, 10 | Action space, observation, frozen-vs-adaptive budget | unchanged defaults, not yet discussed (5 and 10 matter again in CP3/CP4) |
| 8 | CP2 "win" = fight win rate vs Random | used as the target; noisy and every other bot are reported too (`reports/training/`, `reports/eval_*.json`) |

PPO settings that are *not* design decisions (pure training knobs, see `ai/train_boss.py`): 4 parallel envs,
`n_steps=512`, `batch_size=256`, `learning_rate=3e-4`, `n_epochs=10`, `ent_coef=0.01`.

**Known balance backlog that the network will interact with** (design/FUN_REPORT.md §R3.3):
- Feint + playing the opposite is a deterministic dodge.
- A 100% attacker is always read.
- Hexweaver Rot fights are very short.

## Proposals from CP2 training (2026-11-08), NOT applied, need the student's decision

Training used the confirmed defaults unchanged. These are things the results suggest, written as proposals only.
Numbers: `reports/eval_mnemos_cp2.json` (2,400 unseen fights per bot, seed 10000).

| # | What training showed | Why it matters | Proposal (options) |
|---|---|---|---|
| P1 | **Kairos is almost never used**: 0.10 per fight vs Random, ~0 vs Greedy/Healer/Combo. Success when used: 48% vs Random/Noisy, 82% vs Turtle/Adaptive. | Kairos is the signature move. The network has learned "gambling rarely pays", mostly because every episode starts with **fresh memory** (decision 6), so Kairos is often masked or the guess is weak. | (a) Multi-fight episodes with persistent memory (closer to a real run). (b) Wait for the Ghost (CP3) to supply better guesses, then retrain. Not recommended: a Kairos-use bonus in the reward (reward-hacking risk). |
| P2 | **Deterministic network + deterministic bot = the same fight every seed** (e.g. Turtle round 1 lasts exactly 7 turns in all 100 Bastion runs). | Full-run stats vs Turtle/Greedy/Healer/Combo are effectively a handful of distinct fights, and a human could memorize a fully deterministic boss. | `NeuralPolicy(deterministic=False)` with a seeded sampler for play, keeping deterministic for evaluation. Design call: should Mnemos be predictable-but-strong or a bit random? |
| P3 | **Weak spot: Hexweaver at tier 0** (61.5% vs Random, 36% vs Noisy) while Bastion/Trickster vs Random are 94–100%. | Matches the known backlog item "Hexweaver Rot fights are very short". | Balance-analyst pass on Hexweaver Rot; or weight training toward Hexweaver (decision 7). |
| P4 | **Blight is the favorite intent** (31–38% of all intents; opens with Blight 56% of fights). | Possibly the Venom 4 number is strong vs bots that never cleanse. Not degenerate (6 intents in regular use), but worth a look. | Balance-analyst check of Blight/Venom vs scripted bots. No number changed. |
| P5 | **Single fight vs full run gap**: 91% vs Random in single fights, ~78% Mnemos fight win rate in full runs (`reports/compare_frozen_vs_scripted_g100_t0-1_s5000.json`). | Training fights have fresh memory and no intel habits; full runs carry memory across 8 rounds. | Same as P1(a); or add a few run-like episodes to training. |
| P6 | **Harder bots plateau**: Greedy 60%, Healer 58%, Combo 46%, Noisy 68% (vs scripted Mnemos's 7–17% in full runs). | CP2 target met, but the "honest" number (decision 8) is noisy at 68%. | Decision 5 option: add the player's last 3 turn categories to the observation; decision 7: weight noisy/combo more. |
| P7 | (rules-auditor) **"It has come prepared" never fires with `--boss neural`**: the network does not see the unlocked intel habits, so `fight.prepared_habits` stays empty, while the intel screen still lists habits. | Intel lines promise Mnemos "has come prepared"; with the neural boss that is not literally true yet. | (a) Accept for CP2 (frozen base boss) and revisit in CP4 when between-round training makes the counters real. (b) Hide the "prepared" wording under `--boss neural`. (c) Add habit flags to the observation (decision 5). |

## CP3: the Ghost (2026-11-08)

**Decided by the student:**
- The Ghost predicts the **turn category** (attack / defend / heal / setup).
- **Pretrain, then adapt:** behavior cloning on synthetic bot games, then fine-tuning on the player's own turns between rounds.

| # | Choice made while building | Why | Evidence |
|---|---|---|---|
| G1 | Input: 231 numbers from the *player's* side: visible intent, both fighters, 7 card slots by features, last 3 turns | Players react to the intent; features let it handle new cards | `ai/ghost.py` `ghost_features` |
| G2 | Network 231 → 128 → 64 → 4, dropout 0.1, early stopping (patience 5) | Small, so it trains in ~20 s and runs on a phone later | `reports/plots/ghost_cp3_learning_curve.png` |
| G3 | Pretraining data: 5,040 runs, 7 bots × 3 classes × 4 tiers, **scripted** Mnemos | Fast, and covers every class and style | `reports/training/ghost_cp3_meta.json` |
| G4 | **Study = 10 fine-tuning steps** (lr 1e-3, weight decay 1e-3), always from the pretrained weights, from round 2 on, needs at least 4 turns | 40 steps overfit; 10 steps kept the gain on unseen styles at almost no cost | `reports/ghost_cp3_study_experiment.json` |
| G5 | The engine stays torch-free: the Ghost plugs in as a `predictor` (`predict`, `on_turn_open`, `adapt`) | Same pattern as the policy; the CLAUDE.md module rule | `engine/combat.py` `predict_next` |
| G6 | Inference in NumPy (training still in PyTorch) | ~15× faster per turn; easy to port to web or mobile | `ai/ghost.py` `numpy_forward` |
| G7 | **Default stays the frequency counter** (`--player-model counter`); the Ghost is opt-in (`--player-model ghost`) | The CP2 boss was trained with the counter; switching the default changes balance (below) and belongs with CP4 retraining | `reports/cp3_live_*.json` |

**Results (synthetic, fresh seeds 900000+):**
- Ghost **90.7%** vs counter **76.9%** vs always-attack **80.4%** overall.
- Noisy bot (human stand-in): **83.7%** vs 75.2%.
- Studying the player: **+2.5 points** on average for styles the Ghost never trained on; turtle went from 66% to 77%.
- Live with the scripted boss: Kairos success 78.7% → 83.7%; player run win rate 42.2% → 40.6%.

**Open issues and proposals (need the student's decision):**
- **C1, calibration:** well calibrated overall (expected calibration error 0.005), but overconfident on unpredictable players (random bot: 68% confidence vs 55% right; noisy: 87% vs 84%). Options: temperature scaling tuned on noisy/random data, or pretraining on noisier data.
- **C4, class imbalance:** 80% of turns are attacks. The Ghost beats "always attack" overall (90.7% vs 80.4%) but not on the noisy bot (83.7% vs 85.3%). Recall for heal/setup is only about 16–17%. Options: class-weighted loss, or more heal/setup-heavy training data. Measure recall, not just accuracy.
- **Note:** the live player-win-rate drop with the Ghost (−1.6 pts) is within noise (independent ai-evaluator check); only the Kairos success rise (78.7% → 83.7%) is solid.
- **C2:** make the Ghost the default player model when CP4 retrains Mnemos with it in the observation. Evidence that this must wait: with the CP2 neural boss, plugging in the Ghost cut Kairos use from 12 to 1 per ~1,070 fights (noisy and random bots, tier 0). The network was trained reading the *counter's* numbers, so the Ghost's different numbers are a **distribution shift**. Player win rates were unchanged (0% run wins either way vs these bots).
- **C3, CP4 design:** with a mobile/web goal, between-round adaptation could rely on the Ghost (about 0.03 s) instead of PPO fine-tuning of the boss (heavy).
- **C5, from the rules-auditor:**
  - **(a)** With the Ghost plugged in, Kairos can gamble from turn 3 even with no data on *this* player, because the pretrained Ghost always "has a prediction". The counter needed 3 turns of data first. Confirm or change this for CP4.
  - **(b)** `MnemosEnv` has no constructor option for a predictor yet. Add it for CP4 training.
  - **(c)** A counter-only run still emits an empty "study" event. The CLI hides it.
