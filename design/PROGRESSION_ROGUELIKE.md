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
