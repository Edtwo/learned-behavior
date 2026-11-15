// Card art (32x24): one small paper-and-thread picture per card, 36 in all. The id is card_art_<engine card id>.
// card_art_attack / _defend / _heal / _setup / _ritual are the fall-backs for any card without its own picture.
import { def } from "../../sprites.js";
import { paper, felt, satin, stitch, backstitch, hatch, knot, cross, glow, fabric, vignette, smooth, ell, zig, rr, turn, move, flipX, rng, shade, rgba } from "../../craft.js";

const P1 = { lift: 0.4, blur: 0.9 };
const T = (pts, x, y, a = 0, s = 1) => turn(pts, 0, 0, a, s).map(([px, py]) => [px + x, py + y]);

// the little stage every picture sits on: a cloth backdrop, sometimes with a strip of ground
function stage(g, color = "night_1", ground = null, kind = "linen") {
  fabric(g, 0, 0, 32, 24, color, kind);
  if (ground) paper(g, [[-2, 19 + (ground.y || 0)], [10, 18 + (ground.y || 0)], [22, 19.4 + (ground.y || 0)], [34, 18.4 + (ground.y || 0)], [34, 26], [-2, 26]], ground.c || "forest_0", { lift: 0.3, blur: 1, tone: 0.2 });
  vignette(g, 0, 0, 32, 24, 0.45);
}
const leaf = (g, x, y, len, a, c = "forest_2") => satin(g, T(smooth([[0, 0], [len * 0.5, -len * 0.3], [len, 0], [len * 0.5, len * 0.3]]), x, y, a), c, { angle: a + 0.5, spacing: 0.38, shadow: false, outline: false });
const stars = (g, list, c = "light_0") => { for (const [x, y, s] of list) cross(g, x, y, s || 0.6, c); };
const swish = (g, pts, c = "light_0") => stitch(g, smooth(pts, false), { color: c, closed: false, len: 1.1, gap: 1, width: 0.34 });
function axe(g, x, y, a = 0, s = 1) {
  paper(g, T(rr(-0.8, -9, 1.6, 18, 0.6), x, y, a, s), "folk_2", P1);
  paper(g, T(smooth([[-0.6, -9], [3, -10.4], [6.4, -8.6], [6.8, -3.6], [3.2, -4.6], [-0.6, -3.8]]), x, y, a, s), "wolf_2", { ...P1, tone: 0.3 });
  hatch(g, [T([[5.9, -8], [6.1, -4.2]], x, y, a, s).flat()], "light_0", 0.36);
}
function hood(g, x, y, s = 1, c = "red_1", dark = "red_0") {
  paper(g, T(smooth([[0, -6], [4.6, -4], [5.6, 1], [7.4, 6.4], [0, 7.6], [-7.4, 6.4], [-5.6, 1], [-4.6, -4]]), x, y, 0, s), c, { ...P1, tone: 0.2 });
  paper(g, T(ell(0, -0.6, 3.1, 3.6), x, y, 0, s), "night_0", { shadow: false, jitter: 0.06 });
  stitch(g, T(ell(0, -0.6, 3.9, 4.4), x, y, 0, s), { color: shade(c, 0.35), len: 0.9, gap: 0.8, width: 0.28 });
  void dark;
}
function basket(g, x, y, s = 1, a = 0) {
  backstitch(g, T(smooth([[-4.6, -1], [-3, -5.6], [0, -6.8], [3, -5.6], [4.6, -1]], false), x, y, a, s), "folk_3", 0.55);
  paper(g, T(smooth([[-5.4, -1.4], [5.4, -1.4], [4.4, 4.2], [0, 5], [-4.4, 4.2]]), x, y, a, s), "folk_2", { ...P1, tone: 0.25 });
  const w = []; for (let i = 0; i < 5; i++) w.push(T([[-3.8 + i * 1.9, -0.6], [-3.3 + i * 1.65, 4]], x, y, a, s).flat());
  hatch(g, w, "folk_3", 0.3); hatch(g, [T([[-5, 0.6], [5, 0.6]], x, y, a, s).flat(), T([[-4.6, 2.6], [4.6, 2.6]], x, y, a, s).flat()], "folk_1", 0.3);
}
function bottle(g, x, y, c, s = 1, cork = "folk_2") {
  paper(g, T(rr(-1, -8, 2, 3, 0.4), x, y, 0, s), cork, P1);
  felt(g, T(smooth([[-1.4, -5.6], [1.4, -5.6], [1.6, -3], [3.6, -0.6], [3.6, 5.4], [-3.6, 5.4], [-3.6, -0.6], [-1.6, -3]]), x, y, 0, s), c, { ...P1, tone: 0.25 });
  hatch(g, [T([[-2.2, 0], [-2.2, 4]], x, y, 0, s).flat()], shade(c, 0.5), 0.36);
}
function knife(g, x, y, a = 0, s = 1) {
  paper(g, T(smooth([[0, -0.9], [8, -1.1], [11, 0.4], [8, 1.1], [0, 0.9]]), x, y, a, s), "light_0", { ...P1, tone: 0.3 });
  paper(g, T(rr(-6, -1.2, 6.4, 2.4, 1), x, y, a, s), "folk_3", P1);
  knot(g, ...T([[-4.4, 0]], x, y, a, s)[0], 0.4, "folk_1"); knot(g, ...T([[-1.8, 0]], x, y, a, s)[0], 0.4, "folk_1");
}
function trunk(g, x, w, c = "forest_0", top = -2, bot = 26) {
  paper(g, [[x, top], [x + w, top], [x + w + 0.6, bot], [x - 0.6, bot]], c, { lift: 0.5, blur: 1.2, tone: 0.1 });
  hatch(g, [[x + w * 0.3, 4, x + w * 0.3, 8], [x + w * 0.65, 12, x + w * 0.65, 17]], shade(c, 0.25), 0.3);
}
function wolfEyes(g, x, y, s = 1, tilt = 0) {
  glow(g, x, y, 6 * s, "wolf_eye_0", 0.3);
  for (const k of [-1, 1]) {
    const e = turn(ell(x + k * 2.6 * s, y, 1.8 * s, 1.1 * s, k * -0.3, 12), x, y, tilt);
    satin(g, e, "wolf_eye_0", { angle: 1.2, spacing: 0.32, shadow: false, outline: false });
  }
}
function paw(g, x, y, s = 1, a = 0, c = "wolf_0") {
  felt(g, T(ell(0, 1, 1.7, 1.4), x, y, a, s), c, { shadow: false });
  for (const [dx, dy] of [[-1.8, -1], [-0.6, -1.9], [0.7, -1.9], [1.9, -1]]) felt(g, T(ell(dx, dy, 0.6, 0.75), x, y, a, s), c, { shadow: false });
}
function herbBundle(g, x, y, a = 0, c = "forest_2") {
  for (const da of [-0.4, -0.15, 0.1, 0.35]) { backstitch(g, T([[0, 4], [da * 6, -5]], x, y, a), "forest_1", 0.36); leaf(g, ...T([[da * 6, -5]], x, y, a)[0], 3.4, a - 1.57 + da, c); leaf(g, ...T([[da * 3, -1]], x, y, a)[0], 2.6, a - 1.2 + da * 2, c); }
  backstitch(g, T([[-1.2, 2], [1.2, 2.6]], x, y, a), "folk_0", 0.6);
}
function smoke(g, x, y, c = "light_1") {
  swish(g, [[x, y], [x - 2, y - 3], [x + 1.6, y - 6], [x - 1, y - 9], [x + 1.4, y - 12]], c);
}
function tree(g, x, y, s = 1, c = "forest_1") {
  paper(g, T([[-1.2, 0], [1.2, 0], [0.9, -6], [-0.9, -6]], x, y, 0, s), "folk_3", P1);
  felt(g, T(smooth([[0, -15], [4.6, -12.6], [6.4, -8], [4, -4.6], [0, -4], [-4, -4.6], [-6.4, -8], [-4.6, -12.6]]), x, y, 0, s), c, { ...P1, tone: 0.2 });
}

// ============================ shared ============================
def("card_art_flicker", 32, 24, (g) => {              // Hazel Switch
  stage(g, "forest_0");
  swish(g, [[6, 5], [14, 4], [22, 8]]); swish(g, [[5, 9], [12, 8], [18, 11]], "wolf_1");
  paper(g, T(smooth([[-12, 0.9], [0, 0.5], [12, 0.2], [12, -0.2], [0, -0.5], [-12, -0.9]]), 16.5, 13, -0.62), "folk_2", P1);
  leaf(g, 22, 7.4, 4, -1.9); leaf(g, 19.6, 10, 3.4, 0.5); knot(g, 13.4, 15.2, 0.5, "folk_3");
});
def("card_art_hold_fast", 32, 24, (g) => {            // Pull the Hood Tight
  stage(g, "night_1");
  hood(g, 16, 11.6, 1.45);
  backstitch(g, [[13.4, 15.6], [11, 20.4]], "folk_0", 0.42); backstitch(g, [[18.6, 15.6], [21, 20.4]], "folk_0", 0.42);
  knot(g, 11, 20.8, 0.7, "folk_0"); knot(g, 21, 20.8, 0.7, "folk_0");
  knot(g, 14.6, 10.6, 0.5, "folk_0"); knot(g, 17.4, 10.6, 0.5, "folk_0");
});
def("card_art_echoing_blow", 32, 24, (g) => {         // Pebble Toss
  stage(g, "night_1", { c: "forest_0" });
  swish(g, [[4, 17], [10, 7], [18, 4.4], [26, 8.6]]);
  for (const [x, y, r, c] of [[26.6, 9.4, 2.3, "wolf_2"], [17.6, 4.8, 1.8, "wolf_1"], [9.4, 8.4, 1.4, "wolf_1"]]) { felt(g, ell(x, y, r, r * 0.82, 0.4), c, { ...P1, tone: 0.3 }); hatch(g, [[x - r * 0.4, y - r * 0.3, x + r * 0.2, y - r * 0.5]], "light_0", 0.28); }
});
def("card_art_mend", 32, 24, (g) => {                 // Honey Cake
  stage(g, "folk_3", null, "grain");
  felt(g, ell(16, 17.6, 11, 3.2), "folk_0", { ...P1, tone: 0.2 });
  paper(g, [[8, 16.6], [20, 8], [25, 16.6]], "folk_1", { ...P1, tone: 0.2 });
  paper(g, [[8, 16.6], [25, 16.6], [25, 19], [8, 19]], "folk_2", { lift: 0.2, blur: 0.5 });
  satin(g, smooth([[9.4, 16.2], [20, 8.6], [24, 15.6], [22.6, 18.4], [21, 16.4], [18.6, 16.6], [17.4, 19.2], [15.6, 16.6], [12, 16.8], [11, 18]]), "wolf_eye_0", { angle: 0.6, spacing: 0.4, sheen: 0.5 });
  stars(g, [[6, 6, 0.6], [27, 5.4, 0.5]], "wolf_eye_1");
});
def("card_art_sharp_recall", 32, 24, (g) => {         // Hatpin Lunge
  stage(g, "night_1");
  swish(g, [[3, 20], [10, 16]], "wolf_1"); swish(g, [[5, 22.4], [13, 18.6]], "wolf_1");
  paper(g, T([[-12, 0.35], [10, 0.1], [12.6, 0], [10, -0.1], [-12, -0.35]], 16, 12, -0.5), "light_0", { ...P1, jitter: 0.03 });
  knot(g, 5.4, 17.8, 1.7, "light_0"); knot(g, 4.9, 17.2, 0.5, "light_0");
  cross(g, 27.6, 5.6, 1.5, "wolf_eye_1"); cross(g, 27.6, 5.6, 0.9, "light_0", { rot: 0.785 });
});
def("card_art_steady_breath", 32, 24, (g) => {        // Catch Your Breath
  stage(g, "night_1");
  const sp = []; for (let i = 0; i < 26; i++) { const a = i * 0.42, r = 1 + i * 0.3; sp.push([15 + Math.cos(a) * r, 12.4 + Math.sin(a) * r * 0.8]); }
  stitch(g, smooth(sp, false, 3), { color: "light_0", closed: false, len: 1.3, gap: 0.9, width: 0.42 });
  leaf(g, 24.4, 6.8, 3.6, 0.6); leaf(g, 5, 17.6, 3, -0.3, "forest_1"); knot(g, 15, 12.4, 0.6, "wolf_eye_1");
});
def("card_art_shield_bash", 32, 24, (g) => {          // Basket Swing
  stage(g, "forest_0");
  swish(g, [[5, 19], [8, 9], [17, 4.4]]); swish(g, [[8.6, 20.6], [11.4, 12], [18, 8]], "wolf_1");
  basket(g, 20.4, 13.4, 1.35, 0.5);
  stars(g, [[28.6, 5, 0.9], [26, 20.4, 0.6]], "wolf_eye_1");
});
def("card_art_weak_point", 32, 24, (g) => {           // Find the Old Scar
  stage(g, "wolf_0", null, "felt");
  paper(g, smooth([[4, 4], [28, 3], [29.6, 20], [3, 21]]), "wolf_1", { ...P1, tone: 0.2, kind: "felt" });
  backstitch(g, [[8, 7], [24, 17.6]], "light_1", 0.6);
  for (let i = 0; i < 5; i++) { const x = 10 + i * 3.2, y = 8.3 + i * 2.1; hatch(g, [[x - 1.2, y + 1.4, x + 1.4, y - 1.2]], "light_1", 0.44); }
  stitch(g, ell(16.4, 12.4, 6.4, 6.4), { color: "damage", len: 1.3, gap: 1.1, width: 0.42 });
  cross(g, 16.4, 12.4, 1.1, "damage");
});
def("card_art_dull_the_blade", 32, 24, (g) => {       // Pepper in Its Eyes
  stage(g, "night_1");
  wolfEyes(g, 22.6, 8.4, 1.25, 0.1);
  felt(g, smooth([[4, 14], [9, 12.6], [11.4, 17], [9.6, 21.4], [4, 21.4], [2.4, 17]]), "folk_2", { ...P1, tone: 0.2 });
  backstitch(g, [[4.6, 14.2], [9, 13.4]], "folk_0", 0.45);
  const r = rng(12); for (let i = 0; i < 16; i++) { const t = r(); knot(g, 10 + t * 12 + (r() - 0.5) * 3, 14 - t * 6 + (r() - 0.5) * 4, 0.28 + r() * 0.2, i % 3 ? "folk_3" : "damage"); }
});
def("card_art_clean_slate", 32, 24, (g) => {          // Shake It Off
  stage(g, "night_1");
  paper(g, smooth([[9, 5], [16, 3.4], [23, 5], [26.4, 12], [24, 19.6], [20, 17.6], [16, 20.6], [12, 17.6], [8, 19.6], [5.6, 12]]), "red_1", { ...P1, tone: 0.2 });
  satin(g, smooth([[11, 6.6], [15, 5.2], [13.4, 12], [10.4, 16]]), "red_2", { angle: 1.2, spacing: 0.4, shadow: false, outline: false });
  for (const [x, y, c] of [[3.4, 6, "poison"], [28.6, 5, "poison"], [2.6, 15, "light_1"], [29.4, 16.4, "damage"], [6, 22, "light_1"], [26, 21.6, "poison"]]) satin(g, smooth([[x, y - 1.4], [x + 1, y + 0.4], [x, y + 1.3], [x - 1, y + 0.4]]), c, { angle: 1.2, spacing: 0.3, shadow: false });
  swish(g, [[3.6, 10], [5.4, 11.4], [3.8, 12.8]], "wolf_2"); swish(g, [[28.4, 10], [26.6, 11.4], [28.2, 12.8]], "wolf_2");
});
def("card_art_last_light", 32, 24, (g) => {           // Grandmother's Wine
  stage(g, "folk_3", null, "grain");
  glow(g, 12, 12, 11, "wolf_eye_0", 0.22);
  bottle(g, 12, 13.6, "red_0", 1.25);
  paper(g, rr(9.4, 13, 5.2, 3.6, 0.5), "folk_0", { lift: 0.2, blur: 0.4 }); hatch(g, [[10.4, 14.2, 13.6, 14.2], [10.4, 15.4, 12.6, 15.4]], "folk_3", 0.26);
  felt(g, smooth([[20, 12.6], [27, 12.6], [26, 17], [23.5, 18], [21, 17]]), "light_1", { ...P1, tone: 0.3 });
  paper(g, [[20.6, 13.4], [26.4, 13.4], [25.8, 15.2], [21.2, 15.2]], "red_1", { shadow: false, jitter: 0.05 });
  paper(g, rr(22.9, 17.6, 1.2, 2.8, 0.3), "light_1", { shadow: false }); felt(g, ell(23.5, 20.6, 2.6, 0.8), "light_1", P1);
});
def("card_art_kindled_will", 32, 24, (g) => {         // Red's Resolve
  stage(g, "night_0");
  glow(g, 16, 13, 13, "red_1", 0.4);
  hood(g, 16, 13.6, 1.3);
  satin(g, smooth([[16, 9.6], [17.6, 12.4], [16, 15.2], [14.4, 12.4]]), "wolf_eye_0", { angle: 1.4, spacing: 0.34, shadow: false });
  stars(g, [[6, 6, 0.9], [26.6, 5.4, 0.8], [4.6, 15, 0.6], [28, 14.6, 0.6], [9, 2.8, 0.5], [23, 2.6, 0.5]], "wolf_eye_1");
});
// ============================ Way of the Axe ============================
def("card_art_rampart", 32, 24, (g) => {              // Woodpile Wall
  stage(g, "night_1", { c: "forest_0", y: 2 });
  const logs = [[6, 17.4], [12.6, 17.4], [19.2, 17.4], [25.8, 17.4], [9.3, 11.8], [15.9, 11.8], [22.5, 11.8], [12.6, 6.2], [19.2, 6.2]];
  logs.forEach(([x, y], i) => { felt(g, ell(x, y, 3.3, 3.1), i % 2 ? "folk_2" : "folk_3", { ...P1, tone: 0.2 }); paper(g, ell(x, y, 2.3, 2.1), "folk_1", { shadow: false, jitter: 0.06 }); stitch(g, ell(x, y, 1.2, 1.1), { color: "folk_2", len: 0.6, gap: 0.5, width: 0.24, flat: true }); });
});
def("card_art_answer_in_kind", 32, 24, (g) => {       // Answer the Axe
  stage(g, "forest_0");
  swish(g, [[7, 4], [15, 3], [24, 7.6]]);
  axe(g, 15, 13, 0.7, 1.15);
  stars(g, [[26.6, 10.6, 1], [5, 18, 0.6]], "wolf_eye_1");
});
def("card_art_stand_unbroken", 32, 24, (g) => {       // Rooted Like Oak
  stage(g, "night_1", { c: "forest_0", y: -1 });
  for (const [dx, dy] of [[-7, 4.6], [-3.4, 5.6], [3.4, 5.6], [7, 4.6]]) backstitch(g, smooth([[16, 16.6], [16 + dx * 0.5, 18.4], [16 + dx, 17 + dy]], false), "folk_2", 0.5);
  paper(g, [[13.6, 18], [18.4, 18], [17.6, 9], [14.4, 9]], "folk_3", { ...P1, tone: 0.2 });
  felt(g, smooth([[16, 1.4], [22.6, 2.6], [26, 7], [23, 11.6], [16, 12.4], [9, 11.6], [6, 7], [9.4, 2.6]]), "forest_1", { ...P1, tone: 0.2 });
  for (const [x, y] of [[11, 6], [16, 4.6], [21, 6.4], [13.6, 9.4], [19, 9.6]]) leaf(g, x, y, 2.6, -0.5 + x * 0.1, "forest_2");
});
def("card_art_bulwark_slam", 32, 24, (g) => {         // Timber!
  stage(g, "night_1", { c: "forest_0", y: 1 });
  paper(g, rr(3.6, 15.6, 5.4, 5, 0.6), "folk_3", P1); paper(g, ell(6.3, 15.6, 2.7, 1), "folk_1", { shadow: false, jitter: 0.05 });
  swish(g, [[13, 3.4], [20, 4.4], [26, 8.6]]); swish(g, [[11, 6.4], [17, 7], [22, 10]], "wolf_1");
  paper(g, T(rr(-2.2, -15, 4.4, 17, 0.8), 10.6, 16.4, 1.02), "folk_2", { ...P1, tone: 0.2 });
  felt(g, T(smooth([[0, -24], [5, -21.6], [6, -17], [3.6, -14.4], [-3.6, -14.4], [-6, -17], [-5, -21.6]]), 10.6, 16.4, 1.02), "forest_1", { ...P1, tone: 0.2 });
  stars(g, [[28.6, 17, 0.9], [25, 20.6, 0.6]], "light_0");
});
def("card_art_thornwall", 32, 24, (g) => {            // Bramble Hedge
  stage(g, "night_1");
  const r = rng(21);
  for (let v = 0; v < 4; v++) {
    const pts = []; for (let i = 0; i <= 6; i++) pts.push([-1 + i * 5.7, 6 + v * 4.4 + Math.sin(i * 1.4 + v * 2) * 3.4]);
    const sm = smooth(pts, false, 5);
    backstitch(g, sm, v % 2 ? "forest_1" : "forest_2", 0.6);
    for (let i = 4; i < sm.length - 2; i += 5) { const [x, y] = sm[i], d = r() < 0.5 ? -1 : 1; paper(g, [[x - 0.6, y], [x + 0.6, y], [x + d * 0.4, y + d * 2.1]], "folk_0", { shadow: false, jitter: 0.03, tone: 0 }); }
  }
  for (const [x, y] of [[7, 8], [22, 6.4], [14.6, 15.6], [26, 17], [5, 18.6]]) knot(g, x, y, 0.9, "red_0");
});
def("card_art_reprisal", 32, 24, (g) => {             // Settle the Score
  stage(g, "folk_3", null, "grain");
  paper(g, smooth([[3, 3.4], [29, 2.6], [29.6, 20.6], [2.6, 21]]), "folk_2", { ...P1, tone: 0.2 });
  for (let i = 0; i < 4; i++) hatch(g, [[8 + i * 3.6, 6.4, 7.4 + i * 3.6, 17.4]], "folk_0", 0.62);
  hatch(g, [[5, 14.6, 21.4, 8.6]], "damage", 0.62);
  hatch(g, [[25, 6.4, 24.6, 17.4]], "folk_0", 0.62);
});
def("card_art_iron_memory", 32, 24, (g) => {          // Father's Lessons
  stage(g, "folk_3", null, "grain");
  hatch(g, [[4, 5, 28, 5]], "folk_2", 0.7); knot(g, 12, 5, 0.8, "wolf_1"); knot(g, 21, 5, 0.8, "wolf_1");
  axe(g, 12, 14.4, 0, 0.95);
  paper(g, T(rr(-1.4, -6, 2.8, 12, 0.6), 22.4, 14, 0.12), "wolf_1", { ...P1, tone: 0.3 });            // the whetstone
  satin(g, smooth([[22.2, 4.4], [24, 3], [25.4, 4.6], [22.2, 8.6], [19, 4.6], [20.4, 3]]), "red_1", { angle: 0.7, spacing: 0.34 });
});
def("card_art_unyielding", 32, 24, (g) => {           // Heartwood
  stage(g, "forest_0");
  felt(g, ell(16, 12, 10.6, 9.4), "folk_3", { ...P1, tone: 0.2 });
  paper(g, ell(16, 12, 9, 7.9), "folk_1", { shadow: false, jitter: 0.1 });
  for (const r of [7.2, 5.4]) stitch(g, ell(16, 12, r, r * 0.88), { color: "folk_2", len: 1.2, gap: 0.9, width: 0.32, flat: true });
  glow(g, 16, 12, 6, "wolf_eye_0", 0.4);
  satin(g, smooth([[16, 10.4], [17.6, 8.6], [19.8, 9.4], [20.2, 11.8], [16, 16.2], [11.8, 11.8], [12.2, 9.4], [14.4, 8.6]]), "wolf_eye_0", { angle: 0.7, spacing: 0.36 });
});
// ============================ Way of the Basket ============================
def("card_art_seep", 32, 24, (g) => {                 // Nightshade Drops
  stage(g, "night_1");
  bottle(g, 10.6, 13.6, "forest_1", 1.15, "folk_2");
  for (const [x, y, s] of [[20, 7.4, 1], [24, 13, 0.8], [20.6, 18.4, 0.65]]) satin(g, smooth([[x, y - 2.2 * s], [x + 1.6 * s, y + 0.6 * s], [x, y + 2 * s], [x - 1.6 * s, y + 0.6 * s]]), "poison", { angle: 1.2, spacing: 0.34 });
  backstitch(g, smooth([[27, 3], [26, 6], [28, 9]], false), "forest_2", 0.36); knot(g, 28.2, 10.2, 1.2, "night_0"); knot(g, 25.6, 7.4, 1, "night_0");
});
def("card_art_hex_bolt", 32, 24, (g) => {             // Thorn Dart
  stage(g, "forest_0");
  swish(g, [[3, 18.6], [9, 15.4]], "wolf_2"); swish(g, [[4, 21.6], [11, 17.6]], "wolf_1");
  paper(g, T([[-9, 0.6], [5, 0.9], [11, 0], [5, -0.9], [-9, -0.6]], 16, 12, -0.5), "folk_2", { ...P1, jitter: 0.05 });
  satin(g, T([[5, 1], [11.6, 0], [5, -1]], 16, 12, -0.5), "poison", { angle: 0.4, spacing: 0.3 });
  leaf(g, 8.4, 16.6, 3.6, 2.2, "forest_2"); leaf(g, 8.4, 16.2, 3.6, 3.5, "forest_2");
  knot(g, 28, 5.6, 0.6, "poison"); knot(g, 26, 3.6, 0.4, "poison");
});
def("card_art_wither_hex", 32, 24, (g) => {           // Drowsy Poppy
  stage(g, "night_1");
  backstitch(g, smooth([[13, 23], [14.6, 15], [13.6, 9]], false), "forest_2", 0.6);
  felt(g, ell(13.6, 7.4, 3.6, 3.9), "folk_2", { ...P1, tone: 0.25 });
  paper(g, [[10.4, 4.4], ...zig([10.6, 4], [16.6, 4], 4, -1.5), [16.8, 4.4]], "folk_3", { lift: 0.2, blur: 0.4, jitter: 0.04 });
  hatch(g, [[12.4, 5.6, 12.2, 9.6], [14.8, 5.6, 15, 9.6]], "folk_3", 0.28);
  leaf(g, 14.4, 17, 4.4, -0.4, "forest_1");
  for (const [x, y, s] of [[20.6, 12, 0.8], [23.6, 8.6, 1.05], [27, 4.6, 1.3]]) hatch(g, [[x - s, y - s, x + s, y - s], [x + s, y - s, x - s, y + s], [x - s, y + s, x + s, y + s]], "light_1", 0.36);
});
def("card_art_festering_mark", 32, 24, (g) => {       // Nettle Rash
  stage(g, "forest_0");
  backstitch(g, [[16, 23], [16, 5]], "forest_1", 0.6);
  for (const [y, s] of [[18, 1.1], [13, 0.95], [8.4, 0.75]]) for (const k of [-1, 1]) {
    const lf = [[0, 0], ...zig([0.4, -0.4], [8 * s, -3.4 * s], 4, -1.2 * k * s), [8.6 * s, -3.6 * s], ...zig([8 * s, -3], [0.4, 0.6], 4, -1.2 * k * s)];
    paper(g, (k < 0 ? lf.map(([x, y2]) => [-x, y2]) : lf).map(([x, y2]) => [x + 16, y2 + y]), "forest_2", { ...P1, jitter: 0.05, tone: 0.2 });
  }
  for (const [x, y] of [[5, 5], [7.4, 8], [4, 9.6], [26.6, 17], [28.4, 13.6], [25, 20.6]]) knot(g, x, y, 0.6, "damage");
});
def("card_art_bloom_of_rot", 32, 24, (g) => {         // Let It Steep
  stage(g, "folk_3", null, "grain");
  smoke(g, 13, 9.6, "poison"); smoke(g, 18.6, 10, "light_1");
  felt(g, ell(16, 20.4, 10, 2), "folk_0", P1);
  felt(g, smooth([[8, 11], [24, 11], [22.6, 17.4], [19, 20], [13, 20], [9.4, 17.4]]), "light_0", { ...P1, tone: 0.3 });
  paper(g, ell(16, 11.4, 7.2, 1.5), "forest_2", { shadow: false, jitter: 0.05 });
  backstitch(g, smooth([[24, 12.4], [27.6, 13], [27.4, 16], [23.4, 16.6]], false), "light_0", 0.6);
  hatch(g, [[11, 14, 12, 17.4]], "light_1", 0.3); stitch(g, [[10.4, 13], [21.6, 13]], { color: "block", closed: false, len: 0.9, gap: 0.8, width: 0.3 });
});
def("card_art_venom_shroud", 32, 24, (g) => {         // Wormwood Smoke
  stage(g, "night_1");
  smoke(g, 12, 11.6, "light_1"); smoke(g, 17, 10.6, "poison"); smoke(g, 21.6, 12, "light_1");
  herbBundle(g, 16, 18, 1.4, "forest_2");
  knot(g, 9.6, 15.4, 0.6, "damage"); glow(g, 9.6, 15.4, 3, "wolf_eye_0", 0.5);
});
def("card_art_crescendo", 32, 24, (g) => {            // Bitter Harvest
  stage(g, "forest_0");
  herbBundle(g, 9.6, 14, -0.2, "poison");
  paper(g, T(rr(-0.8, 0, 1.6, 8.4, 0.6), 21, 12.6, 0.3), "folk_2", P1);
  paper(g, smooth([[19.4, 13.4], [16.4, 8], [18.6, 3.4], [24, 2.4], [28.6, 5.6], [24.4, 5], [20.6, 6.6], [19.6, 9.6], [21.4, 13]]), "light_0", { ...P1, tone: 0.3 });
  stars(g, [[28, 16.6, 0.8], [5, 4.6, 0.6]], "wolf_eye_1");
});
def("card_art_eclipse", 32, 24, (g) => {              // Wolfsbane Brew
  stage(g, "night_0");
  glow(g, 16, 16, 12, "block", 0.25);
  felt(g, smooth([[7, 11], [25, 11], [26, 16], [22.6, 21.4], [9.4, 21.4], [6, 16]]), "wolf_0", { ...P1, tone: 0.25 });
  paper(g, ell(16, 11.4, 8.4, 1.7), "block", { shadow: false, jitter: 0.05 });
  for (const [x, y, r] of [[12, 8.4, 1], [19, 6.4, 1.3], [15.6, 3.6, 0.8]]) stitch(g, ell(x, y, r, r), { color: "block", len: 0.6, gap: 0.5, width: 0.26 });
  backstitch(g, smooth([[27.4, 22], [26.6, 12], [28, 4.6]], false), "forest_2", 0.4);
  for (const y of [5, 8.4, 11.6]) satin(g, smooth([[28, y - 1.6], [29.8, y], [29, y + 1.6], [27, y + 1.4], [26.6, y - 0.4]]), "block", { angle: 0.8, spacing: 0.3, shadow: false });
});
// ============================ Way of the Stray ============================
def("card_art_quick_cut", 32, 24, (g) => {            // Pocket Knife
  stage(g, "night_1");
  swish(g, [[5, 5.4], [12, 4], [19, 6]], "wolf_2");
  knife(g, 13.6, 14.6, -0.42, 1.2);
  cross(g, 27, 7, 1.1, "light_0");
});
def("card_art_feint", 32, 24, (g) => {                // Read the Tracks
  stage(g, "forest_0", null, "felt");
  paper(g, smooth([[-2, 22], [8, 14], [20, 12], [34, 4], [34, 11], [22, 18], [10, 20], [-2, 27]]), "folk_3", { lift: 0.3, blur: 0.8, tone: 0.15 });
  for (const [x, y, a, s] of [[5.6, 19.4, 0.9, 0.9], [11.6, 15.2, 1.1, 0.85], [18, 13.8, 0.9, 0.8], [24, 10.4, 1.1, 0.72], [29, 7.2, 0.9, 0.62]]) paw(g, x, y, s, a, "night_0");
  stitch(g, ell(24, 10.4, 4.2, 4.2), { color: "pounce", len: 1, gap: 0.9, width: 0.34 });
});
def("card_art_slip_away", 32, 24, (g) => {            // Duck the Branches
  stage(g, "night_1", { c: "forest_0", y: 2 });
  hood(g, 12, 17.6, 0.95);
  paper(g, T(smooth([[-16, 1.4], [0, 1], [16, 0.3], [16, -0.3], [0, -1], [-16, -1.4]]), 17, 8, 0.12), "folk_3", { ...P1, tone: 0.2 });
  for (const [x, y, a] of [[10, 6.6, -1.9], [17, 9.6, 1.3], [24, 7.4, -1.6], [28, 10.4, 1.2]]) leaf(g, x, y, 3.4, a, "forest_2");
  swish(g, [[18, 14.6], [22, 16], [25, 19]], "wolf_2");
});
def("card_art_obscure", 32, 24, (g) => {              // Fog in the Hollow
  stage(g, "night_1");
  trunk(g, 4, 3.4); trunk(g, 14, 4.4, "forest_1"); trunk(g, 25, 3);
  for (const [y, x, w, a] of [[7, -3, 26, 0.5], [12.6, 8, 28, 0.6], [18, -4, 30, 0.7]]) {
    g.save(); g.globalAlpha = a;
    felt(g, smooth([[x, y], [x + w * 0.3, y - 1.6], [x + w * 0.7, y - 0.6], [x + w, y + 0.6], [x + w * 0.7, y + 2.6], [x + w * 0.3, y + 2]]), "light_1", { shadow: 0.2, tone: 0 });
    g.restore();
  }
});
def("card_art_exploit_the_gap", 32, 24, (g) => {      // While It Stumbles
  stage(g, "night_1");
  wolfEyes(g, 11, 9.6, 1.35, 0.5);
  stars(g, [[4.6, 4, 0.8], [17.6, 4.6, 0.6], [8, 17, 0.6]], "pounce");
  stitch(g, smooth([[4, 12], [8, 15.6], [14, 15], [18, 11]], false), { color: "pounce", closed: false, len: 1, gap: 0.9, width: 0.3 });
  knife(g, 21.6, 16.4, -0.7, 0.95);
});
def("card_art_patient_knife", 32, 24, (g) => {        // Whittled Patience
  stage(g, "folk_3", null, "grain");
  paper(g, T(smooth([[-12, 1.6], [6, 1.4], [12, 0], [6, -1.4], [-12, -1.6]]), 15, 15.6, 0.16), "folk_1", { ...P1, tone: 0.2 });
  knife(g, 17, 8.6, 0.5, 0.85);
  for (const [x, y] of [[23, 19.6], [26.6, 17], [20, 21.4]]) { const c = []; for (let i = 0; i < 9; i++) { const a = i * 0.8; c.push([x + Math.cos(a) * (0.4 + i * 0.15), y + Math.sin(a) * (0.4 + i * 0.15)]); } backstitch(g, c, "folk_0", 0.36); }
});
def("card_art_thousand_faces", 32, 24, (g) => {       // Many Hoods
  stage(g, "night_0");
  hood(g, 8.6, 13.4, 0.95, "forest_2"); hood(g, 23.4, 13.4, 0.95, "wolf_1");
  hood(g, 16, 12, 1.2);
  knot(g, 14.8, 11, 0.45, "folk_0"); knot(g, 17.2, 11, 0.45, "folk_0");
  stars(g, [[16, 2.6, 0.8], [4, 4.6, 0.5], [28, 4.6, 0.5]], "pounce");
});
def("card_art_forget", 32, 24, (g) => {               // Scatter the Scent
  stage(g, "night_1");
  swish(g, [[8, 14], [14, 7], [22, 6], [29, 10]], "wolf_2"); swish(g, [[9, 18], [16, 12], [24, 12.6], [30, 16]], "wolf_1");
  felt(g, smooth([[3, 14.6], [7.6, 13.6], [9.6, 17.6], [8, 21.6], [3, 21.6], [1.4, 17.6]]), "light_1", { ...P1, tone: 0.2 });
  const r = rng(31); for (let i = 0; i < 14; i++) { const t = 0.15 + r() * 0.85; knot(g, 9 + t * 20, 15 - Math.sin(t * 3) * 7 + (r() - 0.5) * 5, 0.35 + r() * 0.3, i % 2 ? "pounce" : "light_0"); }
  paw(g, 26, 20, 0.8, 0.4, "wolf_0"); hatch(g, [[24, 18, 28, 22], [28, 18, 24, 22]], "damage", 0.4);
});
// ============================ fall-backs by tag ============================
def("card_art_attack", 32, 24, (g) => { stage(g, "forest_0"); knife(g, 13.6, 14.6, -0.42, 1.2); });
def("card_art_defend", 32, 24, (g) => { stage(g, "night_1"); hood(g, 16, 12, 1.4); });
def("card_art_heal", 32, 24, (g) => { stage(g, "folk_3", null, "grain"); satin(g, smooth([[16, 9], [19, 5.6], [23, 6.6], [24, 11], [16, 20], [8, 11], [9, 6.6], [13, 5.6]]), "heal", { angle: 0.7, spacing: 0.44 }); });
def("card_art_setup", 32, 24, (g) => { stage(g, "night_1"); herbBundle(g, 16, 14, 0, "forest_2"); });
def("card_art_ritual", 32, 24, (g) => { stage(g, "night_0"); glow(g, 16, 12, 11, "pounce", 0.35); cross(g, 16, 12, 5, "pounce"); cross(g, 16, 12, 3.4, "light_0", { rot: 0.785 }); });
void felt; void move; void flipX; void rgba; void tree;
