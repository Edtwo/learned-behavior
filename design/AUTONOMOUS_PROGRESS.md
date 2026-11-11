# Autonomous run: progress

**To resume in a new session, say:** "Continue autonomous mode from design/AUTONOMOUS_PROGRESS.md."
Brief: `prompts/fable_complete_game.md`. Decisions: `design/AUTONOMOUS_DECISIONS.md`.

## Model split (student, 2026-11-11)

From now on **Opus 5.5** does code/backend (CP4 finish, NPC balance, rivals, the Pyodide engine bridge, playtest pipeline, CP6 analysis); **Fable** is used for art, music and visual design (polish bar §4b). Session 2 (Opus) picked up from here.

## Where things stand (session 2, Opus, 2026-11-11 night)

- **v0.2 shipped:** PR #5 merged, tag `v0.2`, new baseline on the CP4 network (v0.1 kept as `reports/baseline_v0.1.json`).
- **Branch `web-engine`** (not merged yet), commits:
  1. NumPy-only boss and Ghost. `ai/boss_view.py` holds the shared observation/mask/intent code; `ai/ghost_numpy.py` has backprop and Adam by hand and matches PyTorch.
  2. Web build: `web/build.py`, `web/src/bridge.js`, Pyodide 0.27.2. Verified in a browser: 40 runs with in-browser Ghost study in 3 s.
  3. NOTES concept 39 and Challenge 05 (backprop).
  4. Playtest pipeline (`analysis/`, `webgame/survey.py`) and the CP6 report, tested on synthetic data only.
- **Running or pending when this was written:**
  - A Sonnet subagent is building the canvas UI in its own worktree (placeholder art plus `art/manifest.json`). Merge its branch into `web-engine` after review.
  - The balance-analyst is checking the friendly folk (`reports/balance_npcs/`).

### RESUME HERE

1. **UI branch:** review the worktree UI branch, merge it into `web-engine`, run `python web/build.py`, start the `web-game` preview (`.claude/launch.json`), and play-test it in the browser.
2. **Consent and survey screens:** add them to the web UI, plus "Save my data" (download JSON in `wolf-playtest-1` format, validated by `analysis/schema.py`). No server, and no real data collection (hard stop).
3. **Folk:** act on the balance report, then decide whether to turn them on by default (log it).
4. **Rivals:** at reduced scope (decision A-007): 3 re-themed archetypes, lost rival fight ≠ end of run.
5. **Wrap-up:** tester subagents, PR for `web-engine`, merge, tag v0.3. Then write `prompts/fable_art_handoff.md` and the final report.

## Plan

| # | Milestone | Due | Status |
|---|---|---|---|
| 1 | Finish CP4, PR, v0.2, baseline | Feb 26 | in progress (see above) |
| 2 | Friendly NPCs (`design/NPCS.md`) | - | design + engine + tests written, balance check and web UI left |
| 3 | Rivals (`design/RIVALS.md`) | - | not started |
| 4 | CP5 web game (Pyodide + canvas), art, sound, polish loop | Mar 26 | engine + bridge done; UI in progress; art/sound/polish = Fable |
| 5 | Playtest pipeline (no real data) | Mar 26 | Python side done; consent/survey/export screens left |
| 6 | CP6 analysis scripts | Apr 16 | done (tested on synthetic data) |
| 7 | Final report and presentation support | Apr 30 | not started |

## Questions batched for the student (hard stops only)

1. **Consent for playtesters.** How does your school want consent handled, especially for testers under 18?
2. **Publishing.** Where should the web build be hosted? I will not deploy it myself.

## What I built and why (session 1, for the student)

- **The Pounce mystery was an exploration problem, not a payoff problem** (decision A-001, NOTES concept 38).
  The last retrain never *tried* the Pounce enough to learn it pays. The older network that did Pounce still won
  more fights under today's rules. Starting training from that network fixed it: the new wolf (`mnemos_cp4_r2`)
  Pounces on 3% / 10% / 31% / 43% of allowed turns as the Ghost's confidence rises, and lands 87%.
  Look at: `python -m ai.cp4_report --model models/mnemos_cp4_r2.zip`.
- **A real bug:** Fog in the Hollow did nothing against the neural wolf. Fixed with an action mask (A-002).
- **The Axe was too weak against the stronger wolf** (33% against 47% and 52%). Axe HP 76 -> 90 and Stray HP
  80 -> 76 bring the classes within about 5 points in the probe (A-003). Not yet confirmed on the final network.
- **A full run was unwinnable** (0.2% run wins; round 2 was a cliff because HP carries over). New rule: Red
  heals 50% of max HP after each won fight at tiers 0-1 (A-005). Probe: about 23% run wins, close games 33%.
- **Friendly folk** (A-004): four helpers, one rapport ladder, all helps through existing hooks. Off by default.
- New tools: `ai/cp4_report.py`, `reports/balance_cp4/difficulty_sweep.py`, `--set` what-ifs in `sim.run`.
