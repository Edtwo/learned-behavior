// gfx.js: the palette, pixel-exact drawing helpers and the built-in 3x5 bitmap font.
// Everything is integer-positioned and anti-alias free. Colors come ONLY from palette.json (fetched at runtime).

export const pal = {};
export function setPalette(p) {
  for (const [k, v] of Object.entries(p)) if (!k.startsWith("_")) pal[k] = v;
}
export const col = (name) => pal[name] || name;

export function mk(w, h) {
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  const g = c.getContext("2d");
  g.imageSmoothingEnabled = false;
  return { c, g, w, h };
}

export function rect(g, x, y, w, h, color) { g.fillStyle = col(color); g.fillRect(x | 0, y | 0, w | 0, h | 0); }
export function px(g, x, y, color) { g.fillStyle = col(color); g.fillRect(x | 0, y | 0, 1, 1); }
export function frame(g, x, y, w, h, color) {           // 1px outline
  rect(g, x, y, w, 1, color); rect(g, x, y + h - 1, w, 1, color);
  rect(g, x, y, 1, h, color); rect(g, x + w - 1, y, 1, h, color);
}
export function ellipse(g, cx, cy, rx, ry, color) {
  g.fillStyle = col(color);
  for (let dy = -ry; dy <= ry; dy++) {
    const hw = Math.round(rx * Math.sqrt(Math.max(0, 1 - (dy * dy) / (ry * ry + 0.0001))));
    g.fillRect(cx - hw, cy + dy, hw * 2 + 1, 1);
  }
}
export function tri(g, a, b, c, color) {
  g.fillStyle = col(color);
  const minY = Math.min(a[1], b[1], c[1]), maxY = Math.max(a[1], b[1], c[1]);
  const minX = Math.min(a[0], b[0], c[0]), maxX = Math.max(a[0], b[0], c[0]);
  const s = (p, q, r) => (p[0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[1] - r[1]);
  for (let y = minY; y <= maxY; y++) {
    let x0 = null, x1 = null;
    for (let x = minX; x <= maxX; x++) {
      const p = [x + 0.5, y + 0.5];
      const d1 = s(p, a, b), d2 = s(p, b, c), d3 = s(p, c, a);
      const neg = d1 < 0 || d2 < 0 || d3 < 0, pos = d1 > 0 || d2 > 0 || d3 > 0;
      if (!(neg && pos)) { if (x0 === null) x0 = x; x1 = x; }
    }
    if (x0 !== null) g.fillRect(x0, y, x1 - x0 + 1, 1);
  }
}
export function line(g, x0, y0, x1, y1, color, th = 1) {
  g.fillStyle = col(color);
  const dx = Math.abs(x1 - x0), dy = Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
  let err = dx - dy;
  for (;;) {
    g.fillRect(x0, y0, th, th);
    if (x0 === x1 && y0 === y1) break;
    const e2 = 2 * err;
    if (e2 > -dy) { err -= dy; x0 += sx; }
    if (e2 < dx) { err += dx; y0 += sy; }
  }
}
// ASCII bitmap: rows of characters, legend maps a character to a palette name ('.' = transparent).
export function ascii(g, rows, legend, x = 0, y = 0) {
  rows.forEach((r, j) => {
    for (let i = 0; i < r.length; i++) {
      const ch = r[i];
      if (ch !== "." && ch !== " " && legend[ch]) px(g, x + i, y + j, legend[ch]);
    }
  });
}
// Palette-only "dim": checkerboard of a dark color (no alpha blending, so no off-palette colors).
export function dither(g, x, y, w, h, color, phase = 0) {
  g.fillStyle = col(color);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) if (((i + j + phase) & 1) === 0) g.fillRect(x + i, y + j, 1, 1);
}

// ---------------------------------------------------------------------------
// 3x5 bitmap font (uppercase only; lowercase is drawn as uppercase). Advance = 4px, line height = 6px.
// ---------------------------------------------------------------------------
const G = {
  A: ".#.|#.#|###|#.#|#.#", B: "##.|#.#|##.|#.#|##.", C: ".##|#..|#..|#..|.##", D: "##.|#.#|#.#|#.#|##.",
  E: "###|#..|##.|#..|###", F: "###|#..|##.|#..|#..", G: ".##|#..|#.#|#.#|.##", H: "#.#|#.#|###|#.#|#.#",
  I: "###|.#.|.#.|.#.|###", J: "..#|..#|..#|#.#|.#.", K: "#.#|#.#|##.|#.#|#.#", L: "#..|#..|#..|#..|###",
  M: "#.#|###|###|#.#|#.#", N: "##.|#.#|#.#|#.#|#.#", O: ".#.|#.#|#.#|#.#|.#.", P: "##.|#.#|##.|#..|#..",
  Q: ".#.|#.#|#.#|##.|.##", R: "##.|#.#|##.|#.#|#.#", S: ".##|#..|.#.|..#|##.", T: "###|.#.|.#.|.#.|.#.",
  U: "#.#|#.#|#.#|#.#|###", V: "#.#|#.#|#.#|#.#|.#.", W: "#.#|#.#|###|###|#.#", X: "#.#|#.#|.#.|#.#|#.#",
  Y: "#.#|#.#|.#.|.#.|.#.", Z: "###|..#|.#.|#..|###",
  0: "###|#.#|#.#|#.#|###", 1: ".#.|##.|.#.|.#.|###", 2: "##.|..#|.#.|#..|###", 3: "##.|..#|.#.|..#|##.",
  4: "#.#|#.#|###|..#|..#", 5: "###|#..|##.|..#|##.", 6: ".##|#..|###|#.#|###", 7: "###|..#|.#.|.#.|.#.",
  8: "###|#.#|###|#.#|###", 9: "###|#.#|###|..#|##.",
  ".": "...|...|...|...|.#.", ",": "...|...|...|.#.|#..", ":": "...|.#.|...|.#.|...", ";": "...|.#.|...|.#.|#..",
  "!": ".#.|.#.|.#.|...|.#.", "?": "##.|..#|.#.|...|.#.", "'": ".#.|.#.|...|...|...", '"': "#.#|#.#|...|...|...",
  "-": "...|...|###|...|...", "+": "...|.#.|###|.#.|...", "/": "..#|..#|.#.|#..|#..", "%": "#.#|..#|.#.|#..|#.#",
  "(": ".#.|#..|#..|#..|.#.", ")": ".#.|..#|..#|..#|.#.", "[": "##.|#..|#..|#..|##.", "]": ".##|..#|..#|..#|.##",
  "*": "...|#.#|.#.|#.#|...", "#": "#.#|###|#.#|###|#.#", "=": "...|###|...|###|...", "<": "..#|.#.|#..|.#.|..#",
  ">": "#..|.#.|..#|.#.|#..", "_": "...|...|...|...|###", "&": ".#.|#.#|.#.|#.#|.##", "~": "...|.##|##.|...|...",
  " ": "...|...|...|...|...",
};
const GLYPH = {};
for (const [k, v] of Object.entries(G)) GLYPH[k] = v.replace(/\|/g, "");

const atlas = new Map();    // color -> canvas with all glyphs
const ORDER = Object.keys(GLYPH);
function atlasFor(color) {
  let a = atlas.get(color);
  if (a) return a;
  const cv = mk(ORDER.length * 4, 5);
  cv.g.fillStyle = col(color);
  ORDER.forEach((ch, n) => {
    const bits = GLYPH[ch];
    for (let i = 0; i < 15; i++) if (bits[i] === "#") cv.g.fillRect(n * 4 + (i % 3), Math.floor(i / 3), 1, 1);
  });
  atlas.set(color, cv.c);
  return cv.c;
}
export function clearAtlas() { atlas.clear(); }

export const textW = (s, scale = 1) => s.length * 4 * scale - scale;

// align: "left" | "center" | "right" (x is the anchor)
export function text(g, str, x, y, color = "light_0", opts = {}) {
  const scale = opts.scale || 1, align = opts.align || "left";
  str = String(str).toUpperCase();
  let sx = x | 0;
  if (align === "center") sx = Math.round(x - textW(str, scale) / 2);
  else if (align === "right") sx = x - textW(str, scale);
  const draw = (cx, cy, c) => {
    const at = atlasFor(c);
    for (let i = 0; i < str.length; i++) {
      let n = ORDER.indexOf(str[i]);
      if (n < 0) n = ORDER.indexOf("?");
      if (str[i] === " ") continue;
      g.drawImage(at, n * 4, 0, 3, 5, cx + i * 4 * scale, cy, 3 * scale, 5 * scale);
    }
  };
  if (opts.shadow) draw(sx + scale, y + scale, opts.shadow);
  if (opts.outline) {
    for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) draw(sx + dx, y + dy, opts.outline);
  }
  draw(sx, y, color);
  return sx;
}
// Word wrap to a pixel width; returns lines.
export function wrap(str, widthPx, scale = 1) {
  const maxChars = Math.max(1, Math.floor((widthPx + scale) / (4 * scale)));
  const out = [];
  for (const para of String(str).split("\n")) {
    let cur = "";
    for (const word of para.split(" ")) {
      if (!cur) cur = word;
      else if ((cur + " " + word).length <= maxChars) cur += " " + word;
      else { out.push(cur); cur = word; }
      while (cur.length > maxChars) { out.push(cur.slice(0, maxChars)); cur = cur.slice(maxChars); }
    }
    out.push(cur);
  }
  return out;
}
export function paragraph(g, str, x, y, widthPx, color = "light_0", opts = {}) {
  const scale = opts.scale || 1, lh = opts.lineHeight || 6 * scale;
  let lines = wrap(str, widthPx, scale);
  const maxLines = opts.maxLines;
  if (maxLines && lines.length > maxLines) {
    lines = lines.slice(0, maxLines);
    const last = lines[maxLines - 1];
    lines[maxLines - 1] = last.slice(0, Math.max(0, last.length - 2)) + "..";
  }
  lines.forEach((ln, i) => text(g, ln, x, y + i * lh, color, { ...opts, align: opts.align || "left" }));
  return lines.length;
}
