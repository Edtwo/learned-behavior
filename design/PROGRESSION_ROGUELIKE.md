# Roguelike progression rework (proposal, 2026-11-17)

The student's direction: the game is **fully a roguelike**. Progression should feel like Slay the Spire (acts, a
map, elites, shops), The Binding of Isaac (items that stack and combine, unlocks between runs) and Risk of Rain
(the run gets harder the longer you take). Mechanics only: all names, items and art stay original (CLAUDE.md §5b).

## What we have now (v0.4)

7-10 short stretches, each ending in a rematch with the Wolf. Between them: fights against lesser beasts, Draft,
Forge, Sanctum, Clearing, Hunt, Keepsake every 3rd round. The Wolf studies Red only in Wolf fights.

## Proposed shape

**1. Three acts, one big map each.** Act 1 the Edge of the Village, Act 2 the Deep Wood, Act 3 Grandmother's
House. Each act is a map of about 12-15 rows (instead of 7 short stretches) with a boss at the end.
- The Wolf **stalks** you across the act: it shows up 2-3 times as a fight node on the map (you can sometimes
  route around it) and is the act boss, getting stronger each act (its four ages already exist in the art).
- **The Wolf watches every fight** (beasts too), so the Ghost learns from far more turns per run. This is the
  biggest change for the experiment: more data per run, but it also learns from fights where you play
  differently. *(Needs a decision; see Q2.)*

**2. Elites.** Harder beasts on the map (marked differently) that drop a **keepsake** (relic). This is the
risk-for-reward choice behind most Slay the Spire routing.

**3. Keepsakes that stack (Isaac / Risk of Rain).** Grow from ~5 relics to ~25-30 small passive items, with
common/uncommon/rare. Many are numbers that **stack** when you find a second copy (e.g. "+1 Block per card
played", two copies = +2), so builds snowball. A few rare ones change rules.

**4. Gold and the Peddler (shop node).** Fights drop "thread" (currency). The Peddler sells cards, keepsakes and
card removal. Card removal matters a lot more now that there is a draw pile.

**5. Mystery stops (? nodes).** Short storybook events with a choice (risk HP for a keepsake, trade a card, ...).
Text-only first, so they are cheap to add.

**6. The night deepens (Risk of Rain timer).** Every map row you take raises a small "night" counter that makes
beasts a bit stronger. Optional; it rewards fast, aggressive routes.

**7. Unlocks between runs (Isaac).** Finishing or dying grants progress that unlocks new cards and keepsakes into
the pools (and later a 4th upbringing). Stored in the browser profile like rivals are. Difficulty tiers 0-3 stay
(Ascension).

## Questions for the student

- **Q1. Run length:** 3 acts (about 40-50 min, Slay-the-Spire length) or 2 acts (about 25-30 min, easier for
  playtesters to finish in one sitting)?
- **Q2. What the Wolf learns from:** every fight (more data, the Wolf "watching from the trees"), or only Wolf
  fights (cleaner data, like now)?
- **Q3. Which parts first:** suggested order is acts + elites + stacking keepsakes, then the Peddler and gold, then
  ? events, then unlocks, then the night timer.

## Card layout note (Fable)

The student wants the hand **inside the scene**, not a separate panel under it: cards fanned at the bottom of the
forest picture, overlapping the ground, with the Wolf and Red in the same space above. This is a Fable layout task
(`prompts/fable_cards_in_scene.md`). Inspiration boundary: the idea of cards living in the scene is fine; never
copy another game's layout, frames or positions.

---

## Decided (A-019) and Phase 1 spec: acts + elites + keepsakes

Student's answers: 3 acts, the Wolf learns from every fight, build everything; open questions follow Slay the
Spire. Build order: (1) acts + elites + keepsakes, (2) gold + Peddler, (3) ? events, (4) night timer, (5) unlocks.
(1) built 2026-11-17 (GDD 9b, A-020..A-025); (2) built 2026-11-17 (GDD 9c, A-026..A-030).

**Act map (StS shape).** Each act is one map of **12 rows** + the boss, 3-4 lanes, paths that branch and merge
(reuse `engine/map.py`'s linking; a whole act is visible at once, like StS). Row 1 is always beast fights. Row 6
is always a **treasure** (a keepsake chest). The row before the boss is always a **campfire**. Elites only from
row 5. Other rows draw from: fight ~50%, elite ~12%, campfire ~14%, clearing (folk) ~12%, hunt (rival) ~6% (if
on), draft ~6%. No two campfires/elites in a row on one path.

**Campfire** replaces Sanctum and Forge as a node: choose **rest** (heal 30% max HP) **or** **forge** (upgrade a
card), like StS. Draft stays as a rarer node.

**Healing (StS).** No more "catch your breath" heal after every fight (`rest_heal` becomes the per-act heal).
After an act boss: heal to full at tier 0-1, 75% of missing HP at tiers 2-3. Campfires and keepsakes are the
other healing.

**The Wolf.** Act boss of each act (its ages: act 1 young, act 2 grown, act 3 ancient; HP/damage scale by act
on top of the tier). Mid-act it **stalks** you: 1 node per act in rows 5-10 marked as the Wolf (elite rewards;
optional, on some lanes). **The Ghost/Memory studies Red in every fight** (beasts, elites, rivals too), so the
Wolf learns from all of them; the Wolf itself only fights in its own nodes. Intel/study screens appear after
Wolf fights and act bosses (keep the experiment logs per fight with `enemy` labels).

**Elites.** 3 new harder beasts per act pool (use the beast system, ~1.6x a normal beast, one special trait
each). Reward: card reward + a keepsake.

**Rewards (StS).** Every won fight: card reward (3 cards, Skip). Elite: + keepsake (common/uncommon/rare by
roll 50/33/17). Boss: rare card reward + **choose 1 of 3 boss keepsakes** (strong, with a drawback).

**Keepsakes (Isaac/RoR stacking).** ~25 passives in `engine/data/relics.json` (extend, keep the 5 existing):
tiers common / uncommon / rare / boss. Duplicates allowed for **stackable** ones (a `stacks: true` flag; effect
scales with count, e.g. "+1 Block at turn start" x2 = +2). Non-stackable ones leave the pool once owned. Effects
use small engine hooks (turn start, card played, fight start/end, on damage taken, on heal) so content stays
data-driven. Show the count on the keepsake icon.

**Fight count.** About 9-11 fights per act (StS-like), 3 boss fights; tune by sim so a tier-0 bot run takes a
similar wall time to v0.4 (Wolf study is the expensive bit; beasts use the cheap Ghost study).

**Balance target for Phase 1:** tier-0 run wins 15-20% for the greedy/combo bots, act 1 cleared by most runs,
no keepsake in >60% of winning runs.
