// book.js: the loading screen is the closed storybook. Its cloth cover is embroidered while Python loads: a needle
// sews the gold border and a wreath of fir sprigs around Greymaw's head, so the thread IS the progress bar. When the
// game is ready his eyes open, and the cover swings open (CSS 3D, hinged at the spine) onto the title page.
// Everything is drawn with the same craft.js tools as the game. Reduced motion = the cover simply fades away.
import { paper, felt, stitch, cross, glow, fabric, vignette, hatch, knot, ell, rr, rng, mix, rgba, text, clearTextCache, clamp01 } from "./craft.js";
import { drawPixelWolf } from "./pixelwolf.js";

const W = 180, H = 320, CX = 96, CY = 160, RING = 55, WS = 1.4;   // WS: the pixel wolf's scale on the cover        // the cover is drawn in the game's own units
const el = () => document.getElementById("book");
let B = null;                                                // { base, thread, p, target, msg, wake, timer, ... }

function canvasIn(parent, cls, w, h) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2.5), s = (w * dpr) / W;
  const c = document.createElement("canvas");
  c.className = cls; c.width = Math.ceil(W * s); c.height = Math.ceil(H * s);
  const g = c.getContext("2d");
  g.setTransform(s, 0, 0, s, 0, 0); g.kk = s;
  parent.appendChild(c);
  return g;
}
const BORDER = rr(21, 11, 150, 298, 6);
function pointOn(pts, t) {            // a point (and direction) a fraction t around a closed outline
  const n = pts.length, len = []; let total = 0;
  for (let i = 0; i < n; i++) { const a = pts[i], b = pts[(i + 1) % n], l = Math.hypot(b[0] - a[0], b[1] - a[1]); len.push(l); total += l; }
  let want = clamp01(t) * total;
  for (let i = 0; i < n; i++) {
    if (want <= len[i] || i === n - 1) { const a = pts[i], b = pts[(i + 1) % n], f = len[i] ? Math.min(1, want / len[i]) : 0; return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, Math.atan2(b[1] - a[1], b[0] - a[0])]; }
    want -= len[i];
  }
  return [pts[0][0], pts[0][1], 0];
}

// The cloth, the binding, the pattern chalked on for the needle to follow, the title and the appliqué wolf.
function drawBase(g) {
  g.clearRect(0, 0, W, H);
  fabric(g, 0, 0, W, H, mix("night_1", "night_0", 0.15), "linen");
  vignette(g, 0, 0, W, H, 0.55);
  // the spine: a darker cloth strip, sewn on
  felt(g, [[0, 0], [15, 0], [15, H], [0, H]], mix("night_0", "wolf_0", 0.25), { shadow: 0.5, lift: 0.4, blur: 2, tone: 0.1, jitter: 0.02 });
  stitch(g, [[12.4, 6], [12.4, H - 6]], { color: "wolf_1", closed: false, len: 2.2, gap: 1.6, width: 0.5 });
  for (const y of [40, 96, 224, 280]) hatch(g, [[2.5, y, 9.5, y]], "wolf_0", 0.9);
  // worn leather corners
  for (const [x, y, sx, sy] of [[W, 0, -1, 1], [W, H, -1, -1]]) {
    paper(g, [[x, y], [x + sx * 24, y], [x, y + sy * 24]], mix("folk_3", "night_0", 0.25), { lift: 0.5, blur: 1.4, tone: 0.2, jitter: 0.06 });
    stitch(g, [[x + sx * 21, y + sy * 2.4], [x + sx * 2.4, y + sy * 21]], { color: "folk_1", closed: false, len: 1.5, gap: 1.2, width: 0.4 });
    knot(g, x + sx * 5, y + sy * 5, 0.9, "wolf_eye_0");
  }
  // the pattern, chalked on the cloth: where the thread will go
  stitch(g, BORDER, { color: rgba("light_1", 0.28), len: 1, gap: 1.8, width: 0.3, flat: true });
  stitch(g, ell(CX, CY, RING, RING), { color: rgba("light_1", 0.26), len: 1, gap: 1.8, width: 0.3, flat: true });
  // little cross-stitch stars
  const r = rng(12);
  for (let i = 0; i < 26; i++) { const x = 26 + r() * 140, y = 20 + r() * 284; if (Math.hypot(x - CX, y - CY) > RING + 9 && (y > 78 || y < 20) && y < 262) cross(g, x, y, 0.5 + r() * 0.7, r() < 0.75 ? "light_1" : "light_0", { flat: true }); }
  // the title, sewn letter by letter
  text(g, "The Wolf", CX, 26, "light_0", { align: "center", font: "title", size: 24, stitched: true, shadow: true });
  text(g, "That Remembers", CX, 52, "wolf_eye_0", { align: "center", font: "title", size: 14.6, stitched: true, shadow: true });
  hatch(g, [[CX - 40, 74, CX - 12, 74], [CX + 12, 74, CX + 40, 74]], "wolf_eye_0", 0.45); cross(g, CX, 74, 1.5, "wolf_eye_0");
  // a moon of pale cloth in the middle of the wreath; Greymaw (pixel art, drawThread) sits in it
  felt(g, ell(CX, CY, 42, 42), mix("night_1", "light_1", 0.16), { lift: 0.6, blur: 2.4, tone: 0.14, stitch: "wolf_1", inset: 1.6, st: { len: 1.4, gap: 1.2, width: 0.36 } });
  // a red ribbon marks the page: the only warm thing on the cover
  paper(g, [[150, -2], [158, -2], [158, 44], [154, 39], [150, 44]], "red_1", { lift: 0.9, blur: 1.8, tone: 0.22, jitter: 0.05 });
  stitch(g, [[154, 2], [154, 34]], { color: "red_2", closed: false, len: 1.4, gap: 1.4, width: 0.3 });
  text(g, "a storybook that learns you", CX, 231, "light_1", { align: "center", size: 6.4 });
}

// Everything the needle adds: border, wreath, the needle itself, the wolf waking, the little sewn label.
function drawThread(g, p, wake, msg, time) {
  g.clearRect(0, 0, W, H);
  stitch(g, BORDER, { color: "wolf_eye_0", len: 2.6, gap: 1.5, width: 0.62, progress: Math.max(0.001, p) });
  // the wreath: fir sprigs, one after another around the ring
  const N = 30, done = p * N, green = [], pale = [];
  for (let i = 0; i < N && i < done; i++) {
    const grow = clamp01(done - i), a = -Math.PI / 2 + (i / N) * Math.PI * 2, x = CX + Math.cos(a) * RING, y = CY + Math.sin(a) * RING;
    const tx = -Math.sin(a), ty = Math.cos(a), nx = Math.cos(a), ny = Math.sin(a), L = 5.4 * grow;
    (i % 2 ? pale : green).push([x - tx * L, y - ty * L, x + tx * L, y + ty * L]);
    for (let k = -1; k <= 1; k++) for (const sd of [-1, 1]) {
      const bx = x + tx * k * 3 * grow, by = y + ty * k * 3 * grow;
      (i % 2 ? pale : green).push([bx, by, bx + (nx * sd * 3.4 + tx * 1.8) * grow, by + (ny * sd * 3.4 + ty * 1.8) * grow]);
    }
  }
  hatch(g, green, "forest_2", 0.62); hatch(g, pale, mix("forest_2", "forest_1", 0.5), 0.62);
  for (let i = 2; i < N && i < done - 0.5; i += 5) { const a = -Math.PI / 2 + (i / N) * Math.PI * 2; knot(g, CX + Math.cos(a) * (RING + 0.5), CY + Math.sin(a) * (RING + 0.5), 1, "red_1"); }
  // the needle and its loose thread, at the end of the border seam
  if (p < 0.995) {
    const [x, y, a] = pointOn(BORDER, p), bob = Math.sin(time * 9) * 1.4;
    g.save(); g.translate(x, y); g.rotate(a - 0.5);
    g.strokeStyle = rgba("wolf_eye_0", 0.9); g.lineWidth = 0.5; g.lineCap = "round";
    g.beginPath(); g.moveTo(0, 0); g.quadraticCurveTo(-6, 7 + bob, -15, 3 + bob * 0.5); g.stroke();
    g.shadowColor = "rgba(0,0,0,0.6)"; g.shadowBlur = 1.5 * (g.kk || 2); g.shadowOffsetY = 1 * (g.kk || 2);
    g.strokeStyle = "#DDE3EA"; g.lineWidth = 0.9; g.beginPath(); g.moveTo(-1, 0.4); g.lineTo(12 + bob * 0.4, -3.4); g.stroke();
    g.restore();
  }
  // Greymaw in the moon, the same pixel sprite as in the game: asleep while the needle sews, he wakes when the
  // story is ready. Drawn every frame here (not in drawBase) so he appears as soon as his sprite sheet loads.
  const s = WS, ox = CX - 31.5 * s, oy = CY - 28 * s - 6;
  g.save(); g.beginPath(); g.arc(CX, CY, 40.4, 0, 6.29); g.clip();
  const breath = !B?.still && Math.floor(time / 0.9) % 2 ? "idle2" : "idle1";
  const eyes = wake <= 0 ? "eyes_closed" : wake < 0.45 ? "eyes_half" : "eyes_open";
  if (wake > 0) for (const ex of [25.5, 38.5]) glow(g, ox + ex * s, oy + 28.5 * s, 12 * clamp01(wake), "wolf_eye_0", 0.45 * clamp01(wake));
  drawPixelWolf(g, [breath, eyes], ox, oy, s);
  g.restore();
  // a label sewn on at the bottom says what is happening
  paper(g, rr(CX - 60, 262, 120, 30, 2.4), "folk_0", { lift: 0.8, blur: 1.8, tone: 0.14, jitter: 0.08, stitch: "folk_3", inset: 1.5, st: { len: 1.5, gap: 1.2, width: 0.36 } });
  text(g, msg || "", CX, 266.6, "folk_3", { align: "center", size: 7.2, maxW: 110 });
  text(g, wake > 0 ? "tap anywhere, or wait" : "the first visit takes a little longer", CX, 278.6, mix("folk_3", "folk_1", 0.5), { align: "center", size: 5.6, maxW: 110 });
}

export function openBook() {
  const root = el();
  if (!root) return;
  const game = document.getElementById("game"), rect = game ? game.getBoundingClientRect() : null;
  const vw = window.innerWidth || 390, vh = window.innerHeight || 800;
  let w = rect && rect.width > 40 ? rect.width : Math.min(vw, (vh * W) / H), h = (w * H) / W;
  const left = rect && rect.width > 40 ? rect.left : (vw - w) / 2, top = rect && rect.width > 40 ? rect.top : (vh - h) / 2;
  const stage = root.querySelector(".stage");
  stage.innerHTML = "";
  const tome = document.createElement("div");
  tome.className = "tome";
  Object.assign(tome.style, { left: left + "px", top: top + "px", width: w + "px", height: h + "px" });
  const pages = document.createElement("div"); pages.className = "pages";          // the block of pages under the cover
  const cover = document.createElement("div"); cover.className = "cover";
  const front = document.createElement("div"); front.className = "front";
  const inside = document.createElement("div"); inside.className = "inside";
  const base = canvasIn(front, "base", w, h), thread = canvasIn(front, "thread", w, h), lining = canvasIn(inside, "lining", w, h);
  cover.append(front, inside); tome.append(pages, cover); stage.appendChild(tome);
  // the inside of the cover: marbled-ish endpaper with a sewn bookplate
  fabric(lining, 0, 0, W, H, "folk_1", "grain"); vignette(lining, 0, 0, W, H, 0.35, "folk_3");
  const r = rng(5);
  for (let i = 0; i < 46; i++) cross(lining, r() * W, r() * H, 1 + r() * 1.2, mix("folk_1", "folk_2", 0.6), { flat: true });
  paper(lining, rr(40, 120, 100, 62, 3), "folk_0", { lift: 0.6, blur: 1.6, tone: 0.12, stitch: "folk_3", inset: 2 });
  text(lining, "This book belongs to", 90, 132, "folk_3", { align: "center", size: 6.4 });
  text(lining, "Red", 90, 142, "red_1", { align: "center", font: "title", size: 17 });
  text(lining, "and to the Wolf who reads it", 90, 164, "folk_3", { align: "center", size: 5.8 });

  const still = !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
  B = { base, thread, p: still ? 1 : 0, target: 0.05, msg: "Threading the needle…", wake: 0, waking: false, t0: performance.now(), fonts: false, still, onOpen: null, opened: false };
  drawBase(base);
  const frame = () => {
    if (!B) return;
    const time = (performance.now() - B.t0) / 1000;
    if (!B.fonts && document.fonts && document.fonts.check('16px "IM Fell English SC"') && document.fonts.check('16px "Patrick Hand"')) { B.fonts = true; clearTextCache(); drawBase(B.base); }
    B.p += (B.target - B.p) * (B.still ? 1 : 0.07);                  // the needle never jumps, it sews toward the target
    if (B.target >= 1 && B.p > 0.985) B.p = 1;
    if (B.waking) B.wake = Math.min(1, B.wake + (B.still ? 1 : 0.045));
    drawThread(B.thread, B.p, B.wake, B.msg, time);
    if (B.waking && B.p >= 1 && B.wake >= 1 && !B.opened && time - B.wakeAt > (B.still ? 0 : 0.9)) swing();
  };
  B.timer = setInterval(frame, 33);            // (a timer, not rAF: it must also run in a background tab)
  frame();
  root.addEventListener("pointerdown", () => { if (B && B.waking && !B.opened) { B.p = 1; B.wake = 1; swing(); } });
}
function swing() {
  const root = el();
  if (!B || !root) return;
  B.opened = true;
  if (B.onOpen) { try { B.onOpen(); } catch (e) { console.error(e); } }
  root.classList.add(B.still ? "static" : "opening");
  root.classList.add("open");
  const timer = B.timer;
  setTimeout(() => { clearInterval(timer); root.remove(); B = null; }, B.still ? 350 : 1900);
}
// msg: what is loading; frac: 0..1 of the embroidery
export function bookProgress(msg, frac) {
  if (!B) return;
  if (msg) B.msg = msg;
  if (frac !== undefined) B.target = Math.max(B.target, Math.min(1, frac));
}
// The game is ready: finish the embroidery, wake the wolf, open the cover. onOpen runs as the cover starts to swing.
export function closeBook(instant = false, onOpen = null) {
  const root = el();
  if (!root) return;
  if (instant || !B) { if (B) clearInterval(B.timer); B = null; root.remove(); if (onOpen) onOpen(); return; }
  B.target = 1; B.onOpen = onOpen; B.waking = true; B.wakeAt = (performance.now() - B.t0) / 1000;
}
