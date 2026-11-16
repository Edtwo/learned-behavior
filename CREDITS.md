# Credits

**The Wolf That Remembers** is an Independent Study Project. Design and direction: the student. Code, art and sound were made with Claude (Anthropic).

## Art

All art is original and **drawn by code**: paper cut-outs, stitches and fabric rendered by `web/src/craft.js` from the patterns in `web/src/art/patterns/`. No image files, no AI-generated images, nothing copied from another game. *Little Red Riding Hood* is a public-domain folk tale.

## Sound and music

All sound effects and both music loops are **synthesized in code** with the Web Audio API (`web/src/audio.js`). There are no audio files, so there is nothing to license.

## Fonts (SIL Open Font License 1.1)

| Font | Used for | Author | License file |
|---|---|---|---|
| Patrick Hand | all handwriting (body text, cards) | Patrick Wagesreiter | `assets/fonts/PatrickHand-OFL.txt` |
| IM Fell English SC | storybook titles | Igino Marini (The Fell Types) | `assets/fonts/IMFellEnglishSC-OFL.txt` |

Both were downloaded from the Google Fonts repository (`github.com/google/fonts`, folders `ofl/patrickhand` and `ofl/imfellenglishsc`) and are shipped unmodified.

## Software

- [Pyodide](https://pyodide.org) (Mozilla Public License 2.0) runs the Python game engine in the browser, with NumPy (BSD).
