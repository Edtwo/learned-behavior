# CLAUDE.md — The Wolf That Remembers (project code name: Learned Behavior)

This file is the project memory. Read it fully at the start of every session.

## 1. Who and why

- The developer is a **high school student** building this as their **Independent Study Project (ISP)**.
- Main goal: **actually learn how neural networks and reinforcement learning work**, not just get working code.
- Claude acts as a **coding mentor** while building. The ISP rubric includes "Neural network understanding", so learning evidence matters as much as the code.
- Platform: Windows 11, VS Code, Python 3.14 in `.venv` (repo lives at `C:\dev\learned-behavior`, deliberately outside OneDrive).

## 1b. Which model does what (decided by the student 2026-11-11)

- **Code, backend, AI/RL, engine, sims, tests, web plumbing:** Claude **Opus 5.5** sessions.
- **Art, music/sound, visual and game-feel design** (the polish bar in `prompts/fable_complete_game.md` §4b): was Claude **Fable**; **since 2026-11-17 the student has no Fable access, so Opus 5.5 does all of it too** (the "Needs from Fable" lists and `prompts/fable_*.md` briefs are Opus's to-do; follow the art direction in `prompts/fable_art_handoff.md` §1b).
- Routine delegated work (searching, running sims, boilerplate, the six testers) goes to **Sonnet** subagents to save usage.
- The autonomous-run files (`design/AUTONOMOUS_PROGRESS.md`, `design/AUTONOMOUS_DECISIONS.md`) stay the shared handoff between sessions.

## 2. Learn-as-you-go rules (always follow)

1. **First use of any AI concept** (neural network, loss, backpropagation, gradient descent, policy, reward, observation, action, PPO, action masking, behavior cloning, overfitting, ...): stop and explain it in plain language, using THIS game as the example, in **5–10 sentences max**.
2. **Keep `learning/NOTES.md` updated every session**: each concept learned, a one-paragraph plain-words explanation, and where it appears in the code (file paths). This is rubric evidence.
3. **About once per major AI feature**, offer an optional **"your turn" challenge**: a small piece of AI code for the student to write/modify, with a pytest test that says if it's right. Challenges live in `learning/challenges/`.
4. **Never overwrite code the student wrote for a "your turn" challenge without asking first.**
5. Keep code readable and well commented. **Ask before big design decisions.**

## 3. Project summary

**Learned Behavior** is a turn-based roguelike card game. The boss, **Mnemos, "the One Who Remembers"**, is a neural network that learns each player's habits between rounds and counters them.

### Core loop (7–10 rounds per run)
1. **Fight**: player battles Mnemos with up to 6 equipped cards.
2. **Study**: Mnemos trains against a model of the player ("Mnemos is studying you...").
3. **Intel**: pre-fight screen shows what it learned, e.g. "Mnemos has noticed you heal below 40% HP. It has come prepared." **Every intel line MUST be generated from measured data, never hardcoded.**
4. **Path choice**: Draft, Forge, or Sanctum (every 3rd round: Relic).
5. **Rematch.**

### Kairos (signature move)
Mnemos predicts the player's next move and commits to a counter. Correct prediction = big hit. Wrong = Kairos misses and Mnemos is **Staggered** (takes extra damage next turn). The boss network receives the Ghost's confidence as an input and must **learn when to gamble** on Kairos.

### Visible learning
- "The Eye" UI glows with prediction confidence (4 brightness steps).
- "PREDICTED" stamp when it reads you correctly.
- Mnemos gains a new eye sprite per major habit learned (max 8 extra eyes).
- "You have changed. Mnemos is relearning you." when prediction accuracy drops.

## 4. Game rules (spec — engine must match this exactly)

Inspired by Slay the Spire **mechanics**; all names, cards and art are **original**.

- **Intent system**: at the start of each player turn, Mnemos chooses its action and shows an intent (Attack N, Defend, Buff, Debuff). It resolves **after** the player's turn. Mnemos commits BEFORE the player acts, so the only way to counter is to predict.
- **Kairos intent**: a glowing eye with "?" instead of a number. Player knows a counter is coming, not which.
- **Energy**: 3 per turn. Cards cost 0–3. Unspent energy is lost.
- **Block**: absorbs damage; resets at the start of the owner's next turn.
- **Status effects** (keep the set small):
  - Exposed: takes 50% more damage (2 turns)
  - Sapped: deals 25% less damage (2 turns)
  - Might: +X damage on attacks (permanent this fight)
  - Venom: lose X HP at turn start, then X decreases by 1
- **Card types**: Strike (attack), Technique (skill), Ritual (power: permanent for the fight, played once).
- **Keywords**: Consume (removed for rest of fight after use), Echo (stays in hand after play, so it can be replayed by paying again; costs more).
- **Rarity**: Common, Uncommon, Rare. Drafts show 3 cards weighted by rarity + Skip (Skip must be a real strategic choice).
- **Upgrades**: each card has one upgraded version (Card+).
- **Between-round path**: Draft (add a new card; no cap since the draw pile) / Forge (upgrade one card) / Sanctum (heal 30% max HP). Every 3rd round a Relic is offered instead (~5 relics, passive).
- **Draw pile (student's decision 2026-11-15, A-014/A-015; reverses the old "NO random draw pile" rule):** start with 10 cards (act mode since A-044, Slay the Spire 2 flow: the 7 starting cards + 3 more basics, NO opening draft; Mother's Parting Gift is the only choice before the first fight; the old modes keep the 3-pick opening draft), no deck cap, copies allowed; draw 5 each turn (A Bigger Basket: 6; hand max 7), discard the rest at turn end, reshuffle the discard when the draw pile is empty (seeded with the run's generator). **No card cooldowns**; Echo stays in hand after play; Consume/Ritual are spent for the fight. Why: with every card always available, combat was "the same combo over and over". **The old rule's reason still holds**, random hands add noise to the Ghost's data ("chose not to heal" vs "had no heal"), so: every turn logs the hand (`hand`, `available`, `possible`, `forced`); the Ghost gets the hand as input (trained with it shown and hidden); **Mnemos never sees the hand** (it Pounces from the hand-hidden view); intel rates count only turns where the choice was possible; forced turns (one possible category) are left out of intel/accuracy, and a Pounce on one is a plain hit.
- **Classes** (names/cards/passives are placeholders until finalized in `design/GDD.md`):
  1. **Bastion** (defense/counter): strong block and retaliation; predictable. Passive idea: keep 25% of unused block. Tests whether Mnemos exploits predictable players.
  2. **Hexweaver** (status combos): sets up Venom/Exposed/Might before payoffs. Tests whether Mnemos punishes setup turns.
  3. **Trickster** (anti-prediction): Obscure (lowers Ghost confidence next turn), Feint (switch action after seeing intent, at energy cost), Forget (erase part of Ghost's recent memory). Tests whether players can resist being modeled.
  - Each class: own starting loadout, unique passive, ~8 class cards. Shared neutral pool ~12 cards. ~36 cards total. Each class needs ≥2 viable build directions.
- **Difficulty tiers 0–3** (like Ascension): raise Mnemos HP, damage, and between-round training budget. These double as experiment difficulty settings.

## 5. Architecture and constraints

### Repo layout
```
engine/          pure-Python rules. NO UI imports, NO torch imports. Must run thousands of battles/min headless.
  data/          cards.json, relics.json, classes.json, intel.json (data-driven content)
  mnemos.py      scripted boss policy (CP1); replaced by the network in CP2
ai/              Gymnasium env, MaskablePPO boss, Ghost player model, card feature encoding
sim/             run.py (batch CLI), play_cli.py (JSON turn-by-turn play), bots/, metrics.py, invariants.py
ui/              Pygame layer (CP5). Reads engine state, never contains rules.
art/             palette.json, manifest.json, programmatic placeholder sprites
assets/fonts/    open-licensed pixel font + its license file
design/          GDD.md, FUN_REPORT.md
learning/        NOTES.md, challenges/ ("your turn" exercises + tests)
tests/           pytest, one file per mechanic
reports/         TEST_LOG.md, baseline.json, plots, sim JSON output
data/synthetic/  bot + persona-agent data. NEVER used in experiment results.
data/human/      real human playtester data ONLY.
.claude/agents/  six testing subagents (all `model: sonnet`)
```

### Hard rules
- Game logic, AI, UI and art live in **separate modules**.
- **Deterministic seeding everywhere** (pass explicit `random.Random(seed)` / numpy Generators; never use global random state).
- Build mechanics **incrementally**: Strike, Technique, block, energy, intents first. Status effects one at a time, each with its own tests.
- Must run on a **normal laptop, no GPU**.
- Scope: 1 boss, 3 classes, ~36 cards, ~5 relics. **AI quality over content.** If time is tight, cut to 2 classes before cutting AI features.

### AI architecture (target)
1. **Base boss**: RL with **MaskablePPO** (sb3-contrib). Action space = intent choice (Kairos is one intent). Trained vs scripted bots with randomized decks.
2. **The Ghost**: small PyTorch network trained with **behavior cloning** to predict the player's next move from game state. Cards represented by **features** (damage, block, heal, cost, type, ...), not IDs, so it generalizes to newly drafted cards.
3. **Between-round adaptation**: Mnemos fine-tunes vs the Ghost for thousands of simulated battles, capped ~30–60 s on a laptop.
4. **Experiment mode**: adaptive boss vs frozen boss (same starting weights). Log Ghost accuracy per round, boss win rate per round, Kairos success rate, build/move diversity, survey data.

### AI implications
- Observation vector includes: energy, block, all statuses with durations, cooldowns, both HPs, turn number, Mnemos's current intent, Ghost's predicted move + confidence, player class one-hot.
- Log every player decision **with the visible intent at that moment**.
- Log every between-round path choice (Draft/Forge/Sanctum/Skip).
- ONE Mnemos model for all classes, trained vs bots of every class.
- Trickster effects that touch the AI (Obscure, Forget) act through **clearly defined hooks into the Ghost** (scale confidence, drop recent log entries), never by secretly breaking the model.
- Experiment control: class is a variable — in human playtests either everyone plays the same class or class is randomized and recorded.

## 5b. Platform, theme and art direction (decided by the student 2026-11-08)

- **Platform:** **web first** (plays in a phone's browser), with an **iOS App Store app as the end goal** (the student has a Mac, so the web build can later be wrapped as a native app). The Pygame plan is replaced.
- **Web tech:** **the same Python engine runs in the browser via Pyodide**, with a JavaScript/canvas front end on top. One copy of the rules: the tests and AI keep working. AI *inference* in the browser uses NumPy (the Ghost already does; the boss network will be exported to NumPy). Python stays the "lab" for training, simulation and the experiment.
- **Theme (APPROVED 2026-11-08):** **Little Red Riding Hood**. Game title: **The Wolf That Remembers** ("Learned Behavior" is now only the project/repo code name). Mnemos becomes **Greymaw, the Wolf That Remembers**; the player is **Red**, with three upbringings (Woodcutter = Axe/Bastion, Grandmother = Basket/Hexweaver, the Road = Stray/Trickster). Kairos = the Pounce, habit eyes = eyes in the dark. Every old → new name is in `design/RETHEME.md`, which is the source of truth for names, text and palette (the GDD stays the source of truth for rules and numbers). **The rename is applied** (branch `retheme-wolf`, 2026-11-08): data files, intent text and the terminal player use the new names; the GDD still uses the old placeholder names for rules (use RETHEME.md to translate). Code identifiers (`mnemos`, `kairos`, ...) stay as internal names either way; only data and UI text change.
- **Art:** **dark storybook pixel art** (pixel rules in section 6 still apply; the palette will be replaced by the one in `design/RETHEME.md` once approved).
- **Inspiration boundary:** the student loves *Night of the Full Moon* (itself a Little Red Riding Hood card game). Borrow only its **mood** (dark, eerie fairy-tale storybook, muted colors with red as the accent). **Never** copy its character designs, roster or names, card frames, map or UI layouts, or story beats. All art and names must be original.
## 6. Art style (final art in CP5; web/phone build)

**Update (student, 2026-11-14): pixel art is REPLACED by a handcrafted stitched storybook** (paper cut-outs + code-stitched embroidery + fabric textures, drawn at full device resolution in code; pop-up book loading screen; handwritten open-licensed font). The pixel-grid, nearest-neighbor and bitmap-font rules below no longer apply; palette, mood, layout and the manifest drop-in workflow stay. Details: `prompts/fable_art_handoff.md` §1b.

- **Dark storybook pixel art**: a night forest in cold blues and mossy greens, Red's hood the only warm color, Greymaw's amber eyes glinting in the trees. The Wolf feels ancient and watchful.
- Render at **180x320 (portrait, decided 2026-11-08)**, scale **4x to 720x1280 with nearest-neighbor**. Layout: the Wolf and path in the top half; Red, statuses and the hand (two rows of three 48x64 cards) in the bottom half. No smoothing/blur/anti-aliasing anywhere. All positions snap to whole pixels.
- One shared palette file `art/palette.json` (24 colors); every sprite/UI/effect uses only these. **Dark storybook palette (approved, `design/RETHEME.md` §5):** night `#0B0A14` `#141A33`, forest `#1E2B22` `#2F4A36` `#4E6B4A`, wolf `#3A3D47` `#5A5F6B` `#8D93A0`, wolf eyes `#F2B33D` `#FFE29A`, Red `#7A1E22` `#C8322F` `#E8655A` (the only warm accent), folk/wood `#E9DFC7` `#C9A27E` `#7B5A3C` `#4A3426`, light `#DDE3EA` `#8A8798`, combat: damage `#FF6B5E`, block `#4A8FE7`, heal `#5CC46B`, poison `#8BC34A`, Pounce violet `#A77BFF` (the only magic color).
- Font: open-licensed pixel font (Press Start 2P or m5x7) with license in `assets/fonts/`.
- Sprite sizes: Mnemos 96x96 in layers (body, base eye, up to 8 extra eyes at anchor points; eyes blink on random timer, 2–3 frames). Player 32x32. Cards 48x64 frame, 32x24 art, cost gem top-left, frame color by type (Strike red, Technique blue, Ritual violet), rarity border (Common gray, Uncommon blue, Rare gold). Intent icons 16x16 (sword, shield, arrow up, skull; Kairos = pulsing eye with "?"). Status icons 8x8. Relic icons 16x16.
- Feedback: 2–4 frame animations only; hit flash = full white 2 frames; 2–3 px screen shake on big hits; floating pixel damage numbers; gold "PREDICTED" stamp with 1-frame flash; Eye glows in 4 steps; new eye = screen dim, eye opens over 3 frames, intel line types out.
- Workflow: **programmatic placeholder sprites first**. All sprite paths and anchors live in `art/manifest.json` so hand-drawn sprites (Aseprite/Piskel) swap in without code changes. Third-party assets must be CC0/open-licensed, credited in `CREDITS.md`, never copied from an existing game.

## 7. Testing system

### Harness
- `python -m sim.run --boss-tier 1 --opponent greedy --games 1000 --seed 0 --out reports/` → JSON metrics: win rates, avg turns, damage per card, card pick rates, Kairos success rate, crash count, fun metrics.
- `python -m sim.play_cli` → prints full state as JSON each turn, accepts an action as JSON. Agents and humans can play with it.
- Bots: Random, Greedy (max damage), Turtle (blocks a lot), Healer (heals below 40% HP), Combo (sets up statuses before big hits), Adaptive (changes style every 3 rounds).
- Invariants checked in every simulated game: no crashes; HP and energy in valid ranges; block resets correctly; status durations tick down; illegal actions always masked; every game ends within a turn limit.

### Fun metrics (computed by sim/run.py, tracked in every report)
- Close-game rate: % of fights won with winner under 25% HP (target **30–35%**; reframed from 40%+ by the student on 2026-11-08 because 40% conflicts with winnability, see design/FUN_REPORT.md R2).
- Comeback rate: % of wins where winner was below 30% HP at some point (target **≥ 35%**).
- Meaningful choices: avg number of legal, non-obviously-bad plays per turn (target 3+).
- Dominant strategy: no single card, relic or path choice in >60% of winning runs.
- Dead cards: picked in <5% of drafts or near-zero win contribution.
- Fight length: avg turns per fight (target 5–10).
- Run variety: how different winning decks are across runs.

### Subagents (`.claude/agents/`, all `model: sonnet`)
- **rules-auditor** — writes pytest edge-case tests for every mechanic from this spec; reports spec mismatches. Tools: Read, Grep, Glob, Bash, Write (tests/ only).
- **sim-tester** — runs sim/run.py across bots and tiers, checks invariants, compares to `reports/baseline.json`, flags regressions (crashes, win rate moves >10 points, stalls). Tools: Read, Bash.
- **persona-playtester** — plays 3–5 runs via play_cli.py as a persona; reports unfair/confusing/exploitable moments and whether intel lines matched behavior. Tools: Read, Bash.
- **balance-analyst** — flags OP/useless cards and relics, dominant strategies, boss reward hacking. Suggests numbers, NEVER applies them. Tools: Read, Bash.
- **fun-critic** — scores fun metrics vs previous version, names 3 biggest fun problems with concrete suggestions (never applies). Tools: Read, Bash.
- **ai-evaluator** — base boss win rate per bot (target 90%+ vs Random), Ghost accuracy per round per bot, Kairos success rate, between-round training under 60 s; plots learning curves to reports/. Tools: Read, Bash.

### Workflow after every feature/change
1. Run `pytest`.
2. Spawn relevant subagents **in parallel**: rules-auditor + sim-tester for engine changes; + ai-evaluator for AI changes; + balance-analyst + persona-playtester + fun-critic for new cards/mechanics/design changes.
3. Fix real bugs and re-run. **Stop after 3 fix-and-retest cycles** and ask the student if problems remain.
4. Append a dated summary to `reports/TEST_LOG.md` (version, what changed, results, open issues).
5. Tag stable versions in Git (v0.1, v0.2, ...) and update `reports/baseline.json` **only after the student approves**.

### Testing rules
- Testers are independent: the agent that wrote a feature must not verify it.
- Agents may write tests and reports but must NOT change balance numbers, reward functions or design decisions without asking.
- Bot/persona data is SYNTHETIC → `data/synthetic/`. Never in experiment results (those come only from `data/human/`).
- Prefer scripted bots for big batches; use persona-playtester sparingly.

## 8. Milestones

- **CP1, Nov 20**: full GDD for 3 classes; playable text prototype with ≥1 complete class + shared pool + scripted Mnemos (other classes may finish early Dec); harness, six subagents and fun-testing loop running; v0.1 approved; Gymnasium env skeleton.
- **CP2, Dec 18**: base Mnemos trained with MaskablePPO, beats random bot 90%+; first learning curves.
- **CP3, Jan 29**: Ghost player model working.
- **CP4, Feb 26**: between-round training loop (<60 s), Kairos, status effects.
- **CP5, Mar 26**: playable **web** version (Pyodide + canvas, portrait, works on phones) with pixel art; human playtesting. (App Store build later, on the student's Mac.)
- **CP6, Apr 16**: analysis and graphs. Final presentation Apr 30.

## 9. Current phase: v0.3 + art pass + draw pile (PRs for the student); next: draw-pile balance decisions, Fable UI for bigger decks, hosting, playtests

- **Draw pile** (2026-11-15, Opus, branch `draw-pile`, decisions A-014/A-015): real hand of 5, opening draft, no cooldowns, hand logged, Ghost sees the hand, Wolf never does. Models `models/ghost_draw.pt`, `models/mnemos_draw.zip` (DEFAULT). Results and open balance items: `reports/TEST_LOG.md` 2026-11-15 (92.4% vs Random, Ghost 76.8% hand-hidden; Catch Your Breath in 91% of winning runs; Stray 7%). `reports/baseline.json` is still the CP4 run until the student approves a new one.

- **Art pass** (2026-11-14, Fable): the handcrafted stitched-storybook look, game feel and synthesized sound are built (`web/src/craft.js`, `web/src/art/patterns/`, `web/src/audio.js`, `web/src/book.js`). What was made, what the student must decide (draw pile, starting draft, more path stops) and what Opus should pick up: `design/AUTONOMOUS_PROGRESS.md`.

- **v0.3** (2026-11-14, PR #6): web game (`web/`, Pyodide), NumPy AI (`ai/boss_view.py`, `ai/ghost_numpy.py`), playtest pipeline + Vercel upload (`api/`, `HOSTING.md`), CP6 analysis (`analysis/`), friendly folk + rivals (ON in the web game, OFF in sims). State and resume steps: `design/AUTONOMOUS_PROGRESS.md`.

**Autonomous run (2026-11-11 onward):** the student authorized Claude to work without stopping for approval (`prompts/fable_complete_game.md`). Every decision is in `design/AUTONOMOUS_DECISIONS.md` with how to undo it; progress and the resume steps are in `design/AUTONOMOUS_PROGRESS.md`.
- **Phase A** Setup — repo structure, CLAUDE.md, environment. ✅ done 2026-11-07
- **Phase B** `design/GDD.md` ✅ approved 2026-11-07 (all open questions answered with defaults). **The GDD is the source of truth for card/boss numbers and rules.**
- **Phase E** ✅ done 2026-11-08: `ai/gym_env.py` (MnemosEnv: 223-number observation, 11 masked intent actions, ±1 reward, one fight per episode; MaskablePPO-compatible, no training yet), `ai/features.py`, `design/AI_DECISIONS.md` (10 decisions to confirm before CP2), Challenge 01 (`learning/challenges/challenge_01_reward.py`, student's, do not overwrite). **Next: CP2, train the base Mnemos.**
- **CP4** ✅ finished 2026-11-11 (v0.2, autonomous run; decisions A-001 to A-006): the final wolf is `models/mnemos_cp4.zip` (`DEFAULT_MODEL`; `--boss neural` now defaults to `--player-model ghost`). It Pounces on 7 / 14 / 36 / 46% of allowed turns as the Ghost's confidence rises (independent check: 6 / 20 / 41 / 51%), ~1.2 per fight, ~90% land **with the Ghost over several fights** (only 48% in single fights vs Random). The missing Pounce was an **exploration failure**, fixed by warm-starting from a network that already Pounced (NOTES concept 38). **Balance changed:** Axe HP 76→90, Stray HP 80→76 (classes within 6 points), and a new rule, **catch your breath**: Red heals 50 / 50 / 40 / 30% of max HP (tiers 0-3) after every won fight (`tiers.N.rest_heal`), because a full run was unwinnable (0.2% run wins; now ~16% at tier 0). Fog in the Hollow now really blocks the neural wolf's Pounce (action mask). **Open:** 86% vs Random in single fights (target 90%; a random Basket deck is the weak cell), close games 40% (target 30-35%). New tools: `ai/cp4_report.py`, `reports/balance_cp4/difficulty_sweep.py`, `--set` what-ifs in `sim.run`. `reports/baseline.json` is now a CP4-network run (v0.1 kept as `reports/baseline_v0.1.json`). **Friendly folk** (`design/NPCS.md`, `engine/npcs.py`, `--npcs`) are built and tested but OFF by default until their balance check.
- *(CP4 history, 2026-11-08)* 🚧 in progress 2026-11-08 (branch `cp4-wolf-learns`, not committed yet): multi-fight training episodes (`fights_per_episode`, memory carries over, the Ghost studies between fights), retrain from CP2 weights (`--init-from`), NumPy boss inference + seeded sampling (`NeuralPolicy(deterministic=False)`: "a little random" for human play, deterministic for evaluation), `ai/experiment_cp4.py` (adaptive vs frozen Ghost on the same seeds), Challenge 04 (`learning/challenges/challenge_04_noise.py`, student's). **Pounce balance changed with the student's approval:** counters raised to the middle (8→12, 6→9, reflect 50%→75%, min 6→9) and a landed Pounce is a critical hit (`kairos.hit_mult` = 2), because the trained network measured the Pounce as worse than Snapping Frenzy and never used it; doubled counters + ×2 overshot (Greymaw 73% fight wins, bots 0% runs) (NOTES concept 34). Archived comparison models: `models/mnemos_cp4_nobuff.zip`, `models/mnemos_cp4_buff1.zip`, `models/mnemos_cp4_x4.zip` (not committed). Anti-stall rules: Bristle and Foul Bite halve on each repeat (`repeat_mult`); one Pounce deals at most 30. **The scripted wolf is legacy** (kept for fast crash/invariant sims; its Pounce bar is 0.80); the next difficulty baseline uses the CP4 network. `DEFAULT_MODEL` stays CP2 until the student approves CP4.
- **CP3** ✅ merged 2026-11-08 (PR #2): the Ghost (`ai/ghost.py`, `ai/train_ghost.py`, `ai/evaluate_ghost.py`, `models/ghost_cp3.pt`) predicts the player's turn category, 90.7% vs counter 76.9% vs always-attack 80.4% on fresh synthetic runs (noisy bot: 83.7% vs 85.3% always-attack, the class-imbalance lesson); studies the player between rounds (10 fine-tune steps, ~0.02 s). Opt-in via `--player-model ghost` (default stays the counter until CP4 retrains Mnemos with it). Decisions/open issues in `design/AI_DECISIONS.md` (CP3 section: G1–G7, C1–C5). Challenge 03 (`learning/challenges/challenge_03_split.py`, student's). Fixed PYTHONHASHSEED nondeterminism in `engine/habits.py`. **Rivals design approved** (`design/RIVALS.md`), build after CP3. **Re-theme approved and applied** (`design/RETHEME.md`, branch `retheme-wolf`).
- **CP2** ✅ merged 2026-11-08 (PR #1; v0.2 NOT tagged, baseline.json unchanged): `ai/train_boss.py` (MaskablePPO, 4 seeded vectorized envs, per-checkpoint eval CSVs in `reports/training/`), `ai/evaluate_boss.py`, `ai/plot_training.py`, `ai/compare_bosses.py`, `ai/mnemos_policy.py` (`NeuralPolicy`; `--boss neural|scripted` in sim.run/play_cli, scripted default). Model `models/mnemos_cp2.zip` (3M steps, the only committed model): **91.3% vs Random** on 2,400 unseen fights; Noisy 68%, Combo 46%. AI_DECISIONS defaults confirmed; proposals P1–P7 (Kairos almost unused, deterministic fights, Hexweaver t0 weak spot, "It has come prepared" with the neural boss) await decisions. Challenge 02 (`learning/challenges/challenge_02_masked_policy.py`). **Next: CP3, the Ghost.**
- **Phases C + D** ✅ done 2026-11-08: engine, 3 classes, run loop, harness, 7 bots, 6 subagents, 3 fun rounds (design/FUN_REPORT.md). **Tagged v0.1**; `reports/baseline.json` saved. GDD is v1.2.
- *(original plan, kept for reference)* **Phase C** headless engine (Bastion + shared pool first, then Hexweaver, then Trickster; statuses one at a time), scripted Mnemos, full run loop, full pytest coverage, play_cli.py, run.py, six bots.
- **Phase D** create subagents; ≥1,000 games per bot per class per tier; class win rates within 10 points; ≥4 personas; `design/FUN_REPORT.md` with top 5 fun problems. **STOP for approval**; up to 3 rounds; tag v0.1 + baseline.json.
- **Phase E** Gymnasium env skeleton (observation vector, masked action space, no training); explain observation/action/reward/policy in NOTES.md; list key design decisions for the neural Mnemos.
- **Finish**: list screenshots/recordings for the CP1 slide.

## 10. Commands

```powershell
.\.venv\Scripts\Activate.ps1          # activate environment
python -m pytest                       # run all tests
python -m sim.run --boss-tier 1 --opponent greedy --games 1000 --seed 0 --out reports/
python -m sim.play_cli                 # play in the terminal
python -m sim.play_cli --boss neural   # play against the trained network
python -m ai.train_boss --timesteps 3000000 --seed 0 --name mnemos_cp2   # train (≈40 min, 4 cores)
python -m ai.evaluate_boss --model models/mnemos_cp2.zip --episodes 200 --seed 10000
python -m ai.compare_bosses --games 100 --boss-tier 0,1 --seed 5000     # frozen neural vs scripted
python -m ai.plot_training --name mnemos_cp2                            # learning-curve PNGs
python -m ai.train_ghost --runs-per-combo 60 --seed 100000               # pretrain the Ghost (~1 min data + ~20 s training)
python -m ai.evaluate_ghost --runs-per-combo 15 --seed 900000           # Ghost vs frequency counter
python -m sim.play_cli --player-model ghost                             # play against a Mnemos that studies you
python -m ai.train_boss --timesteps 1500000 --seed 4 --n-envs 7 --fights-per-episode 3 --player-model ghost --init-from models/mnemos_cp2.zip --name mnemos_cp4   # CP4 retrain (~16 min)
python -m ai.experiment_cp4 --model models/mnemos_cp4.zip --games 40 --seed 700000   # adaptive vs frozen Ghost
python -m sim.play_cli --boss neural --model models/mnemos_cp4.zip --player-model ghost   # play the CP4 wolf
python -m ai.cp4_report --model models/mnemos_cp4.zip                      # Pounce by confidence, class balance, per bot
python -m ai.cp4_report --model models/mnemos_cp4.zip --set class.bastion.hp=84   # a "what if" (nothing is saved)
python reports/balance_cp4/difficulty_sweep.py models/mnemos_cp4.zip 0 40 ""    # full-run difficulty at tier 0
python -m sim.run --boss neural --npcs --games 100                          # runs with the friendly folk switched on
python -m sim.play_cli --boss neural --npcs                                 # play the CP4 wolf, with the Clearing
```
