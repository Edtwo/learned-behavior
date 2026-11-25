// pixeltitle.js (2026-11-25): the title page in pixel art. The scene (art/pixel/title_*.png, made by
// art/pixel/title_pixel.py) is 180 x 320, one pixel per page unit: Greymaw's head black against a huge moon, Red on a
// ledge with her back to us, Grandmother's cottage far below. Live on top: his eyes open and blink, stars twinkle,
// fireflies drift, smoke rises from the chimney. Lettering and buttons are pixel too: text is drawn small with
// the storybook font, snapped to hard pixels, given an outline and a shadow, then drawn without smoothing.
// PIXEL_TITLE = false goes back to the paper title page.
import { S, hit, isPressed, calm } from "./ui.js";
import { rgba } from "./craft.js";
import { drawPixelText, pixelBox } from "./pixelui.js";
export { drawPixelText };

export const PIXEL_TITLE = true;
const L = {};
for (const n of ["bg", "wolf", "fg"]) {
  const im = new Image();
  im.onload = () => { im.ok = true; };
  if (PIXEL_TITLE) im.src = `art/pixel/title_${n}.png`;
  L[n] = im;
}
export const pixelTitleReady = () => PIXEL_TITLE && L.bg.ok && L.wolf.ok && L.fg.ok;

// A pixel button: a hard dark outline, a light top row, a dark bottom row; it sinks 1 px when pressed.
export function pixelButton(g, label, x, y, w, h, fn, o = {}) {
  const hh = hit(x, y, w, h, fn, { ap: o.ap ?? 1, id: o.id || label, sfx: o.sfx });
  const down = isPressed(hh) ? 1 : 0, hover = S.hover && S.hover.x >= x && S.hover.x < x + w && S.hover.y >= y && S.hover.y < y + h;
  const [fill, hi, lo] = o.quiet ? ["night_1", "wolf_0", "night_0"] : hover ? ["red_2", "light_0", "red_1"] : ["red_1", "red_2", "red_0"];
  if (!down) { g.fillStyle = rgba("night_0", 1); g.fillRect(Math.round(x) + 1, Math.round(y + h), Math.round(w) - 1, 1); }   // its shadow
  const yy = y + down;
  pixelBox(g, x, yy, w, h, fill, hi, lo);
  drawPixelText(g, label, x + w / 2, yy + (h - (o.size || 10) * 1.35) / 2 + 2, o.size || 10,
    { top: o.quiet ? "light_1" : "light_0", bottom: o.quiet ? "wolf_2" : "folk_0", outline: o.quiet ? "night_0" : "red_0" });
  return hh;
}

// The scene and its life. t: seconds since the page opened.
const FLIES = Array.from({ length: 12 }, (_, i) => ({ x: (i * 53) % 170 + 5, y: 186 + ((i * 37) % 60), p: i * 1.7, s: 0.3 + (i % 4) * 0.12 }));
const TWINKLE = Array.from({ length: 14 }, (_, i) => [(i * 71 + 13) % 178, (i * 43 + 9) % 180, i * 0.9]);
export function drawPixelTitleScene(g, t) {
  if (!pixelTitleReady()) return false;
  const still = calm();
  g.save(); g.imageSmoothingEnabled = false;
  g.drawImage(L.bg, 0, 0, 180, 320);
  const tw = S.time;
  for (const [x, y, ph] of TWINKLE) if (still || Math.sin(tw * 1.7 + ph) > 0.6) { g.fillStyle = rgba("light_0", 1); g.fillRect(x, y, 1, 1); }
  for (let k = 0; k < 5; k++) {                                                // chimney smoke
    const a = still ? k / 5 : ((tw * 0.35 + k / 5) % 1);
    g.fillStyle = rgba("light_1", 0.7 * (1 - a)); g.fillRect(145 + Math.round(Math.sin(a * 6 + k) * 1.5), Math.round(219 - a * 16), 1, 1);
  }
  const rise = still ? 0 : Math.max(0, 6 - t * 6);                              // he rises into place as the page opens
  g.drawImage(L.wolf, 0, Math.round(rise), 180, 320);
  // his eyes: shut, then half, then open; a slow blink now and then
  const blink = !still && (tw % 6.3) < 0.16;
  const st = t < 1.0 ? 0 : t < 1.5 ? 1 : blink ? 0 : 2;
  if (st) {
    const glowA = st === 2 ? 0.28 + 0.06 * Math.sin(tw * 2) : 0.12;
    for (const ex of [79, 101]) {
      const gr = g.createRadialGradient(ex, 147, 0, ex, 147, 12);
      gr.addColorStop(0, rgba("wolf_eye_0", glowA)); gr.addColorStop(1, rgba("wolf_eye_0", 0));
      g.fillStyle = gr; g.fillRect(ex - 12, 135, 24, 24);
      g.fillStyle = rgba("wolf_eye_0", 1); g.fillRect(ex - 2, 147 - (st === 2 ? 1 : 0), 4, st === 2 ? 2 : 1);
      g.fillStyle = rgba("wolf_eye_1", 1); g.fillRect(ex - 2, 147 - (st === 2 ? 1 : 0), 1, 1);
    }
  }
  g.drawImage(L.fg, 0, 0, 180, 320);
  for (const f of FLIES) {                                                      // fireflies over the valley
    const x = Math.round(f.x + Math.sin(tw * f.s + f.p) * 6), y = Math.round(f.y + Math.cos(tw * f.s * 0.8 + f.p) * 4);
    const on = still ? 0.8 : Math.max(0, Math.sin(tw * 2.3 + f.p));
    if (on > 0.05) { g.fillStyle = rgba("wolf_eye_1", on); g.fillRect(x, y, 1, 1); g.fillStyle = rgba("wolf_eye_0", on * 0.35); g.fillRect(x - 1, y, 3, 1); g.fillRect(x, y - 1, 1, 3); }
  }
  g.restore();
  return true;
}
