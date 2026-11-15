// book.js: the loading screen is a pop-up book. While Python loads, a storybook opens and paper layers stand up
// from the page: the far forest, the trees with Greymaw's eyes among them, Grandmother's cottage, and Red on the path.
// It is plain HTML/CSS 3D (rotateX at the fold); every layer is a canvas drawn with the same craft.js paper tools.
// Reduced motion = the book is simply shown open.
import { paper, felt, stitch, cross, glow, fabric, vignette, hatch, knot, smooth, ell, zig, rr, rng, mix, text } from "./craft.js";
import { paint } from "./sprites.js";
import { eyePair } from "./art/patterns/wolf.js";

const el = () => document.getElementById("book");
function layer(cls, bw, hUnits, draw, style = {}) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2), s = (bw * dpr) / 180;
  const c = document.createElement("canvas");
  c.width = Math.ceil(180 * s); c.height = Math.ceil(hUnits * s);
  const g = c.getContext("2d");
  g.setTransform(s, 0, 0, s, 0, 0); g.kk = s;
  try { draw(g, hUnits); } catch (e) { console.error("book layer", e); }
  const d = document.createElement("div");
  d.className = cls;
  d.style.width = bw + "px"; d.style.height = (bw * hUnits) / 180 + "px";
  for (const [k, v] of Object.entries(style)) d.style.setProperty(k, v);
  d.appendChild(c);
  return d;
}
function pines(g, y, color, seed, hMin, hMax) {
  const r = rng(seed), pts = [[-4, y + 30]];
  for (let x = -4; x < 186;) { const w = 9 + r() * 10, h = hMin + r() * (hMax - hMin); pts.push([x, y], [x + w * 0.5, y - h], [x + w, y]); x += w; }
  pts.push([186, y + 30]);
  paper(g, pts, color, { lift: 0.6, blur: 2, tone: 0.14 });
}

export function openBook() {
  const root = el();
  if (!root) return;
  const stage = root.querySelector(".stage");
  const vw = window.innerWidth || 390, vh = window.innerHeight || 800;
  const bw = Math.round(Math.min(vw * 0.86, vh * 0.52, 440)), fd = Math.round(bw * 0.74), bh = Math.round(bw * 0.8);
  const floor = document.createElement("div");
  floor.className = "floor";
  Object.assign(floor.style, { width: bw + "px", height: fd + "px", left: (vw - bw) / 2 + "px", top: Math.round(vh * 0.47) + "px" });
  const U = (px) => (px * 180) / bw;                 // CSS px -> drawing units
  // the cover, a little bigger than the pages
  const cover = document.createElement("div");
  cover.className = "cover";
  Object.assign(cover.style, { width: bw + 16 + "px", height: fd + bh + 16 + "px", left: "-8px", top: -bh - 8 + "px", transformOrigin: "50% 50%" });
  floor.appendChild(cover);
  // the page lying flat: the path through the grass, on parchment
  const ground = layer("ground", bw, U(fd), (g, h) => {
    fabric(g, 0, 0, 180, h, "folk_0", "grain"); vignette(g, 0, 0, 180, h, 0.25, "folk_2");
    felt(g, smooth([[8, 4], [172, 4], [176, h * 0.62], [150, h - 12], [30, h - 12], [4, h * 0.62]], true, 8), mix("forest_1", "night_0", 0.2), { lift: 0.5, blur: 1.6, tone: 0.2, stitch: "forest_2", inset: 2.4 });
    paper(g, smooth([[84, 4], [98, 4], [108, h * 0.3], [92, h * 0.55], [112, h - 12], [62, h - 12], [70, h * 0.55], [78, h * 0.3]], true, 6), "folk_2", { lift: 0.3, blur: 0.8, tone: 0.2 });
    const r = rng(2), tuft = [];
    for (let i = 0; i < 40; i++) { const x = 14 + r() * 152, y = 12 + r() * (h - 34); if (Math.abs(x - 90) > 22) tuft.push([x, y, x + (r() - 0.5) * 2, y - 3 - r() * 2]); }
    hatch(g, tuft, "forest_2", 0.5);
    text(g, "Once upon a time, a wolf learned to remember.", 90, h - 10, "folk_3", { align: "center", size: 5.6 });
  });
  ground.style.top = "0px";
  floor.appendChild(ground);
  // the page standing at the back: the night sky
  const back = layer("back", bw, U(bh), (g, h) => {
    fabric(g, 0, 0, 180, h, "folk_0", "grain"); vignette(g, 0, 0, 180, h, 0.25, "folk_2");
    g.save(); g.beginPath(); const b = rr(8, 8, 164, h - 12, 4); g.moveTo(b[0][0], b[0][1]); for (const p of b) g.lineTo(p[0], p[1]); g.closePath(); g.clip();
    fabric(g, 0, 0, 180, h, "night_1", "linen");
    const r = rng(6);
    for (let i = 0; i < 30; i++) cross(g, 12 + r() * 156, 12 + r() * (h * 0.6), 0.5 + r() * 0.7, r() < 0.7 ? "light_1" : "light_0", { flat: true });
    glow(g, 132, 40, 30, "light_0", 0.2);
    paper(g, ell(132, 40, 11, 11), "light_0", { lift: 0.3, blur: 1.6, tone: 0.2 });
    paper(g, ell(137, 37, 9.6, 9.6), "night_1", { shadow: false, tone: 0, kind: "linen" });
    pines(g, h - 4, mix("night_1", "forest_0", 0.45), 3, 20, 46);
    g.restore();
    stitch(g, rr(8, 8, 164, h - 12, 4), { color: "folk_3", len: 2, gap: 1.4, width: 0.5 });
  });
  back.style.top = -bh + "px";
  floor.appendChild(back);
  // the layers that stand up from the fold, nearest last
  const pops = [
    [0.07, 96, "-52deg", "0.55s", (g, h) => pines(g, h, mix("night_1", "forest_0", 0.85), 9, 40, 84)],
    [0.2, 112, "-50deg", "0.75s", (g, h) => {
      for (const [x, w, s] of [[6, 13, 1], [40, 8, 2], [128, 9, 3], [158, 15, 4]]) {
        paper(g, [[x, 8], [x + w, 8], [x + w * 1.15, h], [x - w * 0.15, h]], mix("forest_0", "night_0", 0.35), { lift: 0.8, blur: 2, tone: 0.12, jitter: 0.3 });
        felt(g, smooth([[x - 14, 22], [x + w / 2, 0], [x + w + 14, 22], [x + w + 8, 36], [x + w / 2, 42], [x - 8, 36]]), mix("forest_1", "night_0", 0.3 + s * 0.05), { lift: 0.8, blur: 2 });
      }
      // Greymaw, only a darker shape between the trunks, and his eyes
      paper(g, smooth([[62, h], [64, 76], [72, 58], [69, 40], [80, 54], [90, 51], [100, 54], [111, 40], [108, 58], [116, 76], [118, h]], true, 6), "night_0", { lift: 0.4, blur: 3, tone: 0, jitter: 0.4 });
      eyePair(g, 90, 68, 1, 1, 2.3);
      eyePair(g, 26, 60, 1, 1, 1.1); eyePair(g, 148, 52, 1, 1, 1.1); eyePair(g, 50, 84, 0.45, 1, 1);
    }],
    [0.4, 62, "-49deg", "0.95s", (g, h) => {          // Grandmother's cottage, far along the path
      paper(g, rr(118, h - 30, 44, 30, 1), "folk_2", { lift: 0.8, blur: 2, tone: 0.2 });
      paper(g, [[111, h - 28], [140, h - 54], [169, h - 28]], "folk_3", { lift: 0.7, blur: 1.6, tone: 0.2 });
      paper(g, rr(152, h - 56, 6, 16, 1), "folk_3", { lift: 0.4, blur: 1 });
      glow(g, 130, h - 16, 12, "wolf_eye_0", 0.5); paper(g, rr(125, h - 22, 10, 11, 1), "wolf_eye_1", { shadow: false }); hatch(g, [[130, h - 22, 130, h - 11], [125, h - 16.5, 135, h - 16.5]], "folk_3", 0.6);
      paper(g, rr(144, h - 20, 9, 20, 1), "folk_3", { shadow: false, tone: 0.3 }); knot(g, 150.6, h - 10, 0.8, "wolf_eye_0");
      stitch(g, [[113.4, h - 28.6], [140, h - 51.6], [166.6, h - 28.6]], { color: "folk_1", closed: false, len: 1.6, gap: 1.2, width: 0.45 });
    }],
    [0.6, 54, "-47deg", "1.15s", (g, h) => {          // Red, small, with the only warm color on the page
      paint(g, "red_hexweaver", 58, h - 48, 1.5);
      felt(g, [[10, h], ...zig([10, h - 1], [52, h - 1], 8, -7, rng(5)), [52, h]], mix("forest_2", "night_0", 0.2), { lift: 0.5, blur: 1.2 });
    }],
    [0.8, 20, "-44deg", "1.3s", (g, h) => {
      felt(g, [[100, h], ...zig([100, h - 1], [176, h - 1], 13, -9, rng(7)), [176, h]], mix("forest_2", "night_0", 0.3), { lift: 0.5, blur: 1.2 });
      for (const x of [112, 131, 158]) { hatch(g, [[x, h - 4, x, h - 13]], "forest_2", 0.5); knot(g, x, h - 14, 1.2, "light_0"); }
    }],
  ];
  for (const [depth, hU, up, delay, draw] of pops) {
    const d = layer("pop", bw, hU, draw, { "--up": up, "--d": delay });
    const hpx = (bw * hU) / 180;
    d.style.top = Math.round(fd * depth - hpx) + "px";
    floor.appendChild(d);
  }
  stage.appendChild(floor);
  const still = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (still) root.classList.add("static", "open");
  else setTimeout(() => root.classList.add("open"), 80);        // (a timer, not rAF: it must also run in a background tab)
}
// msg: what is loading; frac: 0..1 along the thread
export function bookProgress(msg, frac) {
  const root = el();
  if (!root) return;
  const m = root.querySelector("#bookmsg"), bar = root.querySelector(".thread i");
  if (m && msg) m.textContent = msg;
  if (bar && frac !== undefined) bar.style.width = Math.round(Math.max(0.06, Math.min(1, frac)) * 100) + "%";
}
export function closeBook(instant = false) {
  const root = el();
  if (!root) return;
  if (instant) { root.remove(); return; }
  root.classList.add("done");
  setTimeout(() => root.remove(), 1000);
}
