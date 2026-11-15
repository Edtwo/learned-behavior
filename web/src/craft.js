// craft.js: the ONE renderer for the handcrafted look (paper cut-outs + embroidery + fabric), all drawn in code.
//
// Everything is drawn in LOGICAL units (the screen is 180 x 320 of them) on a canvas that is V.k device pixels
// per unit, so art is sharp on any phone. Nothing here knows about the game: it only knows how to make
//   paper   - a cut-out shape with a slightly wobbly hand-cut edge, paper grain and a soft shadow
//   stitch  - a running stitch along a line (each stitch has a shadow and a highlight, so it looks raised)
//   satin   - a shape filled with parallel threads (for eyes, the hood, anything that should shine)
//   cross / knot - tiny cross-stitches and French knots (stars, fireflies, pupils, berries)
//   fabric  - linen / felt / paper surfaces made from procedural noise
//   text    - handwriting (Patrick Hand) and storybook titles (IM Fell English SC), both open-licensed
// Colors come from art/palette.json (24 colors); shade() only makes small tonal variations of them.

// ---------------------------------------------------------------------------
// palette and color helpers
// ---------------------------------------------------------------------------
export const pal = {};
export function setPalette(p) { for (const [k, v] of Object.entries(p)) if (!k.startsWith("_")) pal[k] = v; }
export const col = (name) => pal[name] || name;

const rgbCache = new Map();
function rgb(c) {
  c = col(c);
  let v = rgbCache.get(c);
  if (v) return v;
  if (c[0] === "#") {
    const h = c.length === 4 ? c.replace(/#(.)(.)(.)/, "#$1$1$2$2$3$3") : c;
    v = [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
  } else {
    const m = c.match(/[\d.]+/g) || [0, 0, 0];
    v = [+m[0], +m[1], +m[2]];
  }
  rgbCache.set(c, v);
  return v;
}
// shade(c, +0.2) = 20% toward white; shade(c, -0.2) = 20% toward black
export function shade(c, a) {
  const [r, g, b] = rgb(c), t = a > 0 ? 255 : 0, k = Math.abs(a);
  return `rgb(${Math.round(r + (t - r) * k)},${Math.round(g + (t - g) * k)},${Math.round(b + (t - b) * k)})`;
}
export function mix(c1, c2, t) {
  const a = rgb(c1), b = rgb(c2);
  return `rgb(${Math.round(a[0] + (b[0] - a[0]) * t)},${Math.round(a[1] + (b[1] - a[1]) * t)},${Math.round(a[2] + (b[2] - a[2]) * t)})`;
}
export function rgba(c, a) { const [r, g, b] = rgb(c); return `rgba(${r},${g},${b},${a})`; }

// ---------------------------------------------------------------------------
// seeded randomness (art must look the same every time: no Math.random in drawings)
// ---------------------------------------------------------------------------
export function rng(seed) {
  let a = seed | 0;
  return function () {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export function hashStr(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h | 0; }
const seedOf = (pts) => { let h = pts.length * 7919; for (let i = 0; i < pts.length; i += 3) h = (Math.imul(h, 31) + Math.round(pts[i][0] * 13 + pts[i][1] * 71)) | 0; return h; };

// ---------------------------------------------------------------------------
// resolution: V.k device pixels per logical unit. Caches listen with onRescale().
// ---------------------------------------------------------------------------
export const V = { k: 2 };
const rescaleFns = [];
export function onRescale(fn) { rescaleFns.push(fn); }
export function setScale(k) {
  k = Math.round(k * 1000) / 1000;
  if (k === V.k) return false;
  V.k = k;
  tiles = {}; patterns = {};
  for (const fn of rescaleFns) fn();
  return true;
}

// An offscreen canvas that is drawn on in logical units. pad = extra room around it for shadows.
export function mk(w, h, pad = 0, scale = 1) {
  const c = document.createElement("canvas"), k = V.k * scale;
  c.width = Math.max(1, Math.ceil((w + pad * 2) * k));
  c.height = Math.max(1, Math.ceil((h + pad * 2) * k));
  const g = c.getContext("2d");
  g.setTransform(k, 0, 0, k, pad * k, pad * k);
  g.kk = k;
  c.lw = w; c.lh = h; c.pad = pad;
  return { c, g, w, h };
}
// Draw a cached piece (or a hand-made image) at logical x, y. o: {w, h, alpha}
export function blit(g, c, x, y, o) {
  if (!c) return;
  const lw = c.lw || c.width, lh = c.lh || c.height, pad = c.pad || 0;
  const w = (o && o.w) || lw, h = (o && o.h) || lh, sx = w / lw, sy = h / lh;
  if (o && o.alpha !== undefined) { const a = g.globalAlpha; g.globalAlpha = a * o.alpha; g.drawImage(c, x - pad * sx, y - pad * sy, (lw + pad * 2) * sx, (lh + pad * 2) * sy); g.globalAlpha = a; }
  else g.drawImage(c, x - pad * sx, y - pad * sy, (lw + pad * 2) * sx, (lh + pad * 2) * sy);
}
const kOf = (g) => g.kk || V.k;

// A cache for static pieces (buttons, panels, card faces...). Cleared when the resolution changes.
const pieceCache = new Map();
onRescale(() => pieceCache.clear());
export function cached(key, w, h, pad, draw, scale = 1) {
  let c = pieceCache.get(key);
  if (c) return c;
  const cv = mk(w, h, pad, scale);
  draw(cv.g, w, h);
  pieceCache.set(key, cv.c);
  if (pieceCache.size > 900) pieceCache.delete(pieceCache.keys().next().value);
  return cv.c;
}
export function dropCached(prefix) { for (const k of [...pieceCache.keys()]) if (k.startsWith(prefix)) pieceCache.delete(k); }

// ---------------------------------------------------------------------------
// procedural textures: small tiles of light/dark specks, laid over a flat color
// ---------------------------------------------------------------------------
let tiles = {}, patterns = {};
const TILE = 192;
function buildTile(kind) {
  const c = document.createElement("canvas");
  c.width = c.height = TILE;
  const g = c.getContext("2d"), im = g.createImageData(TILE, TILE), d = im.data, r = rng(hashStr(kind));
  const put = (i, v) => { d[i] = d[i + 1] = d[i + 2] = v < 0 ? 0 : 255; d[i + 3] = Math.min(255, Math.abs(v) * 255); };
  if (kind === "grain") {
    for (let i = 0; i < d.length; i += 4) put(i, (r() - 0.5) * 0.24);
  } else if (kind === "felt") {
    for (let i = 0; i < d.length; i += 4) put(i, (r() - 0.5) * 0.3);
  } else {                                    // linen: an over-under weave, every thread a little different
    const p = Math.max(2, Math.min(5, Math.round(V.k * 0.8)));
    const row = [], colT = [];
    for (let i = 0; i < TILE; i++) { row.push((r() - 0.5) * 0.12); colT.push((r() - 0.5) * 0.12); }
    for (let y = 0; y < TILE; y++) for (let x = 0; x < TILE; x++) {
      const cx = Math.floor(x / p), cy = Math.floor(y / p), over = (cx + cy) % 2 === 0;
      const f = over ? (y % p + 0.5) / p : (x % p + 0.5) / p;
      const v = (Math.sin(Math.PI * f) - 0.62) * 0.3 + (over ? row[cy] : colT[cx]) + (r() - 0.5) * 0.07;
      put((y * TILE + x) * 4, v);
    }
  }
  g.putImageData(im, 0, 0);
  // loose fibres
  const n = kind === "felt" ? 260 : kind === "grain" ? 46 : 20;
  for (let i = 0; i < n; i++) {
    const x = r() * TILE, y = r() * TILE, a = r() * 6.3, l = (kind === "felt" ? 3 : 6) + r() * 7;
    g.strokeStyle = r() < 0.5 ? "rgba(255,255,255,0.07)" : "rgba(0,0,0,0.09)";
    g.lineWidth = 1;
    g.beginPath(); g.moveTo(x, y);
    g.quadraticCurveTo(x + Math.cos(a) * l * 0.5 + (r() - 0.5) * 4, y + Math.sin(a) * l * 0.5 + (r() - 0.5) * 4, x + Math.cos(a) * l, y + Math.sin(a) * l);
    g.stroke();
  }
  return c;
}
function pattern(g, kind) {
  const key = kind + "|" + kOf(g);
  let p = patterns[key];
  if (p) return p;
  if (!tiles[kind]) tiles[kind] = buildTile(kind);
  p = g.createPattern(tiles[kind], "repeat");
  const s = 1 / kOf(g);
  try { p.setTransform(new DOMMatrix([s, 0, 0, s, 0, 0])); } catch (e) { /* very old browser: coarse grain */ }
  patterns[key] = p;
  return p;
}
// Lay a texture over whatever is already drawn in this rectangle (call inside a clip for shapes).
export function tex(g, kind, x, y, w, h, alpha = 1) {
  g.save(); g.globalAlpha *= alpha; g.fillStyle = pattern(g, kind); g.fillRect(x, y, w, h); g.restore();
}
// A rectangle of cloth. kind: "linen" | "felt" | "grain" (paper)
export function fabric(g, x, y, w, h, color, kind = "linen", alpha = 1) {
  g.fillStyle = col(color); g.fillRect(x, y, w, h);
  tex(g, kind, x, y, w, h, alpha);
}
// Darken the edges of a rectangle (a soft vignette, like light falling on the middle of a page).
export function vignette(g, x, y, w, h, strength = 0.5, color = "night_0") {
  const gr = g.createRadialGradient(x + w / 2, y + h / 2, Math.min(w, h) * 0.25, x + w / 2, y + h / 2, Math.hypot(w, h) * 0.62);
  gr.addColorStop(0, rgba(color, 0)); gr.addColorStop(1, rgba(color, strength));
  g.fillStyle = gr; g.fillRect(x, y, w, h);
}

// ---------------------------------------------------------------------------
// shapes: every shape is just a list of points [[x, y], ...]
// ---------------------------------------------------------------------------
// A smooth closed (or open) curve through the given points (Catmull-Rom).
export function smooth(pts, closed = true, seg = 6) {
  const n = pts.length, out = [];
  const P = (i) => closed ? pts[(i + n) % n] : pts[Math.max(0, Math.min(n - 1, i))];
  const last = closed ? n : n - 1;
  for (let i = 0; i < last; i++) {
    const p0 = P(i - 1), p1 = P(i), p2 = P(i + 1), p3 = P(i + 2);
    for (let s = 0; s < seg; s++) {
      const t = s / seg, t2 = t * t, t3 = t2 * t;
      out.push([
        0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
        0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
      ]);
    }
  }
  if (!closed) out.push(pts[n - 1]);
  return out;
}
export function ell(cx, cy, rx, ry, rot = 0, n = 0) {
  n = n || Math.max(12, Math.ceil((rx + ry) * 1.6));
  const out = [], c = Math.cos(rot), s = Math.sin(rot);
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2, x = Math.cos(a) * rx, y = Math.sin(a) * ry;
    out.push([cx + x * c - y * s, cy + x * s + y * c]);
  }
  return out;
}
export function rr(x, y, w, h, r = 2) {            // rounded rectangle
  r = Math.min(r, w / 2, h / 2);
  const out = [], q = Math.max(3, Math.ceil(r * 1.5));
  const arc = (cx, cy, a0) => { for (let i = 0; i <= q; i++) { const a = a0 + (i / q) * Math.PI / 2; out.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r]); } };
  arc(x + w - r, y + r, -Math.PI / 2); arc(x + w - r, y + h - r, 0); arc(x + r, y + h - r, Math.PI / 2); arc(x + r, y + r, Math.PI);
  return out;
}
// A zig-zag edge between two points (fur, grass, pinked paper). n teeth of height hgt (negative flips side).
export function zig(a, b, n, hgt, r = null, wob = 0.25) {
  const out = [], dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1, nx = -dy / L, ny = dx / L;
  for (let i = 0; i < n; i++) {
    const t0 = i / n, tm = (i + 0.5 + (r ? (r() - 0.5) * wob : 0)) / n, hh = hgt * (r ? 0.7 + r() * 0.6 : 1);
    out.push([a[0] + dx * t0, a[1] + dy * t0]);
    out.push([a[0] + dx * tm + nx * hh, a[1] + dy * tm + ny * hh]);
  }
  return out;
}
export const move = (pts, dx, dy) => pts.map(([x, y]) => [x + dx, y + dy]);
export const flipX = (pts, cx) => pts.map(([x, y]) => [2 * cx - x, y]).reverse();
export function turn(pts, cx, cy, a, s = 1) {
  const c = Math.cos(a) * s, n = Math.sin(a) * s;
  return pts.map(([x, y]) => [cx + (x - cx) * c - (y - cy) * n, cy + (x - cx) * n + (y - cy) * c]);
}
export function bbox(pts) {
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const [x, y] of pts) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  return [x0, y0, x1 - x0, y1 - y0];
}
function area(pts) { let a = 0; for (let i = 0, n = pts.length; i < n; i++) { const p = pts[i], q = pts[(i + 1) % n]; a += p[0] * q[1] - q[0] * p[1]; } return a / 2; }

// Hand-cut wobble: long edges are split, then every point slides a little along its normal (smooth noise,
// so the edge wanders like scissors do instead of looking fuzzy).
export function cut(pts, closed = true, seed = 1, amp = 0.22) {
  if (amp <= 0) return pts;
  const dense = [], n = pts.length, lim = closed ? n : n - 1;
  for (let i = 0; i < lim; i++) {
    const a = pts[i], b = pts[(i + 1) % n], L = Math.hypot(b[0] - a[0], b[1] - a[1]), k = Math.max(1, Math.ceil(L / 2.6));
    for (let j = 0; j < k; j++) dense.push([a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k]);
  }
  if (!closed) dense.push(pts[n - 1]);
  const r = rng(seed), lat = [];
  for (let i = 0; i < 64; i++) lat.push(r() * 2 - 1);
  const m = dense.length, out = [];
  let s = 0;
  for (let i = 0; i < m; i++) {
    const p = dense[i], a = dense[(i - 1 + m) % m], b = dense[(i + 1) % m];
    let tx = b[0] - a[0], ty = b[1] - a[1];
    const L = Math.hypot(tx, ty) || 1; tx /= L; ty /= L;
    if (i) s += Math.hypot(p[0] - dense[i - 1][0], p[1] - dense[i - 1][1]);
    const u = s / 4.2, i0 = Math.floor(u), f = u - i0, w = (1 - Math.cos(f * Math.PI)) / 2;
    const nv = lat[i0 & 63] * (1 - w) + lat[(i0 + 1) & 63] * w;
    const edge = !closed && (i === 0 || i === m - 1) ? 0 : 1;
    out.push([p[0] - ty * nv * amp * edge, p[1] + tx * nv * amp * edge]);
  }
  return out;
}
// Move every point inward by d (for stitches that follow an edge from the inside).
export function inset(pts, d, closed = true) {
  const n = pts.length, sgn = closed ? (area(pts) > 0 ? 1 : -1) : 1, out = [];
  for (let i = 0; i < n; i++) {
    const a = closed ? pts[(i - 1 + n) % n] : pts[Math.max(0, i - 1)], b = closed ? pts[(i + 1) % n] : pts[Math.min(n - 1, i + 1)];
    let tx = b[0] - a[0], ty = b[1] - a[1];
    const L = Math.hypot(tx, ty) || 1; tx /= L; ty /= L;
    out.push([pts[i][0] - ty * d * sgn, pts[i][1] + tx * d * sgn]);
  }
  return out;
}
export function trace(g, pts, closed = true) {
  g.beginPath();
  g.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]);
  if (closed) g.closePath();
}

// ---------------------------------------------------------------------------
// PAPER: a cut-out piece. o: {shadow (0..1 | false), lift, blur, jitter, seed, grain, stitch (color | true),
//                             inset, st: {...stitch options}, tone (0..1 top-to-bottom shading), kind}
// ---------------------------------------------------------------------------
export function paper(g, pts, color, o = {}) {
  const P = cut(pts, true, o.seed ?? seedOf(pts), o.jitter ?? 0.22), c = col(color), k = kOf(g);
  g.save();
  if (o.shadow !== false) {
    g.shadowColor = `rgba(0,0,0,${o.shadow ?? 0.5})`;
    g.shadowBlur = (o.blur ?? 1.5) * k; g.shadowOffsetY = (o.lift ?? 0.7) * k; g.shadowOffsetX = (o.lift ?? 0.7) * 0.35 * k;
  }
  g.fillStyle = c; trace(g, P); g.fill();
  g.restore();
  g.save();
  trace(g, P); g.clip();
  const [bx, by, bw, bh] = bbox(P), tone = o.tone ?? 0.1;
  if (tone) {
    const lg = g.createLinearGradient(0, by, 0, by + bh);
    lg.addColorStop(0, `rgba(255,255,255,${tone * 0.7})`); lg.addColorStop(0.5, "rgba(255,255,255,0)"); lg.addColorStop(1, `rgba(0,0,0,${tone * 1.2})`);
    g.fillStyle = lg; g.fillRect(bx, by, bw, bh);
  }
  tex(g, o.kind || "grain", bx - 1, by - 1, bw + 2, bh + 2, o.grain ?? 1);
  // the cut edge: a thin light rim on top edges, a thin dark rim on bottom edges (paper has thickness)
  g.lineWidth = 0.5;
  g.translate(0, 0.32); g.strokeStyle = "rgba(255,255,255,0.2)"; trace(g, P); g.stroke();
  g.translate(0, -0.64); g.strokeStyle = "rgba(0,0,0,0.28)"; trace(g, P); g.stroke();
  g.restore();
  if (o.stitch) stitch(g, P, { color: o.stitch === true ? shade(c, 0.4) : o.stitch, inset: o.inset ?? 1.1, ...(o.st || {}) });
  return P;
}
// Felt is thicker and softer than paper: softer shadow, fuzzy texture, no sharp cut rim.
export function felt(g, pts, color, o = {}) { return paper(g, pts, color, { kind: "felt", blur: 2, tone: 0.06, jitter: 0.12, ...o }); }

// ---------------------------------------------------------------------------
// STITCHES
// ---------------------------------------------------------------------------
function dashes(pts, closed, len, gap, progress) {
  const n = pts.length, cum = [0], m = closed ? n : n - 1;
  for (let i = 0; i < m; i++) { const a = pts[i], b = pts[(i + 1) % n]; cum.push(cum[i] + Math.hypot(b[0] - a[0], b[1] - a[1])); }
  const L = cum[m];
  if (L < 0.01) return [];
  const count = Math.max(1, Math.round((L + (closed ? 0 : gap)) / (len + gap)));
  const unit = closed ? L / count : (L + gap) / count, dl = Math.max(0.2, unit - gap * (unit / (len + gap)));
  let j = 0;
  const at = (s) => {
    s = Math.max(0, Math.min(L, s));
    while (j < m - 1 && cum[j + 1] < s) j++;
    while (j > 0 && cum[j] > s) j--;
    const a = pts[j], b = pts[(j + 1) % n], f = (s - cum[j]) / ((cum[j + 1] - cum[j]) || 1);
    return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
  };
  const out = [], shown = Math.ceil(count * progress);
  for (let i = 0; i < shown; i++) { const s = i * unit, p = at(s), q = at(s + dl); out.push(p[0], p[1], q[0], q[1]); }
  return out;
}
function strokeSegs(g, segs, dx, dy) {
  g.beginPath();
  for (let i = 0; i < segs.length; i += 4) { g.moveTo(segs[i] + dx, segs[i + 1] + dy); g.lineTo(segs[i + 2] + dx, segs[i + 3] + dy); }
  g.stroke();
}
// Running stitch along a line. o: {color, len, gap, width, inset, closed, progress (0..1: sewn so far), flat}
export function stitch(g, pts, o = {}) {
  const closed = o.closed !== false, w = o.width ?? 0.5;
  const P = o.inset ? inset(pts, o.inset, closed) : pts;
  const segs = dashes(P, closed, o.len ?? 1.7, o.gap ?? 1.0, o.progress ?? 1);
  if (!segs.length) return;
  const c = col(o.color || "folk_0");
  g.save(); g.lineCap = "round";
  if (!o.flat) { g.strokeStyle = "rgba(0,0,0,0.5)"; g.lineWidth = w * 1.1; strokeSegs(g, segs, 0.14, 0.26); }
  g.strokeStyle = c; g.lineWidth = w; strokeSegs(g, segs, 0, 0);
  if (!o.flat) { g.strokeStyle = shade(c, 0.45); g.lineWidth = w * 0.38; strokeSegs(g, segs, -0.04, -0.1); }
  g.restore();
}
// A straight seam between two points (dividers, strings).
export function seam(g, x0, y0, x1, y1, color = "wolf_1", o = {}) { stitch(g, [[x0, y0], [x1, y1]], { color, closed: false, ...o }); }
// A sewn line with almost no gaps (outlines, stems, mouths, whiskers).
export function backstitch(g, pts, color, width = 0.5, o = {}) { stitch(g, pts, { color, width, closed: false, len: 1.5, gap: 0.28, ...o }); }

// Satin stitch: a shape filled with parallel threads. o: {angle, spacing, progress, shadow, outline, sheen}
export function satin(g, pts, color, o = {}) {
  const c = col(color), sp = o.spacing ?? 0.5, prog = o.progress ?? 1, k = kOf(g);
  const [bx, by, bw, bh] = bbox(pts), cx = bx + bw / 2, cy = by + bh / 2, R = Math.hypot(bw, bh) / 2 + 0.5;
  if (o.shadow !== false && prog >= 1) {
    g.save(); g.shadowColor = "rgba(0,0,0,0.55)"; g.shadowBlur = 1.0 * k; g.shadowOffsetY = 0.4 * k;
    g.fillStyle = shade(c, -0.35); trace(g, pts); g.fill(); g.restore();
  }
  g.save();
  trace(g, pts); g.clip();
  if (prog >= 1) { g.fillStyle = shade(c, -0.3); g.fillRect(bx, by, bw, bh); }
  g.translate(cx, cy); g.rotate(o.angle ?? -0.6);
  const n = Math.ceil((2 * R) / sp), shown = Math.floor(n * prog), r = rng(seedOf(pts) + 5);
  const bucket = []; for (let i = 0; i < n; i++) bucket.push(Math.floor(r() * 3));
  const tones = [shade(c, -0.12), c, shade(c, 0.13)];
  g.lineWidth = sp * 1.08; g.lineCap = "butt";
  for (let b = 0; b < 3; b++) {
    g.strokeStyle = tones[b]; g.beginPath();
    for (let i = 0; i < shown; i++) if (bucket[i] === b) { const y = -R + i * sp + sp / 2; g.moveTo(-R, y); g.lineTo(R, y); }
    g.stroke();
  }
  // thread shadows between the strands, then a sheen band across the middle
  g.strokeStyle = "rgba(0,0,0,0.22)"; g.lineWidth = sp * 0.22; g.beginPath();
  for (let i = 0; i < shown; i++) { const y = -R + i * sp; g.moveTo(-R, y); g.lineTo(R, y); }
  g.stroke();
  if (o.sheen !== false) {
    const sh = g.createLinearGradient(-R, 0, R, 0), s0 = o.sheen ?? 0.3;
    sh.addColorStop(0.15, "rgba(255,255,255,0)"); sh.addColorStop(0.42, `rgba(255,255,255,${s0})`); sh.addColorStop(0.6, "rgba(255,255,255,0)");
    sh.addColorStop(1, "rgba(0,0,0,0.18)");
    g.fillStyle = sh; g.fillRect(-R, -R, 2 * R, shown * sp);
  }
  g.restore();
  if (o.outline !== false && prog >= 1) { g.save(); g.strokeStyle = shade(c, -0.5); g.lineWidth = 0.3; trace(g, pts); g.stroke(); g.restore(); }
}
// One cross-stitch (stars, fireflies, sparkles).
export function cross(g, x, y, s, color, o = {}) {
  const c = col(color), w = o.width ?? Math.max(0.35, s * 0.3);
  g.save(); g.lineCap = "round";
  if (o.rot) { g.translate(x, y); g.rotate(o.rot); g.translate(-x, -y); }
  const seg = (dx, dy, st, lw) => { g.strokeStyle = st; g.lineWidth = lw; g.beginPath(); g.moveTo(x - s + dx, y - s + dy); g.lineTo(x + s + dx, y + s + dy); g.moveTo(x + s + dx, y - s + dy); g.lineTo(x - s + dx, y + s + dy); g.stroke(); };
  if (!o.flat) seg(0.12, 0.22, "rgba(0,0,0,0.45)", w);
  seg(0, 0, c, w);
  if (!o.flat) seg(-0.03, -0.08, shade(c, 0.5), w * 0.35);
  g.restore();
}
// A French knot: a tiny raised dot of thread.
export function knot(g, x, y, r, color) {
  const c = col(color);
  g.save();
  g.fillStyle = "rgba(0,0,0,0.5)"; g.beginPath(); g.arc(x + r * 0.2, y + r * 0.35, r, 0, 6.3); g.fill();
  const gr = g.createRadialGradient(x - r * 0.3, y - r * 0.35, r * 0.1, x, y, r);
  gr.addColorStop(0, shade(c, 0.5)); gr.addColorStop(0.5, c); gr.addColorStop(1, shade(c, -0.35));
  g.fillStyle = gr; g.beginPath(); g.arc(x, y, r, 0, 6.3); g.fill();
  g.restore();
}
// A few loose straight stitches inside an area (fur direction, grass, bark).
export function hatch(g, list, color, width = 0.45) {
  const c = col(color);
  g.save(); g.lineCap = "round";
  const segs = []; for (const [x0, y0, x1, y1] of list) segs.push(x0, y0, x1, y1);
  g.strokeStyle = "rgba(0,0,0,0.45)"; g.lineWidth = width; strokeSegs(g, segs, 0.12, 0.22);
  g.strokeStyle = c; strokeSegs(g, segs, 0, 0);
  g.strokeStyle = shade(c, 0.45); g.lineWidth = width * 0.35; strokeSegs(g, segs, -0.03, -0.08);
  g.restore();
}
// A soft glow (eyes in the dark, fireflies, the Pounce).
export function glow(g, x, y, r, color, a = 0.5) {
  const gr = g.createRadialGradient(x, y, 0, x, y, r);
  gr.addColorStop(0, rgba(color, a)); gr.addColorStop(1, rgba(color, 0));
  g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2);
}

// ---------------------------------------------------------------------------
// TEXT. Sizes are in logical units: the body size 7 is about 14-15 CSS px on a phone.
// ---------------------------------------------------------------------------
export const FONT = { body: '"Patrick Hand", "Segoe Print", "Comic Sans MS", cursive', title: '"IM Fell English SC", Georgia, "Times New Roman", serif' };
export const SIZE = 7, LH = 8;
const mcv = document.createElement("canvas").getContext("2d");
const wCache = new Map();
export function clearTextCache() { wCache.clear(); }
const fontOf = (o) => (o && o.font === "title") || (o && !o.font && (o.scale || 1) >= 2) ? FONT.title : FONT.body;
const sizeOf = (o) => (o && o.size) || ((o && o.scale || 1) >= 2 ? 13 : SIZE);
export function textW(str, o) {
  if (typeof o === "number") o = { scale: o };
  const f = fontOf(o), size = sizeOf(o), key = f.length + "|" + str;
  let w = wCache.get(key);
  if (w === undefined) {
    mcv.font = `100px ${f}`;
    w = mcv.measureText(str).width / 100;
    if (wCache.size > 6000) wCache.clear();
    wCache.set(key, w);
  }
  return w * size;
}
// text(g, "words", x, yTop, color, {align, size, font: "title", outline, shadow, maxW, alpha, stitched})
export function text(g, str, x, y, color = "light_0", o = {}) {
  str = String(str);
  if (!str) return x;
  const size = sizeOf(o), f = fontOf(o), align = o.align || "left";
  let w = textW(str, o), sq = 1;
  if (o.maxW && w > o.maxW) {
    sq = Math.max(0.72, o.maxW / w);
    if (w * sq > o.maxW) { while (str.length > 2 && textW(str + "…", o) * sq > o.maxW) str = str.slice(0, -1); str += "…"; }
    w = textW(str, o) * sq;
  }
  let sx = x;
  if (align === "center") sx = x - w / 2; else if (align === "right") sx = x - w;
  const by = y + size * 0.8;
  g.save();
  if (o.alpha !== undefined) g.globalAlpha *= o.alpha;
  g.font = `${size}px ${f}`; g.textBaseline = "alphabetic"; g.textAlign = "left";
  g.translate(sx, by); if (sq !== 1) g.scale(sq, 1);
  if (o.shadow) { g.fillStyle = rgba(o.shadow === true ? "night_0" : o.shadow, 0.7); g.fillText(str, size * 0.06, size * 0.1); }
  if (o.outline) { g.strokeStyle = rgba(o.outline === true ? "night_0" : o.outline, 0.82); g.lineWidth = size * 0.3; g.lineJoin = "round"; g.strokeText(str, 0, 0); }
  g.fillStyle = col(color); g.fillText(str, 0, 0);
  if (o.stitched) {      // sewn lettering: a darker dashed line of thread around every letter
    g.setLineDash([size * 0.13, size * 0.1]); g.lineWidth = size * 0.045; g.lineCap = "round";
    g.strokeStyle = shade(color, -0.45); g.strokeText(str, 0, 0);
  }
  g.restore();
  return sx;
}
export function wrap(str, width, o) {
  const out = [];
  for (const para of String(str).split("\n")) {
    let cur = "";
    for (const word of para.split(" ")) {
      if (!cur) cur = word;
      else if (textW(cur + " " + word, o) <= width) cur += " " + word;
      else { out.push(cur); cur = word; }
    }
    out.push(cur);
  }
  return out;
}
// Draws wrapped text; returns the number of lines. o: {maxLines, lineHeight, align, size, ...text options}
export function paragraph(g, str, x, y, width, color = "light_0", o = {}) {
  const lh = o.lineHeight || sizeOf(o) * (LH / SIZE);
  let lines = wrap(str, width, o);
  if (o.maxLines && lines.length > o.maxLines) {
    lines = lines.slice(0, o.maxLines);
    let last = lines[o.maxLines - 1];
    while (last.length > 1 && textW(last + "…", o) > width) last = last.slice(0, -1);
    lines[o.maxLines - 1] = last.replace(/[ ,.;:]+$/, "") + "…";
  }
  const ax = o.align === "center" ? x + width / 2 : o.align === "right" ? x + width : x;
  lines.forEach((ln, i) => text(g, ln, ax, y + i * lh, color, o));
  return lines.length;
}
export function paragraphH(str, width, o = {}) { return wrap(str, width, o).length * (o.lineHeight || sizeOf(o) * (LH / SIZE)); }

// ---------------------------------------------------------------------------
// small conveniences used by every screen
// ---------------------------------------------------------------------------
export function rect(g, x, y, w, h, color, alpha = 1) {
  if (alpha !== 1) { g.save(); g.globalAlpha *= alpha; g.fillStyle = col(color); g.fillRect(x, y, w, h); g.restore(); }
  else { g.fillStyle = col(color); g.fillRect(x, y, w, h); }
}
export const line = (g, x0, y0, x1, y1, color) => seam(g, x0, y0, x1, y1, color, { len: 2.2, gap: 1.3, width: 0.45 });
// easing helpers for animation (t in 0..1)
export const clamp01 = (t) => Math.max(0, Math.min(1, t));
export const easeOut = (t) => 1 - Math.pow(1 - clamp01(t), 3);
export const easeInOut = (t) => { t = clamp01(t); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
export const backOut = (t) => { t = clamp01(t); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); };
