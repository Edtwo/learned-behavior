# Fable brief: put the hand inside the scene (2026-11-17)

The student's note: "make the cards in your hand within the environment; instead of two defined spaces between the
environment and the cards, have the cards in the actual scene."

Today the fight screen is split: forest scene on top (Wolf, Red's HP), a separate dark panel below with the hand in
two rows of three. Rework it so it reads as **one picture**:

- The forest scene fills the whole 180x320 page (ground, roots and roses running down to the bottom edge).
- The hand is a **fan of cards at the bottom**, lying on the forest floor or held up by Red: slight rotation per
  card, overlapping, the selected card lifts and straightens. Up to 7 cards must fit (A Bigger Basket); tap
  targets stay at least ~40 logical px wide (phones).
- Red stands in the scene (left, mid-height), the Wolf above/right; HP, block and statuses become stitched tags
  near each figure instead of a panel. Energy and End Turn sit in the scene too (e.g. a lantern for energy, a
  painted signpost for End Turn).
- Keep: keyword colouring and the keyword tip (`web/src/ui.js` `richLine`, `drawKeywordTip`; tips show for the
  hovered card on desktop, the selected card on touch). The tip box must stay on-screen above the fanned cards.
- Keep the `hit(..., {kind: "card", slot, playable, cid})` meta, since autoplay (`web/src/autoplay.js`) and the
  tip rely on it. Run `?autoplay=1&runs=3&until=all` after the change: 0 errors, no missing screens.
- Inspiration boundary (CLAUDE.md §5b): the idea of cards living in the scene is fine; do not copy another game's
  layout, frames, card positions or characters.

Also wanted (Opus has the engine side; draw these): a 16x16 `fight` node icon, draft titles for draft_source
reward/beast/node, and the `beast_escape` event text ("Red slips away into the brambles...").
