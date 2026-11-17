// garden.js: the night garden that grows over everything. Wild roses, bramble leaves, thorny canes, toadstools and
// star-flowers, drawn in ink and flat color on black. Other patterns and screens call thicket() to plant a region.
// All original shapes; colors from art/palette.json.
import { def } from "../../sprites.js";
import { paper, hatch, knot, cross, inkLine, fabric, vignette, smooth, ell, turn, rng, mix, shade, rgba, INK } from "../../craft.js";

export const BLACK = () => mix("night_0", "forest_0", 0.16);
const ROSES = {
  red: () => ["red_1", "red_0"],
  blood: () => [mix("red_1", "red_0", 0.55), mix("red_0", "night_0", 0.35)],
  white: () => ["folk_0", mix("folk_0", "light_1", 0.4)],
  pink: () => [mix("red_2", "folk_0", 0.5), mix("red_2", "folk_1", 0.35)],
  dusk: () => [mix("light_1", "night_1", 0.2), mix("light_1", "night_1", 0.55)],
};
const KINDS = ["red", "white", "red", "pink", "white", "blood", "dusk"];
const LEAVES = () => ["forest_1", "forest_2", mix("forest_1", "forest_0", 0.5), mix("forest_2", "forest_1", 0.5), mix("forest_1", "night_1", 0.35)];

// one bramble leaf: the stalk end at (x, y), pointing along ang
export function leaf(g, x, y, len, ang, color, seed = 1) {
  const w = len * 0.3, r = rng(seed), k = 0.85 + r() * 0.3;
  const pts = smooth([[0, 0], [len * 0.3, -w * k], [len * 0.72, -w * 0.62], [len, 0], [len * 0.7, w * 0.66], [len * 0.3, w * k]], true, 4);
  paper(g, turn(pts, 0, 0, ang).map(([px, py]) => [px + x, py + y]), color, { tone: 0.14, jitter: 0.1, seed, ink: len < 5 ? 0.26 : 0.36 });
  const c = Math.cos(ang), s = Math.sin(ang);
  hatch(g, [[x + c * len * 0.1, y + s * len * 0.1, x + c * len * 0.86, y + s * len * 0.86]], rgba(INK, 0.75), 0.3);
}
// a wild rose seen from above: rings of petals closing to a spiral
export function rose(g, x, y, r, kind = "red", seed = 1) {
  const rr0 = rng(seed), [c1, c2] = (ROSES[kind] || ROSES.red)(), rot = rr0() * 6.3, n = 5 + Math.floor(rr0() * 2);
  const ring = (rad, a0, col, wav, sd) => {
    const pts = [];
    for (let i = 0; i < n * 4; i++) { const a = a0 + (i / (n * 4)) * 6.283, rad2 = rad * (1 - wav * (0.5 + 0.5 * Math.cos(a * n - a0 * n))); pts.push([x + Math.cos(a) * rad2, y + Math.sin(a) * rad2]); }
    paper(g, smooth(pts, true, 2), col, { tone: 0.16, jitter: 0.06, seed: sd, ink: r < 4 ? 0.28 : 0.4 });
  };
  ring(r, rot, c1, 0.2, seed);
  if (r > 2.4) ring(r * 0.68, rot + 0.6, mix(c1, c2, 0.5), 0.16, seed + 1);
  if (r > 3.4) ring(r * 0.4, rot + 1.3, c2, 0.1, seed + 2);
  const sp = [];                                      // the heart of the flower: a turn and a half of the pen
  for (let i = 0; i <= 14; i++) { const a = rot + i * 0.62, rad = r * 0.26 * (i / 14); sp.push([x + Math.cos(a) * rad, y + Math.sin(a) * rad]); }
  inkLine(g, sp, false, r < 4 ? 0.24 : 0.32, seed);
}
export function bud(g, x, y, r, kind, ang, seed) {
  const [c1] = (ROSES[kind] || ROSES.red)(), c = Math.cos(ang), s = Math.sin(ang);
  leaf(g, x - c * r * 0.6, y - s * r * 0.6, r * 1.5, ang - 0.5, "forest_1", seed); leaf(g, x - c * r * 0.6, y - s * r * 0.6, r * 1.5, ang + 0.5, "forest_2", seed + 1);
  paper(g, ell(x + c * r * 0.4, y + s * r * 0.4, r * 0.9, r * 0.62, ang), c1, { tone: 0.2, jitter: 0.06, ink: 0.3 });
}
export function toadstool(g, x, y, s = 1, seed = 1) {
  paper(g, [[x - 0.9 * s, y], [x - 0.6 * s, y - 3.4 * s], [x + 0.6 * s, y - 3.4 * s], [x + 0.9 * s, y]], "folk_0", { tone: 0.2, jitter: 0.06, ink: 0.28 });
  paper(g, smooth([[x - 3 * s, y - 3 * s], [x - 2 * s, y - 5.4 * s], [x, y - 6.2 * s], [x + 2 * s, y - 5.4 * s], [x + 3 * s, y - 3 * s], [x, y - 3.5 * s]], true, 3), "red_1", { tone: 0.2, jitter: 0.06, seed, ink: 0.34 });
  for (const [dx, dy] of [[-1.3, -4.4], [0.4, -5.2], [1.5, -4.2]]) knot(g, x + dx * s, y + dy * s, 0.42 * s, "folk_0");
}
// a thorny cane through the given points, with a leaf here and there
export function cane(g, pts, seed = 1, w = 0.9) {
  const r = rng(seed), P = smooth(pts, false, 8), c = mix("forest_0", "folk_3", 0.35);
  inkLine(g, P, false, w + 0.5, seed);
  inkLine(g, P, false, w, seed, c);
  for (let i = 3; i < P.length - 2; i += 3 + Math.floor(r() * 3)) {
    const [x, y] = P[i], [x2, y2] = P[i + 1], a = Math.atan2(y2 - y, x2 - x) + (r() < 0.5 ? 1.3 : -1.3);
    if (r() < 0.6) hatch(g, [[x, y, x + Math.cos(a) * 1.5, y + Math.sin(a) * 1.5]], c, 0.5);
    else leaf(g, x, y, 3.5 + r() * 3.5, a + (r() - 0.5) * 0.6, LEAVES()[Math.floor(r() * 5)], seed + i);
  }
}

// Plant a region. o: {seed, keep(x, y) -> 0..1 chance that something grows here, leaves, roses (per 100 sq units),
//                    size (scale of everything), canes, extras (toadstools, stars), kinds}
export function thicket(g, x0, y0, w, h, o = {}) {
  const r = rng(o.seed ?? 7), keep = o.keep || (() => 1), size = o.size ?? 1, area = (w * h) / 100, lv = LEAVES(), kinds = o.kinds || KINDS;
  for (let i = 0; i < (o.canes ?? Math.round(area * 0.05)); i++) {
    let x = x0 + r() * w, y = y0 + r() * h; const pts = [[x, y]]; let a = r() * 6.3;
    for (let j = 0; j < 4; j++) { a += (r() - 0.5) * 1.6; x += Math.cos(a) * 16 * size; y += Math.sin(a) * 16 * size; pts.push([x, y]); }
    if (pts.every(([px, py]) => keep(px, py) > 0.3)) cane(g, pts, 300 + i + (o.seed || 0), 0.8 * size);
  }
  const nl = Math.round(area * (o.leaves ?? 2.6));
  for (let i = 0; i < nl; i++) {
    const x = x0 + r() * w, y = y0 + r() * h, k = keep(x, y), rnd = r(), len = (4 + r() * 5) * size, a = r() * 6.3, c = lv[Math.floor(r() * lv.length)];
    if (rnd > k) continue;
    leaf(g, x, y, len, a, k < 0.5 ? mix(c, "night_0", 0.35) : c, 500 + i);
    if (r() < 0.35) leaf(g, x, y, len * 0.8, a + 0.9 + r() * 0.5, lv[Math.floor(r() * lv.length)], 900 + i);
  }
  const nr = Math.round(area * (o.roses ?? 0.34)), placed = [];
  for (let i = 0; i < nr * 3 && placed.length < nr; i++) {
    const x = x0 + r() * w, y = y0 + r() * h, rad = (2.6 + r() * r() * 4.6) * size, rnd = r(), kind = kinds[Math.floor(r() * kinds.length)], sd = 40 + i;
    if (rnd > keep(x, y) || placed.some(([px, py, pr]) => Math.hypot(px - x, py - y) < (pr + rad) * 0.8)) continue;
    placed.push([x, y, rad]);
    for (let j = 0; j < 3; j++) leaf(g, x, y, rad * 1.7, sd * 0.7 + j * 2.1, lv[(i + j) % lv.length], sd * 3 + j);
    if (rad < 3.2 * size && r() < 0.4) bud(g, x, y, rad, kind, r() * 6.3, sd); else rose(g, x, y, rad, kind, sd);
  }
  for (let i = 0; i < Math.round(area * (o.extras ?? 0.12)); i++) {
    const x = x0 + r() * w, y = y0 + r() * h, rnd = r(), pick = r();
    if (rnd > keep(x, y)) continue;
    if (pick < 0.3) toadstool(g, x, y, (0.7 + r() * 0.5) * size, i);
    else if (pick < 0.7) { for (let p = 0; p < 5; p++) { const a = p * 1.257 + i; paper(g, ell(x + Math.cos(a) * 1.3 * size, y + Math.sin(a) * 1.3 * size, 0.95 * size, 0.6 * size, a), "folk_0", { tone: 0, jitter: 0.03, ink: 0.2 }); } knot(g, x, y, 0.55 * size, "wolf_eye_0"); }
    else for (let b = 0; b < 3; b++) knot(g, x + (b - 1) * 1.5 * size, y + (b % 2) * 1.1 * size, 0.7 * size, b === 1 ? "red_1" : "red_0");
  }
  return placed;
}
// how strongly things grow at a point: 1 at the edge of a w x h page, falling to 0 toward the middle
export const edgeKeep = (w, h, depth, bias = 1) => (x, y) => {
  const d = Math.min(x, w - x, y * bias, (h - y) * bias);
  return d < 0 ? 1 : Math.max(0, 1 - d / depth);
};

// The page every menu sits on: black, the garden pressing in from the edges, darker toward the middle.
def("scene_page", 180, 320, (g) => {
  fabric(g, 0, 0, 180, 320, BLACK(), "grain");
  thicket(g, -6, -6, 192, 332, { seed: 21, keep: edgeKeep(180, 320, 30, 1.25), leaves: 3.2, roses: 0.4, extras: 0.1 });
  const v = g.createRadialGradient(90, 160, 60, 90, 160, 190);
  v.addColorStop(0, rgba("night_0", 0.5)); v.addColorStop(1, rgba("night_0", 0));
  g.fillStyle = v; g.fillRect(0, 0, 180, 320);
  vignette(g, 0, 0, 180, 320, 0.3);
}, 0);
// loose pieces other screens can place
def("garden_corner", 60, 60, (g) => { thicket(g, -4, -4, 68, 68, { seed: 5, keep: (x, y) => Math.max(0, 1 - Math.hypot(x, y) / 58), leaves: 4, roses: 0.7, extras: 0.2, canes: 2 }); }, 6);
def("garden_band", 180, 34, (g) => { thicket(g, -6, 0, 192, 40, { seed: 9, keep: (x, y) => Math.max(0, Math.min(1, (y - 4) / 14)), leaves: 4.2, roses: 0.8, extras: 0.25, canes: 4 }); }, 6);
for (const k of ["red", "white", "pink", "blood", "dusk"]) def("rose_" + k, 16, 16, (g) => { for (let j = 0; j < 3; j++) leaf(g, 8, 8, 8, j * 2.1 + 0.4, j % 2 ? "forest_2" : "forest_1", j + 3); rose(g, 8, 8, 5.6, k, 11); }, 2);
export { shade };
