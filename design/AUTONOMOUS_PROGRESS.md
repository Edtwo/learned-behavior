# Autonomous run: progress

**To resume in a new session, say:** "Continue autonomous mode from design/AUTONOMOUS_PROGRESS.md."
Brief: `prompts/fable_complete_game.md`. Decisions: `design/AUTONOMOUS_DECISIONS.md`.

## Model split (student, 2026-11-11)

From now on **Opus 5.5** does code/backend (CP4 finish, NPC balance, rivals, the Pyodide engine bridge, playtest pipeline, CP6 analysis); **Fable** is used for art, music and visual design (polish bar §4b). Session 2 (Opus) picked up from here.

## Where things stand (end of session 2, Opus, 2026-11-11/12 overnight)

**All pushed to GitHub (Edtwo/learned-behavior):**
- `main`: v0.2 (CP4), tag `v0.2`.
- **`web-engine`**: everything since v0.2, reviewed, tests passing (1,229 passed, 29 skipped), **not merged into main yet**:
  - **NumPy-only wolf and Ghost:** `ai/boss_view.py`; `ai/ghost_numpy.py` with backprop and Adam by hand, matching PyTorch.
  - **The web game:** `web/` (Pyodide + canvas). All screens; autoplay reaches every screen with 0 errors; checked by eye at phone size.
  - **Playtest screens, OFF by default:** `?playtest=1` or `web/src/config.js`. Consent (placeholder wording), survey, save/delete data; the export passes `analysis/schema.py`.
  - **Pipeline and CP6 analysis:** `analysis/`, `webgame/survey.py`; tested on synthetic data only.
  - **Friendly folk:** balance pass A-009; ON in the web game.
  - **Learning:** NOTES concept 39 and Challenge 05 (backprop).
  - **Art handoff:** `prompts/fable_art_handoff.md`.
- **`rivals-wip`**: the Rivals build by a Sonnet subagent at reduced scope (A-007), branched from `web-engine`.
  - Commit `f8bc250` is its main work.
  - Commit `264e4f4` is **unfinished balance tuning**; the agent hit the usage limit mid-way.
  - **Not reviewed, not merged, its tests not re-run.**

### RESUME HERE (any machine)

1. **Set up on a new machine (e.g. the Mac):**
   ```bash
   git clone https://github.com/Edtwo/learned-behavior.git
   cd learned-behavior
   git checkout web-engine
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   python -m pytest -q
   ```
   Models are in git: `models/mnemos_cp4.zip/.npz`, `models/ghost_cp3.pt/.npz`.
2. **Play the web game:**
   ```bash
   python web/build.py
   python -m http.server 8000 --directory web/dist
   ```
   Then open http://localhost:8000. Autoplay test: `?autoplay=1&runs=3&until=all`.
3. **Rivals:** check out `rivals-wip`, run pytest, review against `design/RIVALS.md` + A-007, and finish the balance check (rival fight wins 55-85% for bots; run wins with rivals ON close to OFF). Then wire a Hunt screen into `web/src/screens.js` (the session API needs `rival_profile`), and merge into `web-engine`.
4. **Release:** independent testers (rules-auditor, sim-tester, ai-evaluator), a TEST_LOG entry, a PR `web-engine` → `main`, merge, tag v0.3.
5. **Art:** a Fable session with `prompts/fable_art_handoff.md`.
6. **Hosting:** decided by the student (2026-11-12): **Vercel**, with automatic anonymous data upload. The school doesn't need a formal consent process; the opt-in screen stays, with final wording. Everything is built (`vercel.json`, `api/`, `analysis/fetch_playtests.py`, `web/dev_server.py`) and verified locally. The student does the Vercel steps in `HOSTING.md` (needs their login).

## Plan

| # | Milestone | Due | Status |
|---|---|---|---|
| 1 | Finish CP4, PR, v0.2, baseline | Feb 26 | in progress (see above) |
| 2 | Friendly NPCs (`design/NPCS.md`) | - | design + engine + tests written, balance check and web UI left |
| 3 | Rivals (`design/RIVALS.md`) | - | built on `rivals-wip`, unreviewed, tuning unfinished |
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
