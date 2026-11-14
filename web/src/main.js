// main.js: boot, game loop, pointer input and the one place that talks to the Python game (via bridge.js).
// RULES NEVER LIVE HERE: we show `state`, and send back one of Python's `legal_actions`.
import { loadGame } from "./bridge.js";
import { setPalette, rect, text, frame, dither } from "./gfx.js";
import { loadManifest } from "./sprites.js";
import { S, W, H, drawFx } from "./ui.js";
import { handleEvents } from "./events.js";
import { drawScreen } from "./screens.js";
import { initAutoplay, autoStep } from "./autoplay.js";
import { initPlaytest, runEnded } from "./playtest.js";

const params = new URLSearchParams(location.search);
const canvas = document.getElementById("game");
canvas.width = W; canvas.height = H;
const ctx = canvas.getContext("2d");
ctx.imageSmoothingEnabled = false;

// ---------------------------------------------------------------------------
// errors (collected so autoplay can report them)
// ---------------------------------------------------------------------------
function pushError(e) {
  const msg = String(e && e.stack ? e.stack : e).slice(0, 400);
  S.errors.push(msg);
  console.error(msg);
}
window.addEventListener("error", (ev) => pushError(ev.error || ev.message));
window.addEventListener("unhandledrejection", (ev) => pushError(ev.reason));

// ---------------------------------------------------------------------------
// settings (per-viewer convenience only; wrapped in try/catch)
// ---------------------------------------------------------------------------
try {
  S.settings.reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const saved = JSON.parse(localStorage.getItem("wolf_settings") || "null");
  if (saved) Object.assign(S.settings, saved);
} catch (e) { /* storage blocked: defaults */ }
S.saveSettings = () => { try { localStorage.setItem("wolf_settings", JSON.stringify(S.settings)); } catch (e) { /* ignore */ } };

// ---------------------------------------------------------------------------
// talking to the game
// ---------------------------------------------------------------------------
function applyView(v) {
  S.view = v;
  S.ui.sel = null; S.ui.pick = null; S.ui.replace = null; S.ui.scroll = 0;
  if (v.state.phase !== "fight") { S.fx = []; S.stamp = null; S.banner = null; }
  handleEvents(v.events || []);
  if (v.done) {
    S.end = { ...v.summary };
    S.screen = "end"; S.inter = [];
    // Rivals remember you across runs (design/RIVALS.md): keep their ledger on this device.
    try { const rp = S.game.rivalProfile(); if (rp) localStorage.setItem("wolf_rivals", rp); } catch (e) { /* storage blocked */ }
    try { runEnded(S.game.log()); } catch (e) { pushError(e); }      // playtest only: opens the survey
  }
}
S.act = (action) => {
  try {
    const v = S.game.act(action);
    if (v.error) pushError("game said: " + v.error);
    applyView(v);
  } catch (e) { pushError(e); }
};
S.start = (classId) => {
  try {
    const seed = S.autoplay ? S.autoplay.seedFor(S.runCount) : Date.now();      // each run gets its own seed
    S.log = []; S.fx = []; S.inter = []; S.eyesShown = 0; S.eyeAnim = {}; S.end = null; S.stamp = null; S.banner = null;
    S.runCount++;
    let rivals = "{}";                                     // rivals ON; "{}" = a fresh ledger
    try { rivals = localStorage.getItem("wolf_rivals") || "{}"; } catch (e) { /* storage blocked */ }
    const v = S.game.newRun(classId, seed, 0, null, true, rivals);     // condition null: assigned from the seed, never shown
    S.screen = "run";
    applyView(v);
  } catch (e) { pushError(e); }
};
S.restart = () => { S.end = null; S.inter = []; S.screen = "class"; S.ui.pick = null; };

// ---------------------------------------------------------------------------
// drawing
// ---------------------------------------------------------------------------
function overlays(g) {
  if (S.screen !== "run" || S.inter.length || S.settingsOpen || S.view.state.phase !== "fight") return;
  drawFx(g);
  if (S.banner) {
    const age = S.t - S.banner.t0;
    if (age > S.banner.ttl) S.banner = null;
    else {
      rect(g, 0, 60, W, 26, "night_0"); frame(g, 0, 60, W, 26, "damage");
      text(g, S.banner.text, 90, 65, "damage", { align: "center", scale: 2 });
      text(g, S.banner.sub, 90, 78, "light_1", { align: "center" });
    }
  }
  if (S.stamp) {
    const age = S.t - S.stamp.t0;
    if (age > S.stamp.ttl) S.stamp = null;
    else {
      const flash = age < 2 && !S.settings.reduced;
      rect(g, 22, 52, 136, 24, flash ? "light_0" : "night_0");
      frame(g, 22, 52, 136, 24, S.stamp.color); frame(g, 24, 54, 132, 20, S.stamp.color);
      text(g, S.stamp.text, 90, 59, flash ? "night_0" : S.stamp.color, { align: "center", scale: 2 });
    }
  }
  if (S.dim > 0) dither(g, 0, 0, W, H, "night_0", S.t & 1);
}

function update() {
  S.t++;
  if (S.flash.wolf > 0) S.flash.wolf--;
  if (S.flash.red > 0) S.flash.red--;
  if (S.shake > 0) S.shake--;
  if (S.dim > 0) S.dim--;
}

function render() {
  S.hits = [];
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  rect(ctx, 0, 0, W, H, "night_0");
  let sx = 0, sy = 0;
  if (S.shake > 0 && !S.settings.reduced) { sx = (S.shake & 1) ? 2 : -2; sy = (S.shake & 2) ? 1 : -1; if (S.shake < 3) { sx = sx >> 1; sy = 0; } }
  ctx.save();
  ctx.translate(sx, sy);
  try { drawScreen(ctx); overlays(ctx); } catch (e) { pushError(e); }
  ctx.restore();
}

function tick() {
  update();
  render();
  if (S.autoplay) { try { autoStep(); } catch (e) { pushError(e); } }
}

// ---------------------------------------------------------------------------
// scaling: an integer factor in DEVICE pixels, so every logical pixel is a crisp square
// ---------------------------------------------------------------------------
function resize() {
  const dpr = window.devicePixelRatio || 1;
  const s = Math.max(1, Math.floor(Math.min((window.innerWidth * dpr) / W, (window.innerHeight * dpr) / H)));
  canvas.style.width = (W * s) / dpr + "px";
  canvas.style.height = (H * s) / dpr + "px";
}
window.addEventListener("resize", resize);

// ---------------------------------------------------------------------------
// input: tap, plus vertical drag for scrolling lists
// ---------------------------------------------------------------------------
function toLogical(ev) {
  const r = canvas.getBoundingClientRect();
  return { x: Math.floor(((ev.clientX - r.left) * W) / r.width), y: Math.floor(((ev.clientY - r.top) * H) / r.height) };
}
function hitAt(p) {
  for (let i = S.hits.length - 1; i >= 0; i--) {
    const h = S.hits[i];
    if (p.x >= h.x && p.x < h.x + h.w && p.y >= h.y && p.y < h.y + h.h) return h;
  }
  return null;
}
let drag = null;
canvas.addEventListener("pointerdown", (ev) => {
  const p = toLogical(ev);
  drag = { y: p.y, scroll0: S.ui.scroll, moved: false };
  const h = hitAt(p);
  S.pressed = h ? { x: h.x, y: h.y, w: h.w } : null;
  try { canvas.setPointerCapture(ev.pointerId); } catch (e) { /* ignore */ }
  ev.preventDefault();
});
canvas.addEventListener("pointermove", (ev) => {
  if (!drag) return;
  const p = toLogical(ev);
  if (Math.abs(p.y - drag.y) > 3 && S.scrollable) {
    drag.moved = true; S.pressed = null;
    S.ui.scroll = Math.max(0, Math.min(S.ui.maxScroll, drag.scroll0 - (p.y - drag.y)));
  }
});
const endPress = (ev, cancel) => {
  if (!drag) return;
  const p = toLogical(ev);
  const moved = drag.moved;
  drag = null;
  const h = hitAt(p);
  const was = S.pressed;
  S.pressed = null;
  if (!cancel && !moved && h && was && was.x === h.x && was.y === h.y) {
    try { h.fn(); } catch (e) { pushError(e); }
  }
};
canvas.addEventListener("pointerup", (ev) => endPress(ev, false));
canvas.addEventListener("pointercancel", (ev) => endPress(ev, true));
canvas.addEventListener("wheel", (ev) => {
  if (S.scrollable) { S.ui.scroll = Math.max(0, Math.min(S.ui.maxScroll, S.ui.scroll + Math.sign(ev.deltaY) * 18)); ev.preventDefault(); }
}, { passive: false });
canvas.addEventListener("contextmenu", (ev) => ev.preventDefault());

// ---------------------------------------------------------------------------
// boot
// ---------------------------------------------------------------------------
async function boot() {
  resize();
  try {
    const pal = await (await fetch("palette.json")).json();
    setPalette(pal);
    await loadManifest("art/manifest.json");
  } catch (e) { pushError(e); S.loadErr = "could not read the palette"; }
  // start drawing the loading screen right away
  if (params.has("autoplay")) setInterval(tick, 6);
  else {
    let last = performance.now(), acc = 0;
    const loop = (now) => {
      acc += now - last; last = now;
      let n = 0;
      while (acc >= 1000 / 30 && n++ < 4) { tick(); acc -= 1000 / 30; }
      if (acc > 200) acc = 0;
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  }
  try {
    S.game = await loadGame((m) => { S.loadMsg = m; });
    S.classes = S.game.classes();
    S.content = S.game.content();
    initPlaytest(params);
    S.screen = "title";
    if (params.has("autoplay")) initAutoplay(params);
  } catch (e) {
    S.loadErr = String(e && e.message ? e.message : e);
    pushError(e);
  }
}
window.WOLF = { S };
boot();
