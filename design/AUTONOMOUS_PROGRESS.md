# Autonomous run: progress

**To resume in a new session, say:** "Continue autonomous mode from design/AUTONOMOUS_PROGRESS.md."
Brief: `prompts/fable_complete_game.md`. Decisions: `design/AUTONOMOUS_DECISIONS.md`.

## Where things stand

- **Started:** 2026-11-11, branch `cp4-wolf-learns`, 1,073 tests passing, 24 skipped (challenges not attempted).
- **Now:** milestone 1 (finish CP4).
- **Blockers:** none.

## Plan and rough estimates

| # | Milestone | Due | Estimate | Status |
|---|---|---|---|---|
| 1 | Finish CP4: Pounce by confidence, classes within 10 points, 90%+ vs Random, 5-10 turns, PR, v0.2, baseline | Feb 26 | 1 session | in progress |
| 2 | Friendly NPCs: `design/NPCS.md`, engine, bots, balance | - | 1-2 sessions | next |
| 3 | Rivals (`design/RIVALS.md`) | - | 2 sessions | |
| 4 | CP5 web game (Pyodide + canvas), art, sound, polish loop | Mar 26 | 4-6 sessions | |
| 5 | Playtest pipeline (opt-in, experiment mode, survey). **No real data.** | Mar 26 | 1 session | |
| 6 | CP6 analysis scripts and graphs (tested on synthetic data only) | Apr 16 | 1 session | |
| 7 | Final report and presentation support | Apr 30 | 1 session | |

Cut order if time runs short: polish beyond the bar, then Rivals, then NPCs down to 2, then content.
Never cut: the learning wolf, visible learning, the human-data pipeline, the experiment.

## Questions batched for the student (hard stops only)

1. **Consent for playtesters.** How does your school want consent handled, especially for testers under 18?
   (I will build the opt-in screen, but collect nothing and invite nobody.)
2. **Publishing.** Where should the web build be hosted (GitHub Pages is free and uses your existing account)?
   I will not deploy it myself.

## Log

### 2026-11-11 Milestone 1 started
- Read the brief, CLAUDE.md, GDD, RETHEME, RIVALS, AI_DECISIONS, TEST_LOG, NOTES. `pytest`: 1,073 passed, 24 skipped.
- Built `ai/cp4_report.py`: one command that prints Pounce use by Ghost confidence, per-class and per-bot
  win rates, and what each kind of turn is worth, with optional forced-Pounce and "what if" rule probes.
- Found that the missing Pounce is an exploration failure, not a bad payoff (decision A-001).
- Retraining from the Pouncing network (`mnemos_cp4_r2`, about 17 minutes, PC must stay on).
