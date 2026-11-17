# How to replace the art with your own

Every picture in the web game is drawn **by code**: a "pattern" in `web/src/art/patterns/` (paper shapes, stitches, fabric), rendered by `web/src/craft.js`. You can replace any of them with **your own image**, with no code change: a drawing, a vector export, or a photo of a real paper cut-out or a piece of embroidery.

`art/manifest.json` lists every picture (id, size, file path, what it is).

## The three steps

1. Make a PNG with a **transparent background** (backdrops and scenes are opaque). Any resolution: it is scaled smoothly to the size in the manifest, so draw big (4x to 8x the listed size looks sharp on phones). Keep the same shape (width : height).
2. Save it at the picture's `path`, for example `art/sprites/red_bastion.png`.
3. Add the id to the `"available"` list in `art/manifest.json`, run `python web/build.py`, reload.

To go back to the code-drawn version, remove the id from `"available"`.

Tips:
- **Photos of real crafts:** photograph on a plain background in even light, cut out the background (any free editor), save as PNG.
- **See every pattern:** open `gallery.html` on the dev server (`python web/dev_server.py`, then `http://localhost:8000/gallery.html?z=4`). `?only=wolf` filters by id.
- `?probe=1` on the game URL tries every path in the manifest instead of only `"available"` (the console shows a 404 for each missing file).
- Keep to the 24 colors in `art/palette.json` where you can (small tonal variation is fine). Red's hood is the only warm color; violet is only for the Pounce.

## Screen and sizes

The page is **180 x 320 units** (portrait) and is drawn at the phone's real resolution, so one unit is 2 to 5 real pixels. All sizes below are in units.

| Ids | Size | Notes |
|---|---|---|
| `wolf_body`, `wolf_head` | 96x96 | Greymaw, layered so the head can bob. Drawn at `anchors.wolf_origin`. The code versions grow up over the run: `wolf_body_0..3`, `wolf_head_0..3` are the pup, the yearling, the grown wolf and the old wolf (the plain names are the grown wolf). **Your `wolf_body` / `wolf_head` replace all four ages**; to replace one age, use its numbered id. If your `wolf_body` already includes the head, the code head is hidden. |
| `wolf_eyes_open` / `_half` / `_closed` | 96x96 | The base eyes, one layer per blink step, centres at `anchors.wolf_base_eyes`. Each age has its own: add `_0` .. `_3`. |
| `wolf_jaws`, `wolf_gown` | 96x96 | Phase 2 (jaws open) and round 8 (Grandmother's nightcap and gown), drawn over the head. |
| `wolf_prowl` | 44x24 | The Wolf from the side, facing right (study screen). |
| `eyes_dark_open` / `_half` / `_closed` | 9x4 | One pair of eyes in the dark (a learned habit). Up to 8 pairs at `anchors.wolf_habit_eyes`. |
| `red_bastion`, `red_hexweaver`, `red_trickster` | 32x32 | Red, one per upbringing. Drawn at `anchors.red_origin`. |
| `red_<class>_surprised` / `_happy` / `_hurt` / `_angry` / `_worried` | 32x32 | Her reactions. If you replace `red_<class>` with your own image, add your own reaction images too, or she keeps one face. |
| `bg_forest_0` .. `bg_forest_4` | 180x128 | Fight backdrops (rounds 1-2, 3-4, 5-6, 7, 8). `bg_forest` replaces all five. |
| `scene_title`, `scene_page`, `scene_victory` | 180x320 / 180x320 / 180x150 | Title backdrop, the cloth behind menus, the victory picture. |
| `intent_*`, `gaze_0..3`, `relic_*`, `path_*` | 16x16 | Intent icons, the Gaze, keepsakes, path stops. |
| `status_*`, `icon_*`, `tag_*` | 8x8 | Status marks, small UI marks, the card-corner marks. |
| `card_art_<card id>` | 32x24 | One picture per card (36). `card_art_attack/_defend/_heal/_setup/_ritual` are fall-backs. On a card the middle strip of the picture is shown, so keep the subject centred. |
| `folk_<npc id>` | 32x32 | The friendly folk, whole figures drawn like Red. Reactions: `folk_<npc id>_happy` / `_surprised` / `_worried`. |
| `rival_<archetype>` | 96x96 | Rival hunters (drawn in the Wolf's place). |

Card frames, buttons, panels, bars, tags and the storybook cover on the loading screen are drawn by code only (`web/src/ui.js`, `web/src/book.js`).

## Want to change a pattern instead?

Patterns are short. For example, Red's hood color is one word in `web/src/art/patterns/red.js`. The tools are in `web/src/craft.js`:

- `paper(g, points, color)`: a cut-out with a wobbly hand-cut edge, grain and a shadow.
- `stitch(g, points, {color})`: a running stitch. `satin(g, points, color)`: a shape filled with threads.
- `cross`, `knot`, `hatch`: cross-stitches, French knots, loose straight stitches.
- `fabric(g, x, y, w, h, color, "linen" | "felt" | "grain")`: a rectangle of cloth or paper.

Shapes are lists of points: `smooth([...])` makes a curve through them, `ell(cx, cy, rx, ry)` an ellipse, `rr(x, y, w, h, r)` a rounded rectangle.

## Fonts and sound

- Fonts: Patrick Hand (handwriting) and IM Fell English SC (titles), both open-licensed, in `assets/fonts/`. To change one, replace the file and the name in `web/src/fonts.css` and `FONT` in `craft.js`, and update `CREDITS.md`.
- Sound and music are made in code (`web/src/audio.js`): each effect is a few lines in the `SFX` table; the two music loops are the `FOREST` and `FIGHT` note tables.
