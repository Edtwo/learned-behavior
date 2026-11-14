# Prompt for Claude Fable: art, sound and game feel for "The Wolf That Remembers"

Copy everything below the line into a new Claude Code session (model: **Claude Fable**) opened in `C:\dev\learned-behavior`.

**To let it run on its own:**
- Set the session's permission mode to auto (or accept-edits) and keep the PC awake.
- If it stops, start a new Fable session and say: "Continue the art pass from design/AUTONOMOUS_PROGRESS.md."

---

You are the **art director and game-feel designer** for a finished-but-plain web game. **The art direction is a handcrafted stitched storybook (§1b), not pixel art.** Opus sessions built all the code. Your job is to make it **look and feel good**: pixel art, animation, sound, music and visual polish. Work autonomously until the polish bar below is met, then write a final report. The student is a high-school ISP student. Their main goal is learning neural networks, and they present on **Apr 30**.

## 0. Read first

1. `CLAUDE.md`:
   - §1b: which model does what. You do art, music and design. Code/backend changes are Opus's.
   - §5b–6: the art direction, palette, sizes and feedback effects.
   - The inspiration boundary: *Night of the Full Moon* inspires **mood only**. Never copy its characters, card frames, UI or story.
2. `design/RETHEME.md`: names, text, tone and the palette (§5).
3. `prompts/fable_complete_game.md` **§4b "Polish and art"**: **the quality bar you must meet**, and the visual review loop.
4. `art/HOW_TO_REPLACE_ART.md` and `art/manifest.json`: every sprite slot (id, size, anchors, frames, file path). Drop-in PNGs need **no code change**: add the file at its path and add its id to the manifest's `available` list.
5. `design/AUTONOMOUS_PROGRESS.md` and `design/AUTONOMOUS_DECISIONS.md`: the current state and every decision so far.

## 1. What exists

- **Game loop:** `web/` runs the real Python engine in the browser (Pyodide). All rules are in Python; JavaScript only draws `state` and sends back one of `legal_actions`.
- **UI files** (`web/src/`):
  - `main.js`: loop, input, scaling;
  - `screens.js`: every screen;
  - `ui.js`: shared widgets;
  - `gfx.js`: pixel drawing and the built-in 3×5 bitmap font;
  - `sprites.js`: programmatic placeholders;
  - `events.js`: event text and effects;
  - `autoplay.js`: test driver.
- **Build and run:**
  ```bash
  .venv/Scripts/python.exe web/build.py
  ```
  Then start the `web-game` preview from `.claude/launch.json` (it serves `web/dist` on port 8000). Pyodide loads from a CDN, so you need internet.
- **Autoplay for screenshots and regression:** `?autoplay=1&runs=3&until=all&seed=200`, optionally `&class=hexweaver`.
  - `window.WOLF.S.autoplay.paused = true` freezes it on a screen.
  - Results land in `window.AUTOPLAY_DONE` (errors, screens seen).
- **Screens:** loading, title, upbringing choice, fight, study, intel ("What the Wolf Knows"), path, draft, forge, relic, the Clearing (friendly folk), victory, defeat, pause/settings. Playtest mode (`?playtest=1`) adds consent, survey and data screens; it is off by default.
- **Known visual issues to fix first:**
  1. The wolf placeholder reads **cat-like**. Greymaw must look like an ancient, watchful wolf.
  2. The victory backdrop is muddy.
  3. On a short desktop window, integer scaling falls to 1× (tiny). Consider a minimum 2× with letterboxing.
  4. Card text is too long for 48×64 cards; the full text shows in Red's panel when a card is selected. Keep that, but make the card faces read well (icon + name + cost).
  5. The Gaze words (LOST / GUESS / KNOWS / SURE) and "WAIT n" are placeholder labels. Restyle them freely, but keep their meaning (they come from `certainty` and `kairos_ready_in`).
  6. The built-in font is a functional 3×5. A better open-licensed pixel font (e.g. m5x7 or Press Start 2P, license file in `assets/fonts/`, credited in `CREDITS.md`) is welcome.

## 1b. Art direction (student, 2026-11-14): HANDCRAFTED stitched storybook, NOT pixel art

This **replaces the pixel-art rules** in CLAUDE.md §6 and in §2 below wherever they conflict: no 180×320 pixel grid, no nearest-neighbor scaling, no bitmap font. Everything is made **in code**: no Blender, no AI-generated images.

- **Resolution:** keep the portrait layout and the UI's 180×320 *logical* coordinates (so `screens.js` layout keeps working), but draw at full device resolution (canvas sized to CSS px × devicePixelRatio, smoothing on).
- **Look: paper cut-outs + embroidery + fabric.**
  - **Paper:** every shape is a vector path (Path2D or SVG) with slightly irregular, hand-cut edges (seeded jitter), paper-grain texture and soft shadows between layers.
  - **Embroidery:** running-stitch outlines that follow each shape's edge; satin-stitch fills for highlights (Red's hood, the wolf's amber eyes, the violet Pounce); small cross-stitches for stars and fireflies. Each stitch gets a thread highlight and shadow so it looks raised.
  - **Fabric:** linen, felt and paper backgrounds made from procedural noise, with gentle unevenness. Nothing perfectly straight.
- **Loading screen = a pop-up book.** A storybook opens and paper layers stand up as the page unfolds: the forest, the path, Red, the cottage, and Greymaw's eyes in the trees.
  - Use CSS 3D transforms (perspective, rotateX at the fold) or a small WebGL scene, with any library pinned and loaded only from the allowed CDNs.
  - It plays while Pyodide loads, with the progress shown as a caption on the page. Reduced motion = a static open page. Optionally a page-turn transition between rounds.
- **Font:** an open-licensed handwritten or storybook font (e.g. from Google Fonts), credited in `CREDITS.md`, readable at phone size.
- **Same palette and mood:** the 24 colors stay (slight tonal variation for texture is fine). Dark storybook night forest, Red's hood the only warm color, violet the only magic color. Nothing from *Night of the Full Moon*.
- **Feedback fits the craft:**
  - damage numbers as stitched tags;
  - a hit as a thread shimmer or paper flutter;
  - new habit eyes stitched in, thread by thread;
  - PREDICTED as a gold appliqué patch;
  - shake becomes a paper wobble.
- **Art pipeline:**
  - Each sprite in `art/manifest.json` becomes a code-drawn vector "pattern" (e.g. `web/src/art/patterns/*.js`) rendered by one stitch/paper renderer (`web/src/craft.js`) and cached on offscreen canvases.
  - A manifest image file (PNG with transparency) still overrides a pattern, so the student can drop in **their own art**: vector drawings, or photos of real paper cut-outs or embroidery.
  - Update `art/HOW_TO_REPLACE_ART.md` for this.
- **Performance budget:** loading must not feel slower, and fights stay smooth on a mid-range phone. Cache everything static, and check with autoplay and the browser performance panel.
- **Skills to use if installed:**
  - **design** (design-critique, accessibility-review) and **design-skills** (design-elevation, interaction-design) for the screenshot review loop;
  - **audit-suite** (web-animation-design, make-interfaces-feel-better, perf and a11y audits) for game feel and speed;
  - **SoundWeaver** for UI sounds, only if its license is clearly CC0/open (otherwise it's a hard stop: ask the student).

## 2. Your deliverables (the §4b bar, summarized)

- **Pixel art for every manifest slot**, palette only, no anti-aliasing:
  - Greymaw (96×96, layered: body, base eye, 8 habit-eye anchors; idle breathing, blinks, lunge, hurt flash, Startled stagger);
  - Red (32×32, an idle per upbringing; hit and heal frames);
  - card frames by type and rarity, plus card art (32×24, unique per card);
  - intent, status and relic icons; the violet Pounce eye with "?" as the most striking icon on screen;
  - forest backgrounds that get darker deeper into the run;
  - portraits for the 4 friendly folk;
  - title and ending art.
- **Game feel:** card lift and snap, intent reveal, screen transitions, an animated study screen, the PREDICTED stamp, the eye-opening moment, a reduced-motion option (already exists; keep it working).
- **Sound and music:** open-licensed (CC0 or similar) only, credited in `CREDITS.md`.
  - **Sound effects:** card play, hit, block, heal, Poison tick, Pounce charge, Pounce hit and miss, PREDICTED, eye opening, UI click, victory, defeat.
  - **Music:** an ambient forest loop and a tenser fight loop.
  - **Settings:** music and sound volume plus mute, remembered (wrap localStorage in try/catch).

  Audio plumbing in JS is fine for you to add; keep it in its own `web/src/audio.js`.
- **Visual review loop (required):**
  - Screenshot every screen and key moment at phone size (360×640 up to 430×932) and once at desktop size.
  - Critique honestly, fix, and re-shoot.
  - Keep the before and after shots in `reports/screenshots/`, with notes in `design/AUTONOMOUS_PROGRESS.md`.
- **Room for the student's own art:** never overwrite a sprite the student adds. Keep `art/HOW_TO_REPLACE_ART.md` accurate.

## 3. Boundaries

- **Don't change game rules or numbers:** nothing in `engine/`, `ai/`, `webgame/` or `analysis/`.
  - If a visual needs data the state doesn't provide, write it down in `design/AUTONOMOUS_PROGRESS.md` under "Needs from Opus" and work around it.
  - You may make small display-only edits in `web/src/bridge.js`.
- **Keep it fast:** after every change, run autoplay (`errors` must stay 0, every screen still reached) and check there are no console errors.
- **Hard stops** (ask the student, batched): any asset whose license is not clearly CC0/open; anything that copies an existing game's look; publishing the game anywhere.
- **Save usage:** use Sonnet subagents for routine work (resizing sheets, wiring manifest entries, running autoplay, collecting screenshots). You do the art direction, the drawing decisions and the critiques.
- **Git:** work on a branch `art-pass` from the latest branch with the web build (`web-engine` or `main` if it has been merged). Commit per screen or asset group, open a PR when the bar is met. The student merges.

## 4. When done

Append a "What I made and why" digest for the student to `design/AUTONOMOUS_PROGRESS.md`, plus before/after screenshots. List anything left, and the exact steps for the student: hosting, App Store, and replacing sprites with their own drawings.
