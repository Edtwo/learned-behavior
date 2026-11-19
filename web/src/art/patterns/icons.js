// Icons: intents (16x16), the Gaze (16x16), statuses and UI (8x8), keepsakes and path choices (16x16).
// One style for all of them: a small felt or paper shape with a few raised stitches.
import { def } from "../../sprites.js";
import { paper, felt, satin, stitch, backstitch, hatch, knot, cross, glow, smooth, ell, zig, rr, turn, rng, shade, text } from "../../craft.js";

const P1 = { lift: 0.4, blur: 0.8 };

// --- what the Wolf intends ------------------------------------------------------
def("intent_attack", 16, 16, (g) => {                 // Claw: three slashes torn through the cloth
  for (let i = 0; i < 3; i++) {
    const x = 3.4 + i * 3.6;
    paper(g, smooth([[x + 2.6, 1.6], [x + 3.9, 2.4], [x + 1.6, 9], [x - 0.9, 14.4], [x - 0.2, 8]]), "damage", { ...P1, jitter: 0.1, tone: 0.25 });
    hatch(g, [[x + 2.5, 3.4, x + 0.3, 11.4]], "folk_0", 0.3);
  }
});
def("intent_defend", 16, 16, (g) => {                 // Bristle: a blue felt shield
  const sh = smooth([[8, 1.4], [13.6, 3], [13.4, 8.6], [8, 14.8], [2.6, 8.6], [2.4, 3]]);
  felt(g, sh, "block", { ...P1, tone: 0.2, stitch: "light_0", inset: 1.3, st: { len: 1.2, gap: 0.9, width: 0.4 } });
  hatch(g, [[8, 4.6, 8, 11], [5.4, 6.6, 10.6, 6.6]], "light_0", 0.5);
});
def("intent_buff", 16, 16, (g) => {                   // Howl: rising amber chevrons
  for (let i = 0; i < 3; i++) {
    const y = 10.4 - i * 4.1, s = 1 - i * 0.16;
    satin(g, [[8, y - 3.2 * s], [8 + 5.6 * s, y + 1.4], [8 + 3.9 * s, y + 3], [8, y], [8 - 3.9 * s, y + 3], [8 - 5.6 * s, y + 1.4]], i === 2 ? "wolf_eye_1" : "wolf_eye_0", { angle: 1.57, spacing: 0.42 });
  }
});
def("intent_debuff", 16, 16, (g) => {                 // a little bone-white skull
  felt(g, smooth([[8, 1.6], [12.6, 3.4], [13.4, 7.8], [11, 10.4], [11, 13.6], [5, 13.6], [5, 10.4], [2.6, 7.8], [3.4, 3.4]]), "light_0", { ...P1, tone: 0.2 });
  knot(g, 5.8, 7, 1.35, "night_0"); knot(g, 10.2, 7, 1.35, "night_0");
  hatch(g, [[8, 9.2, 8, 10.4], [6.6, 11.6, 6.6, 13.4], [8, 11.6, 8, 13.4], [9.4, 11.6, 9.4, 13.4]], "night_1", 0.4);
});
def("intent_heal", 16, 16, (g) => {
  satin(g, smooth([[8, 4.6], [10.2, 2.2], [13.4, 3], [14.2, 6.4], [8, 14], [1.8, 6.4], [2.6, 3], [5.8, 2.2]]), "heal", { angle: 0.7, spacing: 0.46 });
});
// The Pounce: a violet satin eye with a "?" for a pupil. The most striking thing on the screen.
const pounce = (wide) => (g) => {
  glow(g, 8, 8, wide ? 11 : 9, "pounce", wide ? 0.55 : 0.35);
  if (wide) for (let i = 0; i < 8; i++) { const a = i * 0.785 + 0.39; hatch(g, [[8 + Math.cos(a) * 7.4, 8 + Math.sin(a) * 6, 8 + Math.cos(a) * 9, 8 + Math.sin(a) * 7.4]], "pounce", 0.42); }
  satin(g, smooth([[0.6, 8], [4, 4.4], [8, 3.2 - (wide ? 0.5 : 0)], [12, 4.4], [15.4, 8], [12, 11.6], [8, 12.8 + (wide ? 0.5 : 0)], [4, 11.6]]), "pounce", { angle: 1.57, spacing: 0.42, sheen: 0.5 });
  felt(g, ell(8, 8, 3.5, 3.9), "night_0", { shadow: false });
  text(g, "?", 8, 3.9, "light_0", { align: "center", size: 7.4 });
  stitch(g, ell(8, 8, 4.2, 4.6), { color: shade("pounce", 0.4), len: 0.9, gap: 0.8, width: 0.3 });
};
def("intent_pounce", 16, 16, pounce(false), 5);
def("intent_pounce_2", 16, 16, pounce(true), 5);

// --- the Gaze: how sure the Wolf is of you (0 lost, 1 guessing, 2 knows, 3 certain) ---
for (let lvl = 0; lvl < 4; lvl++) {
  def(`gaze_${lvl}`, 16, 16, (g) => {
    const open = [0, 0.42, 0.78, 1][lvl], c = lvl >= 2 ? "wolf_eye_0" : lvl === 1 ? shade("wolf_eye_0", -0.35) : "wolf_1";
    if (lvl >= 2) glow(g, 8, 8, lvl === 3 ? 11 : 8, "wolf_eye_0", lvl === 3 ? 0.5 : 0.25);
    if (lvl === 3) for (let i = 0; i < 10; i++) { const a = i * 0.628; hatch(g, [[8 + Math.cos(a) * 7.6, 8 + Math.sin(a) * 6, 8 + Math.cos(a) * 9.2, 8 + Math.sin(a) * 7.6]], "wolf_eye_1", 0.36); }
    if (lvl === 0) {
      backstitch(g, smooth([[1.4, 7.6], [4.6, 9.4], [8, 10], [11.4, 9.4], [14.6, 7.6]], false), c, 0.6);
      hatch(g, [[4.2, 9.6, 3.4, 11.6], [8, 10.4, 8, 12.6], [11.8, 9.6, 12.6, 11.6]], c, 0.4);
      return;
    }
    const h = 4.6 * open;
    satin(g, smooth([[1, 8], [4.4, 8 - h * 0.78], [8, 8 - h], [11.6, 8 - h * 0.78], [15, 8], [11.6, 8 + h * 0.78], [8, 8 + h], [4.4, 8 + h * 0.78]]), c, { angle: 1.57, spacing: 0.42, sheen: lvl >= 2 ? 0.45 : 0.15 });
    g.fillStyle = "#0B0A14"; g.beginPath(); g.ellipse(8, 8, lvl === 3 ? 0.9 : 1.3, Math.max(0.8, h * 0.86), 0, 0, 6.3); g.fill();
    if (lvl >= 2) knot(g, 6.5, 6.6, 0.5, "wolf_eye_1");
  }, 5);
}

// --- statuses and small UI marks (8x8) -------------------------------------------
def("status_torn", 8, 8, (g) => {                     // a rip, roughly sewn
  paper(g, [[1.2, 0.8], [4.2, 0.8], [3, 3], [4.6, 4.4], [2.8, 7.2], [1.2, 7.2]], "red_2", { ...P1, jitter: 0.06 });
  paper(g, [[5.4, 0.8], [6.8, 0.8], [6.8, 7.2], [4.2, 7.2], [5.9, 4.4], [4.3, 3]], "red_2", { ...P1, jitter: 0.06 });
  hatch(g, [[2.6, 2, 5.6, 2.4], [3.4, 5.6, 5.4, 5.9]], "folk_0", 0.3);
});
def("status_weary", 8, 8, (g) => {                    // a heavy eyelid
  felt(g, smooth([[0.6, 4], [4, 1.6], [7.4, 4], [4, 6.6]]), "light_1", { ...P1 });
  paper(g, smooth([[0.6, 4], [4, 1.6], [7.4, 4], [4, 4.9]]), "wolf_0", { shadow: false, jitter: 0.05 });
  hatch(g, [[1.6, 5.6, 1.2, 6.9], [4, 6.4, 4, 7.6], [6.4, 5.6, 6.8, 6.9]], "light_1", 0.3);
});
def("status_fury", 8, 8, (g) => {                     // a flame
  satin(g, smooth([[4, 0.4], [6, 3], [6.8, 5.4], [4, 7.6], [1.2, 5.4], [2.4, 3.4], [3.2, 4]]), "damage", { angle: 1.4, spacing: 0.36 });
  satin(g, smooth([[4, 3.6], [5.2, 5.4], [4, 6.9], [2.8, 5.4]]), "wolf_eye_0", { angle: 1.4, spacing: 0.34, shadow: false });
});
def("status_poison", 8, 8, (g) => {                   // a green drop
  satin(g, smooth([[4, 0.5], [6.6, 4.6], [4, 7.5], [1.4, 4.6]]), "poison", { angle: 1.2, spacing: 0.36 });
  knot(g, 3.2, 4.6, 0.5, "light_0");
});
def("status_startled", 8, 8, (g) => {                 // "!" in startled violet-white sparks
  satin(g, [[3.1, 0.6], [4.9, 0.6], [4.5, 5], [3.5, 5]], "wolf_eye_1", { angle: 0, spacing: 0.34 });
  knot(g, 4, 6.7, 0.8, "wolf_eye_1");
  cross(g, 1.2, 2, 0.6, "pounce"); cross(g, 6.8, 2.4, 0.6, "pounce");
});
def("icon_block", 8, 8, (g) => {
  felt(g, smooth([[4, 0.6], [7, 1.6], [6.9, 4.4], [4, 7.6], [1.1, 4.4], [1, 1.6]]), "block", { ...P1, stitch: "light_0", inset: 0.9, st: { len: 0.8, gap: 0.7, width: 0.28 } });
});
def("icon_energy", 8, 8, (g) => {                     // energy is counted in amber buttons
  felt(g, ell(4, 4, 3.4, 3.4), "wolf_eye_0", { ...P1, tone: 0.25 });
  stitch(g, ell(4, 4, 2.5, 2.5), { color: "wolf_eye_1", len: 0.7, gap: 0.6, width: 0.26, flat: true });
  for (const [x, y] of [[3.2, 3.2], [4.8, 3.2], [3.2, 4.8], [4.8, 4.8]]) { g.fillStyle = "#0B0A14"; g.beginPath(); g.arc(x, y, 0.42, 0, 6.3); g.fill(); }
  hatch(g, [[3.2, 3.2, 4.8, 4.8], [4.8, 3.2, 3.2, 4.8]], "red_0", 0.24);
});
def("icon_energy_off", 8, 8, (g) => {                 // a spent button: only the thread marks are left
  stitch(g, ell(4, 4, 3, 3), { color: "wolf_0", len: 0.8, gap: 0.7, width: 0.3, flat: true });
  cross(g, 4, 4, 0.8, "wolf_0", { flat: true });
});
def("icon_heart", 8, 8, (g) => {
  satin(g, smooth([[4, 2.4], [5.2, 1], [6.9, 1.5], [7.3, 3.4], [4, 7.3], [0.7, 3.4], [1.1, 1.5], [2.8, 1]]), "red_1", { angle: 0.7, spacing: 0.36 });
});
def("icon_gear", 8, 8, (g) => {                       // settings: a plain shirt button
  felt(g, ell(4, 4, 3.5, 3.5), "light_1", { ...P1, tone: 0.25 });
  stitch(g, ell(4, 4, 2.6, 2.6), { color: "light_0", len: 0.7, gap: 0.6, width: 0.24, flat: true });
  for (const x of [3.1, 4.9]) { g.fillStyle = "#0B0A14"; g.beginPath(); g.arc(x, 4, 0.5, 0, 6.3); g.fill(); }
  hatch(g, [[3.1, 4, 4.9, 4]], "night_1", 0.26);
});
def("icon_eye", 8, 8, (g) => {
  satin(g, smooth([[0.5, 4], [4, 1.6], [7.5, 4], [4, 6.4]]), "wolf_eye_0", { angle: 1.57, spacing: 0.34 });
  g.fillStyle = "#0B0A14"; g.beginPath(); g.ellipse(4, 4, 0.6, 1.8, 0, 0, 6.3); g.fill();
});
// tiny tag marks for the corner of a card
def("tag_attack", 8, 8, (g) => { for (let i = 0; i < 3; i++) hatch(g, [[2.6 + i * 2, 1, 1 + i * 2, 7]], "damage", 0.6); });
def("tag_defend", 8, 8, (g) => felt(g, smooth([[4, 0.8], [6.8, 1.8], [6.7, 4.4], [4, 7.4], [1.3, 4.4], [1.2, 1.8]]), "block", { ...P1 }));
def("tag_heal", 8, 8, (g) => satin(g, smooth([[4, 2.6], [5.2, 1.2], [6.8, 1.7], [7.1, 3.5], [4, 7.1], [0.9, 3.5], [1.2, 1.7], [2.8, 1.2]]), "heal", { angle: 0.7, spacing: 0.36 }));
def("tag_setup", 8, 8, (g) => {                       // a sprig: herbs, tricks and preparations
  backstitch(g, [[4, 7.4], [4, 2]], "forest_2", 0.4);
  for (const [x, y, a] of [[2.6, 5, -0.7], [5.4, 4, 0.7], [2.8, 2.6, -0.7], [4, 1.2, 0]]) satin(g, ell(x, y, 1.5, 0.75, a, 10), "poison", { angle: a + 1.57, spacing: 0.3, shadow: false, outline: false });
});
def("tag_ritual", 8, 8, (g) => { cross(g, 4, 4, 2.2, "pounce"); cross(g, 4, 4, 1.5, "light_0", { rot: 0.785, width: 0.3 }); });

// --- keepsakes (16x16). The id suffix is the engine's relic id. -------------------
def("relic_cracked_hourglass", 16, 16, (g) => {       // Grandmother's Pocket Watch
  backstitch(g, smooth([[8, 3], [11, 1.4], [14, 2.6]], false), "folk_1", 0.4);
  felt(g, rr(6.8, 1.6, 2.4, 2.4, 0.6), "folk_1", P1);
  felt(g, ell(8, 9.4, 5.6, 5.6), "folk_1", { ...P1, tone: 0.25 });
  paper(g, ell(8, 9.4, 4.3, 4.3), "folk_0", { shadow: false, jitter: 0.05 });
  for (let i = 0; i < 12; i += 3) { const a = i * 0.5236; knot(g, 8 + Math.sin(a) * 3.3, 9.4 - Math.cos(a) * 3.3, 0.32, "folk_3"); }
  hatch(g, [[8, 9.4, 8, 6.8], [8, 9.4, 10.2, 10.4]], "night_0", 0.38);
});
def("relic_mourning_veil", 16, 16, (g) => {           // Mother's Shawl
  paper(g, [[1.2, 3], [14.8, 3], [8, 13.4]], "red_0", { ...P1, tone: 0.2 });
  satin(g, [[3.4, 3.6], [12.6, 3.6], [11.6, 5.2], [4.4, 5.2]], "red_1", { angle: 0, spacing: 0.4, shadow: false });
  for (let i = 0; i < 6; i++) { const t = (i + 0.5) / 6; hatch(g, [[1.2 + t * 6.8, 3 + t * 10.4, 0.6 + t * 6.8, 4.8 + t * 10.4], [14.8 - t * 6.8, 3 + t * 10.4, 15.4 - t * 6.8, 4.8 + t * 10.4]], "red_2", 0.32); }
  cross(g, 8, 8.2, 0.8, "folk_0");
});
def("relic_glass_of_lethe", 16, 16, (g) => {          // Lavender Sachet
  felt(g, smooth([[5, 5.4], [11, 5.4], [13.2, 10], [11.6, 14.2], [4.4, 14.2], [2.8, 10]]), "light_1", { ...P1, tone: 0.2 });
  felt(g, smooth([[5.4, 5.6], [4.6, 2.4], [8, 3.4], [11.4, 2.4], [10.6, 5.6]]), "light_1", P1);
  backstitch(g, [[4.8, 5.5], [11.2, 5.5]], "pounce", 0.5);
  for (const [x, y] of [[6.2, 9], [8, 8], [9.8, 9], [7, 11], [9, 11]]) knot(g, x, y, 0.6, "pounce");
  hatch(g, [[8, 12.6, 8, 9.4], [8, 12.6, 6.6, 10.2], [8, 12.6, 9.4, 10.2]], "forest_2", 0.3);
});
def("relic_ink_of_ruin", 16, 16, (g) => {             // Mortar and Pestle
  paper(g, turn(rr(9, 0.6, 2.2, 9, 1), 10, 5, 0.5), "folk_2", P1);
  felt(g, smooth([[2, 7], [14, 7], [12.4, 13], [10, 14.4], [6, 14.4], [3.6, 13]]), "wolf_1", { ...P1, tone: 0.25 });
  hatch(g, [[2.6, 8.2, 13.4, 8.2]], "wolf_2", 0.5);
  knot(g, 5.4, 6.4, 0.5, "poison"); knot(g, 7.2, 6, 0.5, "heal");
});
def("relic_seventh_slot", 16, 16, (g) => {            // A Bigger Basket
  backstitch(g, smooth([[2.6, 8], [4, 3.2], [8, 1.6], [12, 3.2], [13.4, 8]], false), "folk_3", 0.7);
  paper(g, smooth([[1.6, 7.6], [14.4, 7.6], [13, 13.6], [8, 14.6], [3, 13.6]]), "folk_2", { ...P1, tone: 0.25 });
  const w = []; for (let i = 0; i < 6; i++) w.push([3 + i * 2, 8.4, 3.6 + i * 1.8, 13.6]);
  hatch(g, w, "folk_3", 0.36); hatch(g, [[2.2, 9.6, 13.8, 9.6], [2.8, 12, 13.2, 12]], "folk_1", 0.36);
});
def("relic_unknown", 16, 16, (g) => { felt(g, ell(8, 8, 5.4, 5.4), "wolf_eye_0", P1); cross(g, 8, 8, 2, "wolf_eye_1"); });

// --- path choices (16x16) -------------------------------------------------------------
def("path_draft", 16, 16, (g) => {                    // a new card for the basket
  paper(g, turn(rr(2.4, 3, 8, 11, 1), 6.4, 8.5, -0.22), "wolf_1", P1);
  paper(g, turn(rr(5.4, 2.4, 8.4, 11.6, 1), 9.6, 8.2, 0.14), "folk_0", { ...P1, stitch: "red_1", inset: 1, st: { len: 0.9, gap: 0.8, width: 0.3 } });
  satin(g, turn(smooth([[9.6, 6.4], [11, 5], [12.4, 6.2], [9.6, 10.4], [6.8, 6.2], [8.2, 5]]), 9.6, 8.2, 0.14), "red_1", { angle: 0.7, spacing: 0.36, shadow: false });
});
def("path_forge", 16, 16, (g) => {                    // the whetstone and the anvil
  felt(g, [[1.6, 6.4], [3.6, 5], [13.6, 5], [13.6, 8.6], [10.4, 8.6], [9.6, 10.8], [11.6, 12], [11.6, 14.4], [3.6, 14.4], [3.6, 12], [5.6, 10.8], [5, 8.6], [3.4, 8.6]], "wolf_2", { ...P1, tone: 0.3 });
  hatch(g, [[4.4, 6.2, 12.6, 6.2]], "light_0", 0.4);
  cross(g, 12.6, 2.4, 1, "wolf_eye_0"); cross(g, 9.4, 1.8, 0.6, "wolf_eye_1"); cross(g, 14.4, 4.6, 0.5, "damage");
});
def("path_sanctum", 16, 16, (g) => {                  // rest by the candle
  glow(g, 8, 4.6, 7, "wolf_eye_0", 0.4);
  paper(g, rr(5.8, 7.4, 4.4, 7, 0.6), "folk_0", { ...P1, tone: 0.25 });
  hatch(g, [[8, 7.2, 8, 5.8]], "night_0", 0.3);
  satin(g, smooth([[8, 0.8], [9.6, 3.6], [8, 6], [6.4, 3.6]]), "wolf_eye_0", { angle: 1.4, spacing: 0.34 });
  felt(g, rr(3.6, 13.6, 8.8, 1.6, 0.6), "folk_2", P1);
});
def("path_clearing", 16, 16, (g) => {                 // a campfire: someone friendly is here
  glow(g, 8, 8, 8, "wolf_eye_0", 0.35);
  paper(g, turn(rr(2, 11.4, 12, 2.2, 1), 8, 12.5, 0.3), "folk_3", P1); paper(g, turn(rr(2, 11.4, 12, 2.2, 1), 8, 12.5, -0.3), "folk_2", P1);
  satin(g, smooth([[8, 1.2], [11, 6], [11.6, 9.4], [8, 12], [4.4, 9.4], [5.6, 6.6], [6.8, 7.4]]), "wolf_eye_0", { angle: 1.4, spacing: 0.4 });
  satin(g, smooth([[8, 6.2], [9.6, 9], [8, 11], [6.4, 9]]), "wolf_eye_1", { angle: 1.4, spacing: 0.36, shadow: false });
});
def("path_hunt", 16, 16, (g) => {                     // a hunter's arrow and a boot print
  paper(g, turn(rr(7.4, 0.8, 1.1, 14, 0.4), 8, 8, 0.78), "folk_1", P1);
  paper(g, turn([[8, -1], [10, 3], [6, 3]], 8, 8, 0.78), "light_0", P1);
  hatch(g, [[3, 10.4, 2.2, 12.6], [4.4, 11.8, 3, 14], [1.8, 13, 3.6, 13.8]], "folk_0", 0.34);
  cross(g, 4, 3.6, 0.9, "damage");
});
// act-mode stops (A-020..A-031): drawn by Opus 2026-11-18 to replace the borrowed placeholder icons
def("path_elite", 16, 16, (g) => {                    // a horned beast: bigger and meaner than a plain fight
  for (const d of [-1, 1]) paper(g, smooth([[8 + d * 3, 5.6], [8 + d * 6.4, 3.4], [8 + d * 7.4, 0.6], [8 + d * 5.4, 2.6], [8 + d * 2, 4]]), "folk_0", { ...P1, tone: 0.25 });
  felt(g, smooth([[3.4, 6], [8, 3.6], [12.6, 6], [12, 11.4], [8, 15], [4, 11.4]]), "wolf_0", { ...P1, tone: 0.2, stitch: "damage", inset: 1, st: { len: 0.8, gap: 0.7, width: 0.3 } });
  knot(g, 6.2, 8.4, 0.9, "damage"); knot(g, 9.8, 8.4, 0.9, "damage");
  hatch(g, [[6.6, 12, 7.2, 13.2], [8, 12.2, 8, 13.6], [9.4, 12, 8.8, 13.2]], "light_0", 0.34);
});
def("path_treasure", 16, 16, (g) => {                 // a little chest with a stitched band
  glow(g, 8, 7, 8, "wolf_eye_0", 0.25);
  paper(g, rr(2.2, 7.4, 11.6, 7, 0.8), "folk_2", { ...P1, tone: 0.25 });
  paper(g, smooth([[2.2, 7.6], [3, 4.2], [8, 2.8], [13, 4.2], [13.8, 7.6]]), "folk_1", { ...P1, tone: 0.25 });
  backstitch(g, [[2.6, 7.6], [13.4, 7.6]], "wolf_eye_0", 0.45);
  hatch(g, [[5.2, 3.6, 5.2, 14], [10.8, 3.6, 10.8, 14]], "folk_3", 0.36);
  felt(g, rr(6.8, 6.6, 2.4, 3, 0.5), "wolf_eye_0", P1); knot(g, 8, 8.6, 0.4, "night_0");
});
def("path_campfire", 16, 16, (g) => {                 // a fire in a ring of stones: rest, or sharpen a card
  glow(g, 8, 8, 8, "wolf_eye_0", 0.4);
  for (let i = 0; i < 7; i++) { const a = Math.PI * (0.05 + i * 0.15), x = 8 + Math.cos(a) * 6.2, y = 12.4 + Math.sin(a) * 1.8; paper(g, ell(x, y, 1.4, 1), "light_1", { ...P1, tone: 0.25 }); }
  paper(g, turn(rr(3, 10.6, 10, 1.8, 0.8), 8, 11.5, 0.35), "folk_3", P1); paper(g, turn(rr(3, 10.6, 10, 1.8, 0.8), 8, 11.5, -0.35), "folk_2", P1);
  satin(g, smooth([[8, 1], [10.6, 5.4], [10.8, 8.6], [8, 10.8], [5.2, 8.6], [6, 5.6], [7, 6.4]]), "damage", { angle: 1.4, spacing: 0.4 });
  satin(g, smooth([[8, 5], [9.4, 7.8], [8, 9.8], [6.6, 7.8]]), "wolf_eye_0", { angle: 1.4, spacing: 0.34, shadow: false });
});
def("path_peddler", 16, 16, (g) => {                  // a spool of red thread (thread is what the Peddler takes)
  paper(g, rr(3.4, 1.8, 9.2, 2.2, 0.8), "folk_2", { ...P1, tone: 0.25 });
  paper(g, rr(3.4, 12, 9.2, 2.2, 0.8), "folk_2", { ...P1, tone: 0.25 });
  satin(g, rr(4.4, 3.8, 7.2, 8.4, 1.2), "red_1", { angle: 0.12, spacing: 0.42 });
  backstitch(g, smooth([[11.6, 9], [13.6, 10.6], [14.6, 14.6]], false), "red_1", 0.4);
  cross(g, 2.4, 9, 0.7, "wolf_eye_0");
});
def("path_mystery", 16, 16, (g) => {                  // a question mark sewn on dark cloth
  felt(g, ell(8, 8, 7, 7), "night_1", { ...P1, tone: 0.1, stitch: "light_1", inset: 1, st: { len: 0.8, gap: 0.8, width: 0.28 } });
  backstitch(g, smooth([[5.2, 5.6], [6, 3.6], [8, 2.8], [10.2, 3.8], [10.6, 5.8], [8.4, 7.6], [8, 9.8]], false), "folk_0", 0.8);
  knot(g, 8, 12.2, 0.9, "folk_0");
});
def("path_clearing_lantern", 16, 16, (g) => {         // a friend's lantern: someone kind is waiting (the Clearing)
  glow(g, 8, 9, 8, "wolf_eye_0", 0.4);
  backstitch(g, smooth([[5, 4], [8, 0.8], [11, 4]], false), "folk_3", 0.4);
  paper(g, rr(4.6, 4, 6.8, 1.6, 0.5), "folk_3", P1); paper(g, rr(4.6, 13.2, 6.8, 1.6, 0.5), "folk_3", P1);
  paper(g, rr(5.2, 5.4, 5.6, 7.8, 1), "wolf_eye_1", { ...P1, tone: 0.1 });
  satin(g, smooth([[8, 6.4], [9.4, 9.4], [8, 11.6], [6.6, 9.4]]), "wolf_eye_0", { angle: 1.4, spacing: 0.34, shadow: false });
  hatch(g, [[5.2, 9.3, 10.8, 9.3]], "folk_3", 0.3);
});
def("path_keepsake", 16, 16, (g) => {                 // a locket on a thread
  backstitch(g, smooth([[2, 1], [8, 5.6], [14, 1]], false), "wolf_eye_0", 0.36);
  felt(g, smooth([[8, 5.4], [12.4, 8.4], [11.6, 13], [8, 15], [4.4, 13], [3.6, 8.4]]), "wolf_eye_0", { ...P1, tone: 0.25, stitch: "wolf_eye_1", inset: 1.1, st: { len: 0.9, gap: 0.8, width: 0.3 } });
  knot(g, 8, 10.2, 1.1, "red_1");
});
