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

// Greymaw grows up over the run. Four ages, drawn the way Red is (round, simple, a few bold shapes):
//   0 the pup    big head, round eyes, one ear that will not stand up
//   1 the yearling   lean, upright ears, his first fangs
//   2 the grown wolf   a heavy ruff, a hard brow, the old scar          (this one is also plain wolf_body / wolf_head)
//   3 the old wolf   a mane higher than his head, a torn ear, a grey muzzle, eyes like slits
// Every age has the same layers: wolf_body_N, wolf_head_N, wolf_eyes_<open|half|closed>_N, wolf_jaws_N.
// The eyes of every age sit at the same place (anchors.wolf_base_eyes), so the puppet code is the same for all.
export const WOLF_AGES = 4;
const FUR = [() => mix("wolf_2", "light_0", 0.28), () => mix("wolf_1", "wolf_2", 0.6), () => "wolf_1", () => mix("wolf_1", "wolf_0", 0.6)];
const BACK = [() => mix("wolf_2", "wolf_1", 0.4), () => "wolf_1", () => mix("wolf_0", "wolf_1", 0.3), () => mix("wolf_0", "night_0", 0.35)];
const PALE = [() => "light_0", () => mix("light_0", "wolf_2", 0.35), () => "wolf_2", () => mix("wolf_2", "light_0", 0.4)];
const MUZ = [61, 65, 69, 72], HR = [21.5, 20, 21.5, 23.5];          // where the muzzle ends; how big the skull is
const side = (pts, sx) => (sx ? flipX(pts, 48) : pts);

const body = (age) => (g) => {
  const fur = BACK[age](), pale = PALE[age]();
  if (age === 0) {                                     // a small round body, a curl of tail
    paper(g, smooth([[63, 86], [74, 82], [79, 72], [75, 64], [71, 70], [70, 77], [62, 80]], true, 4), fur, { tone: 0.2 });
    paper(g, smooth([[70.6, 70], [75, 64], [79, 72], [75.6, 72.6]], true, 3), pale, { tone: 0, ink: 0.4 });
    paper(g, ell(48, 78.6, 18.6, 17), fur, { tone: 0.18 });
    paper(g, ell(48, 84, 10, 9.4), pale, { tone: 0, ink: 0.4 });
  } else if (age === 1) {                              // sitting up straight, all legs
    paper(g, smooth([[64, 90], [78, 86], [84, 74], [80, 62], [76, 70], [74, 80], [64, 84]], true, 4), fur, { tone: 0.2 });
    paper(g, smooth([[30, 97], [29, 78], [35, 62], [48, 57], [61, 62], [67, 78], [66, 97]], true, 4), fur, { tone: 0.18 });
    paper(g, smooth([[40, 97], [39, 78], [48, 70], [57, 78], [56, 97]], true, 4), pale, { tone: 0, ink: 0.4 });
  } else {                                             // the hunched back, higher than his head: he looms
    const hi = age === 3 ? 62 : 46, n = age === 3 ? 17 : 12;
    paper(g, [[11, 98], [5, 84], ...furArc(48, 72, age === 3 ? 43 : 38, hi, Math.PI * 1.05, Math.PI * 1.95, n, age === 3 ? 6.4 : 4, 11), [91, 84], [85, 98]], fur, { tone: 0.2 });
    if (age === 3) paper(g, [[20, 98], [16, 80], ...furArc(48, 70, 32, 50, Math.PI * 1.1, Math.PI * 1.9, 11, 5, 23), [80, 80], [76, 98]], mix(fur, "wolf_1", 0.4), { tone: 0.16, ink: 0.5 });
    paper(g, smooth([[34, 98], [31, 80], [38, 66], [48, 62], [58, 66], [65, 80], [62, 98]], true, 4), pale, { tone: 0.1, ink: 0.5 });
    const r = rng(3 + age), ticks = [];
    for (let i = 0; i < 14 + age * 5; i++) { const x = 16 + r() * 64, y = 40 + r() * 34; if (Math.abs(x - 48) > 22) ticks.push([x, y, x + (x < 48 ? -1.6 : 1.6), y + 3.4]); }
    hatch(g, ticks, mix(fur, "wolf_2", 0.45), 0.55);
  }
  // front paws (claws come with age)
  for (const sx of [0, 1]) {
    const px = sx ? 57 : 39, w = [5.4, 6, 7.4, 8.4][age];
    paper(g, ell(px + (sx ? 1 : -1) * (age > 1 ? 4 : 0), 93.4, w, 3.8), age > 1 ? FUR[age]() : pale, { tone: 0.16, ink: 0.5 });
    if (age > 1) for (let k = -1; k <= 1; k++) paper(g, [[px + (sx ? 4 : -4) + k * 3.4 - 0.9, 95], [px + (sx ? 4 : -4) + k * 3.4, 98.6 + (age - 2)], [px + (sx ? 4 : -4) + k * 3.4 + 0.9, 95]], "folk_0", { tone: 0, jitter: 0.03, ink: 0.3 });
    else hatch(g, [[px - 1.6, 92, px - 1.6, 95.6], [px + 1.6, 92, px + 1.6, 95.6]], "night_0", 0.4);
  }
};

const head = (age) => (g) => {
  const fur = FUR[age](), pale = PALE[age](), R = HR[age], mz = MUZ[age], dark = mix("night_1", "wolf_0", 0.3);
  // ears
  for (const sx of [0, 1]) {
    const flop = age === 0 && sx === 1, torn = age === 3 && sx === 0;
    const tall = [15, 22, 25, 27][age], x0 = 48 - R * 0.86, tip = [x0 - 1 + (age === 0 ? 2 : 0), 44 - R * 0.55 - tall];
    let ear = age === 0 ? smooth([[x0 - 2, 36], [tip[0] - 2, tip[1] + 6], [tip[0] + 3, tip[1]], [x0 + 9, tip[1] + 5], [x0 + 12, 30]], true, 4) : [[x0 - 2, 38], tip, [x0 + 13, 28]];
    if (torn) ear = [[x0 - 2, 38], [x0 - 2.4, 22], [x0 + 1.6, 25], [x0 + 0.6, 17], [x0 + 5, 21], [x0 + 13, 28]];
    if (flop) ear = smooth([[x0 - 2, 36], [x0 - 6, 24], [x0 - 12, 27], [x0 - 14, 36], [x0 - 8, 34], [x0 + 2, 31], [x0 + 12, 30]], true, 4);
    paper(g, side(ear, sx), fur, { tone: 0.18, jitter: 0.1 });
    if (!flop && !torn) paper(g, side(age === 0 ? ell(tip[0] + 3.4, tip[1] + 9, 3, 4.6) : [[x0 + 2.6, 34], [tip[0] + 2, tip[1] + 7], [x0 + 9.6, 29.6]], sx), dark, { tone: 0, jitter: 0.06, ink: 0.36 });
  }
  // the skull, with a ruff of cheek fur once he is grown
  const skull = age < 2 ? ell(48, 44, R, R * 0.94)
    : [...furArc(48, 44, R, R * 0.9, Math.PI * 0.1, Math.PI * 0.9, age === 3 ? 9 : 7, age === 3 ? 5.4 : 3.6, 31 + age), ...smooth([[48 - R, 40], [48 - R * 0.8, 28], [48, 44 - R * 0.96], [48 + R * 0.8, 28], [48 + R, 40]], false, 5)];
  paper(g, skull, fur, { tone: 0.16, jitter: 0.1 });
  // the pale mask and the muzzle
  paper(g, smooth([[48, 39], [55, 46], [58.5, 54], [56.5, mz - 4], [52, mz], [48, mz + 1], [44, mz], [39.5, mz - 4], [37.5, 54], [41, 46]], true, 4), pale, { tone: 0.12, ink: 0.5 });
  if (age === 3) hatch(g, [[43, mz - 9, 42, mz - 4], [53, mz - 9, 54, mz - 4], [46, mz - 6, 45.6, mz - 2], [50, mz - 6, 50.4, mz - 2]], "light_0", 0.5);     // gone grey
  // nose and mouth
  paper(g, smooth([[44, mz - 12.4], [48, mz - 13.6], [52, mz - 12.4], [50.4, mz - 8.4], [48, mz - 7.2], [45.6, mz - 8.4]], true, 3), "night_0", { tone: 0, jitter: 0.05, ink: 0.3 });
  knot(g, 46.6, mz - 11.6, 0.7, "wolf_1");
  backstitch(g, [[48, mz - 7.2], [48, mz - 4.6]], "night_0", 0.6);
  backstitch(g, smooth([[42.4, mz - 5.6], [45, mz - 3.4], [48, mz - 4.6], [51, mz - 3.4], [53.6, mz - 5.6]], false, 4), "night_0", 0.6);
  // fangs: none, small, long, longer
  const fang = [0, 2.6, 4.6, 6.4][age];
  if (fang) for (const x of [44, 52]) paper(g, [[x - 1.3, mz - 4.2], [x + (x < 48 ? 0.3 : -0.3), mz - 4.2 + fang], [x + 1.3, mz - 4.2]], "folk_0", { tone: 0, jitter: 0.03, ink: 0.3 });
  if (age === 0) { g.save(); g.fillStyle = "rgba(232,101,90,0.45)"; for (const x of [34.6, 61.4]) { g.beginPath(); g.ellipse(x, 52, 3, 1.9, 0, 0, 6.3); g.fill(); } g.restore(); }     // a pup still blushes
  // the brow hardens with age; scars arrive
  if (age >= 2) for (const sx of [0, 1]) paper(g, side([[29.4, 36.6 - (age - 2)], [44, 39.4], [45, 42.4], [36, 38.6 + (age - 2) * 0.8], [29, 39.6]], sx), BACK[age](), { tone: 0, jitter: 0.06, ink: 0.4 });
  else if (age === 1) for (const sx of [0, 1]) hatch(g, [side([[32.6, 36.6], [42.4, 38.4]], sx).flat()], "night_0", 0.7);
  paper(g, smooth([[45.2, 30], [48, 25.6], [50.8, 30], [48, 37]], true, 3), BACK[age](), { tone: 0, jitter: 0.06, ink: 0.36 });                  // the blaze between his eyes
  if (age >= 2) { backstitch(g, [[60.6, 48.6], [66.6, 58]], "light_0", 0.6); hatch(g, [[61.4, 52.4, 64.2, 50.6], [63.2, 55.4, 66, 53.6]], "light_0", 0.5); }
  if (age === 3) { backstitch(g, [[30, 47], [36.4, 56.6]], "light_0", 0.6); hatch(g, [[30.6, 51, 33.6, 49.4]], "light_0", 0.5); }
};

// --- the eyes: round and trusting at first, slits at the end ----------------------------
const EYE = [{ rx: 5.2, ry: 5.6, slant: 0, px: 2.5, py: 2.9 }, { rx: 5.6, ry: 4.6, slant: 0.12, px: 1.6, py: 3.2 }, { rx: 6.6, ry: 3.6, slant: 0.3, px: 1.05, py: 2.9 }, { rx: 6.8, ry: 2.7, slant: 0.4, px: 0.8, py: 2.3 }];
const eyes = (age, open) => (g) => {            // open: 1 open, 0.45 half, 0 closed
  const e = EYE[age];
  for (const sx of [0, 1]) {
    const cx = sx ? 58 : 38, rot = (sx ? -1 : 1) * e.slant;
    g.save(); g.translate(cx, 43.8); g.rotate(rot);
    if (open <= 0) backstitch(g, smooth([[-e.rx, -0.4], [0, 1.6], [e.rx, -0.4]], false, 4), age === 0 ? "night_0" : "wolf_eye_0", 0.7);
    else {
      glow(g, 0, 0, 9 + age * 1.5, "wolf_eye_0", (0.14 + age * 0.06) * open);
      satin(g, ell(0, 0, e.rx, Math.max(0.9, e.ry * open)), "wolf_eye_0", { sheen: false });
      g.fillStyle = "#0B0A14"; g.beginPath(); g.ellipse(sx ? -0.5 : 0.5, 0.2, e.px, Math.min(e.py, e.ry * open * 0.86), 0, 0, 6.3); g.fill();
      if (open > 0.4) { knot(g, -e.rx * 0.34, -e.ry * open * 0.4, age === 0 ? 1.2 : 0.7, "light_0"); if (age === 0) knot(g, e.rx * 0.3, e.ry * 0.36, 0.55, "light_0"); }
    }
    g.restore();
  }
};
// "...all the better to eat you with": the lower jaw drops under the muzzle
const jaws = (age) => (g) => {
  const y = MUZ[age] - 4, d = [9, 12, 16, 19][age], w = [8, 9.4, 11, 12][age];
  paper(g, smooth([[48 - w, y], [48, y + 2], [48 + w, y], [48 + w + 1, y + d * 0.6], [48 + w * 0.5, y + d], [48 - w * 0.5, y + d], [48 - w - 1, y + d * 0.6]], true, 4), FUR[age](), { tone: 0.2 });
  paper(g, smooth([[48 - w + 1.6, y + 1.4], [48, y + 3], [48 + w - 1.6, y + 1.4], [48 + w - 1, y + d * 0.55], [48 + w * 0.4, y + d - 2.4], [48 - w * 0.4, y + d - 2.4], [48 - w + 1, y + d * 0.55]], true, 4), "night_0", { tone: 0, jitter: 0.08, ink: 0.3 });
  paper(g, smooth([[44.6, y + d - 6.4], [48, y + d - 7.6], [51.4, y + d - 6.4], [51, y + d - 3], [48, y + d - 2.4], [45, y + d - 3]], true, 3), "red_0", { tone: 0, jitter: 0.05, ink: 0.3 });
  const up = [2.4, 3.4, 5, 6][age];
  paper(g, [[48 - w + 2, y + 1.4], ...zig([48 - w + 2.2, y + 1.8], [48 + w - 2.2, y + 1.8], 5, up, rng(4), 0.1), [48 + w - 2, y + 1.4]], "folk_0", { tone: 0, jitter: 0.04, ink: 0.3 });
  paper(g, [[48 - w * 0.4, y + d - 2.2], ...zig([48 - w * 0.4, y + d - 2.6], [48 + w * 0.4, y + d - 2.6], 3, -up * 0.7, rng(6), 0.1), [48 + w * 0.4, y + d - 2.2]], "folk_0", { tone: 0, jitter: 0.04, ink: 0.3 });
};
for (let a = 0; a < WOLF_AGES; a++) {
  def("wolf_body_" + a, 96, 96, body(a)); def("wolf_head_" + a, 96, 96, head(a)); def("wolf_jaws_" + a, 96, 96, jaws(a));
  def("wolf_eyes_open_" + a, 96, 96, eyes(a, 1)); def("wolf_eyes_half_" + a, 96, 96, eyes(a, 0.45)); def("wolf_eyes_closed_" + a, 96, 96, eyes(a, 0));
}
// the plain names are the grown wolf (title page, book cover, and what a hand-made image replaces)
def("wolf_body", 96, 96, body(2)); def("wolf_head", 96, 96, head(2)); def("wolf_jaws", 96, 96, jaws(2));
def("wolf_eyes_open", 96, 96, eyes(2, 1)); def("wolf_eyes_half", 96, 96, eyes(2, 0.45)); def("wolf_eyes_closed", 96, 96, eyes(2, 0));

def("wolf_gown", 96, 96, (g) => {
  // round 8, the old wolf in Grandmother's things: her nightcap pulled down between his ears, its tip drooping,
  paper(g, smooth([[64, 16], [76, 9], [88, 16], [89, 26], [84, 26], [81, 18], [70, 19]], true, 3), "folk_0", { tone: 0.2 });
  knot(g, 86.4, 28, 2.6, "light_0");
  paper(g, smooth([[27, 30], [31, 16], [42, 9], [56, 9.4], [66, 16], [69, 30], [58, 26], [48, 25], [38, 26]], true, 4), "folk_0", { tone: 0.22 });
  for (let i = 0; i <= 8; i++) paper(g, ell(28.5 + i * 4.9, 30 - Math.sin((i / 8) * Math.PI) * 4.6, 2.9, 2.4), "light_0", { tone: 0.06, jitter: 0.04, ink: 0.36 });
  hatch(g, [[40, 14, 42, 21], [48, 12, 48, 20], [56, 14, 54, 21]], "folk_1", 0.5);
  // and the frilled collar of her nightgown, buttoned under his chin
  for (const sx of [0, 1]) paper(g, side(smooth([[14, 72], [27, 68], [38, 74], [40, 88], [30, 95], [17, 90]], true, 4), sx), "folk_0", { tone: 0.2 });
  paper(g, [[27, 88], [69, 88], [77, 99], [19, 99]], "folk_0", { tone: 0.22 });
  for (let i = 0; i < 6; i++) hatch(g, [[26 + i * 8.6, 90.6, 24.5 + i * 9.3, 98]], "folk_1", 0.45);
  for (const y of [91, 95.4]) knot(g, 48, y, 1, "light_1");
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
