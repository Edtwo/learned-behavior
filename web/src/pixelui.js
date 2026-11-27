// pixelui.js (2026-11-25): the pixel-art UI kit shared by every screen. Pixel lettering, pixel panels, pixel button
// boxes and the pixel page background (art/pixel/page_bg.png, made by art/pixel/page_pixel.py). Only craft.js is
// imported here, so ui.js can use it without an import cycle. PIXEL_UI = false goes back to the paper/felt UI.
import { FONT, rgba } from "./craft.js";

export const PIXEL_UI = true;

const pageImg = new Image();
pageImg.onload = () => { pageImg.ok = true; };
if (PIXEL_UI) pageImg.src = "art/pixel/page_bg.png";
export function drawPixelPage(g) {
  if (!PIXEL_UI || !pageImg.ok) return false;
  g.save(); g.imageSmoothingEnabled = false; g.drawImage(pageImg, 0, 0, 180, 320); g.restore();
  return true;
}

const hexOf = (name) => {
  const m = rgba(name, 1).match(/\d+/g);
  return m ? [+m[0], +m[1], +m[2]] : [255, 255, 255];
};

// Lettering (2026-11-26): drawn SHARP at screen resolution (R canvas pixels per page unit), not as chunky pixels,
// because pixelated letters at 8-12 units were hard to read. Small text (under 14 units) uses the clear handwritten
// body font; big titles keep the storybook title font. top/bottom: two fill colours (top half / bottom half),
// outline: a 1-unit edge, shadow: a drop shadow below. Cached.
const R = 5;
const textCache = new Map();
export function pixelText(str, size, o = {}) {
  const font = o.font === "title" || (o.font !== "body" && size >= 14) ? FONT.title : FONT.body;
  const fontReady = !document.fonts || (document.fonts.check(`16px "IM Fell English SC"`) && document.fonts.check(`16px "Patrick Hand"`));
  const key = [str, size, o.font, o.top, o.bottom, o.outline, o.shadow, fontReady].join("|");
  if (textCache.has(key)) return textCache.get(key);
  const px = size * R, pad = 3 * R;
  const m = document.createElement("canvas").getContext("2d");
  m.font = `${px}px ${font}`;
  const tw = Math.ceil(m.measureText(str).width) + pad * 2, th = Math.ceil(px * 1.35) + pad * 2;
  const c = document.createElement("canvas"); c.width = tw; c.height = th;
  const q = c.getContext("2d");
  q.font = `${px}px ${font}`; q.textBaseline = "alphabetic"; q.lineJoin = "round"; q.miterLimit = 2;
  const x = pad, y = pad + px;
  if (o.shadow) { q.strokeStyle = q.fillStyle = rgba(o.shadow, 1); q.lineWidth = 2 * R; q.strokeText(str, x, y + 1.5 * R); q.fillText(str, x, y + 1.5 * R); }
  q.strokeStyle = rgba(o.outline || "night_0", 1); q.lineWidth = 2 * R; q.strokeText(str, x, y);
  const grad = q.createLinearGradient(0, y - px * 0.72, 0, y);         // cap height to baseline, hard step in the middle
  grad.addColorStop(0, rgba(o.top || "light_0", 1)); grad.addColorStop(0.5, rgba(o.top || "light_0", 1));
  grad.addColorStop(0.5, rgba(o.bottom || o.top || "light_1", 1)); grad.addColorStop(1, rgba(o.bottom || o.top || "light_1", 1));
  q.fillStyle = grad; q.fillText(str, x, y);
  if (textCache.size > 200) textCache.clear();
  textCache.set(key, c);
  return c;
}
// align: "center" (default) | "left" | "right"; maxW squeezes it narrower if it is too wide.
export function drawPixelText(g, str, x, y, size, o = {}) {
  const c = pixelText(str, size, o);
  let w = c.width / R;
  if (o.maxW && w > o.maxW + 6) w = o.maxW + 6;
  const left = o.align === "left" ? x - 3 : o.align === "right" ? x - w + 3 : x - w / 2;
  g.save(); g.imageSmoothingEnabled = true; g.imageSmoothingQuality = "high";
  g.drawImage(c, left, y - 3, w, c.height / R);
  g.restore();
  return w - 6;
}

// A pixel box: hard dark outline with clipped corners, a fill, a light top row and a dark bottom row.
// border: an optional inner 1-px line (selected panels use amber).
export function pixelBox(g, x, y, w, h, fill, hi, lo, border) {
  x = Math.round(x); y = Math.round(y); w = Math.round(w); h = Math.round(h);
  const px = (c, a, b, ww, hh) => { g.fillStyle = rgba(c, 1); g.fillRect(a, b, ww, hh); };
  g.save(); g.imageSmoothingEnabled = false;
  px("night_0", x + 1, y, w - 2, h); px("night_0", x, y + 1, w, h - 2);
  px(fill, x + 1, y + 1, w - 2, h - 2);
  if (hi) px(hi, x + 2, y + 1, w - 4, 1);
  if (lo) px(lo, x + 2, y + h - 2, w - 4, 1);
  if (border) {
    px(border, x + 2, y + 2, w - 4, 1); px(border, x + 2, y + h - 3, w - 4, 1);
    px(border, x + 2, y + 2, 1, h - 4); px(border, x + w - 3, y + 2, 1, h - 4);
  }
  g.restore();
}
// A pixel divider under a heading: a dark line with a diamond in the middle.
export function pixelRule(g, x0, x1, y) {
  g.save();
  g.fillStyle = rgba("wolf_0", 1); g.fillRect(Math.round(x0), Math.round(y), Math.round(x1 - x0), 1);
  const cx = Math.round((x0 + x1) / 2);
  g.fillStyle = rgba("wolf_eye_0", 1); g.fillRect(cx - 1, Math.round(y) - 1, 3, 3);
  g.fillStyle = rgba("wolf_eye_1", 1); g.fillRect(cx, Math.round(y) - 1, 1, 1);
  g.restore();
}

// Any other pixel picture in art/pixel/ by name (loaded once, drawn without smoothing). false until it has loaded.
const pics = {};
export function drawPixelPic(g, name, x, y, w, h) {
  if (!PIXEL_UI) return false;
  let im = pics[name];
  if (!im) { im = pics[name] = new Image(); im.onload = () => { im.ok = true; }; im.src = `art/pixel/${name}.png`; }
  if (!im.ok) return false;
  g.save(); g.imageSmoothingEnabled = false; g.drawImage(im, x, y, w ?? im.width, h ?? im.height); g.restore();
  return true;
}
