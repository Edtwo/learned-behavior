# Autonomous run: progress

**To resume in a new session, say:** "Continue autonomous mode from design/AUTONOMOUS_PROGRESS.md."
Brief: `prompts/fable_complete_game.md`. Decisions: `design/AUTONOMOUS_DECISIONS.md`.

## Model split (student, 2026-11-11)

From now on **Opus 5.5** does code/backend (CP4 finish, NPC balance, rivals, the Pyodide engine bridge, playtest pipeline, CP6 analysis); **Fable** is used for art, music and visual design (polish bar §4b). Session 2 (Opus) picked up from here.

## Where things stand (session 1 stopped on the usage limit, 2026-11-11)

- **Branch:** `cp4-wolf-learns`. One commit made (`93f3483`). Everything after it is **uncommitted** in the working tree.
- **Milestone 1 (finish CP4) is in progress, not done.** Nothing merged, no PR, no tag, `DEFAULT_MODEL` unchanged.

### RESUME HERE (in this order)

1. **Check the final retrain finished:** `models/mnemos_cp4_r3.zip` should exist (started from
   `mnemos_cp4_r2.zip` under the new numbers, 1.5M steps, about 17 min). If it is missing, rerun:
   `python -m ai.train_boss --timesteps 1500000 --seed 4 --n-envs 7 --fights-per-episode 3 --player-model ghost --init-from models/mnemos_cp4_r2.zip --name mnemos_cp4_r3 --eval-episodes 60 --no-plots`
2. **Run `python -m pytest -q`.** The balance changes (A-003, A-005) broke 38 pinned tests. A Sonnet subagent was
   updating them (tests only) when the session stopped. **Its work is unverified**: check `git diff tests/`,
   make sure no assertion was weakened, and finish any that still fail.
3. **Measure r3:** `python -m ai.cp4_report --model models/mnemos_cp4_r3.zip` (need: Pounce share rising with
   confidence, class gap <= 10) and
   `python reports/balance_cp4/difficulty_sweep.py models/mnemos_cp4_r3.zip 0 40 ""` (need: run wins near 20%,
   close games 30-35%, turns 5-10). Also `python -m ai.evaluate_boss --model models/mnemos_cp4_r3.zip` for the
   90%-against-Random number. If the class gap is over 10 again, that is fix cycle 2 (retune HP with `--set`).
4. If the criteria hold: copy r3 to `models/mnemos_cp4.zip`, promote `DEFAULT_MODEL`, write a new
   `reports/baseline.json` on the CP4 network, update GDD (class HP in section 3, the rest rule in section 9),
   CLAUDE.md status, TEST_LOG, then run the tester subagents, open the PR, merge, tag v0.2.
5. Add a small `tests/test_rest_heal.py` and show the `rest` event in `sim/play_cli.py` (not done yet).
6. Then milestone 2 (helpers): the engine, bots, simulator flag and terminal player are already written and
   tested but uncommitted and **off by default**. Move them to their own branch after v0.2 and run the balance check.

## Plan

| # | Milestone | Due | Status |
|---|---|---|---|
| 1 | Finish CP4, PR, v0.2, baseline | Feb 26 | in progress (see above) |
| 2 | Friendly NPCs (`design/NPCS.md`) | - | design + engine + tests written, balance check and web UI left |
| 3 | Rivals (`design/RIVALS.md`) | - | not started |
| 4 | CP5 web game (Pyodide + canvas), art, sound, polish loop | Mar 26 | not started |
| 5 | Playtest pipeline (no real data) | Mar 26 | not started |
| 6 | CP6 analysis scripts | Apr 16 | not started |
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
