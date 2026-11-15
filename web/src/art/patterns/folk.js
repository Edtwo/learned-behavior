// Folk of the wood: the four friendly folk Red can meet in a Clearing (32x32 portraits, id folk_<npc id>)
// and the three rival hunters (96x96, id rival_<archetype>). All original designs.
import { def } from "../../sprites.js";
import { paper, felt, satin, stitch, backstitch, hatch, knot, cross, glow, smooth, ell, zig, rr, turn, flipX, rng, shade } from "../../craft.js";

const P1 = { lift: 0.5, blur: 1 };
// an embroidery-hoop frame behind every portrait
function hoop(g, c = "night_1") {
  felt(g, ell(16, 16, 15.4, 15.4), "folk_3", { lift: 0.7, blur: 1.4, tone: 0.2 });
  paper(g, ell(16, 16, 13.6, 13.6), c, { shadow: false, kind: "linen", jitter: 0.05 });
}
function clip(g, fn) { g.save(); g.beginPath(); g.arc(16, 16, 13.5, 0, 6.3); g.clip(); fn(); g.restore(); stitch(g, ell(16, 16, 12.4, 12.4), { color: "folk_2", len: 1.1, gap: 0.9, width: 0.32 }); }
const face = (g, x, y, r, c = "folk_1") => { paper(g, ell(x, y, r, r * 1.08), c, { ...P1, jitter: 0.06, tone: 0.16 }); knot(g, x - r * 0.4, y - 0.2, 0.5, "night_0"); knot(g, x + r * 0.4, y - 0.2, 0.5, "night_0"); };

def("folk_lamplighter", 32, 32, (g) => {              // keeper of the waystone lanterns
  hoop(g);
  clip(g, () => {
    glow(g, 25, 13, 11, "wolf_eye_0", 0.5);
    paper(g, smooth([[4, 34], [6, 23], [13, 19.6], [20, 23], [22, 34]]), "wolf_0", { ...P1, tone: 0.2 });
    face(g, 13, 14.4, 4.4);
    paper(g, smooth([[9, 16.6], [13, 17.6], [17, 16.6], [15.6, 21.4], [13, 22.6], [10.4, 21.4]]), "light_1", { lift: 0.2, blur: 0.5 });    // a grey beard
    paper(g, [[6.6, 10.6], [19.4, 10.6], [18, 9.4], [17, 2.6], [9, 2.6], [8, 9.4]], "night_0", { ...P1, tone: 0.1 });                 // a tall hat
    hatch(g, [[8.6, 8.4, 17.4, 8.4]], "wolf_eye_0", 0.5);
    backstitch(g, [[20, 22], [24, 7]], "folk_2", 0.6);
    felt(g, rr(22.4, 9.6, 5.4, 7.4, 1), "wolf_eye_0", { ...P1, tone: 0.2 }); hatch(g, [[25.1, 9.8, 25.1, 16.8], [22.6, 13.3, 27.6, 13.3]], "folk_3", 0.4);
    paper(g, [[22, 9.8], [25.1, 7], [28.2, 9.8]], "folk_3", P1);
  });
});
def("folk_beekeeper", 32, 32, (g) => {                // who trades honey for stories
  hoop(g, "forest_0");
  clip(g, () => {
    paper(g, smooth([[5, 34], [7, 24], [16, 20.6], [25, 24], [27, 34]]), "folk_0", { ...P1, tone: 0.2 });
    face(g, 16, 14.6, 4.6);
    backstitch(g, [[14.4, 16.4], [16, 17.2], [17.6, 16.4]], "folk_3", 0.3, { flat: true });
    felt(g, ell(16, 9.4, 10.6, 2.6), "folk_1", { ...P1, tone: 0.2 });                                           // a wide straw hat
    paper(g, smooth([[10.6, 9.4], [12, 4.6], [16, 3.4], [20, 4.6], [21.4, 9.4]]), "folk_1", { lift: 0.3, blur: 0.6, tone: 0.2 });
    hatch(g, [[11, 8.6, 21, 8.6]], "folk_3", 0.5);
    g.save(); g.globalAlpha = 0.42; paper(g, [[8, 10.6], [24, 10.6], [22.6, 21.6], [9.4, 21.6]], "light_0", { shadow: false, kind: "linen", jitter: 0.1 }); g.restore();   // the veil
    felt(g, rr(22, 22, 6, 6.6, 1), "wolf_eye_0", { ...P1, tone: 0.25 }); paper(g, rr(21.6, 20.8, 6.8, 1.8, 0.5), "folk_0", { lift: 0.2, blur: 0.4 });
    for (const [x, y] of [[6, 7], [26.6, 6]]) { knot(g, x, y, 0.8, "wolf_eye_0"); hatch(g, [[x - 0.3, y - 0.7, x - 0.3, y + 0.7]], "night_0", 0.24); cross(g, x, y - 1.2, 0.6, "light_0", { flat: true }); }
  });
});
def("folk_crow", 32, 32, (g) => {                     // the Crow Who Counts
  hoop(g);
  clip(g, () => {
    paper(g, rr(13, 24, 6, 12, 0.6), "folk_3", P1);
    paper(g, smooth([[8, 23], [8.6, 14], [13, 8], [19, 7], [23.4, 11], [24.6, 19], [22, 24.6], [12, 25]]), "night_0", { ...P1, tone: 0.2, shadow: 0.7 });
    paper(g, smooth([[11, 22.6], [12, 15], [17, 13], [21, 21], [16, 24]]), "wolf_0", { lift: 0.3, blur: 0.6 });
    hatch(g, [[13.4, 16, 14, 21], [15.6, 15.4, 16.4, 21.6], [17.8, 16.4, 18.6, 21]], "wolf_1", 0.36);
    paper(g, [[22.6, 10.6], [29.4, 13], [23, 14.4]], "wolf_2", { ...P1, jitter: 0.05 });
    knot(g, 19.6, 11, 1.1, "wolf_eye_1"); knot(g, 19.8, 11, 0.45, "night_0");
    for (let i = 0; i < 4; i++) hatch(g, [[4 + i * 1.6, 5, 3.6 + i * 1.6, 9]], "light_1", 0.36);            // tally marks: it counts
    hatch(g, [[3, 8, 10, 5.6]], "light_1", 0.36);
  });
});
def("folk_apprentice", 32, 32, (g) => {               // the Woodcutter's Apprentice
  hoop(g, "forest_0");
  clip(g, () => {
    paper(g, [[24.6, 30], [26.2, 7], [27.6, 7.1], [26.6, 30]], "folk_2", P1);
    paper(g, smooth([[24, 6], [27.6, 4], [30.6, 6], [30.4, 11.4], [27.6, 10], [24.4, 10.6]]), "wolf_2", { ...P1, tone: 0.3 });
    paper(g, smooth([[4, 34], [6, 24], [15, 20.6], [24, 24], [26, 34]]), "forest_2", { ...P1, tone: 0.2 });
    hatch(g, [[11, 23, 11, 32], [19, 23, 19, 32]], "folk_3", 0.6);
    face(g, 15, 14.6, 4.8);
    for (const [x, y] of [[12.4, 16.2], [13.4, 17], [16.6, 17], [17.6, 16.2]]) knot(g, x, y, 0.24, "folk_2");
    backstitch(g, smooth([[13, 17.6], [15, 18.8], [17, 17.6]], false), "folk_3", 0.32, { flat: true });
    paper(g, smooth([[9.6, 12], [10.4, 7.6], [15, 6], [19.6, 7.6], [20.4, 12], [15, 10.6]]), "folk_2", { ...P1, tone: 0.2 });         // a soft cap
    paper(g, [[18.6, 11], [23.6, 12.4], [19, 13]], "folk_3", { lift: 0.2, blur: 0.5, jitter: 0.05 });
  });
});
def("folk_unknown", 32, 32, (g) => { hoop(g); clip(g, () => { paper(g, smooth([[5, 34], [7, 23], [16, 19], [25, 23], [27, 34]]), "wolf_0", P1); paper(g, ell(16, 13.6, 5, 5.4), "wolf_1", P1); }); });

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
