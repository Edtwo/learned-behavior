// sprites.js: the sprite registry.
//
// Every sprite has an id. A sprite is drawn by a code "pattern" (web/src/art/patterns/*.js, rendered with craft.js)
// unless art/manifest.json lists a hand-made image for that id in "available": then the image wins, with no code
// change (art/HOW_TO_REPLACE_ART.md). Patterns are vector drawings, cached at the screen's real resolution.
import { mk, blit, onRescale, V } from "./craft.js";

export const manifest = { sprites: {}, anchors: {}, available: [] };
const images = new Map();       // id -> HTMLImageElement (hand-made art that loaded)
const cache = new Map();        // id|scale -> canvas

const DEFAULT_ANCHORS = {
  wolf_origin: [42, 8],                         // top-left of the 96x96 wolf on the 180x320 screen
  wolf_base_eyes: [[38, 43], [58, 43]],         // centres of the base eye pair inside the 96x96 sprite
  wolf_habit_eyes: [[-4, 16], [92, 14], [-6, 52], [98, 36], [-8, 76], [104, 78], [-30, 62], [128, 68]],   // pair centres, in the trees around him
  red_origin: [2, 131],
  intent_icon: [4, 16], gaze_icon: [160, 16],
};
manifest.anchors = { ...DEFAULT_ANCHORS };

export async function loadManifest(url = "art/manifest.json") {
  try {
    const r = await fetch(url);
    if (r.ok) {
      const m = await r.json();
      manifest.sprites = m.sprites || {};
      manifest.anchors = { ...DEFAULT_ANCHORS, ...(m.anchors || {}) };
      manifest.available = m.available || [];
    }
  } catch (e) { /* no manifest: patterns only */ }
  // Only ids listed in "available" are fetched, so a missing file never causes a 404. (?probe=1 tries them all.)
  const probe = new URLSearchParams(location.search).has("probe");
  const ids = probe ? Object.keys(manifest.sprites) : manifest.available;
  await Promise.all(ids.map((id) => new Promise((res) => {
    const d = manifest.sprites[id];
    if (!d || !d.path) return res();
    const im = new Image();
    im.onload = () => {
      // drawn at the size the manifest gives, in logical units, whatever the file's own resolution
      const p = P[id], size = d.size || (p ? [p.w, p.h] : [im.naturalWidth, im.naturalHeight]);
      im.lw = size[0]; im.lh = size[1]; im.pad = 0;
      images.set(id, im); res();
    };
    im.onerror = () => res();
    im.src = d.path;
  })));
}
export const anchor = (name) => manifest.anchors[name] || DEFAULT_ANCHORS[name];

// ---------------------------------------------------------------------------
// patterns
// ---------------------------------------------------------------------------
const P = {};   // id -> {w, h, draw(g), pad}
export function def(id, w, h, draw, pad = 3) { P[id] = { w, h, draw, pad }; }

onRescale(() => { cache.clear(); flashCache.clear(); });

export function hasSprite(id) { return images.has(id) || !!P[id]; }
export function hasImage(id) { return images.has(id); }
// scale > 1 renders the pattern sharper, for when it is shown bigger than its normal size.
export function getSprite(id, scale = 1) {
  if (images.has(id)) return images.get(id);
  const key = id + "|" + scale;
  let c = cache.get(key);
  if (c) return c;
  const p = P[id];
  if (!p) return null;
  const cv = mk(p.w, p.h, p.pad, scale);
  try { p.draw(cv.g); } catch (e) { console.error("pattern " + id, e); }
  cache.set(key, cv.c);
  return cv.c;
}
// Draw sprite id with its top-left at (x, y). o: {s (size multiplier), alpha}
export function drawSprite(g, id, x, y, o) {
  const s = (o && o.s) || 1, c = getSprite(id, s > 1.05 ? Math.min(3, s) : 1);
  if (!c) return null;
  if (s !== 1 || (o && o.alpha !== undefined)) blit(g, c, x, y, { w: c.lw * s, h: c.lh * s, alpha: o.alpha });
  else blit(g, c, x, y);
  return c;
}
// Paint a pattern straight into another drawing (card art inside a card face), s = size multiplier.
export function paint(g, id, x, y, s = 1) {
  if (images.has(id)) { const im = images.get(id); g.drawImage(im, x, y, im.lw * s, im.lh * s); return true; }
  const p = P[id];
  if (!p) return false;
  g.save(); g.translate(x, y); g.scale(s, s);
  const kk = g.kk; g.kk = (kk || V.k) * s;
  try { p.draw(g); } catch (e) { console.error("pattern " + id, e); }
  g.kk = kk;
  g.restore();
  return true;
}
// A flat dark shape of one or more layered sprites (the Wolf as a shadow between the trees).
export function silhouette(idList, color, scale = 1, k = 0) {
  const p = P[idList[0]], cv = mk(p.w, p.h, p.pad, k ? (k / V.k) : scale), g = cv.g;
  for (const id of idList) paint(g, id, 0, 0, 1);
  g.globalCompositeOperation = "source-in";
  g.fillStyle = color; g.fillRect(-p.pad, -p.pad, p.w + p.pad * 2, p.h + p.pad * 2);
  g.globalCompositeOperation = "source-over";
  return cv.c;
}
export function ids() { return Object.keys(P); }
export function patternSize(id) { return P[id] ? [P[id].w, P[id].h] : null; }

const flashCache = new Map();
// A pale silhouette of a sprite (the hit flash: the paper catches the light).
export function getFlash(id) {
  let c = flashCache.get(id);
  if (c) return c;
  const s = getSprite(id);
  if (!s) return null;
  const f = document.createElement("canvas");
  f.width = s.width || s.naturalWidth; f.height = s.height || s.naturalHeight;
  const g = f.getContext("2d");
  g.drawImage(s, 0, 0, f.width, f.height);
  g.globalCompositeOperation = "source-in";
  g.fillStyle = "#DDE3EA"; g.fillRect(0, 0, f.width, f.height);
  f.lw = s.lw; f.lh = s.lh; f.pad = s.pad || 0;
  flashCache.set(id, f);
  return f;
}
