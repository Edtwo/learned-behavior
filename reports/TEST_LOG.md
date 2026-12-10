# Test Log

Dated summaries of every test cycle: version, what changed, results, open issues.

---


## 2026-11-26 — A-054: Classes v2 (Woodcutter / Hedge Witch / Huntsman) + UI pass + music (branch `classes-v2`)
- **Changed:** three class mechanics (Grit, Brews/Cauldron, Shots/Arrows/Aim; `design/CLASSES_V2.md`), card pools
  re-sorted (33 rewritten, 29 new, 9 to shared, 62 retired), tuning pass from the testers, 3 class habits + intel
  lines, AI inputs +7 (card features shot/brew/grit, class resources), new `models/ghost_v2` and `models/mnemos_v2`
  (DEFAULT). Web: sharp handwritten UI text, readable hand names, new class screen, mechanic card art, Huntsman bow
  sprite, recorded music (`web/src/music/`, the student's MusicGPT tracks).
- **pytest:** 2,213 passed, 34 skipped, 3 xfailed. New `tests/test_classes_v2_audit.py` (178, rules-auditor);
  ~90 older tests updated to the new cards (A-054 comments); golden hashes regenerated.
- **rules-auditor:** no engine mismatches (only doc drift: 6 starting Arrows, now documented).
- **ai-evaluator:** Wolf 86.7% vs Random (target 90%, prior wolf ~88%), class gap 2.9 pts; Pounce use rises with
  Ghost confidence 3% -> 7% -> 19% -> 37%; Ghost beats the counter on every bot (hidden hand: random .46, greedy .98,
  combo .75); study 0.016 s mean. Training curve flat (transplant start ~10 pts below the draw wolf, not recovered).
  A second run with more exploration (`mnemos_v2b`, lr 4e-4, entropy 0.03) was worse (Pounces more, lands less:
  77% vs 84% vs Random), so `mnemos_v2` stays.
- **sim (act mode, neural wolf, 7 bots x 3 classes x 60, tier 0, after tuning):** run wins Woodcutter 10.7% /
  Witch 13.6% / Huntsman 10.0% (spread 3.6, was 6.0 before tuning and 15 with the scripted wolf); 0 crashes,
  0 invariant failures, 0 stalls. Reports in `reports/classes_v2/`.
- **fun-critic:** close games 41% (target 30-35%, still high), comebacks 51%, choices 5.1/turn, run variety 0.86
  (up from 0.72). Biggest problems: setup cards (Aim, Poison payoffs) under-picked by bots while payoffs dominate;
  Huntsman tricks unpicked; intel generic (now 3 class habits).
- **Open:** Wolf below 90% vs Random; Huntsman trick cards still rarely picked by bots (made cheaper; needs human
  playtests, bots do not understand them); 46 cards under 5% pick rate (bot taste, check with humans);
  `reports/baseline.json` NOT updated (needs the student's approval).

## 2026-11-18 — A-034: the night reaches the Wolf, campfires burn low (branch `roguelike-acts`)
- **Changed:** act mode only. Act boss and stalk get +0/0/0/12% HP and +0/0/0/5% attack damage by night stage
  (Dusk/Dark/Deep Night/Witching Hour); campfire rest heals 30/30/28/24% of max HP by stage (state shows the amount);
  act 1-2 boss HP mult 1.05/1.45 -> 0.95/1.35. Wolf fight logs record the night stage (experiment control variable).
- **pytest:** 1,815 passed, 34 skipped. New `tests/test_night_wolf.py` (8); `test_night.py` and `test_campfire.py`
  updated. Old-mode golden hashes unchanged.
- **Sims** (`reports/balance_night/`, neural Wolf + Ghost, folk on, 1,260 runs per probe, tier 0): 0 crashes, 0
  invariant failures, 0 stalls. Control (night changes nothing): run wins 15.2%, boss win long/short routes 52/67%.
  Applied (`r3_t0`): run wins 12.3% (14.4% without Random), boss win long/medium/short 46/56/66%, boss by act
  55/53/51%, boss at witching hour 40% (control 45%). Rounds 1-2 (stronger Wolf every stage) gave 7.5% / 9.6%.
- **Not run:** browser autoplay (no web code changed; narrowed scope), tier 1 probe.
- **Open:** run wins 12.3% slightly under the 13-18% goal; Stray 5.7%. `reports/baseline.json` not updated.

## 2026-11-18 — card balance pass (A-043) + remedies (A-042) + Mother's gift (A-041) (branch `roguelike-acts`)
- **Changed:** 7 cards (Grandmother's Wine, Honey Cake, Heartwood, Timber!+, Bitter Harvest, Settle the Score,
  While It Stumbles), measured with `reports/balance_cards/probe.py` (pick rate, win share, lift per card).
  Remedies and Mother's gift are web-game only (off in sims).
- **Sims** (1,260 runs per probe, tier 0, neural Wolf + Ghost, folk on): 0 errors. Run wins 14.4% -> 13.1%; by
  class Defender 17.1 / Poisoner 11.4 / Trickster 10.7 (spread 6.4 points, was 8.4).
- **pytest:** 1,839 passed, 34 skipped. 4 old-mode golden hashes regenerated (runs that draft the changed cards).
- **Browser:** remedies used in a fight (Ash Powder), Peddler shelf drawn, Mother's gift scene; autoplay 2 runs, 0 errors.
- **Open:** heal cards still the strongest; rarely-picked setup cards need human data; remedies' balance effect
  unmeasured (bots don't use them). `reports/baseline.json` not updated.

## 2026-11-18 — Stray balance pass (A-036) + unlocks (A-035) + shorter How-to page (branch `roguelike-acts`)
- **Changed:** the Stray's fully blocked blows Startle beasts/elites/rivals; Stray HP 84 -> 90; Duck the Branches
  10/13 Block. Unlocks between runs (7 milestones, Hunger tiers). "How the Wolf Hunts" cut to 3 one-line rows.
- **Sims** (`reports/balance_stray/`, 1,260 runs/probe, tier 0, neural Wolf + Ghost, folk on): 0 errors, 0 crashes,
  0 invariant failures. Run wins 14.4%; by class Axe 19.8 / Basket 11.4 / Stray 11.9% (was 22.4 / 13.3 / 6.2 at 630 runs).
- **Browser:** class screen (Hunger + next goal), end screen (unlocks), How-to page checked; 0 errors.
- **Open:** the Axe leads by 8 points; independent testers not run on A-035/A-036. `reports/baseline.json` not updated.

## 2026-11-17 — roguelike Phases 3-4: ? events and the night (branch `roguelike-acts`; A-031 to A-033)
- **Changed:** act mode only. ? stops (~22% of nodes; event 85 / beast 10 / Peddler 3 / chest 2%) with 12 data-driven
  storybook events (`engine/data/events.json`, `engine/mysteries.py`); the night timer (+1 per stop, +1 per 2 fight
  turns; Dusk / Dark / Deep Night / Witching Hour at 0 / 12 / 18 / 24 give beasts and elites +0/10/25/50% HP,
  +0/5/12/30% damage, +0/10/25/50% thread; reset after each act boss; the Wolf is never changed); heal cards offered at
  weight 0.15 in act-mode card offers. Bots, play_cli, web session v0.7-mysteries, playtest schema keys, placeholder web
  event screen and night labels.
- **pytest:** 1,807 passed, 34 skipped, 0 failed. New: `test_mysteries.py` (24), `test_night.py` (14),
  `test_heal_offer_weight.py` (4). Golden hashes for `map=False` and `map="stretch"` unchanged.
- **Sims** (`reports/balance_events/`, neural Wolf + Ghost, folk on, 7 bots x 3 classes x 60 seeds = 1,260 runs per
  probe, invariant checks on; plus scripted-Wolf invariant sims tiers 0-1): 0 crashes, 0 invariant failures, 0 stalls,
  0 errors. Tier 0 final (`final_t0` = `r3_t0`): run wins 15.0% (17.5% without Random), Wolf boss by act 55 / 53 /
  61%, class spread 18 points (Stray 6.9%), 4.1 ? stops and 3.3 events per run. Night at the act boss: 25 on average
  (short routes 20, long routes 29). Beasts beaten by stage 97 / 76 / 63 / 50% (night-off control: 97 / 81 / 75 /
  72%). Long routes reach the boss with 57% HP vs short 71%, but the night's own share is small: long-route HP at the
  boss 57.1% vs 58.3% with the night off, run wins 15.0% vs 15.2%. Tier 1: run wins 6.6% (night off 7.1%), boss
  35 / 40 / 58%. Heal cards in tier-0 winning runs: Honey Cake 74% -> 56%, Wine 61% -> 48% (A-033).
- **Browser:** autoplay (seed 7) reached the ? event screen, an upgrade card choice and the night labels; 0 JS errors.
- **Open:** the night bites late beast fights but hardly changes whole-route outcomes (the campfire before the boss
  and the beast escape soak it up); act-3 boss win (61%) is again above acts 1-2 at tier 0; Stray far behind; tier-0
  run wins 15%. `reports/baseline.json` not updated.


## 2026-11-17 — roguelike Phase 2: thread and the Peddler (branch `roguelike-acts`; A-026 to A-030)
- **Changed:** act mode only. Thread (start 99; won fights drop 10-20 / 25-35 / 95-105), the Peddler node (~5% of
  nodes + one guaranteed per act in rows 7-11; 5 cards with one at half price, 3 keepsakes, card removal 75 +25,
  leave any time), 3 thread keepsakes (Magpie Feather, Spool of Red Thread, The Peddler's Favour), bots that shop,
  play_cli and web session v0.6-peddler, placeholder `drawPeddler` web screen, playtest schema keys. Act-3 Wolf boss
  HP x1.6 -> x2.6 (A-029). No card nerfs (A-030).
- **pytest:** 1,766 passed, 34 skipped, 0 failed. New: `test_thread.py` (14), `test_peddler.py` (21). Golden hashes
  for `map=False` and `map="stretch"` unchanged.
- **Sims** (`reports/balance_shop/`, neural Wolf + Ghost, folk on, 7 bots x 3 classes x 60 seeds, invariant checks on):
  0 crashes, 0 invariant failures, 0 errors. Tier 0: Wolf-boss win rate by act 59 / 51 / 46% (target 55-65 / 45-55 /
  40-50; was 57 / 47 / 81% before A-029), run wins 12.2% (14.3% without the Random bot), class spread 12.9 points
  (Stray 4.8%), close games 34%, comebacks 48%, fights 8.0 turns. Tier 1: 38 / 38 / 41%, run wins 4.8%. Peddler:
  1.2 visits, 1.0 removals, 0.8 cards and 0.3 keepsakes bought per run; 266 thread earned, 181 spent.
- **Browser:** autoplay (seed 7) reached the Peddler, 0 JS errors, finished the run.
- **Open:** Honey Cake 81% / Wine 61% of winning runs (nerf what-if failed, A-030); the Crow 75% and the Apprentice
  68% of folk-on wins; tier-0 run wins under 15%; Stray far behind. `reports/baseline.json` not updated.


## 2026-11-17 — roguelike Phase 1: acts, elites, stacking keepsakes (branch `roguelike-acts`; A-020 to A-024)
- **Changed:** `Run(map=True)` = act mode (3 acts x 12 rows + Wolf boss, row 1 fights, row 6 treasure, campfire
  before the boss, elites from row 5, one optional Wolf stalk per act); campfire rest 30% or forge; no per-fight heal,
  act-boss heal full (t0-1) / 75% of missing (t2-3); 9 elites; 27 keepsakes with tiers and stacking (data hooks);
  rewards after every fight, elite/stalk + keepsake, boss rare card + 1 of 3 boss keepsakes; the Ghost studies every
  fight (light study after non-Wolf fights, full study + intel before Wolf fights) and logs shadow guesses in beast
  fights. Web session v0.5-acts; minimal campfire/new-stop UI; play_cli/sim.run `--map [acts|stretch]`.
- **pytest:** 1,691 passed, 34 skipped, 0 failed. New: `test_acts_map.py` (79), `test_campfire.py` (10),
  `test_elites.py` (14), `test_keepsake_stacking.py` (20), `test_study_every_fight.py` (6). Older map tests now run
  the stretch map explicitly; retheme audit allows keepsakes added after the original five.
- **Sims:** 0 crashes, 0 invariant failures, 0 stalls (`invariants_all_bots.json`: neural, map+folk+rivals, all 7 bots,
  3 classes, tiers 0-1, 20 seeds; `invariants_scripted.json`). Balance after 3 tuning rounds (`final_t0/t1.json`):
  tier-0 run wins combo 24.2%, greedy 2.5%, turtle 15.8%, healer 36.7%; tier 1 combo 18.3%, greedy 0.8%. Act 1
  cleared (t0): combo 62%, greedy 40%, turtle 28%, healer 93%. Top keepsake in wins 51% (limit 60%).
- **Browser:** autoplay seed 100: 0 errors, campfire/relic/study/intel screens reached.
- **Not run:** the six independent testers (rules-auditor, sim-tester, ai-evaluator, balance-analyst,
  persona-playtester, fun-critic) on this branch; adaptive-vs-frozen experiment in act mode.
- **Open:** greedy bot near 0%, combo above band, Stray lags (12% vs 20-28%), Honey Cake and the Crow over 60% of
  winning runs; balance numbers wait on the student.

## 2026-11-15 — draw-pile web display + forest map (branch `draw-pile`)

- **Changed (web only, no rules):** `web/src/trail.js` (new forest node map for the Path), fight pile counts and discard animation, scrolling deck grids, forced-Pounce and reshuffle feedback, and a fix for card taps (hand position was used as the deck slot, so taps played the wrong card).
- **Browser autoplay:** before the tap fix, 12 runs, 0 errors, but relic and victory never reached (Red lost early). After: `?autoplay=1&runs=3&until=all`, seeds 200 and 201: 0 errors, no screen missing, one full win.
- **Not run:** pytest (no Python changed), persona playtest, real phones.
- **Open:** real roguelike map needs engine work; balance and baseline still wait on the student.

## 2026-11-15 — draw pile (branch `draw-pile`; decisions A-014/A-015)
- **Changed:** real draw pile (10-card start = 5 core + 2 basics + 3-pick opening draft; hand of 5; discard + reshuffle; no card cooldowns; no deck cap; copies allowed). The hand is logged every turn (`hand`, `available`, `possible`, `forced`); intel habit rates only count turns where the choice was possible; forced turns are out of intel/accuracy and a Pounce on one is a plain hit. The Ghost takes the hand as input (trained shown + hidden); the Wolf never sees the hand. New models `ghost_draw.pt/.npz`, `mnemos_draw.zip/.npz` (observation 223 -> 87, weight-transplanted from CP4, 1.5M steps; the first run died at 1.1M when the PC slept, finished from the 1.0M checkpoint for 500k more).
- **pytest:** 1,502 passed, 34 skipped (challenges not attempted), 0 failed. New: `tests/test_draw_pile.py` (21), `tests/test_audit_draw_pile.py` (26, independent rules-auditor). ~200 older tests updated to the new rules (cooldown tests replaced by discard/reshuffle tests); `tests/data/rivals_off_golden.json` re-captured because every seeded game changed on purpose.
- **Bugs found by the testers and fixed (cycle 1 of 3):** Catch Your Breath could reshuffle and draw itself (rules-auditor); two copies of it could draw each other back for endless energy, "energy out of range: 11" in 42 scripted / 10 neural runs (sim-tester, ai-evaluator). Fix: a played card reaches the discard only after its effects, and mid-turn draws never reshuffle. Re-run: 0 crashes, 0 invariant failures, 0 stalls in 25,200 scripted + 25,200 neural runs; 3 timeouts (bastion + turtle bot, tier 0-1).
- **sim-tester, neural Wolf + Ghost, baseline settings (300 games/cell, seed 0)** vs `reports/baseline.json` (CP4, all cards): run wins 5.95% -> 12.4%; fight wins 57.6% -> 72.4%; rounds cleared 1.28 -> 2.29; fight length 7.2 -> 7.35 turns; Pounce success 92% -> 87%. By tier t0-t3: 17.3/5.7/0.7/0 -> ~31/15/6/1%. Class run wins: Axe 12.1%, Basket 17.9%, Stray 7.0% (spread 10.9 points, just over the 10-point target; was 3.3). Combo bot 23% -> 51%. `reports/baseline.json` NOT updated (needs the student's approval).
- **ai-evaluator:** single fights vs Random **92.4%** (target 90%, CP4 86%); turtle 71%, noisy 57%, adaptive 51%, greedy 45%, healer 37%, combo 30%. Ghost on 54k unseen non-forced turns: **hand hidden (what the Wolf uses) 76.8%**, hand shown 82.1%, +study 76.4%, counter 66.3%, always-attack 69.3%. Pounce use by Ghost confidence 2/6/17/28% of allowed turns (CP4 7/14/36/46%): about half as often, still rising with confidence; ~0.3 Pounces per single fight (CP4 ~1.2). Adaptive vs frozen Ghost (40 games/cell, re-run after the fix, 0 errors): read 83.0% vs 83.1%, Wolf fight wins 18.4% vs 17.7%, Pounces/fight 0.64 vs 0.52: **no measurable benefit from studying** in synthetic runs. Study time mean 0.03 s, max 7.2 s (under 60 s).
- **fun-critic:** close games 52% -> **32%** (target 30-35%, now met), comebacks 61% -> 41% (>= 35%, met), meaningful choices 5.1 -> 4.8, fight length 7.35. **Fails:** Catch Your Breath is in 90.9% of winning runs (was 60.7%, limit 60%); run variety 0.73 -> 0.57. Intel lines are far more varied (e.g. skip_drafts 7 -> 1,039 unlocks). There is no per-turn repetition metric yet, so "less of the same combo" is not measured directly.
- **balance-analyst** (suggestions only, nothing applied): (1) Catch Your Breath is the dominant card: try cost 1, or a 2-copy cap; (2) Duck the Branches block 7 -> 10 (Stray is the weakest class); (3) Honey Cake is over-picked and net negative: heal 9 -> 7 or cost 2; (4) re-check the Basket status engine (Wolfsbane Brew, Nettle Rash, Wormwood Smoke) after (1); (5) leave the Pounce for now; (6) Forge fell from 19.7% to 2.4% of path choices, Skip rose 1.9% -> 19.2%.
- **Not run:** persona-playtester (play_cli works with the opening draft, but personas are slow and costly; better after the balance decisions); browser autoplay of the web build (the Draft/Forge card grid overflows with 10+ cards, a to-do).
- **Open:** the balance items above (student's call); Stray 7%; the adaptive Ghost shows no edge over frozen in synthetic runs; 3 turtle timeouts.

## 2026-11-14 — art pass (branch `art-pass`): display only
- **Changed:** the whole web front end's look, feel and sound (`web/src/`), `art/manifest.json` v2, fonts, `CREDITS.md`. Nothing in `engine/`, `ai/`, `webgame/`, `analysis/`.
- **pytest:** 1,459 passed, 29 skipped (unchanged).
- **Browser autoplay** (`?autoplay=1&runs=3&until=all&seed=200`, 390x844): 0 errors over 5+ runs; screens reached: title, how-to, class, fight (rounds 1-6), study, intel, path, draft, forge, relic, clearing, a Hunt, settings, defeat. No run was won in that sample, so the victory screen was checked by forcing the end state to "won" (it renders; the win path itself is unchanged engine code).
- **Real-time play-through** (timer-driven, same tap targets): approach, deal, card play, the Wolf's card, hits, help notes, page turns: 0 console errors.
- **Sizes checked:** 360x640, 390x844, 1280x800 (letterboxed, fills the height).
- **Drop-in art:** a PNG listed in `"available"` replaced Red with no code change.
- **Not tested:** real phones (frame rate, touch, sound on iOS Safari); sound was not listened to by a person; the independent testers were not run (no rules changed).
- **Open issues:** see `design/AUTONOMOUS_PROGRESS.md` ("Code to-do", "Questions for the student").

## 2026-11-14 — v0.3: the game in the browser (web build, NumPy AI, playtest pipeline, folk, rivals, Vercel)
- **Changed:**
  - NumPy-only wolf and Ghost: `ai/boss_view.py`; `ai/ghost_numpy.py` with backprop and Adam by hand.
  - Pyodide web game (`web/`).
  - Playtest screens and automatic anonymous upload (`api/`, `vercel.json`).
  - CP6 analysis (`analysis/`).
  - Friendly folk balance pass (A-009); rivals with a rest after a won hunt (A-011). Both are ON in the web game and OFF in sims.
  - Decisions A-007 to A-011.
- **pytest:** 1,459 passed, 29 skipped.
- **rules-auditor:** 0 mismatches, 26 new tests (`tests/test_audit_v03.py`). A stale `run.hunt` after another path was cleared (fixed).
- **sim-tester (seed 7100):** 0 crashes/invariant failures/stalls/timeouts in ~17k runs. Neural, all tiers, vs baseline: no combo moved >10 points (5.6% vs 6.0% run wins); the NumPy refactor shows no shift. Folk + rivals ON (tiers 0-1): 8.0% run wins, class spread 9.3 points.
- **ai-evaluator:** NumPy boss = PyTorch on 2,755/2,755 decisions. The Ghost before study is identical. After study, accuracy over 210 runs is 88.8% (NumPy) vs 89.0% (PyTorch), paired z = -1.46 (not significant). A study step takes ~30 ms. No torch/gymnasium is loaded in the web path.
- **Browser:** autoplay reaches every screen including the Clearing, the Hunt and rival fights, with 0 errors. The playtest send path was verified via `web/dev_server.py`.
- **Open:** O-4: with folk + rivals ON, the Hexweaver+Combo bot wins 98% of tier-0 runs (outlier; needs a balance-analyst pass). The Vercel functions are untested until the first real deploy (HOSTING.md step 5). O-1 to O-3 are carried over from v0.2.

## 2026-11-11 — v0.2 candidate: CP4 final (autonomous run + finish, branch `cp4-wolf-learns`)
- **Changed (decisions A-001 to A-006 in design/AUTONOMOUS_DECISIONS.md):** warm-start retrain fixed the missing Pounce (exploration); Fog in the Hollow now masks the neural wolf's Pounce; Axe HP 76→90, Stray 80→76; "catch your breath" rest heal after every won fight (50/50/40/30% by tier); `DEFAULT_MODEL` = `models/mnemos_cp4.zip` (= r3), `--boss neural` defaults to the Ghost; friendly folk built but OFF by default.
- **pytest:** 1,196 passed, 24 skipped.
- **rules-auditor:** 0 mismatches, 34 new tests (`tests/test_audit_cp4_final.py`). Pinned ambiguities: Timber! is a flat 10 (no Fury/Torn); tier 3 Sanctum is 25% in data but the GDD row reads tier-2-only; relic rounds stack rest + 15% (~65% at tier 0); Beekeeper's gift waits for the next actual Draft.
- **sim-tester (seed 5000):** 0 crashes/invariant failures/stalls/timeouts in ~25,000 runs; CP4 neural reproduces `reports/sim_v0.2_full.json` within 7.7 points per combo (run wins 6.0% all tiers, 57.6% fight wins, 7.2 turns, class spread 3.2). Scripted wolf: 28.9% run wins. Folk ON lowers bot run wins 11.7% → 9.7% (tiers 0–1): investigate in the NPC balance check. **Found: `reports/baseline.json` was never replaced** (still v0.1).
- **ai-evaluator (seed 730000):** Pounce share by Ghost confidence 6/20/41/51%, 1.2 per fight, ~90% land (Ghost + multi-fight setup; only 48% in single fights vs Random). Classes 58/61/63 (gap 5). vs Random single fights 88.4% ± 0.9 (target 90%): a real but small miss, entirely Hexweaver at tiers 0–1 (61%/75%). Exploration explanation supported by the training CSVs but rests on single runs. Confident Pounce only ~1 HP better per turn than Snapping Frenzy. Adaptive vs frozen Ghost not significant (z ≈ 0.3–1.0).
- **Open issues:** O-1 Hexweaver vs Random at low tiers (90% target), O-2 close games 40% (target 30–35%), O-3 Turtle bot as Axe never attacks (bot issue), tiers 2–3 near 0% run wins vs the neural wolf, folk balance, GDD tier-3 Sanctum row wording.

## 2026-11-08 — CP4: Greymaw learns to gamble (branch `cp4-wolf-learns`, not yet committed)
- **Changed:**
  - Multi-fight training episodes with shared memory; the Ghost studies between fights (`ai/gym_env.py`).
  - Retraining from CP2 weights (`--init-from`); new model `models/mnemos_cp4.zip` (1.5M steps, ~17 min).
  - NumPy boss inference, `.npz` export, seeded sampling for human play (`ai/mnemos_policy.py`, `sim/play_cli.py`).
  - `--player-model ghost-frozen`; `ai/experiment_cp4.py` (adaptive vs frozen Ghost).
  - **Balance (student-approved):** Pounce counters 8→12 / 6→9 / reflect 50%→75%, min 6→9; a landed Pounce deals ×2 (`kairos.hit_mult`). GDD §6.3 updated.
  - Tests: `tests/test_cp4.py` (10), 3 new critical-hit tests in `tests/test_kairos.py`; Pounce tests read numbers from config; older formula audits run with `no_pounce_crit`; the re-theme audit lists the approved changes.
  - Challenge 04 (`learning/challenges/challenge_04_noise.py`); NOTES concepts 31–37.
- **pytest:** 1,032 passed, 24 skipped (challenges not attempted).
- **Results (synthetic bots):** Pounce 0.76 per fight, 91% land, chosen more often when the Ghost is confident (5% → 40%). Player fight win rate 40% (CP2 boss 54%, scripted 62%), ~7 turns per fight. **sim-tester (25,200 scripted + 8,400 neural runs, reports/sim_cp4/):** 0 crashes, 0 invariant failures, 0 stalls; neural boss 8 timeouts per 4,200 runs (0.1%). The buff ALSO hits the scripted boss: bot run wins 19.3% -> 1.3% vs baseline (HEAD control reproduces baseline exactly, so the drop is entirely the buff). Needs a difficulty decision. Adaptive vs frozen Ghost: +0.8 points, z = 0.6 (no measurable difference: ceiling effect with scripted bots).
- **Tuning history:** no buff → 0 Pounces; doubled counters → ~0 Pounces; doubled + ×2 → Greymaw 73% fight wins (too strong); middle + ×2 → final.
- **Independent testers (cycle 1):**
  - **rules-auditor:** 0 mismatches; 33 new tests (`tests/test_audit_cp4.py`); suite 1,065 passed. Pinned: ×2 applies to the whole counter after tier/Might/statuses; Turnabout counts damage into Block as dealt; env between-fight heal is a fixed 30% (tiers 2–3 Sanctum is 25%).
  - **sim-tester:** 0 crashes/invariant failures/stalls; bot run wins vs scripted boss 19.3% → 1.3% (caused entirely by the Pounce buff; HEAD reproduces baseline).
  - **balance-analyst:** (1) CRITICAL: the neural boss walls Bastion with Bristle + Foul Bite (players win ~2% of fights, 13+ turns; CP2 does the same: 0%), so this predates CP4 and is reward hacking (stalling wins under ±1 reward). (2) Pounce overpowered via ×2: avg 24–35 per landed Pounce, max seen 100 (one-shot). (3) Glass of Lethe in 70% of winning scripted runs (small n).
  - **ai-evaluator:** CP4 vs Random 80.5% (t0) / 86.3% (t1), below the 90% CP2 target (CP2 on the current rules: 84.3 / 91.7). Turtle regressed (CP2 80.8% → 60.7%). Pounce choice rises with confidence (4 / 18 / 27 / 37%), so Q1 was not reproduced. NumPy = PyTorch on 4,827/4,827 decisions. Ghost study 0.005 s. Adaptive vs frozen z ≈ 0.35; experiment can't test relearning yet (runs end in rounds 1–2, the adaptive bot never switches style within a run).
- **Fix cycle 2 (student-approved):** Bristle halves on repeat (14 → 7 → 3); one Pounce capped at 30. Retrained: vs Random 90.9%, Pounce 1.46/fight, 91% land; but the network switched to Foul Bite spam vs Bastion (20% fight wins).
- **Fix cycle 3 (student-approved):** Foul Bite Poison halves on repeat (4 → 2 → 1); scripted wolf Pounce bar 0.55 → 0.80. Classes vs the cycle-2 network: Bastion 44%, Hexweaver 54%, Trickster 54%. Scripted wolf still ~2% bot run wins (bots ~100% predictable): **declared legacy** by the student; next baseline on the CP4 network. Suite: 1,073 passed.
- **Final cycle-3 retrain (2026-11-11, `models/mnemos_cp4.zip`):** Pounce 0.09/fight (was 1.46), flat vs Ghost confidence (2–3%), 91% land; forcing confident Pounces lowers Greymaw's win rate vs 6/7 bots. Player fight wins: Bastion 45%, Hexweaver 61%, Trickster 63% (gap 18). Greymaw 42% fight wins; adaptive vs frozen z = 0.04. CP4 not yet solved; handed to the autonomous run.
- **Open issues:** design/AI_DECISIONS.md CP4 Q1–Q7.

## 2026-11-08 — Re-theme: The Wolf That Remembers (branch `retheme-wolf`, not yet committed)
- **Changed (names and text only; design/RETHEME.md, approved):**
  - Mnemos is now **Greymaw, the Wolf That Remembers**; Red has three upbringings (the Ways of the Axe, Basket and Stray).
  - All 36 cards, 5 keepsakes, 11 intents and 4 Pounce counters are renamed.
  - Statuses display as Torn, Weary, Fury, Poison and Startled.
  - The 19 intel lines and 4 relearning lines are rewritten in the Wolf's voice with **the same measured triggers**.
  - Path names were added for the 8 rounds.
  - The terminal player is fully re-themed (portrait/web UI comes in CP5).
- **Unchanged:** ids, numbers, rules, AI, code identifiers. The GDD keeps the old placeholder names for rules.
- **pytest:** 1,019 passed, 19 skipped. The rules-auditor added `tests/test_audit_retheme.py` (30 tests) and updated 11 of its wording-only tests to read names from the data.
- **sim-tester:** the default 25,200-run batch is **identical, number for number,** to the pre-rename CP3 run, so the rename changed no behavior.
  - The only difference was the order of two `dominant_strategies` lists. It comes from set ordering in `sim/metrics.py` and is now sorted.
- **Process note:** an inline PowerShell edit swallowed a backtick escape in two docs, which are now repaired. Doc edits go through script files from now on.

## 2026-11-08 — CP3: the Ghost player model (local, not yet committed)
- **Changed:**
  - `ai/ghost.py`: Ghost features (231), MLP, `GhostPredictor` with record, predict and adapt, NumPy inference.
  - `ai/train_ghost.py`: behavior cloning, split by run, early stopping.
  - `ai/evaluate_ghost.py`: compares against "always attack", the counter, the Ghost and the Ghost+study, with recall per category.
  - Engine hooks: `Fight(predictor=)`, `predict_next`, `on_turn_open`, and `Run(predictor=)` with a study step between rounds.
  - `--player-model counter|ghost` in `sim.run` and `sim.play_cli`. The default stays the counter.
  - The simulator reuses one worker pool, which cut a Ghost sweep from 111 s to 25 s.
  - **PYTHONHASHSEED fix** in `engine/habits.py`, with a regression test.
  - `models/ghost_cp3.pt` (156 KB), notes 21–30, and Challenge 03.
- **Results (synthetic, fresh seeds):**
  - Ghost 90.7% vs counter 76.9% vs always-attack 80.4%. The independent seed gave 89.7 / 76.3.
  - Noisy bot: Ghost 83.7% vs always-attack 85.3% vs counter 75.2%.
  - Recall: defend 63% (counter 44%), heal 17% (7%), setup 16% (4%).
  - Study (10 steps): −0.7 pts on seen styles, +2.5 on unseen styles (leave-one-out; turtle 66% → 77%). Mean study time 0.02 s.
  - Live with the scripted boss: Kairos success 78.7% → 83.7% (solid); player win rate −1.6 pts (within noise).
- **pytest:** 989 passed, 19 skipped (Challenges 01–03).
- **ai-evaluator:** claims confirmed on seed 777000. Calibration is good overall (expected calibration error 0.005) but overconfident on unpredictable bots. It flagged class imbalance, which is now measured.
- **rules-auditor:** 31 tests, no mismatches, 4 design notes (AI_DECISIONS C5).
- **sim-tester:**
  - Default config unchanged vs the v0.1 baseline; no combo moved more than 10 pts.
  - Ghost runs: 0 crashes, invariant failures, stalls or timeouts.
  - Neural boss + Ghost: Kairos use falls (distribution shift; AI_DECISIONS C2).
- **Open:** calibration (C1), Ghost as default only after CP4 retraining (C2), class imbalance (C4), the 3 student questions on theme/mobile.
## 2026-11-08 — CP2: base Mnemos trained with MaskablePPO (branch cp2-train, NOT tagged)
- **Changed:**
  - New `ai/train_boss.py`, `ai/evaluate_boss.py`, `ai/plot_training.py`, `ai/compare_bosses.py` and `ai/mnemos_policy.py` (`NeuralPolicy`).
  - `--boss neural|scripted` flag in `sim/run.py` and `sim/play_cli.py`. Scripted is still the default.
  - `MnemosEnv(classes=...)` filter. Seeds are unchanged when it isn't used.
  - Trained model `models/mnemos_cp2.zip` (3,000,000 steps, 2,377 s on 4 CPU cores). The reward, masks and observation are the confirmed defaults, unchanged. No engine, balance or data changes.
- **pytest:** 941 passed, 15 skipped.
  - 15 new tests are mine (`tests/test_neural_boss.py`).
  - 105 come from the independent rules-auditor (`tests/test_audit_cp2.py`).
  - The 9 new skips are Challenge 02, which skips until attempted.
- **Training result (CP2 target ≥ 90% vs Random): met.**
  - Held-out single fights at seed 10000, 2,400 per bot: random **0.913**, turtle 0.897, noisy 0.680, adaptive 0.682, greedy 0.597, healer 0.577, combo 0.455.
  - Independent ai-evaluator check at seed 777000, 1,800 per bot: random **0.917**.
  - The untrained network starts at 0.60 vs random. It crosses 0.90 at about 150k steps.
- **Frozen neural vs scripted, full runs, same seeds:** Mnemos fight win rate vs random goes from 0.341 to 0.781, and vs noisy from 0.090 to 0.508. Every bot improves (`reports/compare_frozen_vs_scripted_g100_t0-1_s5000.json`).
- **ai-evaluator:** found no bugs and no reward hacking.
  - Weak spots: Hexweaver at tier 0 (0.56 vs random), and Combo/Greedy/Healer vs Hexweaver or Trickster at low tiers.
  - Kairos is almost unused: 0 vs greedy, healer and combo.
  - Deterministic network plus deterministic bot means the same fight repeats in `sim.run` cells.
  - Train/serve shift: memory is fresh per training fight but persists in real runs.
  - All of these are in design/AI_DECISIONS.md, proposals P1–P6.
- **sim-tester:**
  - Scripted default: within 6.1 points of the baseline in every combo, class spread 3.8 points, 0 crashes, 0 invariant failures, 0 stalls.
  - Neural boss: 3,360 runs across all classes, tiers and bots. 0 crashes, 0 invariant failures, 0 stalls, 0 timeouts, average 6.76 turns. Run win rate is 1.6% (6.2% at t0, about 0 at t1–t3).
  - The play_cli `--boss neural` smoke test is OK.
- **rules-auditor:** 1 mismatch, fixed. `NeuralPolicy` trusted the model to respect the mask; it now falls back to Strike like `MnemosEnv.step`. 1 ambiguity, now proposal P7: "It has come prepared" never fires with the neural boss.
- **Fix-and-retest cycles:** 1.
- **Open issues:**
  - Proposals P1–P7 await the student's decisions.
  - Pre-existing, not from CP2: sim results vary with `PYTHONHASHSEED` (3 of 21 combos on v0.1), which breaks "deterministic seeding everywhere". Logged as a separate task.
  - Environment note: the CPU-only torch index was blocked in the cloud session, so the PyPI torch wheel was used. It runs on CPU and nothing in the repo changed.
- **Not done (needs approval):** tag v0.2, update `reports/baseline.json`.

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
- **Tooling note:** the six testers now load by name.

## 2026-11-07 — v0.0.1 (text prototype, Phase C)
- **Changed:** headless engine (`engine/`), all 3 classes + shared pool (36 cards), 5 relics, scripted Mnemos with Kairos, phase change, Recall, frequency-counter memory, 18 measured intel lines, full 8-round run loop, 6 bots, invariant checks, fun metrics, `sim/run.py`, `sim/play_cli.py`, six tester roles.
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

## 2026-11-07 — v0.0 (setup)
- **Changed:** repo skeleton, README, requirements, .gitignore, virtual environment.
- **Tests:** none yet (no game code).
- **Open issues:** none.

## 2026-11-17 — v0.4: roguelike node map, beasts, balance A-016..A-018, keyword tips, ink-garden art

- **Changed:** forest node map (default in the web game), lesser beasts (losing = escape), card reward after every
  won fight, Catch Your Breath cost 1 + Consume, Stray HP 84, rest 50/50/40/30, the ink-garden art, hover/tap
  tips and violet colour for Echo / Consume / Ritual.
- **Results:** pytest 1562 passed, 34 skipped. Sims (tiers 0-1, map+folk+rivals, `reports/balance_v04/applied_v04d`):
  run wins 10.9% / 2.2%, no dominant card, close games 31.7%, comebacks 42%, classes 13.6 / 12.9 / 6.2.
- **Open:** tier-0 run wins under the 15-20% target; beasts won 97.8% (target 60-85%); Stray lags. Next: the
  roguelike progression rework (`design/PROGRESSION_ROGUELIKE.md`) and cards-in-scene layout.
  `reports/baseline.json` not updated (needs the student's approval).
