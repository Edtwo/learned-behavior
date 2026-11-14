# How to replace the placeholder art

Every sprite in the web game is drawn by code from `art/palette.json` until you give it a real image.
`art/manifest.json` lists every sprite (id, size, image path, description). The renderer is `web/src/sprites.js`.

## The three steps

1. Draw the sprite at the **exact size** listed in the manifest (Aseprite / Piskel). PNG, transparent background
   (except `bg_forest`, which is opaque). **Only the 24 colors in `palette.json`.** No anti-aliasing, no blur.
2. Save it at the sprite's `path`, for example `art/sprites/wolf_body.png`.
3. Add the sprite id to the `"available"` list in `art/manifest.json`. Reload. Done: no code change.

(`?probe=1` on the page URL tries every path in the manifest instead of only `"available"`; handy while drawing,
but the browser console will show a 404 for each missing file.)

Note on the build: `web/build.py` currently copies only `web/src/` into `web/dist/`. For your PNGs and the manifest to
ship, `art/` has to be copied there too (a one-line addition to build.py). Until then `web/src/art/manifest.json`
is a copy of `art/manifest.json`, and sprites go in `web/src/art/sprites/`.

## Screen and scale

- The game draws on a **180x320** canvas (portrait) and scales it by a whole number with nearest-neighbor.
- Every position is a whole pixel. Nothing is rotated or scaled in between.

## Sizes, anchors, frame layout

| Sprite ids | Size | Notes |
|---|---|---|
| `bg_forest` | 180x128 | Opaque backdrop for the top of the fight screen (the wolf and the path). |
| `wolf_body` | 96x96 | Greymaw, layered. Drawn at `anchors.wolf_origin` = (42, 8). Body, head, ears, **closed** mouth. |
| `wolf_gown` | 96x96 | Round 8 only: nightgown and cap, drawn over `wolf_body`. |
| `wolf_jaws` | 96x96 | Phase 2 (below 50% HP): open jaws, drawn over the closed mouth. |
| `wolf_eyes_open` / `_half` / `_closed` | 96x96 | Base eye pair, one layer per blink frame. Eye centres are at `anchors.wolf_base_eyes` = (38,43) and (58,43). Blink order: half, half, closed x3, half, half. |
| `eyes_dark_open` / `_half` / `_closed` | 9x4 | One pair of "eyes in the dark" (habit eyes). Up to 8 pairs appear at `anchors.wolf_habit_eyes` (centres, relative to the wolf's top-left, may be outside the 96x96 box). A new pair opens over 3 steps: closed, half, open. |
| `red_bastion` / `red_hexweaver` / `red_trickster` | 32x32 | Red, one outfit per upbringing (axe / basket / patched cloak). Drawn at `anchors.red_origin` = (2, 128). |
| `intent_attack`, `intent_defend`, `intent_buff`, `intent_debuff`, `intent_heal` | 16x16 | Sword, shield, arrow up, skull, heart. Shown at `anchors.intent_icon` = (4, 16) inside a 20x20 frame. |
| `intent_pounce`, `intent_pounce_2` | 16x16 | The Pounce: violet eye with a "?". Two frames that alternate to pulse. Violet is the only magic color. |
| `gaze_0` .. `gaze_3` | 16x16 | The Gaze, brightness steps 0 (dim) to 3 (blazing). Shown at `anchors.gaze_icon` = (160, 16). |
| `status_torn`, `status_weary`, `status_fury`, `status_poison`, `status_startled` | 8x8 | Status icons. |
| `icon_block`, `icon_energy`, `icon_heart`, `icon_gear`, `icon_eye` | 8x8 | UI icons. |
| `relic_<engine relic id>` (`relic_cracked_hourglass`, `relic_mourning_veil`, `relic_glass_of_lethe`, `relic_ink_of_ruin`, `relic_seventh_slot`), `relic_unknown` | 16x16 | Keepsake icons. The id suffix is the engine's relic id (display names are in `engine/data/relics.json`). |
| `path_draft`, `path_forge`, `path_sanctum`, `path_clearing`, `path_keepsake` | 16x16 | Icons on the path-choice screen. |
| `card_art_attack`, `card_art_defend`, `card_art_heal`, `card_art_setup`, `card_art_ritual` | 32x24 | Art for every card of that tag (rituals use `card_art_ritual`). |
| `card_art_<card_id>` (optional) | 32x24 | Art for one specific card, e.g. `card_art_hold_fast`. Add the id to `available` and it wins over the tag art. |

### Card layout (drawn by code around your 32x24 art)

48x64 card (compact 43x56 when you carry a 7th card, no art, name only):

- 1 px border in the **rarity** color (Common `wolf_1`, Uncommon `block`, Rare `wolf_eye_0`).
- 2 px frame in the **type** color (Strike `red_1`, Technique `block`, Ritual `pounce`), then a `night_1` panel.
- Cost gem: 9x9, top-left, centre (7, 7). Tag label top-right.
- Art: 32x24 at (8, 11). Name: 2 lines starting at y=37. Rules text: 2 lines starting at y=50.
- The frame is drawn in code (`cardSprite` in `web/src/ui.js`); if you want a hand-drawn frame, say so and a `card_frame_<type>`
  sprite can be added to the manifest the same way.

## Palette

Only colors from `art/palette.json`: night `#0B0A14` `#141A33`; forest `#1E2B22` `#2F4A36` `#4E6B4A`; wolf `#3A3D47`
`#5A5F6B` `#8D93A0`; wolf eyes `#F2B33D` `#FFE29A`; Red `#7A1E22` `#C8322F` `#E8655A` (the only warm accent); folk/wood
`#E9DFC7` `#C9A27E` `#7B5A3C` `#4A3426`; light `#DDE3EA` `#8A8798`; combat: damage `#FF6B5E`, block `#4A8FE7`, heal
`#5CC46B`, poison `#8BC34A`, Pounce violet `#A77BFF`.

## Font

There is no font file in `assets/fonts/` yet, so text is drawn with a built-in 3x5 bitmap font (`web/src/gfx.js`,
uppercase only, 4 px per character). To swap in an open-licensed pixel font later, replace `text()` in `gfx.js`.
