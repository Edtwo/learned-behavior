// Folk of the wood: the four friendly folk Red can meet in a Clearing (32x32 figures, id folk_<npc id>)
// and the three rival hunters (96x96, id rival_<archetype>). All original designs.
import { def } from "../../sprites.js";
import { paper, felt, satin, stitch, backstitch, hatch, knot, cross, glow, smooth, ell, zig, rr, turn, flipX, rng, shade, mix } from "../../craft.js";

// The folk are drawn the way Red is: a small whole figure, 32x32, round head, dot eyes, one telling prop.
// Each has reactions: folk_<id>_<mood> with mood in FOLK_MOODS (calm is the plain folk_<id>).
export const FOLK_MOODS = ["calm", "happy", "surprised", "worried"];
const O = { tone: 0.16, jitter: 0.07 };
const CROWC = () => mix("night_1", "wolf_0", 0.45), HATC = () => mix("night_1", "wolf_0", 0.3);     // blue-black, so they read on a black page
function boots(g, c = "folk_3") { for (const x of [12.2, 17]) paper(g, [[x, 25.5], [x + 2.8, 25.5], [x + 2.8, 29], [x + 4, 30.6], [x - 0.4, 30.6]], c, { jitter: 0.08 }); }
function coat(g, c, o = {}) { return paper(g, smooth([[11, 13], [16, 11], [21, 13], [24, 19.5], [25.6, 27], [21, 28.4], [16, 28.8], [11, 28.4], [6.4, 27], [8, 19.5]], true, 4), c, { ...O, ...o }); }
// eyes, brows and mouth on a head centred at (16, cy)
function look(g, mood, cy = 10.2, mouth = true) {
  const L = 14.3, R = 17.7, ey = cy + 0.1, ink = "night_0";
  if (mood === "happy") {
    for (const x of [L, R]) backstitch(g, smooth([[x - 0.9, ey + 0.3], [x, ey - 0.6], [x + 0.9, ey + 0.3]], false, 3), ink, 0.42);
    g.save(); g.fillStyle = "rgba(232,101,90,0.55)"; for (const x of [13.1, 18.9]) { g.beginPath(); g.ellipse(x, ey + 1.6, 0.95, 0.6, 0, 0, 6.3); g.fill(); } g.restore();
    if (mouth) backstitch(g, smooth([[14.6, cy + 2.4], [16, cy + 3.6], [17.4, cy + 2.4]], false, 3), "red_0", 0.4);
  } else if (mood === "surprised") {
    for (const x of [L, R]) { paper(g, ell(x, ey - 0.1, 1.05, 1.15), "folk_0", { tone: 0, jitter: 0.03, ink: 0.24 }); knot(g, x, ey, 0.42, ink); }
    hatch(g, [[13.4, ey - 2, 15.1, ey - 2.3], [16.9, ey - 2.3, 18.6, ey - 2]], ink, 0.36);
    if (mouth) paper(g, ell(16, cy + 3.1, 0.7, 0.85), "red_0", { tone: 0, jitter: 0.03, ink: 0.24 });
    hatch(g, [[25.4, 3.4, 27.2, 1.6], [26.6, 6, 29, 5.4]], "wolf_eye_1", 0.55);
  } else if (mood === "worried") {
    knot(g, L, ey, 0.55, ink); knot(g, R, ey, 0.55, ink);
    hatch(g, [[13, ey - 1.1, 15.2, ey - 1.9], [19, ey - 1.1, 16.8, ey - 1.9]], ink, 0.36);
    if (mouth) backstitch(g, smooth([[15, cy + 3.2], [16, cy + 2.7], [17, cy + 3.2]], false, 3), "red_0", 0.34);
  } else {
    knot(g, L, ey, 0.55, ink); knot(g, R, ey, 0.55, ink);
    if (mouth) backstitch(g, [[15, cy + 2.7], [16, cy + 3.1], [17, cy + 2.7]], "red_0", 0.3);
  }
}
const head = (g, cy = 10.2, c = "folk_1") => paper(g, ell(16, cy, 4.4, 4.7), c, { tone: 0.14, jitter: 0.05 });

const FOLK = {
  // keeper of the waystone lanterns: an old man in a long coat and a tall hat, his lantern on a pole
  lamplighter: (mood) => (g) => {
    glow(g, 26.6, 8.6, 9, "wolf_eye_0", 0.45);
    backstitch(g, [[25.4, 29.6], [26.4, 12.4]], "folk_2", 0.9);
    paper(g, [[23.6, 6.4], [26.6, 3.6], [29.6, 6.4]], "folk_3", { jitter: 0.06 });
    paper(g, rr(24, 6.2, 5.2, 6.4, 0.8), "wolf_eye_0", { tone: 0.2, jitter: 0.06 }); hatch(g, [[26.6, 6.4, 26.6, 12.4], [24.2, 9.4, 29, 9.4]], "folk_3", 0.4);
    boots(g, "night_0"); coat(g, "wolf_0");
    hatch(g, [[16, 14, 16, 28.4]], "night_0", 0.4); for (const y of [16.6, 20, 23.4]) knot(g, 17.4, y, 0.5, "wolf_eye_0");
    paper(g, ell(23.4, 20.4, 1.3, 1.3), "folk_1", { tone: 0, jitter: 0.04 });                                     // the hand on the pole
    head(g, 10.6);
    paper(g, smooth([[11.8, 11.6], [13.4, 12.6], [16, 12.2], [18.6, 12.6], [20.2, 11.6], [19.4, 15.6], [16, 17.6], [12.6, 15.6]], true, 3), "light_0", { tone: 0.2, jitter: 0.06 });   // a white beard
    look(g, mood, 9.6, false);
    paper(g, rr(9.4, 6, 13.2, 1.8, 0.8), HATC(), { tone: 0, jitter: 0.05 });                                 // a tall hat
    paper(g, [[11.2, 6.2], [11.8, 0], [20.2, 0], [20.8, 6.2]], HATC(), { tone: 0.1, jitter: 0.06 });
    hatch(g, [[11.6, 4.8, 20.4, 4.8]], "wolf_eye_0", 0.7);
  },
  // who trades honey for stories: all in cream, a straw hat and veil, a jar in both hands, two bees
  beekeeper: (mood) => (g) => {
    boots(g); coat(g, "folk_0");
    hatch(g, [[12.4, 16, 11.6, 27.6], [19.6, 16, 20.4, 27.6]], "folk_2", 0.36);
    paper(g, rr(13.2, 19, 5.6, 6, 1), "wolf_eye_0", { tone: 0.25, jitter: 0.05 }); paper(g, rr(12.8, 18, 6.4, 1.7, 0.5), "folk_2", { tone: 0, jitter: 0.04 });   // the jar
    hatch(g, [[14.4, 21, 14.4, 23.6]], "wolf_eye_1", 0.5);
    for (const x of [12.4, 19.6]) paper(g, ell(x, 21.6, 1.25, 1.25), "folk_1", { tone: 0, jitter: 0.04 });
    head(g, 10.4); look(g, mood, 10.4);
    g.save(); g.globalAlpha = 0.34; paper(g, [[9.6, 7.4], [22.4, 7.4], [21.6, 16.6], [10.4, 16.6]], "light_0", { tone: 0, jitter: 0.08, ink: 0.3 }); g.restore();   // the veil
    paper(g, ell(16, 6.8, 9.6, 2.2), "folk_1", { tone: 0.2, jitter: 0.05 });                                     // a wide straw hat
    paper(g, smooth([[11.6, 6.8], [12.6, 2.6], [16, 1.6], [19.4, 2.6], [20.4, 6.8]], true, 3), "folk_1", { tone: 0.2, jitter: 0.05 });
    hatch(g, [[11.8, 5.8, 20.2, 5.8]], "folk_3", 0.6);
    for (const [x, y] of [[4.6, 11], [27.6, 14.6]]) { paper(g, ell(x, y - 1, 1.3, 0.7, 0.4), "light_0", { tone: 0, jitter: 0.03, ink: 0.18 }); knot(g, x, y, 0.9, "wolf_eye_0"); hatch(g, [[x - 0.2, y - 0.8, x - 0.2, y + 0.8]], "night_0", 0.26); }
  },
  // the Crow Who Counts: a big black bird on a post, tally marks scratched into it
  crow: (mood) => (g) => {
    paper(g, [[11.4, 31], [12, 22.6], [20, 22.6], [20.6, 31]], "folk_3", { tone: 0.2, jitter: 0.08 });             // the post
    for (let i = 0; i < 4; i++) hatch(g, [[13.2 + i * 1.5, 25, 13 + i * 1.5, 28.6]], "folk_0", 0.34);
    hatch(g, [[12.6, 28, 18.8, 25.4]], "folk_0", 0.34);
    hatch(g, [[14.4, 22.6, 14, 20.6], [17.6, 22.6, 18, 20.6]], "wolf_eye_0", 0.6);                                 // feet
    paper(g, smooth([[8.4, 19], [9, 11.6], [12.6, 6.6], [17.6, 5.2], [22, 7.6], [23.8, 13], [22.6, 19], [16, 21.6]], true, 4), CROWC(), { tone: 0.2, jitter: 0.07 });
    paper(g, smooth([[6, 21], [9, 15.6], [10.6, 20]], true, 3), CROWC(), { tone: 0, jitter: 0.05 });            // tail
    paper(g, smooth([[10.6, 18.6], [11.6, 12.4], [16.4, 11], [19.6, 17.6], [15, 20]], true, 3), "wolf_0", { tone: 0.2, jitter: 0.06 });
    hatch(g, [[12.8, 13.6, 13.4, 18.6], [15, 13, 15.8, 19], [17, 14, 17.8, 18.4]], "wolf_1", 0.34);
    if (mood === "surprised") { hatch(g, [[14, 5.4, 13, 2.6], [16.4, 4.8, 16.4, 1.8], [18.8, 5.2, 20, 2.6]], CROWC(), 0.9); hatch(g, [[26.6, 4, 28.6, 2.4], [27.4, 7, 30, 6.6]], "wolf_eye_1", 0.55); }   // feathers up
    paper(g, mood === "happy" ? [[22, 9.4], [28.6, 9.6], [22.4, 12.6]] : [[22, 9.2], [29.4, 11.2], [22.4, 12.8]], "wolf_2", { tone: 0.2, jitter: 0.05 });       // beak
    if (mood === "surprised" || mood === "happy") hatch(g, [[22.6, 12.4, 27.4, 13.2]], "wolf_2", 0.6);
    if (mood === "happy") backstitch(g, smooth([[17.4, 9.6], [18.8, 8.4], [20.2, 9.6]], false, 3), "wolf_eye_1", 0.6);
    else { knot(g, 18.8, 9.2, mood === "surprised" ? 1.5 : 1.15, "wolf_eye_1"); knot(g, 19, 9.2, 0.45, "night_0"); if (mood === "worried") hatch(g, [[16.8, 7.6, 20, 6.6]], "wolf_1", 0.5); }
  },
  // the Woodcutter's Apprentice: young, freckled, a green tunic, a soft cap with a feather, a hand-axe
  apprentice: (mood) => (g) => {
    paper(g, [[24, 24], [25.6, 9.6], [26.8, 9.7], [25.8, 24]], "folk_2", { tone: 0.2, jitter: 0.05 });
    paper(g, smooth([[23.2, 9], [26.4, 6.6], [29.6, 8.6], [29.4, 13.6], [26.6, 12.2], [23.6, 12.8]], true, 3), "wolf_2", { tone: 0.3, jitter: 0.05 });
    hatch(g, [[28.8, 9, 28.7, 12.8]], "light_0", 0.36);
    boots(g);
    paper(g, [[11, 22], [21, 22], [21.4, 27], [10.6, 27]], "folk_2", { tone: 0.2, jitter: 0.06 });                 // breeches
    paper(g, smooth([[11, 13], [16, 11], [21, 13], [23.4, 18], [22.6, 23.6], [16, 24.4], [9.4, 23.6], [8.6, 18]], true, 4), "forest_2", { ...O });
    hatch(g, [[13, 13, 13.6, 23.4], [19, 13, 18.4, 23.4]], "folk_3", 0.6); hatch(g, [[9.6, 20.6, 22.4, 20.6]], "folk_3", 0.7); knot(g, 16, 20.6, 0.7, "wolf_eye_0");   // braces and a belt
    paper(g, ell(24.4, 18.6, 1.3, 1.3), "folk_1", { tone: 0, jitter: 0.04 });
    head(g, 10.2);
    g.save(); g.fillStyle = "rgba(123,90,60,0.7)"; for (const [x, y] of [[12.6, 11.8], [13.6, 12.5], [18.4, 12.5], [19.4, 11.8], [16, 11.6]]) { g.beginPath(); g.arc(x, y, 0.22, 0, 6.3); g.fill(); } g.restore();
    look(g, mood, 10.2);
    paper(g, smooth([[11, 8.6], [11.6, 4.6], [16, 3], [20.4, 4.6], [21, 8.6], [16, 7.4]], true, 3), "folk_2", { tone: 0.2, jitter: 0.06 });   // a soft cap
    paper(g, [[19.6, 7.4], [24.4, 8.8], [20, 9.4]], "folk_3", { tone: 0, jitter: 0.05 });
    paper(g, smooth([[12.6, 4.6], [9, 0.6], [10.6, 5.6]], true, 3), "red_1", { tone: 0.1, jitter: 0.05 });        // a red feather
  },
  unknown: () => (g) => { boots(g, "wolf_0"); coat(g, "wolf_0"); head(g, 10.2, "wolf_1"); hatch(g, [[14.8, 8.6, 16, 7.6], [16, 7.6, 17.2, 8.6], [17.2, 8.6, 16, 10.4]], "light_0", 0.5); knot(g, 16, 12, 0.4, "light_0"); },
};
for (const id of Object.keys(FOLK)) {
  def("folk_" + id, 32, 32, FOLK[id]("calm"));
  if (id !== "unknown") for (const mood of FOLK_MOODS.slice(1)) def(`folk_${id}_${mood}`, 32, 32, FOLK[id](mood));
}
export function folkFigure(g, id, mood = "calm") { (FOLK[id] || FOLK.unknown)(FOLK_MOODS.includes(mood) ? mood : "calm")(g); }

// --- rivals: hooded hunters, each with one telling prop ---------------------------------
function hunter(g, cloak, trim) {
  paper(g, smooth([[48, 22], [62, 30], [70, 56], [80, 98], [16, 98], [26, 56], [34, 30]], true, 8), cloak, { lift: 1.2, blur: 2.6, tone: 0.18 });
  paper(g, smooth([[48, 40], [58, 52], [66, 98], [30, 98], [38, 52]], true, 8), trim, { lift: 0.5, blur: 1.4, tone: 0.14 });
  paper(g, smooth([[48, 14], [60, 20], [64, 34], [58, 48], [48, 52], [38, 48], [32, 34], [36, 20]]), cloak, { lift: 1, blur: 2, tone: 0.2, stitch: shade(cloak, 0.3), inset: 1.6 });
  paper(g, ell(48, 35, 9, 11), "night_0", { shadow: false, jitter: 0.1, tone: 0 });
  knot(g, 44.4, 34, 0.9, "light_0"); knot(g, 51.6, 34, 0.9, "light_0");
}
def("rival_gamekeeper", 96, 96, (g) => {
  paper(g, rr(73.2, 24, 2.2, 74, 1), "folk_2", { lift: 0.6, blur: 1.2 });
  paper(g, [[74.3, 10], [79, 26], [69.6, 26]], "wolf_2", { lift: 0.6, blur: 1.2, tone: 0.3 });
  hunter(g, "forest_1", "forest_0");
  for (let i = 0; i < 5; i++) { paper(g, rr(31 + i * 7, 58 + (i % 2) * 4, 6.4, 9, 1), "wolf_2", { lift: 0.5, blur: 1, tone: 0.3 }); knot(g, 34.2 + i * 7, 60 + (i % 2) * 4, 0.6, "wolf_0"); }
  backstitch(g, [[30, 56], [66, 56]], "folk_3", 0.7);
});
def("rival_hedge_witch", 96, 96, (g) => {
  hunter(g, "folk_3", "forest_0");
  const r = rng(4);
  for (let i = 0; i < 7; i++) { const x = 30 + r() * 36, y = 60 + r() * 30; backstitch(g, [[x, y + 4], [x + (r() - 0.5) * 2, y]], "forest_2", 0.4); knot(g, x, y - 0.6, 0.9, i % 2 ? "poison" : "heal"); }
  felt(g, smooth([[70, 56], [76, 56], [76.6, 62], [80, 68], [78, 76], [68, 76], [66, 68], [69.4, 62]]), "poison", { lift: 0.6, blur: 1.2, tone: 0.25 });
  paper(g, rr(70.6, 52, 4.8, 4.4, 0.6), "folk_2", { lift: 0.3, blur: 0.6 }); hatch(g, [[69, 66, 69, 73]], "light_0", 0.5);
  for (const sx of [0, 1]) { const tw = [[36, 20], [28, 8], [31, 18], [24, 14], [33, 24]]; paper(g, sx ? flipX(tw, 48) : tw, "folk_3", { lift: 0.4, blur: 0.8, jitter: 0.1 }); }
});
def("rival_toll_keeper", 96, 96, (g) => {
  paper(g, rr(19, 34, 2.2, 64, 1), "folk_2", { lift: 0.6, blur: 1.2 });
  glow(g, 20, 34, 18, "wolf_eye_0", 0.45);
  felt(g, rr(15, 26, 10, 14, 2), "wolf_eye_0", { lift: 0.6, blur: 1.2, tone: 0.25 }); hatch(g, [[20, 26.6, 20, 39.4], [15.6, 33, 24.4, 33]], "folk_3", 0.6);
  paper(g, [[13.6, 26.4], [20, 20], [26.4, 26.4]], "folk_3", { lift: 0.4, blur: 0.8 });
  hunter(g, "wolf_0", "night_1");
  backstitch(g, [[34, 62], [62, 62]], "folk_2", 0.8);
  for (let i = 0; i < 4; i++) { felt(g, ell(40 + i * 5.4, 66 + (i % 2) * 2.4, 2.6, 2.6), "wolf_eye_0", { lift: 0.4, blur: 0.8, tone: 0.3 }); stitch(g, ell(40 + i * 5.4, 66 + (i % 2) * 2.4, 1.6, 1.6), { color: "wolf_eye_1", len: 0.5, gap: 0.5, width: 0.22, flat: true }); }
});
void satin; void zig; void turn;
