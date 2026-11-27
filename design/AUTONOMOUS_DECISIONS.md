# Autonomous decisions log

Every design, balance, reward or process decision made during the autonomous run. Newest at the bottom. Each entry says how to undo it.

**How to read an entry:** the question, the options, the choice, why, the evidence (numbers and files), and the undo.

---

## A-001 (2026-11-11) Why did the Pounce stop paying, and what is the smallest fix?

**Question.** The final cycle-3 retrain (`models/mnemos_cp4.zip`) Pounces 0.09 times per fight. The hand-off
hypothesis was "Foul Bite spam used to wear players down so a capped Pounce could finish them; without the spam
the Pounce does not pay".

**What I measured first (no retrain, about 15 seconds of simulation).** New tool: `python -m ai.cp4_report`.

| | `mnemos_cp4` (does not Pounce) | `mnemos_cp4_cap` (the cycle-2 network, trained BEFORE the Foul Bite rule) |
|---|---|---|
| Greymaw fight wins, **today's rules** | 45.8% | **48.7%** |
| Pounces per fight | 0.09 | 1.00 |
| Pounce share of allowed turns at Ghost confidence <60 / 60-80 / 80-95 / 95+ | 4 / 3 / 4 / 3% | 16 / 28 / 38 / 42% |
| Red's HP lost on a confident Pounce turn | 19.9 (n=151) | 15.8 (n=1,937) |
| Red's HP lost on a confident Snapping Frenzy turn | 13.3 | 14.5 |
| Red's HP lost on a confident Maul turn | 12.5 | 9.4 |

Files: `reports/balance_cp4/report_mnemos_cp4.json`, `reports/balance_cp4/report_mnemos_cp4_cap.json`.

And the training histories (`python reports/balance_cp4/traj.py ...`): in BOTH earlier runs that learned to Pounce,
Pounce use sat near 0 for the first 600,000 to 900,000 steps and then jumped (and the win rate jumped with it,
+7 to +12 points). In the final run it simply never jumped within 1.5M steps.

**Conclusion.** The hypothesis is **not supported**. With the Foul Bite rule in place the old Pouncing network
still Pounces once per fight, still gambles more when the Ghost is surer, and wins MORE fights than the network
that never Pounces. A confident Pounce turn is worth more than any other single turn. The final retrain did not
"discover that the Pounce is bad". It **never discovered the Pounce at all**: an *exploration* failure. It starts
from CP2 weights, where the Pounce score is very low, so it almost never tries one, so it never learns they pay.
The earlier "forced Pounces lower the win rate" probe was misleading for the same reason: a network that has
never Pounced has no idea how to play the turns *after* a Pounce (those situations are outside what it trained on).

**Options.**
1. Warm-start the retrain from `mnemos_cp4_cap.zip` (a network that already knows how to Pounce) under today's
   rules. No rule or reward change.
2. Raise the entropy bonus (`ent_coef`) so the network explores more. Changes training for every intent.
3. Buff the Pounce again. A rule change, and round 3 of that already overshot once.
4. Add a reward bonus for Pouncing. Rejected: reward hacking risk (AI_DECISIONS P1).

**Choice: option 1.** It is the smallest change, changes no game rule and no reward, and it tests the conclusion
directly: if the Pounce really were a bad bet under today's rules, 1.5M more steps of training would unlearn it.

**Undo.** Nothing in the game changed. Delete `models/mnemos_cp4_r2*.zip` and `reports/training/mnemos_cp4_r2_*`.
The previous network is kept as `models/mnemos_cp4_nopounce.zip`.

---

## A-002 (2026-11-11) Fog in the Hollow (Obscure) did nothing against the neural wolf

**Question.** The card says "Next turn, the Wolf is too unsure of you to Pounce (its confidence is halved)".
Reading `ai/gym_env.py` showed that for the network the halving only changed the *label* stored on the Pounce
intent. The network read the un-halved confidence and could Pounce anyway. The scripted wolf was fine (halved
confidence falls under its 0.80 bar). So the card's text was false against the wolf people will actually play,
which breaks pillar 3 ("everything it knows, it shows") and the rule that Trickster hooks are real, defined hooks.

**Options.** (1) Mask the Pounce while a confidence scale is pending, and show the network the dimmed
confidence. (2) Only show the dimmed confidence and hope the network learns not to Pounce (needs Obscure-heavy
training data; the text could still be false). (3) Reword the card.

**Choice: option 1.** A mask is a *rule*, so it is true from the first game and needs no retraining. The
observation still has 223 numbers; only the confidence value is multiplied by the pending scale.

**Evidence.** `tests/test_obscure_neural.py` (4 new tests). One independent audit test pinned the old behaviour
and was rewritten with a note (`tests/test_audit_cp2.py::test_obscure_blocks_the_neural_kairos_once_then_resets`).

**Undo.** Revert the two edits in `ai/gym_env.py` (`action_masks`, `_obs`) and `Memory.peek_scale` in
`engine/memory.py`, and restore the old audit test from git.

---

## A-003 (2026-11-11) The retrain worked; class balance: Axe HP 76 -> 90, Stray HP 80 -> 76

**Result of A-001.** `models/mnemos_cp4_r2.zip` (1.5M steps from the Pouncing network, today's rules):

| Measure (tiers 0-1, 1,260 three-fight episodes, `reports/balance_cp4/report_mnemos_cp4_r2.json`) | Value |
|---|---|
| Pounce share of allowed turns at Ghost confidence <60 / 60-80 / 80-95 / 95+ | **3% / 10% / 31% / 43%** |
| Pounces per fight, share that land | 0.75, 87% |
| Greymaw fight wins | 55.2% (the network that never Pounced: 45.8%) |
| Player fight wins: Axe / Basket / Stray | **32.7% / 47.3% / 52.2% (gap 19.5)** |

So the Wolf now gambles more the surer the Ghost is, which was the point of CP4. But the stronger Wolf makes the
class gap worse, and the Axe is the victim.

**Why the Axe is weak (measured, per bot).** Axe player fight wins by bot: random 10%, greedy 45%, turtle **0%**,
healer 42%, combo 42%, adaptive 34%, noisy 37%. Two things are going on:
1. The Turtle bot playing the Axe spends all 3 energy on Block every turn and deals **zero damage**, so it can
   never win (0 of 180 fights). That is the game working as designed (stalling never wins), but it drags the
   Axe's average down by about 7 points.
2. Even without that cell the Axe is behind. Its whole plan is Block, and the Wolf has two tools that ignore
   Block: Poison (Foul Bite) and the Pounce on a defend turn (Tear the Cloak strips all Block, then hits for 24).
   Its fights are also the longest (7 turns against 5), so it faces more Pounces.

**Options (all tested as in-memory "what ifs" on the r2 network, about 7 seconds each).**

| What if | Axe / Basket / Stray player fight wins | Gap |
|---|---|---|
| today's numbers | 32.7 / 47.3 / 52.2 | 19.5 |
| Axe HP 84 | 38.6 / 47.3 / 52.2 | 13.6 |
| Axe HP 90 | 42.8 / 47.3 / 52.2 | 9.4 |
| Axe HP 96 | 46.1 / 47.3 / 52.2 | 6.1 |
| **Axe HP 90, Stray HP 76** | **42.8 / 47.3 / 48.1** | **5.3** |

Other options considered and not taken: Steady Hands keeps 50% of Block instead of 25% (changes a passive and a
rule the invariant checker pins); Tear the Cloak strips only half the Block (weakens the Wolf's signature
answer to predictable blockers, which is the lesson the Axe exists to teach); changing the Turtle bot (changes
the opponents the network trains against).

**Choice: Axe HP 90, Stray HP 76** (`engine/data/classes.json`). HP was already the knob used for class balance
(fun round 3 set 76 / 80 / 80 against the *scripted* wolf, when the Axe was the strongest class). It is one number
per class, it changes no rule, and it fits the fiction: the Woodcutter's daughter is the sturdy one.

**Honest caveat.** These numbers were measured on a network trained with the old HP. The final retrain
(`mnemos_cp4_r3`) sees the new HP and may shift them. The gap is re-measured on r3 before v0.2.

**Undo.** Set `"hp"` back to 76 (bastion) and 80 (trickster) in `engine/data/classes.json`, revert the tests
listed in the TEST_LOG entry, and retrain.

---

## A-005 (2026-11-11) Difficulty (open question Q3): "catch your breath", a rest after every won fight

**Question.** AI_DECISIONS Q3 was left open: against the CP4 wolf bots clear under one round of an 8-round run.
Measured again on r2 at tier 0, 630 full runs: bots win **0.2% of runs**; they win round 1 in 86% of runs and
round 2 in **14%**. The v0.1 baseline, the last difficulty the student approved, was 19.3% run wins. A game
nobody can finish cannot show the Wolf learning over a run, and "a win ending" is part of the definition of done.

**Why round 2 is a cliff.** HP carries over between fights. A fight against this Wolf costs most of Red's HP bar
(over a third of fights end with the winner under 25% HP), and one path choice heals at most 30%. So Red starts
round 2 half dead against a Wolf that now also knows her.

**Options (full-run "what ifs", `python reports/balance_cp4/difficulty_sweep.py`, 630 runs each, tier 0).**

| What if (with the A-003 class HP) | Run wins | Close games (target 30-35%) | Comebacks (>= 35%) | Turns (5-10) | Player fight wins by class |
|---|---|---|---|---|---|
| today's rules | 0.2% | 36% | 61% | 6.1 | 43 / 58 / 50 |
| rest 40% | 11.7% | 41% | 56% | 6.3 | 71 / 75 / 77 |
| **rest 50%** | **22.9%** | **33%** | **45%** | **6.3** | **77 / 78 / 86** |
| (older network) Wolf HP x0.9, damage x0.75, rest 25% | 18.1% | 36% | 46% | 6.1 | 80 / 81 / 83 |

Weakening the Wolf's HP and damage at tier 0 also works, but it changes every fight number at tier 0: the
network's training fights, the "90% against Random" yardstick, and several hundred tests that assume tier 0 is
"times 1.0". The rest changes **no fight at all**. Only how hurt Red is when the next one starts.

**Choice.** New rule, in data: `tiers.N.rest_heal` in `engine/data/mnemos.json`. After every WON fight (not the
last) Red heals that share of her max HP before the path choice. Tier 0: 50%, tier 1: 50%, tier 2: 40%,
tier 3: 30%. Measured at tier 1 with rest 50%: 4.6% run wins, so tier 1 is properly hard, and tiers 2-3 are for
people who want to suffer.
The training environment's between-fight heal now follows the same number
(`max(30%, rest + 10%)` in `ai/gym_env.py`) so the HP the network sees in fights 2 and 3 matches the real game.

**Side effects to watch.** The Sanctum (+30%) matters less when you already rest, so bots should pick Draft and
Forge more. That is good for build variety but the path shares are re-checked in the v0.2 baseline. The Stray
wins more runs than the others in this probe (33% against 17-18%), although fight win rates are within 10
points. Logged as an open item for the balance-analyst.

**Undo.** Delete the four `"rest_heal"` lines in `engine/data/mnemos.json` (missing = no rest; the code path
does nothing) and revert the two lines in `MnemosEnv._next_fight`.

---

## A-004 (2026-11-11) Friendly folk: the design in `design/NPCS.md`

**Question.** The brief asks for friendly NPCs with rapport and gives a starting proposal. Several details were
left open.

**Choices (each is small and lives in `engine/data/npcs.json` or one function).**

| Open point | Options | Choice | Why |
|---|---|---|---|
| Where the Clearing appears | every few rounds / at every path choice when someone can appear | **Every path choice** (after rounds 1, 2, 4, 5, 7) | There are only 5 path choices in a run. With fewer Clearings, rapport 3 could never be reached, and the cost of a visit (giving up Draft, Forge or Sanctum) already limits it |
| How rapport rises | dialogue choices / paying costs | **Visit = +1 (costs the path choice); optional gift = +1 more (costs HP, max HP or a smaller next Draft)** | "Costs something real", cannot be ground out, and needs no dialogue-tree code |
| What each level gives | free-form per NPC / one ladder | **One ladder for everyone:** rapport 1 = perk, 2 = signature help once per run, 3 = once per fight | One rule to learn, one rule to test, easy to tune |
| The Apprentice's condition | Forge twice (the brief's example) / Forge once | **Forge once** | With 5 path choices, "twice" left too few choices to ever build rapport with him |
| The Apprentice's free upgrade | player picks the card / seeded pick | **Seeded pick** | If the player picked, visiting him would be a Forge plus rapport, strictly better than the Forge |
| Does the Wolf's network see which helps you hold? | add observation numbers and retrain / no new numbers | **No new numbers.** Every help acts through things the network already sees (dimmed confidence and a masked Pounce, Poison removed, its own HP) | Keeps the 223-number observation and the trained model valid. The brief's rule is "it appears in the boss observation if it changes the fight": the *effects* do. Holding a help is hidden the same way your next card is hidden |
| Experiment mode | identical in both conditions / randomized | **Identical** (seeded from the run seed, own random stream) and logged as a variable | The brief's default |
| On by default? | yes / no | **Off by default in the engine** (`Run(npcs=True)`, `--npcs`) until the balance check passes; the web build will switch it on | Every older seed, test and the v0.2 baseline stay exactly reproducible |
| Do bots dodge a Pounce the crow reveals? | no / yes | **Yes, but only for the crow** (bots still ignore the same reveal from Read the Tracks, as before) | Otherwise the crow's help would be worth nothing in simulations. Changing how bots use Read the Tracks would change the trained network's opponents, which is a separate decision |

**Evidence.** `tests/test_npcs.py` (27 tests), `tests/test_npcs_cli.py` (2). A first smoke run of 1,260 runs with
the folk on: 0 crashes, 0 invariant failures. The balance check against the CP4 network comes after v0.2.

**Undo.** Delete `engine/npcs.py`, `engine/data/npcs.json`, the two test files, and revert the `npcs`/`helps`
additions in `engine/run.py`, `engine/combat.py`, `sim/` (they are all behind `npcs=False`).

---

## A-006 (2026-11-11) Promote the final CP4 wolf, new baseline, v0.2. One criterion is missed.

**The final network** is `models/mnemos_cp4.zip` (= `mnemos_cp4_r3`: 1.5M more steps from r2, trained with the
A-003 class HP and the A-005 rest). The earlier networks are kept locally (not in git): `mnemos_cp4_nopounce`,
`mnemos_cp4_r2`, `mnemos_cp4_cap`, `mnemos_cp4_mid`, `mnemos_cp4_x4`, `mnemos_cp4_buff1`, `mnemos_cp4_nobuff`.

| CP4 criterion | Measured on the final network | Met? |
|---|---|---|
| Learns when to gamble on the Pounce | Pounce on 7% / 14% / 36% / 46% of allowed turns at Ghost confidence <60 / 60-80 / 80-95 / 95+; 1.05 per fight; 88% land | **yes** |
| Upbringings within 10 points (player fight wins, tiers 0-1) | Axe 56.4%, Basket 60.8%, Stray 62.5%: gap 6.2. In full tier-0 runs: 75.5 / 77.1 / 79.0, and run wins 16.1 / 14.6 / 17.1% | **yes** |
| Fights last 5-10 turns | 6.4 in training-style fights, 7.2 in full runs | **yes** |
| Beats Random 90%+ (single fights, all tiers, the CP2 yardstick) | **86.0%**. Axe 88-97% and Stray 84-98% by tier, but a randomly played Basket deck wins 43% at tier 0 and 34% at tier 1 | **no** |
| Fun metrics near target (full tier-0 runs) | run wins 16% (v0.1: 19.3%), close games 40% (target 30-35), comebacks 52% (>= 35), no timeouts | close |

**The missed criterion (open item O-1).** For scale: the CP2 network scores 58% on the same test under today's
rules (the anti-stall rules for Bristle and Foul Bite cost it its favourite moves), so 86% is a large step up,
but it is not 90%. The gap is one cell: a *random* Basket player. One cheap probe (Nightshade Drops usable every
other turn instead of every turn) moved it only from 86.0% to 87.3% and I did not apply it. This is the same
weak spot noted at CP2 (AI_DECISIONS P3). I chose to stop here rather than start a third balance cycle on the
Basket: the Basket is the *middle* class in every other measurement, so nerfing it to beat a random player would
reopen the class gap that was just closed. To revisit before the final report.

**Open item O-2.** Close games are at 40%, above the 30-35% band (the band was 40%+ until fun round 2).
**Open item O-3.** The Turtle bot playing the Axe never attacks and wins 0% of fights. Bot issue, not a rule issue.

**Choices.**
- `DEFAULT_MODEL` is now `models/mnemos_cp4.zip`, and `--boss neural` defaults to `--player-model ghost` in
  `sim.run` and `sim.play_cli` (the network was trained reading the Ghost; with the frequency counter it sees
  inputs it never trained on). The scripted wolf still defaults to the counter.
- `reports/baseline.json` is replaced by a run on the CP4 network (`reports/sim_v0.2_full.json`, 25,200 runs).
  The v0.1 baseline is kept as `reports/baseline_v0.1.json`.
- Tag **v0.2** after the testers report and the PR is merged.

**Undo.** `git checkout v0.1 -- reports/baseline.json`, set `DEFAULT_MODEL` back in `ai/mnemos_policy.py`,
delete the tag with `git tag -d v0.2`.

## A-007 (2026-11-11) Web engine first, then the experiment pipeline, then a scoped-down Rivals

**Question.** In what order to build the remaining code milestones, and how big should Rivals be?

**Options.** (1) The original order: NPCs → Rivals → web → pipeline → analysis. (2) Web engine + pipeline + CP6
analysis first (the ISP's evidence), then Rivals at reduced scope. (3) Cut Rivals entirely.

**Choice: option 2.** The mission's cut order says Rivals go before NPCs, and the learning wolf, the human-data
pipeline and the experiment are never cut. Rivals also add risk to the experiment (rival fights end runs before
the wolf has learned much). Rivals, when built, use these answers to `design/RIVALS.md` §10:
- **Q1** keep 8 rounds.
- **Q2** a lost rival fight costs HP and the trophy, **not the run** (protects the experiment).
- **Q3** no fleeing for now.
- **Q4** the Ghost studies **wolf fights only** (rival turns are logged but not used, so the experiment
  measures one thing).
- **Q5** start with **3 archetypes**, re-themed to the Little Red Riding Hood world (the RIVALS.md names
  predate the re-theme).

**Evidence.** The web engine is done and verified in a browser (A-008 below). Folk balance is being checked first.

**Undo.** Build Rivals at full scope from RIVALS.md; nothing here removes anything.

## A-008 (2026-11-11) How the game runs in a browser

**Choice.** Pyodide 0.27.2 (Python 3.12 + NumPy from the jsDelivr CDN) runs the **same engine**. The wolf and the
Ghost load from `.npz` files. The Ghost's between-round study uses **backprop + Adam written in NumPy**
(`ai/ghost_numpy.py`), which matches PyTorch exactly in tests (dropout off). `ai/boss_view.py` holds the
observation/mask/intent code shared by training and play (no Gymnasium). `webgame/session.py` is the only API
JavaScript uses.

**Evidence.** In a browser: loads in ~1.5 s; 40 full runs with 146 study steps in 3.0 s.

**Note for the experiment.** In the browser the adaptive Ghost studies with the NumPy trainer (its own seeded
dropout), while the Python lab uses PyTorch. Both are the same algorithm, but they are not bit-identical with
dropout on. The analysis must use the logs from the browser itself, never mix them with lab sims.

**Undo.** `git revert` the web-engine commits. The Python lab is unaffected.

## A-009 (2026-11-11) Friendly folk: fix the bots, small number changes, ON in the web game

**Question.** The balance-analyst found folk ON lowered bot run wins (11.4% -> 9.75%). Turn them off, buff them, or fix the bots?
**Evidence.** `reports/balance_npcs/` (21,000 runs per condition + in-memory probes): about 2/3 of the drop was the
bots visiting instead of their early Drafts; helps were net positive (+1.3 points); the Lamplighter and Beekeeper
were net negative, and the Apprentice was met in only 2% of runs.
**Choice.** Bot policy fix (deck full and HP >= 60% before visiting; better preference order) plus the analyst's
measured number set (cheaper gifts, more Beekeeper healing, Apprentice 15 and always available). Re-measured:
folk off 11.62% vs on 11.76% run wins, class spread narrower (6.7 -> 5.7). **Folk are ON in the web game.**
Sims and the baseline keep them off (`--npcs`). Details: `design/NPCS.md` §9.
**Undo.** `git revert` this commit; or set `npcs=False` in `webgame/session.py`.

## A-010 (2026-11-12) Hosting on Vercel with automatic anonymous upload (student's choice of host)

**Decided by the student:** host on Vercel; the school doesn't require a consent process.
**Choices.**
- The opt-in screen stays, with final wording (testers are likely minors; one tap; good experiment practice).
- Playtest mode is ON when hosted and OFF on localhost.
- Each finished run is sent to `api/submit.js` (a Node function with no dependencies), which does light checks and stores it in Upstash Redis (`pt:<id>` list + `pt:players` set). "Delete my data" calls `api/delete.js`.
- `analysis/fetch_playtests.py` downloads everything and stores only runs that pass the full `analysis/schema.py` check.
- `ghost_x` is rounded to 4 decimals, so runs are 20-100 KB.

**Verified:** a browser autoplay through `web/dev_server.py` sent 2 runs; both passed `validate_export`. The Node functions were not run locally (no Node on this PC); check them with one real run after deploying (HOSTING.md step 5).
**Undo.** Set `PLAYTEST_ENABLED = false` in `web/src/config.js`; delete `api/`.

## A-011 (2026-11-14) Rivals: rest after a won hunt, ON in the web game, excluded from the CP6 analysis

**Evidence.** `reports/balance_rivals/` (4,200 runs each, neural wolf, tiers 0-1, seed 52000): bots win 72-76% of
rival fights per archetype (target 55-85%), but rivals ON cut run wins 11.8% -> 3.6%, because a Hunt replaced
the path choice and paid only a Draft, with no rest heal.
**Choice.** "Catch your breath" also applies after a WON rival fight -> run wins 9.0% with rivals ON (rival
fights still 76%). Hunting stays an optional risk-for-a-card. Rivals are ON in the web game (the ledger is kept
in the browser's localStorage, so rivals remember you across runs) and OFF in sims and the baseline (`--rivals`).
`analysis/cp6_report.py` drops `"enemy": "rival"` turns and fights, so the experiment measures the wolf only.
**Undo.** Remove the rest block in `Run._end_rival_fight`; pass `rivalProfile = null` in `web/src/main.js`.

## A-012 (2026-11-14) Art pass: how the handcrafted look is built

**Direction (student, handoff section 1b):** paper cut-outs + embroidery + fabric, drawn in code at full device resolution. No pixel grid, no AI images.
**Choices.**
- One renderer, `web/src/craft.js`; patterns in `web/src/art/patterns/`; `web/src/sprites.js` is the registry. `gfx.js` (pixel helpers, bitmap font) is deleted.
- The UI keeps its 180x320 logical layout; the canvas is sized to the window at up to 5.5 device pixels per unit, rendering at most ~60 times a second.
- Fonts: Patrick Hand + IM Fell English SC (SIL OFL), self-hosted in `assets/fonts/` with their license files.
- **All sound and music are synthesized in code** (`web/src/audio.js`) instead of using downloaded assets or the SoundWeaver skill: no license question at all.
- The loading screen is a CSS-3D pop-up book (`web/src/book.js`), no library.
- New sprite ids in the manifest (version 2): `wolf_head`, `wolf_body_0/_2`, `wolf_head_0/_2`, `wolf_prowl`, `bg_forest_0..4`, `scene_*`, `folk_*`, `rival_*`, `tag_*`, `card_art_<id>` for all 36 cards. Anchors changed: `wolf_habit_eyes` (moved off the Wolf's ears into the trees), `red_origin` (2,131).
- Small tooling edits outside the art files: `web/build.py` copies the fonts; `web/dev_server.py` honors `PORT` and has a dev-only `/__shot/<name>` endpoint that saves canvas screenshots to `reports/screenshots/`; `web/src/autoplay.js` taps through the new how-to page. Dev URL flags: `?book=1` (keep the book open), `?timer=1` (run the loop on a timer in a hidden tab).
**Undo.** `git revert` the art-pass merge; the v0.3 placeholder UI comes back whole.

## A-013 (2026-11-14) Student playtest notes: presentation done, rule changes held for a decision

**Done as presentation only (no rule or number changed):** rules text on cards; cards dealt from the basket each turn (animation; every card is still available); the Wolf grows young -> old by round (sprite and size only); the Wolf's move pops up as its own card; claw marks, cuts, stronger wobble; approach animation; how-to page; tap-to-explain intent and Gaze; the path choice drawn as a trail map.
**Held (need the student + code work):** a real random draw pile (conflicts with the documented "no random draw pile" rule that protects the Ghost's training data), drafting the starting deck / drawing after wins, more than one stop between Wolf fights. Written up in `design/AUTONOMOUS_PROGRESS.md` ("Questions for the student").
**Undo.** Each feature is local to `web/src/screens.js` / `ui.js` / `events.js`.

## A-014 (2026-11-15) The student chose a real draw pile (not built yet)

**Decided by the student** after playing the art-pass build: combat felt static, "the same combo over and over". Asked directly, with the cost explained (noise in the Ghost's data, engine + Ghost + boss retrain, new baseline), the student chose **"Use a draw pile"**.
**What this reverses.** the old rule, "NO random draw pile". The reason for the old rule still matters, so the build must log the hand each turn, give the Ghost the hand, and count intel rates only over turns where the choice was possible.
**Status.** Not built. It is engine and AI work, so it goes to a work session. Open details (deck size, hand size, cooldowns, starting draft) are listed there for the student.
**Undo.** Nothing to undo yet; remove the brief.


## A-015 (2026-11-15) The draw pile, built (the student's six answers)

**Asked as one batch; the student chose the proposed default every time:**
1. Deck 10, hand 5, no cap; draw 5 at turn start, discard the rest at turn end, reshuffle the discard when the draw pile is empty (seeded: `Run.rng_deck`, its own stream). Copies allowed. Hand max 7 (the web layout).
2. Start deck = the 5 tuned core cards + a 2nd Hazel Switch + a 2nd Pull the Hood Tight (`classes.json`) + an **opening draft** of 3 picks (pick 1 of 3, no skip; `Run(opening_draft=True)`, logged in `draft_log` with `source: "opening"`, not in `path_log`).
3. **Card cooldowns removed** (data + engine). Consume stays. **Echo = stays in the hand after play** (replay by paying again). Rituals and Consume go to a spent pile.
4. Draft **adds** the card (no replace; `replace` stays `None` in the action for old clients); Forge unchanged; Skip unchanged (+5 max HP, 4-card next draft).
5. Catch Your Breath: "Gain 1 Energy. Draw 1 card." (+: draw 2). Timber!: no cooldown (+: cost 0). Many Hoods: unchanged. A Bigger Basket: draw 1 extra card each turn.
6. **The Pounce and the hand:** the Wolf never sees the hand. A turn is **forced** when only one category was possible (`possible` has one entry; defend is always possible, an empty turn counts as defend). A Pounce that "reads" a forced turn deals the counter's base damage × tier, no ×2, no special effect, and is neither hit nor miss (`fight.kairos_forced`); forced turns are left out of intel, the frequency counter, the Ghost's training/study and accuracy.

**Choices made in the build (mine, all reversible):**
- Turn records add `hand`, `available` (affordable hand cards), `possible`, `forced`, `could_spend`. `analysis/schema.py` requires the hand fields for runs whose `version >= "v0.4"`; older all-cards exports stay valid but must never be pooled with draw-pile runs.
- The Ghost's input: a 7-slot hand block (+ a "hand known" flag) and a public deck summary replace the 7 equipped-slot block (250 numbers). Trained and studied on every turn twice, hand shown and hidden; the Wolf asks with the hand hidden. New model `models/ghost_draw.pt`/`.npz`.
- The Wolf's observation: the 7-slot card block (168 numbers, it included which cards were playable) became `deck_features` (32 numbers: pile sizes, the tag mix of cards not seen since the shuffle, the deck's average card). 223 -> 87 numbers. Retrained from CP4 by weight surgery (`transplant` in `ai/train_boss.py`): `models/mnemos_draw.zip`/`.npz`. The CP4 models are kept but no longer run.
- `Fight.quick()` defaults to the 5 core cards (a deck of <= 5 is fully in hand every turn), so rule tests stay simple. `tests/conftest.py` makes `Run` skip the opening draft in older tests (`engine.run.OPENING_DRAFT_DEFAULT`); `tests/test_draw_pile.py` covers it.
- Bots: never skip the opening draft; later, take the best offer only if it is worth >= 0.9 x the deck's average card (else Skip); "Draft by default" until the deck has 14 cards.
**Undo.** Revert the `draw-pile` branch merge; `models/mnemos_cp4.*` and `models/ghost_cp3.*` still exist for the old rules.
- **Fixes from the tester round (2026-11-15):** (1) a played card joins the discard pile only after its effects, so Catch Your Breath can never draw itself (rules-auditor). (2) **A card's mid-turn draw never reshuffles the discard pile** (only the turn-start draw does): two copies of Catch Your Breath could otherwise draw each other back for endless energy (sim-tester: "energy out of range: 11"). Card text now says "Draw 1 card (from your draw pile)". The invariant energy bound went 10 -> 20, since a chain of copies can legitimately pass 10. Undo: `reshuffle=False` in `_apply_effect` op "draw".

## A-016 (2026-11-15) The run becomes a roguelike node map (student's answers to prompts/opus_roguelike_map.md)

**Decided by the student (all defaults):**
1. **Map shape:** rows of stops before each Wolf fight 1,1,2,2,3,3,4 (rounds 1-7; ~16 stops + 8 Wolf fights, target 15-20 min runs); 2-3 lanes per row; each stop links to 1-2 stops in the next row; every lane ends at the Wolf; the player sees only the stretch to the next Wolf.
2. **Small fights:** new **lesser beasts** (scripted forest creatures) as a `fight` node, plus the existing rival Hunts. The Ghost/Wolf studies **only Wolf fights**; every logged turn names its enemy.
3. **Card rewards:** pick 1 of 3 (or skip for +max HP) after **every** won fight; Draft nodes become a rarer, bigger offer (uncommon or better).
4. **Healing:** rebalance by sim: lower the after-Wolf rest, keep Sanctum at 30%, weaken the Catch Your Breath card (it is in 91% of winning runs; limit 60%); target ~15-20% run wins at tier 0.

## A-017 (2026-11-15) Node-map rebalance: Catch Your Breath gets Consume; after-Wolf rest 40/40/32/24%

**Evidence** (`reports/balance_map/`, neural wolf, tier 0, map + folk + rivals ON as in the web game, 60 games per
class/bot, seed 81000): with the map's card rewards, bots won **34.5%** of runs (target 15-20%). Catch Your
Breath (0 cost: +1 energy, +1 card) was in 85% of winning runs; the Combo bot chained copies (5,652 plays in 58 runs).
| Variant | Run wins | Card in winning runs | Class spread |
|---|---|---|---|
| map as built | 34.5% | 85% | 24 pts |
| rest 30% | 24.9% | 83% | - |
| card cost 1 + rest 30% | 8.4% | - | - |
| Consume | 22.6% | 68% | 18 pts |
| **Consume + rest 40%** | **17.1%** | 70% | 14 pts |
| Consume + rest 30% | 14.0% | 64% | 12 pts |
| Consume + uncommon + rest 40% | 14.6% | 64% (+ Sharp Recall 61%) | Trickster 6.9% |

**Choice.** Consume (each copy once per fight, which kills the chain) + rest 40% at tiers 0-1, scaled the same
at tiers 2-3 (32%, 24%). Run wins land in the target band; close games 25% and comebacks 33% both improved.
**Open (O-5).** The card is still in 70% of winning runs (limit 60%), and the class spread is 14 points (limit 10;
the Stray/Trickster lags). Next levers: the card's +1 energy, or Trickster HP. Retest with the testers.
**Fixed along the way:** `sim.run --set card.X.field` silently ignored card-level fields such as keywords; it now
sets them, and raises on unknown fields.
**Undo.** Remove "consume" from steady_breath in `engine/data/cards.json`; set rest_heal back to 0.5/0.5/0.4/0.3.

## A-018 (2026-11-17): balance cycles 2-3 on the node map, beasts lose softly

**Problem.** After A-017, the testers found Catch Your Breath still in 70% of winning runs, the Stray 14 points behind,
and the lesser beasts a free win (99.5%).
**Changes.** Catch Your Breath costs 1 (was 0; still Consume). Stray HP 76 -> 84. Rest after a Wolf fight back to
50/50/40/30% (the beasts now wear Red down between Wolves). Beasts stronger: HP 53/46/50 with damage scaled to match.
Losing to a beast is an **escape** like a lost Hunt (Red keeps max(hp, 25% max HP), no reward, walks on), because a
small fight should threaten, not end the run before the Wolf has learned much.
**Measured** (`reports/balance_v04/applied_v04d`, tiers 0-1, map+folk+rivals): run wins 10.9% at tier 0 / 2.2% at
tier 1; no card in >60% of winning runs (dominant-card problem solved); classes 13.6 / 12.9 / 6.2; close games 31.7%;
comebacks 42%. **Open:** tier-0 run wins under the 15-20% target, beasts still won 97.8% (target 60-85%), the Stray
lags. The 3-cycle limit was reached; the student chose to ship v0.4 and rework progression next (roguelike direction).
**Undo.** steady_breath cost 0; trickster hp 76; rest_heal 0.4/0.4/0.32/0.24; beasts.json from commit a68448a; remove
the `beast_escape` branch in `engine/run.py` `_after_beast`-style handling (search "beast_escape").

## A-019 (2026-11-17): the game becomes a full roguelike (student's answers)

Answers to `design/PROGRESSION_ROGUELIKE.md`: **3 acts** (Edge of the Village, Deep Wood, Grandmother's House);
**the Wolf learns from every fight** (it watches from the trees during beast fights too); build **all** of: acts +
elites + stacking keepsakes, gold ("thread") + the Peddler, ? events, unlocks between runs, and the **night timer**
(the student likes that it hurries players who always take the longest route to the Wolf). Standing rule from the
student: **for open progression questions, follow Slay the Spire's answer** (mechanics only, original content).
Build order: (1) acts + elites + keepsakes, (2) gold + Peddler, (3) ? events, (4) night timer, (5) unlocks.
**Undo.** Each phase lands behind its own PR; v0.4 (tag) is the pre-rework game.

## A-020 (2026-11-17): act mode is the map mode; healing follows Slay the Spire

**What.** `Run(map=True)` now means the act mode (3 acts of 12 rows + the Wolf, `engine/acts.py`,
`engine/data/acts.json`); the A-016 stretch map stays as `Run(map="stretch")` and `Run(map=False)` is unchanged (all
golden hashes and older tests pass). The web game, `sim.run --map` and `play_cli --map` use the act mode. Per-fight
"catch your breath" is off in act mode; campfires (rest 30% or forge) and the act-boss heal (full at tiers 0-1, 75%
of missing at 2-3) replace it. Spec gaps filled the Slay the Spire way: the treasure row gives one keepsake (no
choice but Leave it), the act boss heals before its rewards, the boss pays rare cards only, the final boss ends the
run at once. Losing to a beast, elite or rival stays an escape (A-018); losing to the Wolf ends the run.
**Undo.** `Run(map=...)`: make `acts_on` require `map == "acts"`; set `lose_ends_run` flags in acts.json.

## A-021 (2026-11-17): nine elites with one trait each, beasts scaled per act

**What.** 3 elites per act in `engine/data/beasts.json` (`"elite": true`, `"act"`), about 1.6x a beast's HP.
New trait ops in `engine/combat.py`: frenzy (+Fury each turn, capped), hide (Block each turn), venom_bite (a hit that
takes HP gives Poison), curse (Red starts Weary/Torn), regen (heals each turn). Beasts and elites scale by a level
(act and row) and per-act HP/damage multipliers (acts.json `beasts` / `elites`, tuned by sim).
**Undo.** Remove the elite entries; set the multipliers to 1.0.

## A-022 (2026-11-17): 27 stacking keepsakes as data

**What.** relics.json grows from 5 to 27 (the five originals first, unchanged, marked `classic`): 8 common, 5
uncommon (+2 classic), 3 rare (+2 classic), 6 boss. Fields `tier`, `stacks`, `effects`; effects run through small
engine hooks (`engine/keepsakes.py`). Stackable keepsakes can be offered again and scale with the count; the counts
are in `public_state()["keepsakes"]`. The old path and stretch map only offer the 5 classic ones. Names are original
(Acorn Charm, Tin Thimble, Heel of Bread, Rosemary Sprig, Bramble Pin, Copper Button, Drop of Honey, River Pebble,
Whetstone, Nightshade Vial, Torn Ribbon, Wren Feather, Spinning Spindle, Ember in a Jar, Rowan Berries, Silver
Needle; boss: Moonlit Lantern, Black Iron Kettle, Grandmother's Spinning Wheel, The Wolf's Milk Tooth, The
Huntsman's Game Bag, Cracked Hand-Mirror).
**Undo.** Delete the entries after the fifth; the code then has nothing to run.

## A-023 (2026-11-17): the Ghost watches every fight (light study + shadow guesses)

**What.** Per the student's A-019 answer, in act mode beast, elite and rival fights write into the run's Memory and
the Ghost snapshots them. After each non-Wolf fight the Ghost does a **light study** (`study.light_steps` = 3 steps,
event `watched`, no screen); before each Wolf fight the full study + intel, as before. In non-Wolf fights the Ghost
also makes a **shadow prediction** each turn that is only logged (no Gaze, no Pounce, not in `fight_accuracies`), so
Ghost accuracy can be measured per fight in every fight (`prediction_accuracy` on beast/elite/rival fight logs).
Wolf fights get `wolf_fight` = 1, 2, 3 ... and `analysis/cp6_report.py` plots by it. **Consequence for the
experiment:** the first Wolf fight now comes after several studies, so "round 1 is identical in both conditions by
construction" no longer holds for Wolf fights; the first BEAST fight (before any study) is the new matched baseline.
**Undo.** `Run._watch()` return `{"memory": Memory()}` in act mode too; drop `shadow_predict`.

## A-024 (2026-11-17): act-mode balance after 3 tuning rounds (limit reached)

**Measured** (`reports/balance_acts/final_t0.json`, `final_t1.json`; neural Wolf + Ghost, folk on, 3 classes x 40
seeds per bot): tier 0 run wins combo 24.2%, greedy 2.5%, turtle 15.8%, healer 36.7% (all bots 19.8%); tier 1:
18.3 / 0.8 / 8.3 / 15.0%. Act 1 cleared at tier 0: combo 62%, greedy 40%, turtle 28%, healer 93%. No keepsake in
more than 60% of winning runs (top: Black Iron Kettle 51%). Close games 39%, comebacks 53%, fight length 8.0 turns.
**Open:** greedy (no blocking) almost never wins; turtle loses the act-1 boss (the Wolf reads it); combo above
the 15-20% band; Stray behind (12% vs 20/28%); Honey Cake (mend) in 62% and the Crow in 64% of tier-0 winning runs.
**Undo.** Multipliers in acts.json (`wolf`, `beasts`, `elites`).


## A-025 (2026-11-17): Phase 1 answers (student)

Keep the **escape** when losing to a beast, elite or rival (only the Wolf ends the run), so runs last longer and the
Wolf gets more data. **Accept Phase 1 balance** for now (tier 0: combo 24%, healer 37%, turtle 16%, greedy 2.5%);
retune after gold, the shop and events land. **Experiment:** the first beast fight is the matched starting point
for adaptive vs frozen (the Wolf studies Red from the first fight on).


## A-026 (2026-11-17): thread, the run's money (Phase 2, Slay the Spire's gold)

Act mode only. Start with 99; won fights drop beast/rival 10-20, elite/stalk 25-35, act boss 95-105 (own random
stream, so no other dice move). In `state.thread`, every act-mode `path_log` entry and won `fight_log` entries; the
run summary has `acts.thread` (end, earned, spent, removals). GDD 9c.
**Undo.** Remove `thread` from acts.json and the "Thread and the Peddler" block in `engine/run.py` (with the
`_gain_thread` calls in `_end_act_wolf`, `_end_act_beast`, `_end_rival_fight`).

## A-027 (2026-11-17): the Peddler, a shop node

Node weight 5 (~5% of nodes, never two in a row) plus at least one per act in rows 7-11 (a beast-fight node there is
swapped if needed). Sells 5 cards (class + shared, one at half price; 45-55 / 68-82 / 135-165 by rarity), 3 keepsakes
(143-157 / 238-262 / 285-315 by tier) and one card removal per visit (75, +25 per later removal, min deck 5). Leave
any time. Playable in play_cli, the web session (v0.6-peddler) and a placeholder web screen (`drawPeddler`); the
playtest schema accepts the new path_log keys. Small open points answered the Slay the Spire way: removal works on
any card; the stock is fixed per node (no reroll); sold items stay on the stall marked "sold".
**Undo.** Remove "peddler" from `node_weights`/`no_repeat` and the `peddler` block in acts.json, step 4 of
`generate_act` (engine/acts.py), `drawPeddler` + the trail/autoplay entries in web/src.

## A-028 (2026-11-17): three thread keepsakes

Magpie Feather (common, stacks, +25% thread from fights: passive `thread_mult`), Spool of Red Thread (common, stacks,
+60 thread: pickup `thread`), The Peddler's Favour (uncommon, single, 25% off at the Peddler: passive `discount`).
Act-mode pools only (the old modes still offer the five classic keepsakes). 30 keepsakes now.
**Undo.** Delete the three entries from `engine/data/relics.json` (the ops are ignored when no keepsake uses them).

## A-029 (2026-11-17): the act-3 Wolf is much tougher (backwards act difficulty fixed)

The sim-tester found players beat the act boss 30% / 45% / 70% by act (act 1 hardest), mostly because the runs that
reach act 3 are the strong ones. Probes (`reports/balance_shop/`, neural Wolf + Ghost, folk on, 7 bots x 3 classes x
40-60 seeds): with the shop and HP x1.05 / 1.45 / 1.6, tier 0 = 57 / 47 / 81%; x2.0 in act 3 = 57 / 42 / 66%;
**x2.6 = 59 / 51 / 46%** (target ~55-65 / 45-55 / 40-50). Tier 1: 38 / 38 / 41% (flat). Applied
`wolf.boss_hp_mult` = [1.05, 1.45, 2.6]. Cost: tier-0 run wins 18.8% -> 12.2% (all bots; 14.3% without Random),
tier 1 4.8%.
**Undo.** `acts.json` `wolf.boss_hp_mult` back to [1.05, 1.45, 1.6].

## A-030 (2026-11-17): no nerf for Honey Cake / Grandmother's Wine (the what-if did not fix it)

Honey Cake (mend) is in ~81% and Grandmother's Wine (last_light) in ~61% of tier-0 winning runs (limit 60%).
What-if (`r1b_t0.json`): Honey Cake heal 9/12 -> 7/10 and Wine 20/28 -> 16/22 only moved Honey Cake to 71% while
act-2 boss wins fell to 34% and run wins to 9%. Not applied: it breaks the targets without fixing the share, and these
are shared cards, so changing them would also change the old path and the stretch map (their golden hashes). The
share is mostly a bot effect (the Healer bot wins most and always drafts heals; every bot values heals). For the
student: an act-mode-only answer (heal cards rarer in act-mode rewards, or Honey Cake made Consume) or smarter bots;
decide after human playtests.
**Undo.** Nothing was changed.

## A-031 (2026-11-17): ? stops ("Mysteries") with 12 storybook events

Slay the Spire's ? room (mechanics only, all text ours). Node weight 30 (fight 50 -> 40, campfire 14 -> 12) = ~22%
of act nodes. A ? becomes an event 85 / beast 10 / Peddler 3 / chest 2% (fixed odds, no Slay-the-Spire escalation:
simpler to explain). 12 events (3 per act + 3 shared), each met once per run; choices are data ops in
`engine/data/events.json` (heal, lose HP, max HP, thread, card, card reward, upgrade, remove, transform, keepsake,
next-fight debuff, beast/elite fight, gamble). No curse cards exist, so the "bad card" option is a debuff for the next
fight (Torn or Weary 2, like an elite's Curse). Choices Red cannot pay for are shown locked. Logged in `path_log`
(`choice: "event"`, `event`, `option`, `outcome`; `mystery` = what the ? became) and `summary.acts.events`. Bots score
choices by a rough op value and take a ? over a beast about half the time. Web: placeholder `drawMystery` screen.
**Undo.** Remove "mystery" from `node_weights` (fight back to 50, campfire to 14) and the `mystery` block in acts.json;
the rest is then dead code (`engine/mysteries.py`, `events.json`, the "Mysteries" section of run.py).

## A-032 (2026-11-17): the night timer

Risk of Rain's timer on a node map. Every path has the same number of stops, so the "long way" is the slow way: the
night rises +1 per stop and +1 per 2 fight turns. Stages Dusk 0 / Dark 12 / Deep Night 18 / Witching Hour 24 give
beasts and elites +0 / 10 / 25 / 50% HP, +0 / 5 / 12 / 30% damage and +0 / 10 / 25 / 50% thread (risk and reward).
**The Wolf and rivals are never changed** (the Wolf's numbers are tuned and the experiment compares Wolf fights).
Dawn: the night resets to 0 after each act boss (`carry_over` 0), logged per act in `summary.acts.nights`. Bots skip
optional elites/stalk at the witching hour. Tuned in 3 rounds (`reports/balance_events/r1-r3`): round 1 (1 hour per 3
turns, stages 10/18/26, max +35%) barely mattered; rounds 2-3 made late fights bite. Final tier 0: beasts at the
witching hour are beaten 50% of the time vs 72% with the night switched off; on whole runs the night costs about 1
HP point at the boss on long routes and ~0.2 run-win points (open problem).
**Undo.** Set every stage's hp/dmg/thread to 0 in acts.json `night` (the counter stays as a harmless log), or remove
the `night` block and the "The night" section of run.py.

## A-033 (2026-11-17): heal cards are rarer in act mode (student request via the coordinator, follow-up to A-030)

Slay the Spire's way: in every act-mode card offer (opening draft, fight rewards, Draft stops, ? events, Peddler) a
heal-tagged card (Honey Cake, Grandmother's Wine) has weight `heal_offer_weight` inside its rarity; card numbers are
unchanged, so the old path, the stretch map and their golden hashes are untouched. Measured (tier 0, share of winning
runs with the card): weight 1.0 = Honey Cake 74% / Wine 61%; 0.35 = 69 / 57%; 0.2 = 66 / 53%; **0.15 = 56 / 48%**
(both under 60%; run wins 15.0%); 0.1 = 44 / 34% but run wins fell to 12.5%. Applied 0.15. The act-mode Consume on
Honey Cake (the next lever) was not needed. Tier 1 at 0.15: 55 / 42%.
**Undo.** `acts.json` `heal_offer_weight` = 1.0 (the act-mode pick then equals a uniform pick, though it goes through
`rng.choices`, so act-mode seeds do not replay older act-mode runs exactly).

## A-047 (2026-11-19): 12 new cards for build variety (design/NEW_CARDS_PROPOSAL.md, approved by the student)

A third build per playstyle plus 3 shared cards, **act mode only** (`acts.json act_only_cards`; the old modes keep
the original 36 so their seeds and the legacy experiment are unchanged).
- **Defender, The Heavy Axe:** Splitting Maul (2, deal 10, hit twice with 8+ Block), Woodsman's Rhythm (1, 6 Block,
  draw 1 more next turn), The Old Oak Falls (3, rare, deal 14, +8 with 10+ Block).
- **Poisoner, Herbal Remedies:** Foxglove Tea (1, 2 Poison, draw 1), Sap and Salve (1, heal = foe's Poison, max 6),
  Witch's Garden (2, rare Ritual, 2 Poison and 1 Weary every turn).
- **Trickster, Many Small Cuts:** Sleight of Hand (0, draw 2, Consume), Thousand Cuts (1, 2 x4), Wrong-Footed
  (2, rare, 5 x3, double if Startled).
- **Shared:** Sharpen the Stick (1, 1 Fury, draw 1, Consume), Second Wind (1, 4 Block per other card this turn),
  Red's Courage (2, rare Ritual, draw 1 more card every turn).
Two proposal cards were simplified to avoid costs that change mid-fight (The Old Oak Falls, Red's Courage).
New engine pieces: `hits_if_block`, `block_min`, ops `heal_by_poison`, `block_per_card`, `draw_next_turn`, rituals
`witchs_garden`, `red_courage`; the AI's card features mark the new ones "conditional".
**Balance** (WEB=true, 1,260 runs): run wins 14.2% -> 16.3% (goal 13-18%); Defender 18.3 / Poisoner 13.3 /
Trickster 17.4 (gap 5 points, was 8.7; the Trickster's new build works on beasts). Tuned in 3 rounds: The Old Oak
Falls 22+12 -> 14+8 (it was in 95% of Defender wins, now 55%), Splitting Maul 9 -> 10 and 10+ -> 8+ Block, Witch's
Garden 1 -> 2 Poison. **Open:** Sap and Salve and Witch's Garden are rarely picked by bots (bots undervalue heal
and setup); wait for human data. **Undo:** empty `act_only_cards` and remove the 12 entries from cards.json.

## A-046 (2026-11-19): clearer cards and Slay the Spire card rewards (the student's request)

**Clearer cards:** (1) texts say "your foe" instead of "the Wolf" (beasts are most fights); the 4 Pounce cards keep
"the Wolf". (2) In fights a card shows the damage it would really deal now (Fury, Weary, Torn, Startled), green
when higher, red when lower (`Fight.live_text`, markers «N» ‹N›). (3) Status words on cards are tinted (Torn red,
Weary grey, Poison green, Fury red, Startled violet, Block blue) and explained in the hover/selection tip.
**Card rewards (act mode, `acts.json card_rewards`):** rarity odds by fight (normal 60/32/8, elite and boss
45/40/15), a rare pity offset (starts -3, +1 per common shown, resets on a rare, max +25), and fight rewards may
come already upgraded (act 2: 15%, act 3: 30%), shown "upgraded!" on the draft screen.
**Balance** (`reports/balance_cards/`, WEB=true, 1,260 runs, tier 0): rewards alone gave 14.9% run wins but the
Defender 21.9% (gap 11 points; upgrades help its block cards most; Heartwood 20 and HP 84 did not move it). Fix:
Bulwark keeps **15%** of unused Block (was 25%). Result: 14.2% run wins; Defender 19.8 / Poisoner 11.0 /
Trickster 11.9 (gap 8.7). Old-mode Defender golden hashes regenerated (the passive is a class rule).
`sim/invariants.py` now reads the engine's BULWARK_KEEP instead of its own 0.25. **Proposed, not built:**
12 new cards for more build variety (`design/NEW_CARDS_PROPOSAL.md`). **Undo:** card_rewards block in acts.json,
BULWARK_KEEP 0.25, the texts in cards.json.

## A-045 (2026-11-19): the opening comic (the student's request)

The first time someone presses Begin, a one-page, three-panel comic tells why Red is in the forest: (1) at home,
Mother hands Red the basket ("Take her this basket. And stay on the path!"), Grandmother lies sick across the wood;
(2) Red walks the only road, through the Wolf's forest, eyes in the trees, "CREAK..."; (3) Greymaw's face on a
red burst, more eyes opening, "GRRRR!", "Greymaw has hunted this road for a hundred years... and he remembers
everyone." Comic style: ink borders on slanted gutters, halftone dots, yellow caption boxes, speech bubble, tilted
sound effects, speed lines; each panel slams in (white flash, shake). **It plays by itself after every Begin**
(student's tweak, same day): a panel every 3 s, the last held 3.6 s, then the game goes on; a progress line along
the bottom; Skip is always there and a tap jumps ahead. Autoplay skips it. Pixel art from the existing sheets.
Code: `web/src/comic.js`. **Undo:** in drawTitle's Begin handler go straight to `after`.

## A-044 (2026-11-19): no opening draft, Slay the Spire 2 flow (the student's request)

Act mode (the web game) has no 3-pick draft before the first fight. Red starts with her 7 starting cards plus 3 more
basics from `acts.json starter_extra` (10 cards: 3 Hazel Switch, 4 Pull the Hood Tight, 3 of her own), and Mother's
Parting Gift is the only choice before the map. Every other card is earned on the way. `Run(map=True)` ignores
`opening_draft`; the old modes keep it (golden hashes unchanged).
**Measured** (`reports/balance_cards/probe.py`, 1,260 runs, tier 0): bots without the web extras fall from 13.1% to
8.4% run wins, but with Mother's gift and remedies (new `play_game(web=True)`, probe flag `WEB=true`; bots now drink
heal remedies below half HP and spend the others in elite/boss fights or when in danger) the web game's setup lands
at **13.8%** (Defender 18.6 / Poisoner 11.7 / Trickster 11.2), inside the 13-18% goal. Balance probes for the web
game should use WEB=true from now on. **Undo:** delete the A-044 block in `Run.__init__` and `starter_extra`.

## A-043 (2026-11-18): card balance pass, Slay the Spire style (design/STS_LESSONS.md lesson 7)

**Method** (`reports/balance_cards/probe.py`, act mode, neural Wolf + Ghost, folk on, tier 0, 1,260 runs per probe):
for every card, pick rate when offered, share of winning runs that end with it, and LIFT = run win rate with it
minus without it (same class). Winning runs last longer and collect more cards, so the average lift is about +0.05;
only big gaps count. Pick rates are the bots' taste, not people's.
**Changed** (3 rounds, `c0_base` -> `c1_applied` -> `c2` -> `c3`):
| Card | Was | Now | Lift before -> after |
|---|---|---|---|
| Grandmother's Wine (last_light) | heal 20/28 | 16/22 | +0.35 -> +0.30 |
| Honey Cake (mend) | heal 9/12 | 8/11 | +0.25 -> +0.18 |
| Heartwood (unyielding) | 30/40 Block | 25/34 | +0.25 -> +0.17 |
| Timber! (bulwark_slam) | upgrade: cost 0 | upgrade: +4 damage | +0.24 -> +0.20 |
| Bitter Harvest (crescendo) | cost 3, 10/14 | cost 2, 12/16 | -0.12 -> +0.02 |
| Settle the Score (reprisal) | 8/11 + HP lost | 11/15 + HP lost | -0.10 -> +0.02 |
| While It Stumbles (exploit_the_gap) | 9/12 | 11/14 | -0.07 -> 0.00 |
Run wins 14.4% -> 13.1% (goal 13-18%); classes Defender 19.8 -> 17.1, Poisoner 11.4 -> 11.4, Trickster 11.9 -> 10.7
(spread 8.4 -> 6.4 points). Tried and rejected: Settle the Score at cost 1 (Defender 25%, in 85% of its wins).
**Still open:** heal cards stay the strongest (lift +0.18/+0.30) in a long run; the cards bots rarely pick
(Bloom of Rot, Wither Hex, Clean Slate, Kindled Will, Weak Point, Iron Memory at 5-8%) need human pick data before
changing (bots undervalue setup cards). **Undo:** the old numbers above, in cards.json.

## A-042 (2026-11-18): remedies (Slay the Spire's potions; design/STS_LESSONS.md lesson 4)

Red has a pocket with 2 slots. After every won fight a remedy may drop: 40% at first, +10% after each miss and -10%
after each find, like the Spire; if her pockets are full it is lost (a note says so). The Peddler sells 2 (40-80
thread). Using one costs no energy and is NOT a card: it never changes what the turn counts as, so the Ghost's data
and the intel stay clean (same rule as the folk's helps). 9 remedies in `engine/data/remedies.json` (heal 12, 12
damage, 14 Block, +2 energy, draw 2, 6 Poison, 2 Torn + 2 Weary, cleanse + heal 5, Moon Water = no Pounce next turn
through the same hook as Fog in the Hollow). `Run(remedies=True)`, act mode only; the web session turns it on,
sims and tests do not (old seeds unchanged). Logged as `summary.remedies` (found, full, bought, used with turn and
enemy). UI: two pocket slots beside Red's Block (tap to read, tap again to use), a shelf at the Peddler.
**Not measured yet:** the balance effect (bots never use remedies). **Undo:** `remedies=node_map is True` -> False
in `webgame/session.py`.

## A-041 (2026-11-18): Mother's Parting Gift (Slay the Spire's Neow; research in design/STS_LESSONS.md)

Before the opening draft Red picks 1 of 4 gifts, one rolled from each row of `engine/data/blessings.json`: two small
free gifts, a trade (lose 6-8 max HP for something better), a gamble (lose 15% max HP for a random boss keepsake).
`Run(blessing=True)`, act mode only; the web session turns it on, sims and tests do not (old seeds unchanged). Own
random stream `{seed}-blessing`. Logged as `summary.blessing` (offers, picked, what it gave). Bots pick at random.
**Undo:** `blessing=node_map is True` -> `False` in `webgame/session.py`.
**Staged as a scene (student's request, same day):** Mother (pixel sprite `npc_mother` in the creatures sheet) stands
in the lit cottage doorway with Red on the step; she talks in a speech bubble (a greeting, then a line about the
gift you look at: `say` and `greeting` in blessings.json); the gifts lie below as wrapped parcels whose string
colour shows the kind (green small, amber trade, red gamble). Only the idea of a character presenting items in a
scene comes from the student's Night of the Full Moon reference; the layout and art are original.

## A-040 (2026-11-18): swipe cards up to play them (the student's request)

Press a card and drag: it follows the finger. Let go at least 34 units above where it started, or flick it up, and
it is played from where it is (it flies to the Wolf or to Red as before); let go lower and it slides back into the
fan. A playable card glows and says "Let go to play" past the line; one that can't be played says so and shakes
home. Tapping still works (tap to lift, tap again to play; the Quick play setting still plays on one tap).
Code: pointer handling in `web/src/main.js`, drawing and `S.swipePlay` in `web/src/screens.js`.

## A-039 (2026-11-18): enemies talk in speech bubbles (the student's request)

The Wolf, all 12 beasts and elites and the 3 rivals say short lines in a paper bubble beside their head: when the
fight starts, sometimes when they move (45%) or take a big hit (55%), once when nearly beaten, once when Red is low,
and the Wolf always after a Pounce lands or misses. Friendly folk's help lines appear in a bubble above Red.
Lines: `engine/data/barks.json` (flavour only; nothing claims a measured habit, the intel lines stay the only
place for that). Code: `web/src/bubbles.js`, hooks in `web/src/events.js`. Display randomness only (no game rules).
**Bug fixed on the way:** beast fights labelled the foe "Greymaw" and the log said "The Wolf uses ...".
**Undo:** remove the `bark(`/`say(` calls in events.js and the drawBubbles call in screens.js.

## A-038 (2026-11-18): playstyle names (the student's request)

The three classes are named for how they play instead of where Red grew up: **Defender** ("Blocks hard and hits
back"), **Poisoner** ("Weakens and poisons the Wolf"), **Trickster** ("Fools the Wolf's guesses"); were the Ways of
the Axe, Basket and Stray. Class screen: "How Will Red Fight? / Choose a playstyle". Only `engine/data/classes.json`
names/titles and that heading changed; ids, cards and passives are the same. "Trickster" left the retheme test's
banned-old-words list. **Undo:** restore the names and titles in classes.json.

## A-037 (2026-11-18): Red is pixel art (the student's request)

**What:** the student is redoing the art and asked for Red as a compact, Pokemon-like pixel sprite. `art/pixel/red_pixel.py`
draws a 32x32 sheet (`art/pixel/red_sheet.png`: rows Axe / Basket / Stray; frames idle 1, idle 2, attack, block,
hurt, heal) from the 24-colour palette. `web/src/pixelred.js` draws it with smoothing off, picking the frame from
what just happened (strike, hit, heal, block); drawRed() (fight, campfire, title, class select, end screen),
conversation portraits and the map token use it. In fights she is drawn 1.25x, feet in the same place.
Only Red changed: the Wolf, folk, scenes and cards keep the stitched-storybook look for now.
**Undo:** `PIXEL_RED = false` in `web/src/pixelred.js` (the paper Red comes back everywhere).
**Then the Wolf (same day):** `art/pixel/wolf_pixel.py` -> `art/pixel/wolf_sheet.png` (64x64, drawn at 1.5x in the same
96 box: idle 1/2, jaws, eye layers open/half/closed for the blink, Grandmother's nightcap for the last fight).
`web/src/pixelwolf.js`; drawWolf() uses it in fights, the intel page and the defeat screen. Growth stages still
scale him. Not changed yet: the title and map silhouettes, the side-on `wolf_prowl` on the study screen, rivals and
beasts. **Undo:** `PIXEL_WOLF = false` in `web/src/pixelwolf.js`.
**Then the beasts and rivals:** `art/pixel/creatures_pixel.py` (toolkit `art/pixel/pix.py`) draws all 12 beasts and
elites (until now beast fights showed the Wolf's picture) and the 3 rivals, 64x64 with a breathing frame, into
`art/pixel/creatures_sheet.png` + `.json` (id -> row). drawWolf() draws them in the Wolf's place in fights
(`drawPixelCreature` in pixelwolf.js); a new beast with no row falls back to the old drawing. Dark fur gets a
moonlit rim so crows and the Hag's Cat read against the night. Same undo flag.

## A-036 (2026-11-18): Stray balance pass

**Found** (`reports/balance_stray/probe.py`, act mode, neural Wolf + Ghost, folk on, tier 0, 1,260 runs): the Stray
won 6.2% of runs (Axe 22%, Basket 13%). Its whole kit works through missed Pounces (Hard to Read, While It
Stumbles, Whittled Patience, Read the Tracks, Fog), but in act mode about 8 of 11 fights are beasts and elites,
which never Pounce, so the Stray fought most of the run with no class tools and reached the Wolf low on HP.
**Changed:** (1) Hard to Read, part 2: a beast, elite or rival whose blow the Stray fully blocks is Startled for 1
turn (`engine/combat.py` `STRAY_SLIP`; the Wolf is unchanged); (2) Stray HP 84 -> 90; (3) Duck the Branches Block
7 -> 10 (upgraded 10 -> 13). Each alone did little (slip only: 6.2%; HP 90: 9%; Block 10: 10%); together, 12%.
Block 9 instead of 10 gave only 8%: 10 is what fully blocks the common beast hits, so the Startle fires.
**Result** (`s6_final`): Stray 11.9%, Basket 11.4%, Axe 19.8% (spread 8.4 points, target under 10); overall run
wins 12.3% -> 14.4% (goal 13-18%); Stray beasts won 85% -> 93%, Wolf bosses 47% -> 54%.
**Watch:** the Axe is now the outlier (20%). Old-mode golden hashes for Stray runs were regenerated (a deliberate
rules change). **Undo:** `STRAY_SLIP = False`, HP back to 84 in classes.json, slip_away 7/10 in cards.json.

## A-035 (2026-11-18): unlocks between runs (Phase 5 of A-019)

**What:** `engine/unlocks.py` + `engine/data/unlocks.json`. 7 milestones hold back 8 cards (Clean Slate, Thornwall,
Venom Shroud, Patient Knife, Kindled Will, Iron Memory, Eclipse, Thousand Faces) and 8 keepsakes (Magpie Feather,
River Pebble, Spindle, Peddler's Favour, Silver Needle, Game Bag, Ember Jar, Cracked Mirror). Milestones count runs,
the deepest act and elites slain, never wins, so everything opens within about 8 runs (Isaac-style drip, never a
wall). Difficulty tiers open by winning the tier below (Slay the Spire's Ascension), named **Hunger** in the UI.
`Run(unlocks=None)` (default) = everything unlocked: sims, tests and baselines are unchanged (all golden hashes pass).
**Why:** the student asked for Slay the Spire / Isaac progression; held-back items are spicy extras (each class keeps
its core build directions from the start). **Watch:** the Stray already starts weak and loses Patient Knife and
Thousand Faces until Act 2/3; if early Stray runs feel thin, move those to the "first night" milestone.
**Undo:** stop passing the profile in `web/src/main.js` (`newRun(..., unlocks)`), or empty the milestone lists.

## A-034 (2026-11-18): the night reaches the Wolf, campfires burn low (the student's answers to A-032)

The A-032 sims showed the night hardly made slow routes cost more. The student chose: (1) the act boss and the stalking
Wolf grow with the night stage Red reaches them at (`boss_hp`, `boss_dmg` per stage in acts.json `night`), and (2) a
campfire rest heals less as the night deepens (`rest` per stage; the campfire state shows the real amount and the
stage). Every Wolf `fight_log` entry now has `night`, `night_stage`, `night_hp_bonus`, `night_dmg_bonus`: **how late a
player met the Wolf is a new variable between players**, so the experiment must control for it (or compare players
at the same stage). Tuned in 3 rounds (`reports/balance_night/`, tier 0, 1,260 runs each, control `r1_t0_nightoff` =
the night changes nothing, 15.2% run wins, boss win long/short routes 52/67%):
round 1 (Wolf +0/5/10/20% HP, +0/0/5/10% dmg, rest 30/27/24/20%) 7.5% run wins; round 2 (only the witching hour grows
the Wolf: +12% HP / +5% dmg; rest 30/28/26/22%) 9.6%; **round 3 applied**: Wolf +0/0/0/12% HP and +0/0/0/5% damage,
rest 30/30/28/24%, and to offset, act 1-2 boss `boss_hp_mult` 1.05/1.45 -> 0.95/1.35. Result: run wins 12.3% (just
under the 13-18% goal), boss win long/medium/short routes 46/56/66% (long routes lose 6 points more than in the
control, short ones the same), boss by act 55/53/51% (act 3 no longer above acts 1-2).
**Undo.** In acts.json set every stage's `boss_hp`/`boss_dmg` to 0 and `rest` to 0.30, and `wolf.boss_hp_mult` back to
[1.05, 1.45, 2.6]. The code (run.py `_rest_share`, `_night_bonus_at`, `night_dmg_mult` in state.py/mnemos.py) then
changes nothing; old modes never set `night_dmg_mult` (1.0), so their golden hashes are unchanged either way.

## A-048 (2026-11-19): why the Wolf hunts Red (story, the student asked for a stronger motive)

Long ago Grandmother, then a girl in that same red hood, tricked Greymaw and got away, the only traveler who ever did. He has studied everyone on his road since, so he will never be fooled twice; now Red walks it in that hood. Changed: the comic (Mother gives Red the old hood; panel 3 captions), 9 new Wolf barks in `engine/data/barks.json`, lore note in `design/RETHEME.md` section 3. Text only, no rules. Undo: revert those three files.

## A-049 (2026-11-20): content expansion toward Slay the Spire 2 scale, batch 1 (the student asked for StS2-sized content, curses, more pixel art)

New engine toolkit (conditions, scaling, X cost, Keep, curses, made cards, data Rituals with hooks), 81 new cards (two new builds per playstyle + 12 shared), 3 token cards, 6 curses and 5 curse-trade ? events. All new cards are act-mode only (`act_only` flag; `draft_pool(cls, act=False)` leaves them out), so the old modes, the training env, the bots' random decks and the golden tests are unchanged. Balance: 30 cards retuned to the old curve and act-mode beasts/elites +~10% HP; tier 0 run wins 17.9% (Defender 14.5 / Poisoner 20.7 / Trickster 18.3). Plan and targets: `design/CONTENT_EXPANSION.md`. Undo: remove the `act_only` cards, the curse events and the A-049 ops; restore `acts.json` beasts/elites hp_mult.

## A-050 (2026-11-25): content expansion batch 2 (keepsakes, remedies, 62 cards) and act-mode class balance

32 keepsakes, 11 remedies, 16 cards per playstyle, 8 shared, 6 curses (details: `design/CONTENT_EXPANSION.md` Batch 2). Audit fixes (curses and could_spend, Cold Feet, Sleepless Night below 0, Startled stacking, a fight ending before the first move). Rituals do not trigger on their own card (like the Spire). Act-mode balance: `acts.json` `class_hp_bonus` (Defender +18, Trickster +8), per-playstyle `starter_extra`, Bloodied Axe 3 -> 2 HP. Tier 0: 15.3% run wins (Defender 15.5 / Poisoner 17.4 / Trickster 13.1). Undo: drop `class_hp_bonus`, set `starter_extra` back to the list, remove the batch-2 entries.

## A-051 (2026-11-25): pixel art for the friendly folk, the forest and the card pictures

Five folk sprites (Lamplighter, Beekeeper, Crow, Apprentice, Peddler) in the creature sheet; a pixel forest per stage of the night behind every fight; 9 pixel card pictures used for every card without its own paper picture. All drawn in code from the palette (`art/pixel/world_pixel.py`, `creatures_pixel.py`). Undo: `PIXEL_WORLD = false` in `web/src/pixelworld.js` (forest and cards); the folk fall back to paper if their rows are removed from the creature sheet.

## A-052 (2026-11-25): content expansion batch 3 (beasts, cards, keepsakes, remedies, events) and act-mode beast difficulty

18 beasts and elites (act-only, pixel sprites, barks), junk cards from beast moves (Burrs, Mud), 60 cards, 40 keepsakes, 10 remedies, 20 events (details: `design/CONTENT_EXPANSION.md` Batch 3). Two free Echo cards made cost 1 (infinite replay). Act-mode beasts/elites tougher (`acts.json` hp_mult and dmg_mult). Tier 0: 17.0% run wins (Defender 17.4 / Poisoner 15.2 / Trickster 18.3). Undo: remove the batch-3 entries and restore the beasts/elites multipliers (hp 0.85/1.0/1.15, dmg 0.75/0.9/1.0; elites hp 0.92/1.02/1.07, dmg 0.85/1.0/1.0).

## A-053 (2026-11-25): Mother's Parting Gift reworked (the student: "looks really ugly and only has static options")

Like Slay the Spire's Neow, the four gifts are now rolled fresh every run from a bigger pool (9 small gifts, 7 trades, 5 gambles, 4 trade prices, 4 gamble prices; `engine/data/blessings.json`) and rolled down to concrete things before the player chooses: the named card, keepsake, remedies or curse and the exact numbers ("Fortress of Logs (rare card) / Start your first fight Weary for 3 turns"). New gift kinds: choose 1 of 3 cards (common for a small gift, rare for a trade; a no-Skip pick right after, logged with source "gift"), two named remedies, change basics into random cards, lose HP now, start the first fight Weary. Trades and gambles now pair a random gift with a random price, so the same gift costs something different each run. The screen was redrawn: a smaller doorway scene where Mother holds out the gift Red looks at (the card itself, the keepsake, or a parcel), four rows that say exactly what you get (green) and what it costs (red), and a panel with the full card or keepsake text. Tier 0 bot runs (bots pick a gift at random, 1,260 runs): 19.0% run wins (Defender 21.7 / Poisoner 20.2 / Trickster 15.0), up from 17.0%, inside the probe's +-3 noise but worth watching. Undo: restore `blessings.json`, `_take_blessing` in `engine/run.py` and `drawBlessing` in `web/src/screens.js` from before A-053.

## A-054 (2026-11-26): Classes v2: Woodcutter (fighter), Hedge Witch (mage), Huntsman (archer)

The student asked for three classes that feel like fighter, mage and archer, each with its own playstyle and cards plus some shared ones, and chose (2026-11-26): storybook names, a new mechanic per class (with retraining), and the Huntsman keeps the anti-prediction tricks. Full design: `design/CLASSES_V2.md`. Ids stay `bastion` / `hexweaver` / `trickster`.
- **Woodcutter (90 HP), Grit:** +1 Grit (max 10) when a blow costs her HP, when she blocks all of it, or when her own card costs her HP; starts each fight with 2. Cards "Spend N Grit: ..." (`spend_grit` op; `all` = spend everything). Keeps 15% of unused Block.
- **Hedge Witch (72 HP), Brews:** a `brew` keyword card goes into the Cauldron (max 3) and its effects happen at the start of her next turn (after the draw, before the Wolf commits). Brews are tagged `setup` (the turn she brews is a setup turn for the Wolf's model). Statuses +1 as before.
- **Huntsman (80 HP), Shots/Arrows/Aim:** a card with `"arrows": N` is a Shot and needs N Arrows (5 at fight start, max 10; `fletch` op). `aim` op: + damage on every hit of the next Shot, then Aim goes to 0. Keeps Obscure/Read the Tracks/Scatter the Scent; a missed Pounce also returns 1 Arrow.
- **Cards** (`design/tools/classes_v2_cards.py`): 33 cards rewritten (same ids), 29 new, 9 moved to shared, 62 retired (owner `retired`: never drafted, still loadable). Pools now Woodcutter 54 / Witch 63 / Huntsman 51 / shared 44.
- **AI:** card features +3 (shot, brew, grit), Wolf and Ghost inputs +4 (Grit, Arrows, Aim, Brews brewing). New `models/ghost_v2.pt` (76.4% val, 72.1% hand hidden; was 76.8% hidden) and `models/mnemos_v2` (weight-transplanted from `mnemos_draw.zip`, `transplant_v2` in `ai/train_boss.py`).
- **Web:** the class resource row above Red's HP bar; Brew/Shot/Grit/Arrows/Aim tooltips. Text drawing changed too (sharp handwritten font for small labels, `web/src/pixelui.js`).
Undo: `git revert` the classes-v2 commit (cards.json is rebuilt by the script, so reverting the data restores the old pools); set `DEFAULT_GHOST` / `DEFAULT_MODEL` back to `ghost_draw` / `mnemos_draw`.
- **Tuning pass (same day, after the independent testers):** starter Bubbling Kettle Brew 6 + 1 Poison (a random Witch had pulled the Wolf down to 64% vs Random), Simmering Hex Torn 1 + 3 Poison, Bitter Harvest 14 +5/status, Answer the Axe 6 + (2 Grit) 5, Settle the Score 8 + (3 Grit) 10, Loose an Arrow 7; from the balance-analyst: Payback 6 +3 per 10 missing HP (was 8/+4), Grand Finale 22 (was 30, 93% pick rate), Deadly Dose 4 Poison, Misdirect and Throw Your Voice cost 0 (dead trick cards), Huntsman 6 starting Arrows (was 5), Pull the Arrows Free 2 Arrows. All in `design/tools/classes_v2_cards.py` (`TUNE`) so the script stays the one source.
- **Class habits (fun-critic: intel was generic):** `grit_spend_high`, `brew_on_quiet`, `shoot_full_aim` in `engine/habits.py` + `engine/data/intel.json`, measured only on turns where the choice was possible; turn records now log `grit`, `arrows`, `aim`, `brewing` at turn open.
- **UI pass (student: "improve the ui"):** minimum UI text raised (SMALL 6.2 -> 6.6, tiny labels to >= 6), card names written in the visible strip of a crowded hand, class select leads with role / mechanic / two plain lines / difficulty (full passive once picked), beast fights say "the Wolf is watching" instead of "pounce in 99", pixel card pictures for Shot / Brew / Grit / Aim / Fletch (`art/pixel/world_pixel.py`).
