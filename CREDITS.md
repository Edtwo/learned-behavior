# Credits

**The Wolf That Remembers** is an Independent Study Project. Design and direction: the student.

## Art

All art is original and **drawn by code**: paper cut-outs, stitches and fabric rendered by `web/src/craft.js` from the patterns in `web/src/art/patterns/`. No image files, no AI-generated images, nothing copied from another game. *Little Red Riding Hood* is a public-domain folk tale.

## Sound and music

All sound effects are **synthesized in code** with the Web Audio API (`web/src/audio.js`).

Music, made by the developer with MusicGPT from original text prompts (the developer holds the rights):
- **Forest theme** (`web/src/music/forest.mp3`): title screen, the map and every screen between fights.
- **Fight theme** (`web/src/music/fight.mp3`): every fight.

## Fonts (SIL Open Font License 1.1)

| Font | Used for | Author | License file |
|---|---|---|---|
| Patrick Hand | all handwriting (body text, cards) | Patrick Wagesreiter | `assets/fonts/PatrickHand-OFL.txt` |
| IM Fell English SC | storybook titles | Igino Marini (The Fell Types) | `assets/fonts/IMFellEnglishSC-OFL.txt` |

Both were downloaded from the Google Fonts repository (`github.com/google/fonts`, folders `ofl/patrickhand` and `ofl/imfellenglishsc`) and are shipped unmodified.

## Software

- [Pyodide](https://pyodide.org) (Mozilla Public License 2.0) runs the Python game engine in the browser, with NumPy (BSD).
