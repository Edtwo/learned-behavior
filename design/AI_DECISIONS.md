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


## CP4: Greymaw learns to gamble (2026-11-08)

**Decided by the student:** the Ghost studies the player between rounds and Greymaw reads it ("Ghost studies, boss reads it"); human play is "a little random" (seeded sampling), evaluation stays deterministic; CP4 before the rivals system and the web build.

| # | Choice | Why | Evidence |
|---|---|---|---|
| D1 | **Multi-fight episodes** (`fights_per_episode=3`): memory carries over, the Ghost studies between fights, the player heals 30%, +1/-1 per fight, the episode ends when the player dies | Fresh memory every episode was why CP2 never used Kairos (P1) and why single fights differ from runs (P5) | `ai/gym_env.py`, `tests/test_cp4.py` |
| D2 | **Retrain from CP2 weights** (`--init-from`), 1.5M steps (~16 min, 7 envs), Ghost plugged in | Transfer learning; fixes the distribution shift from counter to Ghost inputs (C2) | `reports/training/mnemos_cp4_eval.csv` |
| D3 | **NumPy boss inference** + `export_numpy` (.npz) | The browser build (Pyodide) cannot run PyTorch; NumPy matches PyTorch on 358/358 decisions | `ai/mnemos_policy.py`, `tests/test_cp4.py` |
| D4 | **Seeded sampling for people** (`sample=True` in play_cli), argmax for evaluation | Resolves P2: a fully deterministic wolf can be memorized | `NeuralPolicy(deterministic=False)` |
| D5 | **Pounce balance (approved by the student in 3 steps):** counters 8→12, 6→9, reflect 50%→75%, min 6→9, and a landed Pounce is a **critical hit ×2** (`kairos.hit_mult`) | Measured: a landed Pounce dealt ~14 vs ~23 for Snapping Frenzy, so the network never gambled. Doubled counters alone: still ~0 Pounces. Doubled counters + ×2: Greymaw won 73% of fights, bots 0% of runs. The middle values were chosen to make it a real gamble | NOTES concept 34; `reports/training/mnemos_cp4_{nobuff,buff1,x4}_eval.csv`; `reports/experiment_cp4_x4.json` |
| D6 | **Adaptive vs frozen experiment** on identical seeds (`ai/experiment_cp4.py`) | A controlled experiment: only the studying differs | `reports/experiment_cp4.json`, `reports/plots/experiment_cp4_adaptive_vs_frozen.png` |

**Results (final `models/mnemos_cp4.zip`, synthetic bots, tiers 0–1):**
- **P1 resolved:** Greymaw Pounces 0.76 times per fight (CP2: ~0.02) and **91% land**. It gambles by confidence: it Pounces on 5% of allowed turns when the Ghost is under 60% sure, 18% at 60–80%, 38% at 80–95% and 40% above 95%.
- **Difficulty:** players (bots) win 40% of fights vs 54% against CP2 and 62% against the scripted boss. Fights last ~7 turns (target 5–10). **Correction (sim-tester):** run wins ARE a useful measure. With the OLD Pounce numbers, bots won 19.3% of runs vs the scripted boss (v0.1 baseline, reproduced exactly on HEAD). The Pounce buff also applies to the scripted boss (it Pounces ~1.5x per fight at ~80% success), which dropped bots to 1.3% of runs (fight wins 82% -> 59%), and vs the CP4 network bots clear only 0.67 rounds on average. "A little random" barely changes strength (41% vs 40%).
- **Adaptive vs frozen Ghost:** 60.1% vs 59.3% Greymaw fight wins (+0.8 points, standard error 1.3, z = 0.6): **no measurable difference** against scripted bots. That is a ceiling effect: a scripted bot never changes, so studying it teaches nothing new. The real test is human players (CP5–CP6).

**Open for the student (CP4):**
- **Q1:** At ≥95% Ghost confidence Greymaw Pounces slightly *less often* than at 80–95%. Not yet explained (maybe a big Frenzy is even better on those turns).
- **Q2:** Promote `models/mnemos_cp4.zip` to `DEFAULT_MODEL` (play_cli `--boss neural` default), tag v0.2, and update `reports/baseline.json`? Only with approval.
- **Q3 (important):** The Pounce buff makes the whole game far harder: vs the scripted boss bot run wins fell 19.3% -> 1.3% (all 84 combos down, tiers 2-3 ~0%); vs the CP4 network bots clear 0.67 of 8 rounds. Needs a difficulty decision before v0.2/baseline (reports/sim_cp4/).
- **Q4:** Should the experiment add a bot that *changes style mid-run*, so the adaptive Ghost has something to learn before human data exists? (ai-evaluator: yes; the current `adaptive` bot switches every 3 rounds, but runs end in rounds 1–2, so it never switches.)
- **Q5 (critical, from balance-analyst, verified):** the network walls **Bastion** with Bristle (Ward) + Foul Bite (Venom) spam: players win ~2% of fights vs CP4 and 0% vs CP2 (13+ turn fights). It existed since CP2, hidden by averages over classes. Reward hacking: stalling still earns +1.
- **Q6:** the ×2 Pounce has a dangerous damage tail (avg 24–35, max 100 seen on Hexweaver). Options: hit_mult 1.5, or cap one Pounce at ~30–35.
- **Q7:** CP4 is below the CP2 target vs Random (80.5% t0 / 86.3% t1) and regressed vs Turtle (80.8% → 60.7%).

**CP4 fix cycles 2–3 (decided by the student, 2026-11-09):**
- **Q5 fixed:** Bristle (Ward) Block halves for each Bristle in a row (14 → 7 → 3) and Foul Bite (Blight) Poison halves the same way (4 → 2 → 1) (`repeat_mult` in engine/data/mnemos.json, `make_intent` in engine/mnemos.py). Measured with the network: Bastion fight wins 2% → 47% after the Bristle rule, but the retrained network switched to Foul Bite spam (Poison ignores Block, 55% of its intents vs Bastion, Bastion 20%); with the Foul Bite rule Bastion is back to 44% vs 54% / 54%.
- **Q6 fixed:** one Pounce deals at most 30 (`kairos.max_damage`).
- **Scripted wolf = legacy (student decision):** its Pounce bar was raised 0.55 → 0.80 (kept, because it matters against unpredictable players such as humans), but against scripted bots it is ~100% sure, so bots still win only ~2% of runs vs it (v0.1: 19.3%). It stays for fast crash/invariant sims; the next difficulty baseline will be built on the CP4 network, not the scripted wolf.
- **After cycle 3 (2026-11-11):** the final retrain with the Foul Bite rule almost stopped Pouncing (0.09/fight, flat vs confidence; forced confident Pounces lower its win rate vs 6/7 bots) and the classes drifted to 45 / 61 / 63% player fight wins. Hypothesis (untested): Poison chip damage was what made a capped Pounce lethal. Open for the next run.
