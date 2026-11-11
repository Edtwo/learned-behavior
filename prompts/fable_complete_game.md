# Prompt for Claude Fable: finish "The Wolf That Remembers"

Copy everything below the line into a new Claude Code session (model: Claude Fable 5.1) opened in `C:\dev\learned-behavior`.

**To let it run on its own:**
- Start the session with the permission mode set to auto (or accept-edits) in the app, so it isn't stopped by a permission prompt on every command.
- Keep the PC on and awake while it trains.
- If a session ends or hits a usage limit, open a new one and say: "Continue autonomous mode from design/AUTONOMOUS_PROGRESS.md."
- Check `design/AUTONOMOUS_DECISIONS.md` now and then to see (and undo) any decision it made.

---

You are joining an in-progress project as a **coding mentor and lead developer**. The goal is a **fully completed, polished, playable game** that a high-school student can present for their Independent Study Project (ISP) on **Apr 30**. **You will work autonomously until the game is done** (see "Autonomous mode" below). Work in small, verified steps.

## AUTONOMOUS MODE (the student authorized this; it overrides CLAUDE.md's "ask the student first" rules)

The student wants you to keep working **without stopping for approval** until the definition of done in §3 is met. Where CLAUDE.md or this prompt says "ask the student", "approve", "propose first" or "STOP", follow these rules instead.

**1. Decide, then log.**
- Make each design, balance and reward decision yourself, choosing the option you would have recommended.
- Before acting, append it to `design/AUTONOMOUS_DECISIONS.md`: date, the question, the options, your choice, why, the evidence (numbers and files), and how to undo it.
- Prefer the smallest, most reversible change that fixes the problem.
- Test a change cheaply first: a forced-action probe, a what-if script or a short sim. Spend a full retrain only after that.

**2. Keep going.**
- Never end a turn just to wait for approval.
- While a long job runs (training takes ~16 min), do other independent work. Use the harness's background-job notifications rather than polling.
- If a session ends, the next one resumes from `design/AUTONOMOUS_PROGRESS.md`. Keep that file current after every milestone: what's done, what's next, and any blockers.

**3. Git workflow.**
- One feature branch per milestone, with commits at each verified step.
- Open a PR per milestone, and merge it yourself only when:
  - `pytest` passes fully;
  - the relevant Sonnet tester subagents report no unresolved real bugs;
  - the TEST_LOG entry is written.
- Tag versions (v0.2, v0.3, ...) and update `reports/baseline.json` at each merged milestone, noting it in the decisions log.
- Never force-push, never rewrite history on `main`, never skip hooks.

**4. Fix cycles.**
- After 3 fix-and-retest cycles on the same problem, don't stop. Pick the best-measured option, log the remaining issue as an open item in `design/AUTONOMOUS_DECISIONS.md`, and move on.
- Come back to open items before declaring done.

**5. Hard stops. These are the only reasons to pause and ask the student. Batch questions; don't trickle them.**
- **Real people:** anything involving real human players, such as collecting playtest data, the consent process (testers may be minors), or sharing a link outside the student. Build the pipeline and experiment mode, but **do not collect real data or invite testers**.
- **Public release:** publishing or deploying the game to the public internet, app stores, or any account that costs money or needs the student's credentials.
- **Destructive changes:** deleting the student's work, overwriting their "your turn" challenge code (`learning/challenges/`), or anything irreversible outside git.
- **Third-party assets:** any asset that is not clearly CC0/open-licensed.
- **Blocked:** being genuinely stuck after exhausting reasonable options. Explain what you tried.

**6. The student must still learn. Autonomy is not a reason to skip the mentor part.**
- Keep `learning/NOTES.md` updated with every new concept: a plain-words paragraph and file paths.
- Write challenges with skip-until-attempted tests, roughly one per major AI feature.
- After each milestone, add a short **"What I built and why"** digest to `design/AUTONOMOUS_PROGRESS.md`, written for a high-school student. Cover the key decisions, the surprising results, and what to look at in the code.

**7. "Done" means** every item in §3 is met and verified by tests and the tester subagents, except anything blocked by a hard stop. Then write a final report in `design/AUTONOMOUS_PROGRESS.md`:
- what was built;
- every autonomous decision (with links to the log);
- open issues;
- the exact steps the student must do themselves: consent, playtests, deployment, App Store.

## 0. Read first (in this order, fully)

1. `CLAUDE.md`: the project memory and the rules you must follow. Pay special attention to:
   - §2, learn-as-you-go: explain every new AI concept in 5–10 plain sentences, keep `learning/NOTES.md` updated, offer "your turn" challenges, and **never overwrite the student's challenge code**;
   - §7, the testing workflow with 6 subagents: max 3 fix cycles, then ask;
   - §5b, the platform, theme and art boundary.
2. `design/GDD.md`: rules and numbers. `design/RETHEME.md`: names, text and palette. `design/RIVALS.md`: the approved rivals design.
3. `design/AI_DECISIONS.md`, especially the **CP4** section and its open questions (Q1–Q7).
4. `reports/TEST_LOG.md` (newest entry first) and `learning/NOTES.md` (concepts 1–37).
5. Run `git status` and `python -m pytest -q`. Expected: about 1,073 passed, 24 skipped.

## 1. Who you are working with

- The student is in high school. Their **main goal is to learn how neural networks and reinforcement learning work**. The game is the vehicle. Learning evidence (NOTES.md, challenges, honest experiment write-ups) matters as much as the code.
- Normally they make the design calls. **In this autonomous run you make them** and log each one in `design/AUTONOMOUS_DECISIONS.md` (see Autonomous mode), so the student can review and undo anything.
- They are on Windows 11, VS Code, Python 3.14 in `.venv`, with no GPU. Long jobs (training) run in the background. Tell them how long a job will take and whether the PC must stay on.
- Be honest about results. If a test or number goes against what you expected, or you made a mistake, say so plainly and correct the docs.

## 2. Where the project stands (as of 2026-11-10)

- **Done and merged:**
  - CP1: engine, 3 classes, 7 bots, harness, v0.1 baseline;
  - CP2: MaskablePPO boss `models/mnemos_cp2.zip`;
  - CP3: the Ghost player model;
  - the re-theme to **The Wolf That Remembers** (Little Red Riding Hood; Greymaw the wolf; Red with three upbringings).
- **CP4 is in progress on branch `cp4-wolf-learns`. Nothing is committed.** What it contains:
  - multi-fight training episodes;
  - retraining from CP2 weights;
  - NumPy boss inference with seeded sampling;
  - the adaptive vs frozen experiment (`ai/experiment_cp4.py`);
  - Challenge 04;
  - Pounce balance changes, all student-approved:
    - counters 12 / 9 + 2 per heal / reflect 75%, min 9;
    - a landed Pounce deals ×2 damage;
    - one Pounce is capped at 30 damage;
  - anti-stall rules: Bristle and Foul Bite halve on each repeat;
  - the scripted wolf declared **legacy**.
- **The final cycle-3 retrain finished (2026-11-11):** `models/mnemos_cp4.zip`, 1.5M steps from CP2 weights, with the Foul Bite repeat rule. Its numbers are the **current CP4 state, and CP4 is NOT solved:**
  - **The Pounce is almost unused again:**
    - 0.09 per fight; it was 1.46 before the Foul Bite rule.
    - Its choice barely depends on Ghost confidence (2–3% of allowed turns at every confidence level).
    - Landed Pounces still hit 91%.
    - **Forcing a Pounce whenever the Ghost is ≥90% sure LOWERS Greymaw's win rate against 6 of 7 bots** (scratch probe), so with the current rules a Pounce is genuinely a bad bet.
    - **Untested hypothesis:** Foul Bite spam used to wear players down so that a capped 30-damage Pounce could finish them, and without the spam the Pounce rarely pays.
  - **Classes (player fight wins vs the network, tiers 0–1, synthetic bots):** Bastion 45%, Hexweaver 61%, Trickster 63%. That's an 18-point gap, so the 10-point target is not met. (Before the Foul Bite rule: 20 / 52 / 51.)
  - **Overall:**
    - Greymaw wins 42% of fights and beats Random about 86–94%.
    - Fights last 4–7 turns.
    - Adaptive vs frozen Ghost: no difference (z = 0.04, the ceiling effect with scripted bots).
  - **Your first job:**
    - Find out *why* the Pounce stopped paying. Test the hypothesis with cheap probes, starting from the archived models and the forced-Pounce method in NOTES concept 34.
    - Pick the smallest fix that makes the Pounce a real, confidence-dependent gamble *and* brings the classes within 10 points.
    - Log it, retrain (~16 min) and re-test.
  - **Archived models for comparison** (not committed): `models/mnemos_cp4_{nobuff,buff1,x4,mid,cap}.zip`. Each one's eval CSV is in `reports/training/`.
- **What not to do:**
  - Promote `DEFAULT_MODEL`, update `reports/baseline.json` and tag v0.2 only when CP4 meets its done criteria, and log each in `design/AUTONOMOUS_DECISIONS.md`.
- **Lessons already learned the hard way** (they're in NOTES concept 34):
  - Check the payoff before blaming the AI. An RL agent optimizes the reward you built.
  - Test a balance change cheaply, by forcing actions on an existing network, before spending a 16-minute retrain.
  - Always break results down **per class**. Averages hid a Bastion stall for two checkpoints.
  - Scripted bots are almost perfectly predictable, which makes Pounce success and adaptive-Ghost gains look fake. That's a ceiling effect.

## 3. Definition of "fully completed"

A stranger can open a link on their phone and play a complete, **good-looking, good-feeling** run against a wolf that visibly learns them, and the student has the data and graphs to show it. Every screen must pass the **§4b polish bar and visual review loop**. Concretely:

1. **CP4 finished.**
   - The boss learns when to gamble on the Pounce.
   - The three upbringings are within 10 points of each other in fight win rate against the network.
   - It beats Random 90%+.
   - Fights last 5–10 turns.
   - The fun metrics are near target.
   - CP4 PR merged; v0.2 tagged and a new baseline made on the CP4 network (when the criteria above are met; logged).
2. **Rivals system** built from `design/RIVALS.md` (approved design).
3. **Friendly NPCs with rapport** (new; see §4). Write `design/NPCS.md` first, log it, then build.
4. **CP5: the web game (due Mar 26).**
   - **Engine:** the same Python engine runs in the browser through **Pyodide**, with a JavaScript canvas front end. Portrait 180×320, scaled ×4 with nearest-neighbor. Playable on phones.
   - **AI in the browser:** the boss and the Ghost run in NumPy (`.npz` exports). There is no PyTorch in the browser.
   - **Art:** dark storybook pixel art from the 24-color palette, with programmatic placeholders first. All sprites go through `art/manifest.json`.
   - **The full loop:** fight → study → intel → path → rematch, plus visible learning: the Eye's 4 glow steps, the PREDICTED stamp, eyes in the dark, and relearning lines.
   - **Every intel line is generated from measured data, never hardcoded.**
   - **Also needed:**
     - a title screen;
     - choosing an upbringing;
     - a short tutorial fight;
     - pause and settings (sound, text speed, reduced motion);
     - save/resume a run;
     - a win and loss ending;
     - a credits screen (`CREDITS.md`, open-licensed assets only).
   - Loads in a few seconds on a phone, with no console errors.
5. **Human playtesting pipeline.**
   - Opt-in, anonymous logging, with no names or emails. How consent works at the student's school is a **hard stop**: build the opt-in and consent screen, but add the question to the batch for the student, and don't collect real data.
   - Every player decision is logged **with the visible intent at that moment**, along with path choices.
   - Data goes only to `data/human/`, and synthetic data never mixes in.
   - An experiment mode assigns adaptive vs frozen and records it.
   - A short in-game survey.
6. **CP6: analysis (due Apr 16).** Scripts that turn `data/human/` into the graphs for the presentation:
   - Ghost accuracy per round;
   - boss win rate per round;
   - Pounce success;
   - adaptive vs frozen with standard errors (Challenge 04 math);
   - build and move diversity;
   - survey results.
   - Plus an honest written summary, including null results.
7. **Presentation support (Apr 30).** A list of screenshots and recordings, and a one-page "how the AI works" explainer in the student's words, drafted *with* them, not *for* them.
8. **Later (out of scope unless asked):** an iOS App Store wrapper on the student's Mac.

**Cut order if time is short** (from CLAUDE.md: AI quality over content):
1. Polish beyond the §4b bar (extra animations, extra music tracks). **The §4b bar itself is never cut.**
2. Rivals.
3. NPCs reduced to 2 and fewer rapport levels.
4. Content.

**Never cut:** the learning wolf, visible learning, the human-data pipeline and the experiment.

## 4. New feature: friendly NPCs with rapport (write the design doc, log it, then build)

The student wants **friendly characters Red meets on the journey. As rapport grows, they help.** Design this so it fits the game's core idea (a wolf that learns you) and doesn't break the experiment.

**Constraints**
- All names, looks and stories are **original**. They come from the general Little Red Riding Hood and folk-tale mood only. **Never** use characters, names, designs or story beats from *Night of the Full Moon* or any other game.
- **NPC help must never secretly change the AI.** Anything an NPC does to the Ghost or the boss goes through clearly defined hooks, like Trickster's Obscure and Forget. It's recorded in the decision log, and it appears in the boss observation if it changes the fight.
- **The experiment stays valid.** NPC state (who you met, rapport levels, help used) is logged with the run. In experiment mode, NPC availability is either identical in both conditions or recorded as a variable. Default: identical in both conditions, and logged as a variable. Record the choice in the decisions log.
- Balance: NPC help must not become a dominant strategy (no single NPC in >60% of winning runs). Test it with the balance-analyst.
- No random draw pile, and deterministic seeding everywhere, as for all game content.

**Starting proposal** (use it as your default; refine it from measured balance results):
- **Where you meet them:** a new path option every few rounds, **"a Clearing"**, alongside Draft, Forge and Sanctum. Some NPCs appear only after certain events. For example, the Woodcutter's apprentice turns up only if you've chosen Forge twice.
- **Rapport 0–3 per NPC.** It rises through choices that cost something real: give HP, a card, a keepsake, a skipped reward, or come back to them instead of taking a path reward. It can also rise through small dialogue choices that match the NPC's values. It never rises through grinding.
- **4 original NPCs, each tied to a game system:**

| NPC | Concept | Rapport help (example) |
|---|---|---|
| **The Lamplighter** | Keeps the waystone lanterns lit on the forest road | Rapport 1: tells you how predictable you've been lately, from measured data. Rapport 3: once per run, a lantern flash lowers the Ghost's confidence for one turn, through the Obscure hook. Teaches the player about being modeled. |
| **The Beekeeper** | Lives at the forest's edge and trades honey for stories | Rapport 1: a small heal at the Sanctum. Rapport 3: a salve that cleanses Poison once per fight. This is a real answer to Foul Bite and helps the Woodcutter's known weakness. |
| **The Crow Who Counts** | A talking crow that tallies everything | Rapport 1: reveals one intel habit early. Rapport 3: on one Pounce per run, the crow caws a warning, which reveals the Pounce's prediction like Feint's reveal hook. |
| **The Woodcutter's Apprentice** | Young and eager, carries a hand-axe | Rapport 1: a free upgrade at the Forge. Rapport 3: joins one fight as a 1-turn ally attack. |

- **Greymaw notices.** Optionally, the wolf remembers who helps you: "The Wolf has smelled honey on your cloak." That line must come from measured data, like every intel line. This could tie into the rivals system.
- **Dialogue:**
  - Short, in the wolf-tale voice of `design/RETHEME.md`.
  - All text lives in a data file such as `engine/data/npcs.json`, never hardcoded in UI code.
  - The engine owns NPC rules; the UI only shows them.

**Build plan:**
1. Write a design doc, `design/NPCS.md`, and log the decision in `design/AUTONOMOUS_DECISIONS.md`.
2. Engine rules and data with tests.
3. Bot support in the sims.
4. Balance check.
5. UI in the web build.
6. A persona-playtester pass.

## 4b. Polish and art: the game must look and feel GOOD, not just work

"Done" includes meeting this bar. Placeholders are only a first step, and **a screen counts as finished when it passes the visual review loop below**, not when it works.

**Art direction (from CLAUDE.md §5b–6 and `design/RETHEME.md` §5)**
- Dark storybook pixel art.
- A night forest in cold blues and mossy greens, with Red's hood the only warm color and Greymaw's amber eyes glinting.
- The 24-color palette only, no anti-aliasing, and whole-pixel positions.
- Mood inspiration only. **Nothing resembling *Night of the Full Moon*'s** characters, card frames or UI.

**Art quality bar**
- **Real pixel art, not geometric shapes.**
  - Characters and the wolf use shading: at least 3 tones per material, plus a dark outline or selective outline.
  - Clear silhouettes, readable at 1× (180×320).
- **Greymaw (96×96)** looks ancient and watchful:
  - layered body, base eye, and the 8 habit-eye anchors;
  - idle breathing (2–3 frames) and random blinks;
  - an attack lunge, a hurt flash, and a Startled stagger.
- **Red (32×32):**
  - a different idle for each upbringing (axe / basket / stray-cloak);
  - hit and heal frames.
- **Cards (48×64):**
  - frames by type (Strike red, Technique blue, Ritual violet) and rarity borders;
  - 32×24 art unique to each card (no repeated generic icon);
  - a readable cost gem.
- **Backgrounds:** a layered forest per round band, with at least 3 parallax-free layers and a subtle fog or firefly animation. They get darker as the run goes deeper.
- **UI:** the 16×16 intent icons, 8×8 status icons and 16×16 relic icons all follow one consistent style. The **pulsing violet Pounce eye with "?"** is the most striking icon on screen.
- **NPCs:** each NPC gets a portrait and a small sprite in the same style.
- **Title screen:** the wolf's eyes opening in a dark treeline, Red's hood as the only color, and the game title in the pixel font.

**Game feel (juice)**
- **Cards:**
  - they lift on hover or touch, play with a snap, and have energy-cost feedback;
  - illegal plays give a gentle shake rather than silently failing.
- **Combat feedback:**
  - floating damage, block and heal numbers;
  - a 2-frame white hit flash, and 2–3 px screen shake on big hits;
  - the intent reveals with a short animation.
- **Prediction moments:**
  - the gold **PREDICTED** stamp with a 1-frame flash;
  - the Eye glow in 4 steps;
  - a new habit eye: the screen dims, the eye opens over 3 frames, and the intel line types out.
- **Screens:**
  - smooth transitions (fades or wipes) between fight → study → intel → path;
  - a "The Wolf circles. It is learning your scent..." study screen with animation, never a frozen wait.
- **Reduced motion:** a setting that turns off shake and flashes.

**Sound** (all CC0 or similarly open-licensed, credited in `CREDITS.md`)
- **Sound effects:** card play, hit, block, heal, Poison tick, Pounce charge, Pounce hit and miss, PREDICTED, a new eye opening, UI clicks, victory, defeat.
- **Music:** a quiet ambient forest loop with wind and night birds, and a tenser loop for the fight.
- **Settings:** separate music and sound volume sliders and a mute, remembered between sessions.
- Asset licenses that aren't clearly CC0/open are a hard stop.

**Phone usability**
- Every tap target is at least 44 px on a real phone screen.
- Text is readable without zooming, with good contrast on dark backgrounds.
- No layout breaks at common phone sizes (360×640 up to 430×932) or on desktop.
- Each screen loads without visible pop-in.

**Visual review loop (required for every screen and every animation)**
1. Run the web build locally and open it in a browser at phone size (and once at desktop size).
2. Take screenshots of every screen and key moment: title, upbringing choice, fight, a Pounce, PREDICTED, study, intel, path choice, a Clearing/NPC, victory, defeat.
3. Critique each screenshot honestly against the bar above. Check readability, contrast, palette use, consistency, clutter, and whether it looks like a real game or a prototype. Write the critique and fixes into `design/AUTONOMOUS_PROGRESS.md`.
4. Fix and re-screenshot. Repeat until a screen passes. Keep the before and after screenshots in `reports/screenshots/`; they're great presentation material.
5. Once per milestone, run a **persona-playtester** (Sonnet) in the web build, or through `play_cli` if the browser isn't available to it, focused on feel and clarity: "Did I understand what the wolf was doing? Was anything confusing or ugly?"

**Leave room for the student's own art.**
- Every sprite path and anchor lives in `art/manifest.json`, so hand-drawn sprites (Aseprite/Piskel) swap in without code changes.
- Write `art/HOW_TO_REPLACE_ART.md`: sizes, palette, anchors and frame layout for each sprite.
- The student may want to draw Greymaw and Red themselves. Make that easy, and don't overwrite any art they add.

## 5. Save usage: delegate to Sonnet subagents

The student's plan has limited usage, so keep Fable for the work that needs it:
- **design decisions;**
- **tricky debugging;**
- **AI and RL reasoning;**
- **explaining concepts to the student;**
- **reviewing what subagents report.**

Delegate everything else to subagents running on **Sonnet** (set `model: "sonnet"` on the Agent call):
- **The six testers** in `.claude/agents/` already use Sonnet (`model: sonnet`). Use them as CLAUDE.md §7 says.
- **Routine work goes to Sonnet subagents too:**
  - searching or reading many files;
  - running and summarizing simulations or training evaluations;
  - writing boilerplate (data files, simple UI screens, sprite placeholders, test scaffolding);
  - mechanical refactors and doc updates from notes you give them.
- **Give each subagent a complete, self-contained brief:** files, goal, what done looks like, and what NOT to change (no balance numbers, rewards or design decisions).
- **Check what they report before telling the student it's done.** A subagent's report is a claim, not proof.
- **Don't spawn subagents for tiny tasks** (one file read, one small edit). Doing it yourself is cheaper.
- **Use Haiku** only for trivial lookups, if available.

## 6. How to work (every feature)

1. Plan in small steps. Keep the task list current.
2. Write readable, commented code. Engine, AI, UI and art stay in separate modules. The engine never imports UI or torch.
3. Run `pytest` after each change. Add tests for every new mechanic, one file per mechanic.
4. Run subagents **in parallel**:
   - rules-auditor + sim-tester for engine changes;
   - + ai-evaluator for AI changes;
   - + balance-analyst + persona-playtester + fun-critic for new mechanics or design changes.
   They are independent testers: never verify your own feature yourself as the "independent" check.
5. Fix real bugs. After 3 fix-and-retest cycles on the same problem, log it as an open item and move on (Autonomous mode, rule 4).
6. Append a dated entry to `reports/TEST_LOG.md`.
7. Update `learning/NOTES.md` with any new concept: a paragraph plus file paths. Offer about one "your turn" challenge per major AI feature, in `learning/challenges/`, with a pytest that skips until attempted.
8. Update the CLAUDE.md status and commands.
9. Commit on a feature branch (never directly on `main`), and open and merge PRs per Autonomous mode, rule 3. Commit messages and PRs follow the repo's existing style.

**Known gotchas in this repo:**
- On Windows, scripts using `ProcessPoolExecutor` need an `if __name__ == "__main__":` guard.
- Never run a bare `python -` in Bash, because it waits on stdin forever.
- Edit docs with small Python scripts or the Edit tool, **not** inline PowerShell strings with backticks, which have corrupted docs here twice.
- `tests/test_audit_retheme.py` compares against commit `067182f`. Every balance change (yours or the student's) must be added to its `APPROVED_LATER_CHANGES` list.

## 7. How to start

Don't wait for a reply. Briefly state what you read and the current state, and create `design/AUTONOMOUS_PROGRESS.md` with this plan and rough time estimates against the milestone dates. Then start working through it:
1. Finish CP4.
2. NPC design doc, then NPCs.
3. Rivals.
4. CP5 web build.
5. Playtest pipeline (no real data).
6. CP6 analysis tooling, using synthetic data only to test the scripts.
7. Final report.
