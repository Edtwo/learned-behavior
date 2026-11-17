// Red (32x32): one small hooded figure, three upbringings, her face deep in the hood.
// Every upbringing has reactions: red_<class>_<mood> with mood in MOODS (calm is the plain red_<class>).
//   red_bastion  raised by the Woodcutter: an axe on her back
//   red_hexweaver  raised by Grandmother: the herb basket on her arm
//   red_trickster  raised on the Road: a patched cloak and a scarf pulled up over her face
import { def } from "../../sprites.js";
import { paper, felt, satin, stitch, backstitch, hatch, knot, cross, smooth, ell, zig, rr, rng, shade } from "../../craft.js";

function boots(g) {
  for (const x of [12.2, 17]) {
    paper(g, [[x, 25.5], [x + 2.8, 25.5], [x + 2.8, 29], [x + 4, 30.6], [x - 0.4, 30.6]], "folk_3", { lift: 0.3, blur: 0.6, jitter: 0.08 });
  }
}
function cloak(g, tattered) {
  const hem = tattered ? zig([27.5, 27], [4.5, 27], 7, -1.8, rng(9)) : [[27.5, 27.2], [22, 28.6], [16, 29], [10, 28.6], [4.5, 27.2]];
  const body = [...smooth([[11, 12.5], [16, 9], [21, 12.5], [24.6, 19.5]], false, 4), ...hem, [7.4, 19.5]];
  paper(g, body, "red_1", { tone: 0.16, lift: 0.9, blur: 1.6 });
  // the shaded side, and a satin ribbon of highlight down the front fold
  paper(g, [[17.5, 11], [21, 12.8], [24.4, 19.6], [27, 26.6], [19, 28.2]], "red_0", { shadow: false, jitter: 0.1, tone: 0.1 });
  satin(g, [[14.6, 15], [16.2, 15], [15.4, 27.6], [12.6, 27.4]], "red_2", { angle: 1.45, spacing: 0.4, shadow: false, outline: false });
  if (!tattered) stitch(g, [[5.6, 26.2], [10, 27.5], [16, 27.9], [22, 27.5], [26.4, 26.2]], { color: "red_2", closed: false, len: 1.2, gap: 0.9, width: 0.38 });
}
export const MOODS = ["calm", "surprised", "happy", "hurt", "angry", "worried"];
// the face inside the hood: two eyes, brows, a mouth (hidden when the scarf is up), and a mark or two outside it
function face(g, mood, scarf) {
  const dot = (x, y, r) => knot(g, x, y, r, "night_0"), ink = "night_0";
  const L = 14.3, R = 17.7, ey = 10.3;
  if (mood === "surprised") {
    for (const x of [L, R]) { paper(g, ell(x, ey - 0.1, 1.05, 1.15), "folk_0", { shadow: false, tone: 0, jitter: 0.03, ink: 0.24 }); dot(x, ey, 0.42); }
    hatch(g, [[13.4, 8.3, 15.1, 8], [16.9, 8, 18.6, 8.3]], ink, 0.36);
    if (!scarf) paper(g, ell(16, 13.3, 0.7, 0.85), "red_0", { shadow: false, tone: 0, jitter: 0.03, ink: 0.24 });
    hatch(g, [[25.4, 3.4, 27.2, 1.6], [26.6, 6, 29, 5.4], [24, 1.6, 24.6, -0.4]], "wolf_eye_1", 0.55);                     // a start
  } else if (mood === "happy") {
    for (const x of [L, R]) backstitch(g, smooth([[x - 0.9, ey + 0.3], [x, ey - 0.6], [x + 0.9, ey + 0.3]], false, 3), ink, 0.42, { flat: true });
    g.save(); g.fillStyle = "rgba(232,101,90,0.6)"; for (const x of [13.1, 18.9]) { g.beginPath(); g.ellipse(x, 11.9, 0.95, 0.6, 0, 0, 6.3); g.fill(); } g.restore();
    if (!scarf) backstitch(g, smooth([[14.6, 12.6], [16, 13.8], [17.4, 12.6]], false, 3), "red_0", 0.42, { flat: true });
    cross(g, 26.4, 4, 0.9, "wolf_eye_1", { flat: true }); cross(g, 5.4, 7, 0.6, "wolf_eye_1", { flat: true });
  } else if (mood === "hurt") {
    hatch(g, [[L - 0.9, ey - 0.6, L + 0.5, ey], [L + 0.5, ey, L - 0.9, ey + 0.6], [R + 0.9, ey - 0.6, R - 0.5, ey], [R - 0.5, ey, R + 0.9, ey + 0.6]], ink, 0.4);   // > <
    if (!scarf) backstitch(g, [[14.6, 13.3], [15.3, 12.8], [16, 13.4], [16.7, 12.8], [17.4, 13.3]], "red_0", 0.38, { flat: true });
    for (const [x, y, a] of [[26, 6, 0.3], [4.6, 4.6, -0.4]]) cross(g, x, y, 1.1, "damage", { flat: true, rot: a });
  } else if (mood === "angry") {
    dot(L, ey + 0.1, 0.55); dot(R, ey + 0.1, 0.55);
    hatch(g, [[13, 8.5, 15.3, 9.4], [19, 8.5, 16.7, 9.4]], ink, 0.46);                                                    // brows pulled down
    if (!scarf) backstitch(g, [[14.9, 13.3], [16, 12.9], [17.1, 13.3]], "red_0", 0.38, { flat: true });
  } else if (mood === "worried") {
    dot(L, ey, 0.55); dot(R, ey, 0.55);
    hatch(g, [[13, 9.2, 15.2, 8.4], [19, 9.2, 16.8, 8.4]], ink, 0.36);                                                    // brows tilted up
    if (!scarf) backstitch(g, smooth([[15, 13.4], [16, 12.9], [17, 13.4]], false, 3), "red_0", 0.34, { flat: true });
    paper(g, smooth([[21.2, 6.6], [22, 8.2], [21.2, 9], [20.4, 8.2]], true, 3), "block", { shadow: false, tone: 0, jitter: 0.03, ink: 0.2 });          // a bead of sweat
  } else {
    dot(L, ey, 0.55); dot(R, ey, 0.55);
    if (!scarf) backstitch(g, [[15, 12.9], [16, 13.3], [17, 12.9]], "red_0", 0.3, { flat: true });
  }
}
function hood(g, scarf, mood = "calm") {
  paper(g, [[18.5, 2.4], [24.8, 0.4], [23, 6.2]], "red_0", { lift: 0.4, blur: 0.8, jitter: 0.08 });         // the hood's point
  paper(g, smooth([[16, 1.4], [21.6, 3.2], [24.2, 9], [22, 14.6], [16, 16.6], [10, 14.6], [7.8, 9], [10.4, 3.2]]), "red_1", { tone: 0.2, lift: 0.8, blur: 1.4 });
  satin(g, smooth([[9.4, 5.6], [12.4, 2.9], [16, 2.2], [14.4, 3.9], [11.6, 6.2], [10.4, 9.4]]), "red_2", { angle: -0.9, spacing: 0.38, shadow: false, outline: false });
  // her face in the shadow of the hood
  paper(g, ell(16, 10.2, 4.4, 4.7), "folk_1", { shadow: 0.6, lift: 0.2, blur: 0.9, jitter: 0.05, tone: 0.14 });
  paper(g, smooth([[11.7, 9.4], [12.6, 6.4], [16, 5.3], [19.4, 6.4], [20.3, 9.4], [18, 7.9], [15.2, 8.3], [13, 8]]), "folk_3", { shadow: false, jitter: 0.06 });
  if (scarf) {
    paper(g, [[11.4, 11.2], [20.6, 11.2], [20.2, 14.6], [16, 15.6], [11.8, 14.6]], "night_1", { lift: 0.3, blur: 0.6, jitter: 0.08 });
    hatch(g, [[13, 12.6, 15, 12.9], [17, 12.9, 19, 12.6]], "wolf_1", 0.32);
  }
  face(g, mood, scarf);
  stitch(g, ell(16, 10.2, 5.3, 5.6), { color: "red_2", len: 1.0, gap: 0.8, width: 0.34 });
  knot(g, 16, 17, 0.75, "folk_0");                                                           // the clasp
}

const bastion = (mood) => (g) => {
  // the axe, slung across her back (drawn first so the cloak covers the handle)
  paper(g, [[21.6, 26], [26.2, 4.6], [27.6, 4.9], [23.2, 26.4]], "folk_2", { lift: 0.4, blur: 0.8, jitter: 0.06 });
  paper(g, smooth([[23.6, 3.2], [27.6, 1.2], [31, 3.4], [31.2, 9], [28.2, 7.6], [24.6, 8.2]]), "wolf_2", { tone: 0.3, lift: 0.5 });
  hatch(g, [[30.4, 3.8, 30.5, 8.2]], "light_0", 0.4);
  boots(g); cloak(g, false); hood(g, false, mood);
  backstitch(g, [[9.4, 13.6], [22.4, 18.6]], "folk_3", 0.5);                                 // the axe strap
};
const hexweaver = (mood) => (g) => {
  boots(g); cloak(g, false); hood(g, false, mood);
  // the basket: woven, with a checked cloth and herbs peeking out
  backstitch(g, smooth([[2.6, 21.4], [3.6, 16.8], [6.6, 15.4], [9.6, 16.8], [10.6, 21.4]], false), "folk_3", 0.6);
  paper(g, ell(6.6, 21, 4.3, 1.5), "folk_0", { lift: 0.2, blur: 0.5, jitter: 0.05 });
  knot(g, 5, 20.2, 0.6, "poison"); knot(g, 7.6, 20, 0.6, "heal"); hatch(g, [[6.4, 20.6, 6.2, 18.6]], "forest_2", 0.35);
  paper(g, [[2.2, 21.4], [11, 21.4], [10, 27.6], [3.2, 27.6]], "folk_2", { tone: 0.22, lift: 0.5 });
  const w = []; for (let i = 0; i < 4; i++) w.push([3.4 + i * 2, 22.4, 4 + i * 2, 26.8]);
  hatch(g, w, "folk_3", 0.34); hatch(g, [[2.9, 23.4, 10.4, 23.4], [3.2, 25.6, 10.1, 25.6]], "folk_1", 0.34);
};
const trickster = (mood) => (g) => {
  boots(g); cloak(g, true); hood(g, true, mood);
  // patches from a dozen other cloaks
  const patch = (x, y, w, h, c, a) => {
    g.save(); g.translate(x + w / 2, y + h / 2); g.rotate(a); g.translate(-x - w / 2, -y - h / 2);
    paper(g, rr(x, y, w, h, 0.5), c, { lift: 0.25, blur: 0.5, jitter: 0.08, stitch: "folk_0", inset: 0.55, st: { len: 0.7, gap: 0.6, width: 0.26 } });
    g.restore();
  };
  patch(8.6, 19.4, 4.2, 4, "folk_2", -0.2); patch(18.8, 20.6, 4.6, 3.6, "forest_2", 0.15); patch(13.6, 22.8, 3.2, 3, "wolf_1", 0.3);
  cross(g, 21.6, 16.4, 0.7, "folk_0");
};

const DRAW = { bastion, hexweaver, trickster };
// figure(g, cls, mood): draw her directly (screens.js uses this for the large conversation portraits)
export function figure(g, cls = "bastion", mood = "calm") { (DRAW[cls] || bastion)(MOODS.includes(mood) ? mood : "calm")(g); }
for (const cls of Object.keys(DRAW)) {
  def("red_" + cls, 32, 32, DRAW[cls]("calm"));
  for (const mood of MOODS.slice(1)) def(`red_${cls}_${mood}`, 32, 32, DRAW[cls](mood));
}
