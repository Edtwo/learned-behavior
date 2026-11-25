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

// Pixel lettering: a small canvas (1 px = 1 page unit). top/bottom: two fill colours (a retro gradient),
// outline: the 1-px edge, shadow: a 1-px drop shadow below. Cached.
const textCache = new Map();
export function pixelText(str, size, o = {}) {
  const fontReady = !document.fonts || document.fonts.check(`16px "IM Fell English SC"`);
  const key = [str, size, o.font, o.top, o.bottom, o.outline, o.shadow, fontReady].join("|");
  if (textCache.has(key)) return textCache.get(key);
  const font = o.font === "body" ? FONT.body : FONT.title;
  const m = document.createElement("canvas").getContext("2d");
  m.font = `${size}px ${font}`;
  const tw = Math.ceil(m.measureText(str).width) + 6, th = Math.ceil(size * 1.35) + 6;
  const c = document.createElement("canvas"); c.width = tw; c.height = th;
  const q = c.getContext("2d");
  q.font = `${size}px ${font}`; q.textBaseline = "alphabetic"; q.fillStyle = "#fff";
  q.fillText(str, 3, 3 + size);
  const d = q.getImageData(0, 0, tw, th).data;
  const on = new Uint8Array(tw * th);
  let y0 = th, y1 = 0;
  for (let i = 0; i < tw * th; i++) if (d[i * 4 + 3] >= 110) { on[i] = 1; const y = (i / tw) | 0; y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  const top = hexOf(o.top || "light_0"), bot = hexOf(o.bottom || o.top || "light_1");
  const edge = hexOf(o.outline || "night_0"), sh = o.shadow ? hexOf(o.shadow) : null;
  const out = q.createImageData(tw, th), od = out.data;
  const put = (i, col) => { od[i * 4] = col[0]; od[i * 4 + 1] = col[1]; od[i * 4 + 2] = col[2]; od[i * 4 + 3] = 255; };
  for (let y = 0; y < th; y++) for (let x = 0; x < tw; x++) {
    const i = y * tw + x;
    if (on[i]) { put(i, y <= (y0 + y1) / 2 ? top : bot); continue; }
    const near = (dx, dy) => { const xx = x + dx, yy = y + dy; return xx >= 0 && yy >= 0 && xx < tw && yy < th && on[yy * tw + xx]; };
    if (near(1, 0) || near(-1, 0) || near(0, 1) || near(0, -1)) put(i, edge);
    else if (sh && (near(-1, -2) || near(-2, -2) || near(0, -2))) put(i, sh);
  }
  q.putImageData(out, 0, 0);
  if (textCache.size > 300) textCache.clear();
  textCache.set(key, c);
  return c;
}
// align: "center" (default) | "left" | "right"; maxW squeezes it narrower if it is too wide.
export function drawPixelText(g, str, x, y, size, o = {}) {
  const c = pixelText(str, size, o);
  let w = c.width;
  if (o.maxW && w > o.maxW + 6) w = o.maxW + 6;
  const left = o.align === "left" ? x - 3 : o.align === "right" ? x - w + 3 : x - w / 2;
  g.save(); g.imageSmoothingEnabled = false;
  g.drawImage(c, Math.round(left), Math.round(y) - 3, w, c.height);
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
