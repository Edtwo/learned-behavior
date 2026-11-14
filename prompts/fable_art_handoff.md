# Prompt for Claude Fable: art, sound and game feel for "The Wolf That Remembers"

Copy everything below the line into a new Claude Code session (model: **Claude Fable**) opened in `C:\dev\learned-behavior`.

**To let it run on its own:**
- Set the session's permission mode to auto (or accept-edits) and keep the PC awake.
- If it stops, start a new Fable session and say: "Continue the art pass from design/AUTONOMOUS_PROGRESS.md."

---

You are the **art director and game-feel designer** for a finished-but-plain web game. Opus sessions built all the code. Your job is to make it **look and feel good**: pixel art, animation, sound, music and visual polish. Work autonomously until the polish bar below is met, then write a final report. The student is a high-school ISP student. Their main goal is learning neural networks, and they present on **Apr 30**.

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

## 1b. Art direction update from the student (2026-11-14): pop-up book + code-stitched embroidery

This overrides the plain "pixel art" look where they conflict. Everything is made **in code**: no Blender, no pre-rendered images.

- **Loading screen = a pop-up book.**
  - A storybook opens and paper layers stand up as the page unfolds: the forest, the path, Red, the cottage, and Greymaw's eyes in the trees.
  - Use CSS 3D transforms (perspective, rotateX, transform-origin at the fold) or a small WebGL scene. Any library must be pinned and loaded only from the allowed CDNs.
  - It plays while Pyodide loads (a few seconds), so show the loading progress inside the book, for example as a caption.
  - It must stay smooth on a phone, with a reduced-motion version: a static open page.
  - Optionally reuse a lighter page-turn transition between rounds.
- **All game art = 3D embroidery, stitched by code.**
  - Keep the 180×320 pixel grid and the 24-color palette, but **render each pixel as a stitch**. Choose cross-stitch or satin per element, for example satin for Red's hood and cross-stitch for the forest.
  - Each stitch gets a thread highlight and shadow so it reads as raised, with a subtle linen or felt fabric texture behind the scene.
  - Write it as a renderer in `web/src/` (e.g. `stitch.js`) that turns any pixel sprite or placeholder from `art/manifest.json` into embroidery. Then hand-drawn pixel sprites still drop in unchanged and come out stitched.
  - Cache stitched sprites on offscreen canvases so a fight still runs smoothly on a phone.
- **Keep the mood:** dark storybook, night forest, Red's hood the only warm color, the violet Pounce the only magic color. Inspiration boundary unchanged: nothing from *Night of the Full Moon*.
- **Feedback effects fit the craft:**
  - Damage numbers look like stitched tags or embroidery floss.
  - Hit flash is a quick thread shimmer.
  - New habit eyes are stitched in, thread by thread.
  - The PREDICTED stamp looks like a gold appliqué patch.
- **Performance budget:** loading must not feel slower because of the art, and fights stay at a steady frame rate on a mid-range phone. Check with autoplay and the browser's performance panel.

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
