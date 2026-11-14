# Autonomous run: progress

**To resume in a new session, say:** "Continue autonomous mode from design/AUTONOMOUS_PROGRESS.md."
Brief: `prompts/fable_complete_game.md`. Decisions: `design/AUTONOMOUS_DECISIONS.md`.

## Model split (student, 2026-11-11)

From now on **Opus 5.5** does code/backend (CP4 finish, NPC balance, rivals, the Pyodide engine bridge, playtest pipeline, CP6 analysis); **Fable** is used for art, music and visual design (polish bar §4b). Session 2 (Opus) picked up from here.

## Where things stand (2026-11-14, Opus): code side DONE -> next is Fable (art, sound, game feel)

- **`main` = v0.3** (tag `v0.3`, PR #6). Everything is merged: the web game, NumPy AI, playtest pipeline + Vercel upload, CP6 analysis, friendly folk, rivals. 1,459 tests pass; independent testers are clean (reports/TEST_LOG.md, 2026-11-14).
- **Old branches** (`web-engine`, `rivals-wip`, `cp3-ghost`, `cp4-wolf-learns`, `retheme-wolf`, `fix-retheme-test-pin`, `claude/*`) are fully merged and safe to delete. Deletion was left to the student.

### RESUME HERE
1. **Art pass (Fable):** start a Fable session with `prompts/fable_art_handoff.md`, on a branch `art-pass` off `main`.
2. **Hosting (student):** HOSTING.md steps 1-5 (Vercel + Upstash). The production branch is `main`.
3. **Open items:**
   - O-4: the Hexweaver+Combo bot wins 98% of tier-0 runs with folk + rivals ON (balance-analyst pass).
   - O-1: Basket vs Random at 88%.
   - O-2: close games at 40%.
   - The Vercel functions are untested until the first real deploy.
4. **After playtests:** `python -m analysis.fetch_playtests`, then `python -m analysis.cp6_report` (CP6, Apr 16).

## What I built and why (session 3, for the student)

- **Rivals are in the game.** Three original hunters (the Gamekeeper, the Hedge-Witch, the Toll-Keeper) who remember you across runs. Their taunts come only from true facts in the Grudge Ledger.
  - Measured problem: rivals made runs much harder (3.6% wins), because a hunt gave no rest. The fix: a won hunt gives the same "catch your breath" heal (decision A-011), which brought it to 9.0%.
  - Rival fights never touch the wolf's memory or the Ghost, and the CP6 analysis skips them, so your experiment still measures only the wolf.
- **The NumPy AI is proven equal to PyTorch.** An independent check: the browser wolf made the same choice on 2,755 of 2,755 decisions. The hand-written backprop study reads players 88.8% of the time vs 89.0% for PyTorch, a difference smaller than its noise (z = -1.5). See NOTES concept 39 and Challenge 05.
- **A lesson from testing:** the game looked broken in the browser ("The Wolf uses Thorn Lash" in a rival fight) after I had already fixed it. The browser was running an old cached copy of the code. Always check you are testing the code you think you are.

## Plan

| # | Milestone | Due | Status |
|---|---|---|---|
| 1 | Finish CP4, PR, v0.2, baseline | Feb 26 | done (v0.2) |
| 2 | Friendly NPCs (`design/NPCS.md`) | - | done (v0.3) |
| 3 | Rivals (`design/RIVALS.md`) | - | done (v0.3) |
| 4 | CP5 web game (Pyodide + canvas), art, sound, polish loop | Mar 26 | playable on phones (placeholder art); art/sound/polish = Fable |
| 5 | Playtest pipeline (no real data) | Mar 26 | done, OFF by default; consent wording + hosting = student |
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
