# Prompt for Claude Opus: make the run a roguelike (a real node map)

Open a new Claude Code session (model: **Claude Opus 5.5**) in `C:\dev\learned-behavior` and paste everything below the line.

---

**The student decided (2026-11-15): "the goal is to turn this into a roguelike".** The path between Wolf fights should be a real node map like Slay the Spire's, set in the forest: nodes lead up to each Wolf fight, few at the start and more toward the final battle. Talking to the friendly folk, upgrades and card drafts happen at nodes instead of all at once after a win.

You are the code/engine/AI session (`CLAUDE.md` section 1b). Follow the learn-as-you-go rules in section 2. The art session (Fable) has already built the map screen; your job is the rules and the data behind it.

## 0. Read first

1. `CLAUDE.md` (sections 2, 4, 5, 7), `design/GDD.md`, `design/AUTONOMOUS_PROGRESS.md`, `design/AUTONOMOUS_DECISIONS.md` (A-014, A-015).
2. `engine/run.py` (phases, `legal_actions`, `path_log`), `engine/npcs.py`, `engine/rivals.py`, `webgame/session.py`.
3. `web/src/trail.js`: the map screen. Read `graphOf()` and `fromEngine()`: they are the contract in section 3.

## 1. The student's notes (their words, shortened)

- Cards are drawn like holding a hand; a card draft at the start; **after each win against the Wolf or a combat node you add more cards to your deck**. (The draw pile and the opening draft are built: PR 8.)
- **Nodes like Slay the Spire that lead up to the Wolf: few at the beginning, more and more toward the final battle.** NPC talks, upgrades and drafts happen in these nodes.
- Combat feels like the same combo over and over: the run needs more variety.

## 2. Stop and ask the student BEFORE building (one batch, a default for each)

These are big design decisions.

1. **How many rows of nodes before each Wolf fight.** Proposal: 1, 1, 2, 2, 3, 3, 4 (rounds 1 to 7), so a run is about 16 stops plus 8 Wolf fights. Check the run length against the playtest plan: a run should stay near 15 to 20 minutes.
2. **Branching.** Proposal: 2 to 3 lanes per row, each node links to 1 or 2 nodes in the next row, every lane ends at the Wolf. You see the whole stretch to the next Wolf, not the whole run.
3. **Node kinds and how often.** Today: Draft, Forge, Sanctum, Clearing (folk), Hunt (rival), Keepsake (after rounds 3 and 6). New: a small **fight** node?
4. **Small fights: who is the enemy, and does the Wolf learn from them?** This matters for the experiment. Options: (a) only Hunts (rivals already exist); (b) lesser beasts with scripted moves. Proposal: the Ghost studies **only Wolf fights** (as now with Hunts), and every logged turn says which enemy it was against, so the analysis can separate them.
5. **Card reward after every won fight** (Wolf and small fights) instead of only at Draft nodes? Then what is a Draft node for (a bigger or rarer offer)?
6. **Healing.** Catch your breath heals 50/50/40/30% after each Wolf fight, and Sanctum heals 30%. With several stops per stretch both need new numbers. Catch Your Breath (the card) is already in 91% of winning runs: the limit is 60%.
7. **Skip.** Is skipping a node reward still a real choice?

## 3. The contract with the web game (already implemented on the display side)

`web/src/trail.js` draws any graph it is given. Add a `map` to the run state while `phase == "path"`:

```json
"map": {
  "rounds": 8,
  "here": "n12",
  "nodes": [
    {"id": "n12", "row": 5, "col": 0, "kind": "wolf", "round": 2, "state": "done"},
    {"id": "n13", "row": 6, "col": 0, "kind": "draft", "state": "future"},
    {"id": "n14", "row": 6, "col": 1, "kind": "forge", "state": "future"},
    {"id": "n20", "row": 8, "col": 0, "kind": "wolf", "round": 3, "state": "future"}
  ],
  "edges": [["n12", "n13"], ["n12", "n14"], ["n13", "n20"], ["n14", "n20"]]
}
```

- `row` counts up from the village (row 0, kind `start`). `col` orders nodes inside a row, left to right.
- `kind`: `start`, `wolf`, `draft`, `forge`, `sanctum`, `clearing`, `hunt`, `keepsake`, `fight`. A new kind needs a 16x16 icon: write it under "Needs from Fable" in `design/AUTONOMOUS_PROGRESS.md`.
- `state`: `done` (visited) or `future`. The screen works out "here" and "open" itself.
- A node the player can walk to is a legal action `{"type": "map", "node": "<id>"}`. A Wolf node can be one too.
- Until `state.map` exists the screen builds the same picture from today's rules (one row of stops), so nothing breaks while you work.
- The autoplay driver (`web/src/autoplay.js`) taps `path_<kind>` targets; add `path_wolf` and `path_fight` to its list when those become choices. After every change: `python web/build.py`, then `?autoplay=1&runs=3&until=all&seed=200` must end with `errors: 0` and nothing missing.

## 4. What must not be lost: the experiment

- `path_log` gets one entry per node visited (row, kind, hp_pct, what was taken). Update `analysis/schema.py` and `tests/test_playtest_export_format.py` together.
- The map is generated from the run's own `random.Random` (deterministic seeding), and the same seed gives the same map for the adaptive and the frozen condition.
- Intel lines stay measured. "You always rest before the Wolf" style lines can now use the map, but only from logged data.
- More content between Wolf fights changes difficulty: rerun the full workflow in `CLAUDE.md` section 7 and report against `reports/baseline.json`. Update the baseline only after the student approves.

## 5. Other open items for a code session

- **PR 8 (draw pile) checks that were never run:** the persona playtest, and a rules audit of the web path. The browser autoplay was run on 2026-11-15 and found one display bug (fixed: tapping a card played a different card).
- **Balance waiting on the student:** Catch Your Breath in 91% of winning runs; less varied winning decks; a new baseline.
- **Hunt text:** in a Hunt the first damage line can say "The Wolf takes N damage" (should name the rival).
- **Piles:** `fight.player.piles` gives counts only. If the student wants to tap the basket to see what is left, add the card ids of the draw and discard piles to the view (sorted, so the order of the draw pile is not leaked) and write it under "Needs from Fable".
- **Starting draft / cards after wins:** built in PR 8 as an opening draft of 3 picks; "a card after every win" is question 5 above.

## 6. Boundaries

- Branch from `draw-pile` (or from `main` once PR 7 and PR 8 are merged). Open a PR; the student merges.
- Do not restyle `web/src/` (art is Fable's); small display edits to show new data are fine.
- Stop after 3 fix-and-retest cycles and ask. Never write to `data/human/`.
