// Scenes: the layered paper forest behind the fight (180x128, five versions that get darker as the run goes
// deeper), the title page, the two endings and the cloth every menu sits on (all 180 wide).
//   bg_forest_0 village edge + birch hollow   bg_forest_1 old mill + bramble path   bg_forest_2 black pond + toll bridge
//   bg_forest_3 the deep woods                bg_forest_4 Grandmother's cottage
// A hand-made "bg_forest" image in the manifest replaces all five.
import { def } from "../../sprites.js";
import { thicket, BLACK } from "./garden.js";
import { paper, felt, satin, stitch, backstitch, hatch, knot, cross, glow, fabric, vignette, tex, rect, smooth, ell, zig, rr, turn, rng, shade, mix, rgba } from "../../craft.js";

function pines(g, y, color, seed, hMin, hMax, o = {}) {
  const r = rng(seed), pts = [[-8, y + 40]];
  for (let x = -8; x < 190;) {
    const w = 8 + r() * 9, h = hMin + r() * (hMax - hMin);
    pts.push([x, y], [x + w * 0.2, y - h * 0.45], [x + w * 0.12, y - h * 0.45], [x + w * 0.5, y - h], [x + w * 0.88, y - h * 0.45], [x + w * 0.8, y - h * 0.45]);
    x += w;
  }
  pts.push([190, y], [190, y + 40]);
  paper(g, pts, color, { lift: 0.8, blur: 2.4, tone: 0.12, jitter: 0.18, ...o });
}
function trunk(g, x, w, color, seed, top = -6, bot = 116, birch = false) {
  const r = rng(seed);
  paper(g, [[x, top], [x + w, top], [x + w * 1.12, bot], [x - w * 0.12, bot]], color, { lift: 1, blur: 2.6, tone: 0.1, jitter: 0.3 });
  const marks = [];
  for (let i = 0; i < 9; i++) { const yy = 6 + r() * (bot - 16), xx = x + w * (0.15 + r() * 0.6); marks.push(birch ? [xx, yy, xx + w * 0.3, yy + 0.3] : [xx, yy, xx + (r() - 0.5), yy + 3 + r() * 3]); }
  hatch(g, marks, birch ? "night_1" : shade(color, 0.22), birch ? 0.6 : 0.4);
  // a branch stub or two
  for (let i = 0; i < 2; i++) { const yy = 18 + r() * 50, d = r() < 0.5 ? -1 : 1, bx = d < 0 ? x : x + w; paper(g, [[bx, yy], [bx + d * (6 + r() * 6), yy - 5 - r() * 4], [bx + d * (5 + r() * 5), yy - 6 - r() * 4], [bx, yy - 2.6]], color, { lift: 0.5, blur: 1.2, jitter: 0.1 }); }
}
function canopy(g, seed, c1, c2) {
  const r = rng(seed);
  for (let x = -10; x < 190; x += 15) {
    const y = -3 + r() * 5, rx = 13 + r() * 6, ry = 8 + r() * 5;
    felt(g, smooth([[x - rx, y - 2], [x - rx * 0.6, y + ry * 0.7], [x - rx * 0.1, y + ry], [x + rx * 0.5, y + ry * 0.75], [x + rx, y - 2], [x, y - ry]]), r() < 0.5 ? c1 : c2, { lift: 1.2, blur: 2.6, tone: 0.1 });
  }
}
function ground(g, band, dark) {
  const c1 = mix("forest_0", "night_0", dark), c2 = mix("forest_1", "night_0", dark * 1.2);
  paper(g, smooth([[-8, 110], [36, 103], [90, 100], [144, 103], [188, 109], [192, 140], [-12, 140]], true, 8), c1, { lift: -0.6, blur: 2.4, tone: 0.12 });
  // the path to Grandmother's, with a hand-sewn edge
  const path = smooth([[86, 102], [96, 102], [104, 112], [118, 134], [64, 134], [78, 112]], true, 6);
  paper(g, path, mix("folk_3", "night_0", 0.15 + dark), { lift: 0.3, blur: 1, tone: 0.18 });
  stitch(g, smooth([[85.4, 104], [77, 114], [66, 130]], false), { color: mix("folk_2", "night_0", dark), closed: false, len: 1.6, gap: 1.2, width: 0.4 });
  stitch(g, smooth([[96.6, 104], [105, 114], [116, 130]], false), { color: mix("folk_2", "night_0", dark), closed: false, len: 1.6, gap: 1.2, width: 0.4 });
  paper(g, [[-6, 120], ...zig([-6, 119], [62, 122], 11, -6, rng(41 + band)), [64, 124], [70, 140], [-6, 140]], c2, { lift: -0.5, blur: 1.6, tone: 0.1 });
  paper(g, [[116, 124], ...zig([118, 122], [186, 119], 11, -6, rng(43 + band)), [186, 140], [112, 140]], c2, { lift: -0.5, blur: 1.6, tone: 0.1 });
  const r = rng(77 + band), tuft = [];
  for (let i = 0; i < 26; i++) { const x = r() < 0.5 ? r() * 60 : 120 + r() * 60, y = 108 + r() * 16; tuft.push([x, y, x + (r() - 0.5) * 2, y - 2 - r() * 2.4]); }
  hatch(g, tuft, mix("forest_2", "night_0", dark), 0.4);
}

function forest(band) {
  return (g) => {
    const dark = [0, 0.12, 0.22, 0.4, 0.3][band], sky = mix("night_1", BLACK(), [0.55, 0.62, 0.7, 0.9, 0.75][band]);
    fabric(g, 0, 0, 180, 128, sky, "linen");
    const hz = g.createLinearGradient(0, 40, 0, 110);
    hz.addColorStop(0, rgba("light_1", 0)); hz.addColorStop(1, rgba(band === 2 ? "block" : "light_1", 0.16 - dark * 0.2));
    g.fillStyle = hz; g.fillRect(0, 40, 180, 70);
    const r = rng(100 + band);
    for (let i = 0; i < [18, 14, 10, 3, 8][band]; i++) cross(g, 4 + r() * 172, 3 + r() * 44, 0.45 + r() * 0.5, r() < 0.7 ? "light_1" : "light_0", { flat: true });
    if (band < 3) {                                   // a thin paper moon (never a full one)
      const mx = 151, my = [66, 62, 64][band];
      glow(g, mx, my, 24, "light_0", 0.16);
      paper(g, ell(mx, my, 8.6, 8.6), "light_0", { lift: 0.3, blur: 1.4, tone: 0.2, jitter: 0.1 });
      paper(g, ell(mx + 3.6, my - 2.4, 7.4, 7.4), sky, { shadow: false, jitter: 0.1, tone: 0, kind: "linen" });
    }
    pines(g, 72, mix(sky, "forest_0", 0.42), 200 + band, 12, 30);
    // the special thing in each stretch of the path
    if (band === 0) { paper(g, [[8, 74], [8, 66], [14, 61], [20, 66], [20, 74]], "night_0", { lift: 0.3, blur: 1 }); knot(g, 14, 69, 1, "wolf_eye_0"); glow(g, 14, 69, 5, "wolf_eye_0", 0.5); }
    if (band === 1) {
      paper(g, [[18, 76], [21, 52], [33, 52], [36, 76]], "night_0", { lift: 0.4, blur: 1.2 });
      for (let i = 0; i < 4; i++) paper(g, turn([[26.2, 53], [27.8, 53], [29, 34], [25, 34]], 27, 53, i * 1.571 + 0.4), mix("night_0", "wolf_0", 0.4), { lift: 0.3, blur: 0.8, jitter: 0.08 });
    }
    pines(g, 86, mix(sky, "forest_0", 0.75), 300 + band, 16, 40);
    if (band === 4) {                                 // Grandmother's cottage, one window lit
      paper(g, [[132, 96], [132, 74], [172, 74], [172, 96]], "folk_3", { lift: 0.8, blur: 2, tone: 0.2 });
      paper(g, [[126, 76], [152, 56], [178, 76]], "night_0", { lift: 0.6, blur: 1.6 });
      paper(g, rr(160, 52, 5, 12, 0.5), "night_0", { lift: 0.3, blur: 0.8 });
      glow(g, 144, 84, 12, "wolf_eye_0", 0.5); paper(g, rr(140, 79, 8, 9, 1), "wolf_eye_0", { shadow: false, jitter: 0.08 }); hatch(g, [[144, 79, 144, 88], [140, 83.5, 148, 83.5]], "folk_3", 0.5);
      paper(g, rr(156, 82, 8, 14, 1), "night_1", { shadow: false, jitter: 0.08 });
      stitch(g, [[127.6, 76.6], [152, 58], [176.4, 76.6]], { color: "wolf_1", closed: false, len: 1.4, gap: 1.1, width: 0.4 });
    }
    // tree trunks, left and right of where the Wolf stands
    const tc = mix("forest_0", "night_0", 0.25 + dark), tc2 = mix("forest_0", "night_0", dark * 0.6);
    if (band === 0) { trunk(g, 22, 6, "light_1", 5, -6, 112, true); trunk(g, 160, 5, mix("light_1", "night_1", 0.25), 6, -6, 110, true); }
    trunk(g, band === 3 ? 34 : 38, band === 3 ? 9 : 5, tc, 10 + band, -6, 108);
    trunk(g, 138, band === 3 ? 10 : 6, tc, 20 + band, -6, 108);
    trunk(g, -2, band === 3 ? 16 : 11, tc2, 30 + band); trunk(g, 166, band === 3 ? 18 : 12, tc2, 40 + band);
    if (band >= 1) trunk(g, 16, 7, tc2, 50 + band);
    if (band >= 3) { trunk(g, 150, 8, tc2, 60 + band); const m = []; const rr2 = rng(9); for (let i = 0; i < 16; i++) { const x = rr2() * 180, y = 8 + rr2() * 10; m.push([x, y, x + (rr2() - 0.5) * 2, y + 6 + rr2() * 10]); } hatch(g, m, mix("forest_1", "night_0", 0.3), 0.36); }
    canopy(g, 500 + band, mix("forest_0", "night_0", dark), mix("forest_1", "night_0", dark + 0.1));
    ground(g, band, dark);
    if (band === 1) for (const [x0, d] of [[2, 1], [178, -1]]) {      // brambles creep onto the path
      backstitch(g, smooth([[x0, 104], [x0 + d * 12, 96], [x0 + d * 24, 106], [x0 + d * 34, 100]], false), "forest_1", 0.6);
      for (const t of [8, 18, 28]) knot(g, x0 + d * t, 100 + (t % 3) * 2, 0.8, "red_0");
    }
    if (band === 2) {                                 // the Black Pond, and the Toll Bridge beyond it
      paper(g, smooth([[-6, 104], [30, 99], [56, 104], [30, 109], [-6, 110]]), mix("night_1", "block", 0.18), { lift: -0.4, blur: 1, tone: 0.05 });
      hatch(g, [[6, 103, 16, 103], [22, 106, 34, 106], [12, 107.6, 18, 107.6]], "light_1", 0.36);
      paper(g, [[122, 100], [124, 92], [182, 88], [182, 100], [170, 100], [160, 94], [146, 94], [136, 100]], "folk_3", { lift: 0.5, blur: 1.4, tone: 0.2 });
      stitch(g, [[125, 93.4], [181, 89.6]], { color: "folk_2", closed: false, len: 1.4, gap: 1.1, width: 0.4 });
    }
    // the garden creeps in: roses in the canopy and brambles at both sides of the path
    thicket(g, -4, -6, 188, 22, { seed: 70 + band, keep: (x, y) => (Math.abs(x - 90) > 34 ? 0.9 : 0.25) * Math.max(0, 1 - y / 15), leaves: 3.4, roses: 0.7, extras: 0, canes: 2 });
    thicket(g, -6, 96, 192, 36, { seed: 80 + band, keep: (x, y) => (Math.abs(x - 90) > 36 + (128 - y) * 0.3 ? Math.min(1, (y - 98) / 8) : 0), leaves: 3.6, roses: 0.75, extras: 0.3, canes: 3, kinds: band >= 3 ? ["blood", "dusk", "white", "blood"] : undefined });
    vignette(g, 0, 0, 180, 128, 0.5 + dark * 0.4);
  };
}
for (let b = 0; b < 5; b++) def("bg_forest_" + b, 180, 128, forest(b), 0);

// The forest floor under the fight (180x192, drawn at y=128): the scene keeps going down to the bottom of the page so
// Red, her bars and the fanned hand all sit IN the forest instead of on a separate table (student's note 2026-11-17).
// It darkens toward the bottom so the cards stay readable.
function floor(band) {
  return (g) => {
    const dark = [0, 0.12, 0.22, 0.4, 0.3][band];
    const c1 = mix("forest_0", "night_0", Math.min(0.9, dark + 0.2)), c2 = mix("forest_1", "night_0", Math.min(0.9, dark * 1.2 + 0.25));
    fabric(g, 0, 0, 180, 192, c1, "linen");
    // the path to Grandmother's comes on toward the reader, widening as it goes
    const path = smooth([[64, -2], [118, -2], [134, 60], [156, 194], [24, 194], [46, 60]], true, 6);
    paper(g, path, mix("folk_3", "night_0", 0.3 + dark), { lift: 0.3, blur: 1.2, tone: 0.18 });
    stitch(g, smooth([[64, 0], [46, 60], [24, 192]], false), { color: mix("folk_2", "night_0", 0.2 + dark), closed: false, len: 1.8, gap: 1.3, width: 0.45 });
    stitch(g, smooth([[118, 0], [134, 60], [156, 192]], false), { color: mix("folk_2", "night_0", 0.2 + dark), closed: false, len: 1.8, gap: 1.3, width: 0.45 });
    // mossy banks on both sides of the path
    const r = rng(600 + band);
    paper(g, [[-6, -2], ...zig([-6, 0], [52, 2], 10, -5, r), [40, 60], [18, 194], [-6, 194]], c2, { lift: -0.4, blur: 1.6, tone: 0.1 });
    paper(g, [[186, -2], ...zig([186, 0], [130, 2], 10, -5, r), [142, 60], [162, 194], [186, 194]], c2, { lift: -0.4, blur: 1.6, tone: 0.1 });
    const tuft = [];
    for (let i = 0; i < 60; i++) { const left = r() < 0.5, y = 4 + r() * 120, x = left ? r() * (40 - y * 0.1) : 140 + y * 0.1 + r() * 40; tuft.push([x, y, x + (r() - 0.5) * 2.4, y - 2 - r() * 3]); }
    hatch(g, tuft, mix("forest_2", "night_0", 0.2 + dark), 0.45);
    // a few pebbles on the path, and roots crossing it
    for (let i = 0; i < 7; i++) { const y = 14 + r() * 90, x = 70 + (r() - 0.5) * (40 + y * 0.6); paper(g, ell(x, y, 1.6 + r() * 1.4, 1 + r() * 0.8), mix("light_1", "night_0", 0.55 + dark * 0.5), { lift: 0.3, blur: 0.8, tone: 0.2, jitter: 0.1 }); }
    for (const [y, x0, x1] of [[34, 30, 74], [70, 118, 158]]) backstitch(g, smooth([[x0, y], [(x0 + x1) / 2, y - 3], [x1, y + 1]], false), mix("folk_3", "night_0", 0.45 + dark * 0.4), 0.7);
    // the rose-and-bramble garden creeps in from the sides, like the scene above
    thicket(g, -8, 0, 196, 150, { seed: 640 + band, keep: (x, y) => (Math.abs(x - 90) > 58 + y * 0.12 ? 0.55 : 0), leaves: 3.2, roses: 0.6, extras: 0.2, canes: 3, kinds: band >= 3 ? ["blood", "dusk", "white", "blood"] : undefined });
    // night settles toward the bottom of the page, where the hand is held
    const gr = g.createLinearGradient(0, 40, 0, 192);
    gr.addColorStop(0, rgba("night_0", 0)); gr.addColorStop(0.55, rgba("night_0", 0.45)); gr.addColorStop(1, rgba("night_0", 0.8));
    g.fillStyle = gr; g.fillRect(0, 40, 180, 152);
    const top = g.createLinearGradient(0, 0, 0, 10);      // meet the scene's own vignette at the seam
    top.addColorStop(0, rgba("night_0", 0.35)); top.addColorStop(1, rgba("night_0", 0));
    g.fillStyle = top; g.fillRect(0, 0, 180, 10);
    vignette(g, 0, 0, 180, 192, 0.45 + dark * 0.3);
  };
}
for (let b = 0; b < 5; b++) def("bg_floor_" + b, 180, 192, floor(b), 0);
def("bg_forest", 180, 128, forest(0), 0);
export const bandOfRound = (round, rounds = 8) => (round >= rounds ? 4 : [0, 0, 1, 1, 2, 2, 3, 3][Math.max(0, Math.min(7, round - 1))]);

// --- the cloth every menu page sits on ------------------------------------------------
// (scene_page, the page every menu sits on, is the night garden: garden.js)

// --- the title page: a dark treeline; the eyes and Red are drawn live on top ------------
def("scene_title", 180, 320, (g) => {
  fabric(g, 0, 0, 180, 320, mix("night_1", BLACK(), 0.6), "linen");
  const hz = g.createLinearGradient(0, 60, 0, 230);
  hz.addColorStop(0, rgba("light_1", 0)); hz.addColorStop(1, rgba("light_1", 0.2));
  g.fillStyle = hz; g.fillRect(0, 60, 180, 170);
  const r = rng(5);
  for (let i = 0; i < 26; i++) cross(g, 4 + r() * 172, 4 + r() * 70, 0.45 + r() * 0.55, r() < 0.7 ? "light_1" : "light_0", { flat: true });
  glow(g, 152, 102, 26, "light_0", 0.16);
  paper(g, ell(152, 102, 9, 9), "light_0", { lift: 0.3, blur: 1.6, tone: 0.2 });
  paper(g, ell(155.8, 99.6, 7.8, 7.8), "night_1", { shadow: false, tone: 0, kind: "linen" });
  pines(g, 150, mix("night_1", "forest_0", 0.4), 11, 16, 40);
  pines(g, 172, mix("night_1", "forest_0", 0.8), 12, 22, 56);
  // (the Wolf, a darker shape between the trees, and his eyes are drawn live on top: screens.js)
  for (const [x, w, s] of [[-4, 20, 1], [26, 9, 2], [146, 10, 3], [164, 22, 4]]) trunk(g, x, w, mix("forest_0", "night_0", 0.45), s, -6, 250);
  canopy(g, 9, mix("forest_0", "night_0", 0.3), mix("forest_1", "night_0", 0.35));
  // the hill and the long path
  paper(g, smooth([[-10, 232], [40, 214], [90, 208], [140, 214], [190, 230], [190, 330], [-10, 330]], true, 8), mix("forest_0", "night_0", 0.3), { lift: -1, blur: 3, tone: 0.2 });
  const path = smooth([[86, 210], [94, 210], [100, 232], [92, 258], [112, 292], [130, 326], [52, 326], [72, 292], [70, 258], [82, 232]], true, 6);
  paper(g, path, mix("folk_3", "night_0", 0.3), { lift: 0.3, blur: 1.2, tone: 0.2 });
  stitch(g, smooth([[85, 212], [80, 232], [68, 258], [70, 292], [54, 322]], false), { color: "folk_3", closed: false, len: 2, gap: 1.5, width: 0.45 });
  stitch(g, smooth([[95, 212], [102, 232], [94, 258], [114, 292], [128, 322]], false), { color: "folk_3", closed: false, len: 2, gap: 1.5, width: 0.45 });
  paper(g, [[-6, 262], ...zig([-6, 260], [60, 276], 12, -8, rng(3)), [60, 330], [-6, 330]], mix("forest_1", "night_0", 0.45), { lift: -0.6, blur: 2 });
  paper(g, [[124, 278], ...zig([124, 276], [186, 258], 12, -8, rng(4)), [186, 330], [124, 330]], mix("forest_1", "night_0", 0.45), { lift: -0.6, blur: 2 });
  // the night garden: roses hang from the canopy and crowd the foot of the page, the path stays open
  thicket(g, -6, -6, 192, 30, { seed: 31, keep: (x, y) => Math.max(0, 1 - y / 20), leaves: 3.4, roses: 0.7, extras: 0, canes: 3 });
  thicket(g, -6, 226, 192, 100, { seed: 32, keep: (x, y) => (Math.abs(x - 90) > 30 + (y - 226) * 0.12 ? Math.min(1, (y - 226) / 22 + (Math.abs(x - 90) > 66 ? 0.5 : 0)) : 0), leaves: 3.4, roses: 0.6, extras: 0.3, canes: 5 });
  vignette(g, 0, 0, 180, 320, 0.6);
}, 0);

// --- victory: morning at Grandmother's cottage (Red is drawn live at the door) -------------
def("scene_victory", 180, 150, (g) => {
  fabric(g, 0, 0, 180, 150, mix("night_1", "light_1", 0.3), "linen");
  const hz = g.createLinearGradient(0, 20, 0, 120);
  hz.addColorStop(0, rgba("light_0", 0)); hz.addColorStop(1, rgba("light_0", 0.4));
  g.fillStyle = hz; g.fillRect(0, 20, 180, 100);
  pines(g, 92, mix("night_1", "forest_1", 0.55), 21, 12, 32);
  paper(g, smooth([[-10, 112], [50, 100], [120, 102], [190, 112], [190, 160], [-10, 160]], true, 8), "forest_1", { lift: -0.8, blur: 2.4, tone: 0.16 });
  // the cottage
  paper(g, rr(66, 58, 70, 50, 1), "folk_2", { lift: 1, blur: 2.6, tone: 0.18 });
  paper(g, rr(112, 30, 9, 22, 1), "folk_3", { lift: 0.5, blur: 1.2 });
  paper(g, [[56, 62], [101, 28], [146, 62]], "folk_3", { lift: 1, blur: 2.2, tone: 0.2 });
  stitch(g, [[60, 60.6], [101, 30.6], [142, 60.6]], { color: "folk_1", closed: false, len: 1.8, gap: 1.3, width: 0.5 });
  for (let i = 0; i < 5; i++) hatch(g, [[70 + i * 14, 56, 74 + i * 12, 46]], "folk_2", 0.4);
  for (const x of [74, 114]) { glow(g, x + 7, 76, 16, "wolf_eye_0", 0.45); paper(g, rr(x, 68, 14, 15, 1), "wolf_eye_1", { lift: 0.2, blur: 0.6, jitter: 0.08 }); hatch(g, [[x + 7, 68, x + 7, 83], [x, 75.5, x + 14, 75.5]], "folk_3", 0.6); }
  paper(g, smooth([[94, 108], [94, 84], [101, 79], [108, 84], [108, 108]]), "folk_3", { lift: 0.3, blur: 0.8, tone: 0.2 }); knot(g, 105.4, 96, 0.8, "wolf_eye_0");
  stitch(g, smooth([[116.5, 28], [114, 20], [119, 12], [115, 4]], false), { color: "light_0", closed: false, len: 1.6, gap: 1.2, width: 0.5 });
  const path = smooth([[95, 108], [107, 108], [118, 128], [134, 156], [60, 156], [82, 128]]);
  paper(g, path, "folk_1", { lift: 0.3, blur: 1, tone: 0.2 });
  const r = rng(8);
  for (let i = 0; i < 22; i++) { const x = r() < 0.5 ? 4 + r() * 70 : 124 + r() * 52, y = 112 + r() * 34; hatch(g, [[x, y, x, y - 3]], "forest_2", 0.36); knot(g, x, y - 3.6, 0.7, i % 3 ? "light_0" : "folk_0"); }
  vignette(g, 0, 0, 180, 150, 0.3);
}, 0);
void satin; void tex; void rect;
