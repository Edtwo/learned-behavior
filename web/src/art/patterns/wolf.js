// Greymaw, the Wolf That Remembers (96x96, layered like a paper puppet).
//   wolf_body  hunched shoulders, mane, chest, paws        wolf_head  ears, long muzzle, brows, old scar
//   wolf_eyes_open / _half / _closed  the amber satin-stitch eyes (centres at anchors.wolf_base_eyes)
//   wolf_jaws  phase 2: the jaws open                      wolf_gown  round 8: Grandmother's nightcap and gown
//   eyes_dark_*  one pair of "eyes in the dark" (a habit the Wolf has learned)
import { def } from "../../sprites.js";
import { paper, felt, satin, stitch, backstitch, hatch, knot, cross, glow, smooth, ell, zig, flipX, rng, shade, mix } from "../../craft.js";

// a ring of fur spikes around an ellipse, from angle a0 to a1 (radians)
function furArc(cx, cy, rx, ry, a0, a1, n, depth, seed) {
  const r = rng(seed), out = [];
  for (let i = 0; i <= n; i++) {
    const a = a0 + (a1 - a0) * (i / n), a2 = a0 + (a1 - a0) * ((i + 0.5 + (r() - 0.5) * 0.3) / n), d = depth * (0.6 + r() * 0.8);
    out.push([cx + Math.cos(a) * rx, cy + Math.sin(a) * ry]);
    if (i < n) out.push([cx + Math.cos(a2) * (rx + d), cy + Math.sin(a2) * (ry + d)]);
  }
  return out;
}

// Greymaw grows up over the run, in four ages:
//   wolf_*_0 the pup (a small body under a head too big for it, short fangs)   wolf_*_1 young and lean
//   wolf_*_2 grown (also the plain wolf_body / wolf_head)                      wolf_*_3 old and fearsome
// body(stage) / head(stage) draw the three grown shapes (stage 0 young, 1 grown, 2 old); the pup is the young
// wolf redrawn smaller. Hand-made "wolf_body" / "wolf_head" images in the manifest replace every age.
export const WOLF_AGES = 4;
const PUP = 0.88;                                    // the pup's head, shrunk about the eye line so the eyes stay on their anchors
const pupHead = (g, fn) => { g.save(); g.translate(48, 43.6); g.scale(PUP, PUP); g.translate(-48, -43.6); fn(g); g.restore(); };
const body = (stage, pup = false) => (g) => {
  if (pup) { g.save(); g.translate(48, 97); g.scale(0.72, 0.66); g.translate(-48, -97); }
  const big = [0.86, 1, 1.12][stage], dark = [0, 0.12, 0.3][stage];
  const humpC = mix("wolf_0", stage ? "night_0" : "wolf_1", stage ? dark : 0.25), maneC = mix("wolf_1", stage ? "wolf_0" : "wolf_2", stage ? dark : 0.2);
  // the hunched back: higher than the head, so the Wolf looms
  const hump = [[13, 98], [5, 84], ...furArc(48, 70, 41 * (0.9 + big * 0.1), 55 * big, Math.PI * 1.06, Math.PI * 1.94, 14, 3.4 + stage * 1.6, 11), [91, 84], [83, 98]];
  paper(g, hump, humpC, { tone: 0.16, lift: 1.2, blur: 2.4 });
  const r = rng(3), fur = [];
  for (let i = 0; i < 30 + stage * 16; i++) { const a = Math.PI * (1.08 + r() * 0.84), d = 0.55 + r() * 0.38, x = 48 + Math.cos(a) * 41 * d, y = 70 + Math.sin(a) * 55 * big * d; if (y < 60) fur.push([x, y, x + Math.cos(a) * 2.6, y + Math.sin(a) * 2.6 + 0.8]); }
  hatch(g, fur, mix("wolf_1", "wolf_0", dark), 0.5);
  // the mane around the neck: thin on a young wolf, a heavy ruff on an old one
  const mr = [25.5, 31, 34][stage];
  paper(g, furArc(48, 54, mr, mr, 0, Math.PI * 2, 18 + stage * 4, 3 + stage * 2.2, 5).slice(0, -1), maneC, { tone: 0.14, lift: 1 });
  const mane = [];
  for (let i = 0; i < 26 + stage * 14; i++) { const a = r() * 6.28, d = 0.72 + r() * 0.26, x = 48 + Math.cos(a) * mr * d, y = 54 + Math.sin(a) * mr * d; mane.push([x, y, x + Math.cos(a) * 3, y + Math.sin(a) * 3]); }
  hatch(g, mane, "wolf_2", 0.45);
  // front legs and the pale chest
  for (const sx of [0, 1]) {
    const leg = [[25, 70], [38, 68], [39.5, 92], [24, 92]];
    paper(g, sx ? flipX(leg, 48) : leg, mix("wolf_0", "wolf_1", 0.55), { tone: 0.2 });
  }
  const bib = [[37, 62], [59, 62], [63, 78], ...zig([62, 80], [34, 80], 5, -8, rng(8)), [33, 78]];
  paper(g, bib, "wolf_2", { tone: 0.2, stitch: shade("wolf_2", 0.35), inset: 1.4 });
  hatch(g, [[42, 70, 41, 75], [48, 71, 48, 77], [54, 70, 55, 75], [45, 78, 44, 83], [51, 78, 52, 83]], "light_0", 0.4);
  for (const cx of [31.5, 64.5]) {
    felt(g, smooth([[cx - 8, 93], [cx - 6, 88.5], [cx, 87.5], [cx + 6, 88.5], [cx + 8, 93], [cx + 6, 97], [cx - 6, 97]]), "wolf_2", { tone: 0.12 });
    hatch(g, [[cx - 3.5, 92, cx - 4, 96.5 + stage * 0.6], [cx, 92, cx, 97 + stage * 0.6], [cx + 3.5, 92, cx + 4, 96.5 + stage * 0.6]], "night_0", 0.5 + stage * 0.12);
  }
  if (pup) g.restore();
};
def("wolf_body", 96, 96, body(1));
def("wolf_body_0", 96, 96, body(0, true)); def("wolf_body_1", 96, 96, body(0)); def("wolf_body_2", 96, 96, body(1)); def("wolf_body_3", 96, 96, body(2));

const head = (stage, pup = false) => (g) => {
  const headC = stage === 0 ? mix("wolf_1", "wolf_2", 0.18) : stage === 2 ? mix("wolf_1", "wolf_0", 0.22) : "wolf_1";
  // ears: tall, wide apart, tipped outward. A grown wolf has an old notch in one; an old wolf in both.
  const earL = stage === 2 ? [[24, 37], [16.5, 4], [20.5, 14], [24, 15], [23, 20], [28, 13], [41, 27]] : [[24, 37], [16.5, 4], [28, 13], [41, 27]];
  const earR = stage === 0 ? [[55, 27], [68, 13], [79.5, 4], [72, 37]] : [[55, 27], [68, 13], [79.5, 4], [77.5, 16], [73.5, 18.5], [76.5, 23], [72, 37]];
  paper(g, earL, "wolf_0", { tone: 0.2 }); paper(g, earR, "wolf_0", { tone: 0.2 });
  paper(g, [[25, 32], [20.5, 12], [35, 25.5]], "night_1", { shadow: false, jitter: 0.12 });
  paper(g, stage === 0 ? [[71, 32], [75.5, 12], [61, 25.5]] : [[71, 32], [74.5, 20], [71.5, 17.5], [61, 25.5]], "night_1", { shadow: false, jitter: 0.12 });
  hatch(g, [[23, 28, 22, 20], [26, 27, 25.5, 21], [73, 28, 73.5, 23], [69.5, 27, 70, 22]], "wolf_1", 0.4);
  // the head: wide at the cheeks, then a long narrow muzzle pointing down at you
  const cheek = stage === 0 ? 0.6 : stage === 2 ? 1.25 : 1, k = (x) => 48 + (x - 48) * (x < 30 || x > 66 ? 0.86 + cheek * 0.14 : 1);
  const shape = [[34, 30], [41, 27], [48, 26], [55, 27], [62, 30], [69, 37], [72, 46],
    [79, 51], [72, 54], [76.5, 60.5], [68, 60.5], [67, 65], [59, 66.5], [57.5, 75], [53, 82.5], [48, 84], [43, 82.5], [38.5, 75],
    [37, 66.5], [29, 65], [28, 60.5], [19.5, 60.5], [24, 54], [17, 51], [24, 46], [27, 37]].map(([x, y]) => [k(x), y]);
  paper(g, shape, headC, { tone: 0.18, lift: 1.1, blur: 2, stitch: shade(headC, 0.3), inset: 1.5, st: { len: 1.5, gap: 1.2, width: 0.42 } });
  hatch(g, [[22, 51.5, 26, 52.5], [22.5, 59, 27, 58], [30, 63, 33, 60.5], [74, 51.5, 70, 52.5], [73.5, 59, 69, 58], [66, 63, 63, 60.5],
    [31, 33, 33, 30.5], [65, 33, 63, 30.5]].map(([x0, y0, x1, y1]) => [k(x0), y0, k(x1), y1]), "wolf_2", 0.45);
  // dark forehead blaze and the pale top of the muzzle
  paper(g, [[48, 26.5], [52, 35], [49.5, 45], [46.5, 45], [44, 35]], "wolf_0", { shadow: 0.25, lift: 0.3, blur: 0.8 });
  paper(g, smooth([[43.5, 45], [48, 43.5], [52.5, 45], [56.5, 62], [55, 74], [48, 78.5], [41, 74], [39.5, 62]]), stage === 2 ? "light_1" : "wolf_2", { tone: 0.22, lift: 0.5, blur: 1.2 });
  hatch(g, [[46, 49, 45.5, 54], [50, 49, 50.5, 54], [48, 56, 48, 61], [44.5, 60, 44, 65], [51.5, 60, 52, 65]], "light_0", 0.38);
  // eye sockets (so a closed eye is a dark hollow) and the brows, heavier with age
  for (const sx of [0, 1]) {
    const sock = smooth([[30, 40], [36, 39.2], [42, 42], [46, 47], [40, 48], [34, 46.5]]);
    paper(g, sx ? flipX(sock, 48) : sock, "night_0", { shadow: false, jitter: 0.08, tone: 0 });
    const brow = stage === 0 ? [[26, 36.6], [45, 40.4], [45.4, 42.2], [27, 39]] : stage === 2 ? [[23.5, 33], [46, 39.6], [46.6, 44.4], [25, 38.8]] : [[24.5, 34.5], [45.5, 40], [46, 43.2], [26, 38.6]];
    paper(g, sx ? flipX(brow, 48) : brow, "wolf_0", { lift: 0.6, blur: 1.2, tone: 0.2 });
  }
  hatch(g, [[29, 36.4, 33, 37.4], [35, 38, 39, 39], [67, 36.4, 63, 37.4], [61, 38, 57, 39]], "wolf_1", 0.4);
  // the nose, the mouth, two fangs (longer every stage)
  felt(g, smooth([[43, 69.5], [48, 68], [53, 69.5], [51.5, 74.5], [48, 76.2], [44.5, 74.5]]), "night_0", { lift: 0.4, blur: 0.9 });
  hatch(g, [[45.5, 70.4, 48.5, 70]], "wolf_2", 0.4);
  backstitch(g, [[48, 76.5], [48, 79.5]], "night_0", 0.5);
  backstitch(g, smooth([[48, 79.5], [45, 81.3], [41.5, 80], [39.5, 76.5]], false), "night_0", 0.5);
  backstitch(g, smooth([[48, 79.5], [51, 81.3], [54.5, 80], [56.5, 76.5]], false), "night_0", 0.5);
  const fang = pup ? 83 : [84, 86.5, 89.5][stage];
  paper(g, [[42.2, 81], [45, 81.6], [43.4, fang]], "folk_0", { lift: 0.3, blur: 0.6, jitter: 0.06 });
  paper(g, [[51, 81.6], [53.8, 81], [52.6, fang]], "folk_0", { lift: 0.3, blur: 0.6, jitter: 0.06 });
  for (const [x, y] of [[41.5, 71], [43, 73.5], [54.5, 71], [53, 73.5]]) knot(g, x, y, 0.42, "wolf_0");
  if (stage >= 1) {            // the old scar across the muzzle (Find the Old Scar)
    backstitch(g, [[56, 50], [62.5, 58.5]], "light_1", 0.42);
    hatch(g, [[56.2, 52.6, 58.6, 51], [58.2, 55.2, 60.6, 53.6], [60.2, 57.8, 62.6, 56.2]], "light_1", 0.38);
  }
  if (stage === 2) {           // and a newer one through the brow
    backstitch(g, [[31, 31], [36.5, 50]], "light_1", 0.42);
    hatch(g, [[30, 34.6, 33.6, 33.8], [31.4, 39.6, 35, 38.8], [34, 48, 37.4, 47.2]], "light_1", 0.38);
    hatch(g, [[40, 30, 39, 26], [44, 29, 44, 24.6], [52, 29, 52, 24.6], [56, 30, 57, 26]], "light_1", 0.4);      // grey in the fur
  }
};
def("wolf_head", 96, 96, head(1));
def("wolf_head_0", 96, 96, (g) => pupHead(g, head(0, true))); def("wolf_head_1", 96, 96, head(0)); def("wolf_head_2", 96, 96, head(1)); def("wolf_head_3", 96, 96, head(2));

// --- the base eyes ------------------------------------------------------------
function wolfEyes(g, open) {            // open: 1 open, 0.45 half, 0 closed
  for (const sx of [0, 1]) {
    const f = (pts) => sx ? flipX(pts, 48) : pts;
    if (open <= 0) { backstitch(g, f(smooth([[31, 42.2], [36, 43.4], [41, 45], [45, 47]], false)), "wolf_eye_0", 0.5, { flat: true }); continue; }
    const lo = 43.6 + 3.4 * open, mid = 41.2 + (1 - open) * 2.2;
    const eye = smooth([[30.6, 40.9 + (1 - open) * 1.2], [36, mid - 0.9], [41.3, mid + 1.3], [45.3, 46.8], [40, lo], [34.6, lo - 1.3]]);
    const cx = sx ? 96 - 38 : 38;
    glow(g, cx, 43.6, 9, "wolf_eye_0", 0.22 * open);
    satin(g, f(eye), "wolf_eye_0", { angle: sx ? 0.35 : -0.35 + Math.PI, spacing: 0.42, sheen: 0.45 });
    if (open > 0.3) {
      g.fillStyle = "#0B0A14"; g.beginPath(); g.ellipse(sx ? 57.4 : 38.6, 43.9, 0.95, 2.5 * open, sx ? -0.25 : 0.25, 0, 6.3); g.fill();
      knot(g, sx ? 58.9 : 37.2, 42.5, 0.5, "wolf_eye_1");
    }
  }
}
def("wolf_eyes_open", 96, 96, (g) => wolfEyes(g, 1));
def("wolf_eyes_half", 96, 96, (g) => wolfEyes(g, 0.45));
def("wolf_eyes_closed", 96, 96, (g) => wolfEyes(g, 0));
// the pup's eyes and jaws follow its smaller head
def("wolf_eyes_open_0", 96, 96, (g) => pupHead(g, (q) => wolfEyes(q, 1))); def("wolf_eyes_half_0", 96, 96, (g) => pupHead(g, (q) => wolfEyes(q, 0.45))); def("wolf_eyes_closed_0", 96, 96, (g) => pupHead(g, (q) => wolfEyes(q, 0)));

const jawsDraw = (g) => {
  // "...all the better to eat you with": the lower jaw drops
  paper(g, smooth([[38.5, 78], [48, 80], [57.5, 78], [59.5, 88], [54, 96], [42, 96], [36.5, 88]]), "wolf_1", { tone: 0.2 });
  paper(g, smooth([[40, 79.5], [48, 81], [56, 79.5], [57, 87.5], [52.5, 93], [43.5, 93], [39, 87.5]]), "night_0", { shadow: false, tone: 0, jitter: 0.1 });
  felt(g, smooth([[44, 88], [48, 86.5], [52, 88], [52, 92], [48, 93], [44, 92]]), "red_0", { shadow: false });
  backstitch(g, [[48, 87.5], [48, 92]], shade("red_0", -0.3), 0.4, { flat: true });
  paper(g, [[40.2, 80], ...zig([40.5, 80.6], [55.5, 80.6], 5, 5.2, rng(4), 0.1), [55.8, 80]], "folk_0", { lift: 0.3, blur: 0.6, jitter: 0.05 });
  paper(g, [[43, 93.4], ...zig([43, 93], [53, 93], 4, -3.6, rng(6), 0.1), [53, 93.4]], "folk_0", { lift: 0.2, blur: 0.5, jitter: 0.05 });
};
def("wolf_jaws", 96, 96, jawsDraw); def("wolf_jaws_0", 96, 96, (g) => pupHead(g, jawsDraw));

def("wolf_gown", 96, 96, (g) => {
  // Grandmother's nightcap, pulled down between the ears, with a drooping tip
  paper(g, smooth([[66, 21], [76, 15.5], [86, 22], [86.5, 30], [82.5, 30], [80, 23.5], [71, 24.5]]), "folk_0", { tone: 0.2 });
  knot(g, 84.6, 31.6, 2.3, "light_0");
  paper(g, smooth([[29.5, 31.5], [33, 20], [44, 13.5], [56, 14], [66, 21], [68, 31.5], [58, 28], [48, 27], [38, 28]]), "folk_0", { tone: 0.22, lift: 1 });
  const frill = []; for (let i = 0; i <= 8; i++) frill.push([30 + i * 4.75, 31.3 - Math.sin((i / 8) * Math.PI) * 4.4]);
  for (const [x, y] of frill) felt(g, ell(x, y, 2.7, 2.2), "light_0", { lift: 0.3, blur: 0.7, tone: 0.1 });
  stitch(g, frill, { color: "light_1", closed: false, len: 1.2, gap: 0.9, width: 0.4 });
  hatch(g, [[40, 18, 42, 23], [48, 16, 48, 22], [56, 18, 54, 23]], "folk_1", 0.4);
  // the nightgown: a frilled collar on each side of the muzzle and a buttoned front
  for (const sx of [0, 1]) {
    const wing = smooth([[15, 66], [27, 62], [37, 68], [39.5, 84], [30, 91], [17, 85]]);
    paper(g, sx ? flipX(wing, 48) : wing, "folk_0", { tone: 0.2, stitch: "light_1", inset: 1.6 });
  }
  paper(g, [[27, 86], [69, 86], [76, 99], [20, 99]], "folk_0", { tone: 0.25 });
  for (let i = 0; i < 6; i++) hatch(g, [[26 + i * 8.6, 89, 24.5 + i * 9.3, 98]], "folk_1", 0.35);
  for (const y of [88.5, 93.5]) knot(g, 48, y, 0.9, "light_1");
});

// --- eyes in the dark (habit eyes). Also drawn live while a new pair is being stitched in. ---
// open: 0 closed .. 1 open; progress: how much of the thread has been sewn (0..1)
export function eyePair(g, cx, cy, open = 1, progress = 1, s = 1) {
  if (open > 0.05 && progress >= 1) glow(g, cx, cy, 7 * s, "wolf_eye_0", 0.2 * open);
  for (const side of [-1, 1]) {
    const x = cx + side * 2.6 * s;
    if (open <= 0.05) { backstitch(g, [[x - 1.6 * s, cy + side * 0.3 * s], [x + 1.6 * s, cy - side * 0.3 * s]], "wolf_eye_0", 0.4, { flat: true, progress }); continue; }
    const pts = ell(x, cy, 1.9 * s, 1.25 * s * open, side * -0.28, 14);
    satin(g, pts, "wolf_eye_0", { angle: 0.9 * side, spacing: 0.36 * s, progress, shadow: false, outline: false, sheen: 0.5 });
    if (open > 0.6 && progress >= 1) { g.fillStyle = "#0B0A14"; g.beginPath(); g.ellipse(x, cy, 0.38 * s, 1.05 * s * open, 0, 0, 6.3); g.fill(); }
  }
}
def("eyes_dark_open", 9, 4, (g) => eyePair(g, 4.5, 2, 1), 6);
def("eyes_dark_half", 9, 4, (g) => eyePair(g, 4.5, 2, 0.45), 6);
def("eyes_dark_closed", 9, 4, (g) => eyePair(g, 4.5, 2, 0), 6);

// The Wolf seen from the side, circling (the study screen). 44x24, facing right.
def("wolf_prowl", 44, 24, (g) => {
  const far = [[30.4, 16], [31.6, 23], [29.4, 23], [28, 16]], far2 = [[15.6, 16], [17.4, 23], [15.2, 23], [13, 16]];
  paper(g, far, "night_0", { shadow: false, jitter: 0.08 }); paper(g, far2, "night_0", { shadow: false, jitter: 0.08 });
  const body = smooth([[1, 13], [6, 10.4], [12, 9], [20, 7.6], [28, 8], [31.6, 6.8], [35, 8], [36, 4], [37.8, 7.6], [40.2, 9.6], [44, 12.2], [43.4, 13.8], [39, 14.6], [35, 14.8],
    [33.4, 16.6], [33.6, 23], [31.2, 23], [30.2, 17.4], [22, 16.6], [15.4, 17.6], [14.8, 23], [12.4, 23], [11.4, 16.4], [9, 13.8], [5, 13.6], [1.8, 15.2]], true, 4);
  paper(g, body, "wolf_0", { lift: 0.6, blur: 1.4, tone: 0.2, jitter: 0.14 });
  hatch(g, [[14, 10.4, 17, 10], [20, 9.6, 23, 9.6], [26, 10, 29, 9.8], [18, 13, 21, 13.4], [8, 11.6, 5, 12.4]], "wolf_1", 0.4);
  knot(g, 39.2, 10.6, 0.7, "wolf_eye_0");
}, 4);
