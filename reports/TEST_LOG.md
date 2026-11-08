# Test Log

Dated summaries of every test cycle: version, what changed, results, open issues.

---

## 2026-11-08 — v0.1 + Phase E (Gymnasium environment skeleton, not yet committed)
- **Changed:**
  - The engine can now pause at Mnemos's decision point (`policy=None`, then `commit_intent()`).
  - `ai/features.py` describes cards by features.
  - `ai/gym_env.py`: `MnemosEnv` with a 223-number observation, 11 actions, action masking, ±1 reward and optional shaping.
  - New docs and exercises: `design/AI_DECISIONS.md`, `learning/NOTES.md` (8 concepts), and Challenge 01.
- **pytest:** 821 passed, 6 skipped (Challenge 01, waiting for the student).
  - The Gymnasium `check_env` passes.
  - 30 masked random episodes all end, and masks are never violated.
  - Same seed gives the same episode.
  - MaskablePPO builds and predicts with masks. No training was done.

## 2026-11-08 — **v0.1** (CP1 text prototype, tagged)
- **Changed:** the honesty fixes, all display-only:
  - G1: the enrage Might is included in the shown intent damage and labelled "Enraged".
  - G2: "This turn counts as" says "nothing played yet" before your first card.
  - G3: the Kairos pip says "allowed from next turn".
  - G4: a new "Mnemos has come prepared: <intel line>" event appears whenever a shown habit shaped its intent.
- **pytest:** 811 passed, 0 failed.
- **Simulation:** `reports/sim_v0.1_full.json`, 84,000 runs. 0 crashes, 0 invariant failures, 0 stalls, 0 timeouts.
  - Run win rate 19.3%; class spread 5.4 points.
  - Close-game 29.3%; comeback 36.9%; 0 dead cards; no dominant strategies.
- **Baseline:** `reports/baseline.json` = this report, approved by the student 2026-11-08. The sim-tester compares against it from now on.
- **Known gaps (backlog, FUN_REPORT §R3.3):**
  - Close-game rate is 0.7 points under target.
  - Kairos is right about 71–73% of the time against the noisy bot (target 55–70%).
  - Feint + playing the opposite is a deterministic solve.
  - Hexweaver Rot fights are too short for more than about one Kairos.

## 2026-11-08 — v0.0.4 (Phase D, fun round 3, final)
- **Changed:** F1–F8 (GDD v1.2):
  - class HP 76/80/80
  - enrage from turn 15
  - Kairos guess sampled from beliefs
  - heal habit counts any heal card; new "always_attack" line
  - new readouts: turn_counts_as, certainty (renamed from eye), kairos_ready_in, recent_turns
  - honest Forget/Obscure text
  - close-game target reframed to 30–35% plus comeback ≥ 35%
- **pytest:** 806 passed, 0 failed. The rules-auditor updated its files to v1.2 and added 47 tests in `test_audit_v0_4.py`.
- **Simulation:** `reports/sim_v0.0.4_full.json`, 84,000 runs. 0 crashes, 0 invariant failures, 0 stalls, 0 timeouts.
  - Run win rate 19.3%; class spread 5.3 points.
  - Kairos vs noisy about 71–73%; close-game 29.3%; comeback 36.9%.
- **Personas (tier 0, wins out of 3):** Berserker 0, Mender 3, Planner 3, Deceiver 3.
- **Verdicts:** balance-analyst "ship as is"; fun-critic "good enough to tag v0.1, no blocker".
- **Open:** honesty fixes G1–G4 (FUN_REPORT §R3.4), then the v0.1 tag and baseline once approved. Backlog in §R3.3.

## 2026-11-07 — v0.0.3 (Phase D, fun round 2)
- **Changed:** all 20 approved round-1 changes (A1–E4, GDD v1.1), plus:
  - a 7th bot, "noisy" (the human stand-in)
  - live HP in the run state during a fight
  - status events report the amount actually applied after the cap
  - the invariant cap tightened to the rule cap (Exposed/Sapped 4, Staggered 2)
  - the dominant-strategy metric now excludes each class's starting deck
- **pytest:** 748 passed. The rules-auditor updated its files to v1.1 and added 98 tests in `test_audit_v0_3.py`. No spec mismatches; 5 ambiguities noted.
- **Simulation:** `reports/sim_v0.0.3_full.json`, 84,000 runs, 0 crashes, 0 invariant failures, 0 stalls, 235 timeouts.
  - All 235 timeouts are Bastion × Adaptive (turtle phase).
  - Run win rate 0.02% → 15.3%; average rounds cleared 0.84 → 3.28; 0 dead cards; run variety 0.34 → 0.66.
- **Personas, round 1 → round 2:**
  - Berserker 0/3 → 1/3
  - Mender 0/3 → 0/3, but reached rounds 8, 6 and 7
  - Planner 0/3 → 3/3
  - Deceiver 0/3 → 2/3
- **Open issues:**
  - Class spread is 13 points.
  - Kairos lands 77.9% vs the noisy bot.
  - The heal habit is unmeasurable for natural play, which breaks pillar 3.
  - 235 timeouts.
  - Close-game rate is 29%.
  - Proposals F1–F8 are in `design/FUN_REPORT.md` §R2.4.

## 2026-11-07 — v0.0.2 (Phase D, fun round 1)
- **Changed:**
  - The student's rulings: Exposed/Sapped count down only on turns where they act, Drain counts as an Attack intent, and Hex Bolt's bonus counts only Exposed/Sapped/Venom.
  - The CLI now shows statuses Mnemos applies to the player.
  - The invariant duration bound was raised from 12 to 99. It was a sanity bound in the checker, not a game rule.
- **pytest:** 635 passed. That includes 45 new rules-auditor tests in `tests/test_audit_v0_2.py`.
- **Simulation:** 72,000 runs in `reports/sim_v0.0.2_full.json`. 0 crashes, 0 invariant failures, 0 stalls, 0 timeouts.
- **Fun-testing:** 4 personas plus the balance-analyst and fun-critic. The game is not winnable yet (0.02% run wins, round-2 cliff), and Kairos is solved from both sides.
  - Full details are in `design/FUN_REPORT.md`, with 20 proposed changes (A1–E4) awaiting approval.
- **Open issues:** everything in FUN_REPORT §4.
- **Tooling note:** the six subagents now load by name.

## 2026-11-07 — v0.0.1 (text prototype, Phase C)
- **Changed:** headless engine (`engine/`), all 3 classes + shared pool (36 cards), 5 relics, scripted Mnemos with Kairos, phase change, Recall, frequency-counter memory, 18 measured intel lines, full 8-round run loop, 6 bots, invariant checks, fun metrics, `sim/run.py`, `sim/play_cli.py`, six subagents in `.claude/agents/`.
- **pytest:** 587 passed, 2 xfailed (open design questions). 179 tests are mine, 410 come from the independent rules-auditor (`tests/test_audit_v0.py`).
- **rules-auditor:** found 5 mismatches.
  - Fixed: `end_turn()` kept running after a fight ended.
  - Fixed: Recall's phase-2 share was 13% instead of the GDD's 15%.
  - Fixed: Ward/Guarded block scaled with the round, which the GDD doesn't allow.
  - Open: whether Drain counts as an Attack intent (affects Stand Unbroken).
  - Open: whether Hex Bolt's "any status" includes Might and Staggered.
  - It also listed 12 spec ambiguities, each pinned by a test.
- **sim-tester:** 21,600 runs (all classes × tiers × bots, 300 each). 0 crashes, 0 invariant failures, 0 stalls, 0 timeouts. The recheck after the fixes (7,200 runs) was also clean.
- **Open issues (for Phase D):**
  - The game is far too hard: run win rate about 0%, average 0.84 of 8 rounds cleared, round-2 fight win rate 22%.
  - Kairos lands 90–93% of the time against the Bastion and Hexweaver bots.
  - Dead cards: Bloom of Rot and Forget.
  - Exposed from Unravel can expire without ever making Mnemos hit harder, because it ticks even on turns where Mnemos doesn't attack.
- **Process notes:**
  - Engine bugs found by my own tests: the killing-blow turn wasn't recorded, and the CLI didn't handle PowerShell's BOM.
  - New agent files only load at session start, so this round ran them as general-purpose Sonnet agents that read their `.claude/agents/*.md` instructions.

## 2026-11-07 — v0.0 (setup)
- **Changed:** repo skeleton, CLAUDE.md, README, requirements, .gitignore, virtual environment.
- **Tests:** none yet (no game code).
- **Open issues:** none.
