// main.js: boot, game loop, pointer input and the one place that talks to the Python game (via bridge.js).
// RULES NEVER LIVE HERE: we show `state`, and send back one of Python's `legal_actions`.
import { loadGame } from "./bridge.js";
import { setPalette, setScale, V, rgba, clearTextCache, easeInOut } from "./craft.js";
import { loadManifest } from "./sprites.js";
import "./art/patterns/index.js";
import { S, W, H, drawKeywordTip } from "./ui.js";
import { handleEvents } from "./events.js";
import { drawScreen, drawOverlays, drawSettingsLayer, screenName } from "./screens.js";
import { initAutoplay, autoStep } from "./autoplay.js";
import { initPlaytest, runEnded } from "./playtest.js";
import { audio } from "./audio.js";
import { openBook, bookProgress, closeBook } from "./book.js";

const params = new URLSearchParams(location.search);
const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");
const AUTO = params.has("autoplay");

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
audio.init(S.settings);

// ---------------------------------------------------------------------------
// talking to the game
// ---------------------------------------------------------------------------
function applyView(v) {
  S.view = v;
  S.ui.sel = null; S.ui.pick = null; S.ui.replace = null; S.ui.scroll = 0; S.ui.rem = null;
  if (v.state.phase !== "fight") { S.bubbles = null; S.barkKey = null; S.fx = []; S.sparks = []; S.queue = []; S.stamp = null; S.banner = null; S.intentKey = null; S.disp = {}; }
  handleEvents(v.events || []);
  if (v.done) {
    S.end = { ...v.summary };
    S.screen = "end"; S.inter = [];
    audio.sfx(S.end.won ? "victory" : "defeat", 0.3);
    // Rivals remember you across runs (design/RIVALS.md): keep their ledger on this device.
    try { const rp = S.game.rivalProfile(); if (rp) localStorage.setItem("wolf_rivals", rp); } catch (e) { /* storage blocked */ }
    // Unlocks between runs (A-035): count this run, keep the profile on this device, show what is new.
    try {
      const u = S.game.unlocks();
      if (u) { S.end.unlocks = u; S.unlockInfo = null; if (!S.autoplay) localStorage.setItem("wolf_unlocks", JSON.stringify(u.profile)); }
    } catch (e) { pushError(e); }
    try { runEnded(S.game.log()); } catch (e) { pushError(e); }      // playtest only: opens the survey
  }
}
S.act = (action) => {
  try {
    const f = S.view && S.view.state && S.view.state.fight;
    S.lastIntent = f && f.mnemos ? f.mnemos.intent : null;        // so the Wolf's move can be shown as it is played
    if (action && (action.type === "path" || action.type === "relic") && S.view && S.view.state) (S.trailLog = S.trailLog || {})[S.view.state.round] = action.type === "relic" ? "keepsake" : action.choice;   // for the trail map
    const v = S.game.act(action);
    if (v.error) pushError("game said: " + v.error);
    applyView(v);
  } catch (e) { pushError(e); }
};
S.start = (classId) => {
  try {
    const seed = S.autoplay ? S.autoplay.seedFor(S.runCount) : Date.now();      // each run gets its own seed
    S.log = []; S.fx = []; S.sparks = []; S.queue = []; S.cardFx = []; S.inter = []; S.eyesShown = 0; S.trailLog = {}; S.trail = null; S.eyeAnim = {}; S.end = null; S.stamp = null; S.banner = null;
    S.disp = {}; S.intentKey = null; S.anim = { wolf: null, red: null }; S.fightKey = null; S.hand = null; S.wolfCard = null; S.slashes = []; S.help = null;
    S.runCount++;
    let rivals = "{}";                                     // rivals ON; "{}" = a fresh ledger
    try { rivals = localStorage.getItem("wolf_rivals") || "{}"; } catch (e) { /* storage blocked */ }
    let unlocks = "{}";                                    // unlocks ON; "{}" = a first-time player (A-035)
    try { unlocks = localStorage.getItem("wolf_unlocks") || "{}"; } catch (e) { /* storage blocked */ }
    const open = (S.unlockInfo && S.unlockInfo.tiers) || [0];
    const tier = open.includes(S.ui.tier) ? S.ui.tier : 0;
    const v = S.game.newRun(classId, seed, tier, null, true, rivals, unlocks);     // condition null: assigned from the seed, never shown
    S.screen = "run";
    applyView(v);
  } catch (e) { pushError(e); }
};
S.restart = () => { S.end = null; S.inter = []; S.screen = "class"; S.ui.pick = null; };

// ---------------------------------------------------------------------------
// drawing
// ---------------------------------------------------------------------------
function update() {
  S.t++;
  if (S.flash.wolf > 0) S.flash.wolf--;
  if (S.flash.red > 0) S.flash.red--;
  if (S.dim > 0) S.dim--;
}
function runQueue() {
  if (!S.queue.length) return;
  const due = S.queue.filter((q) => q.at <= S.time);
  if (!due.length) return;
  S.queue = S.queue.filter((q) => q.at > S.time);
  for (const q of due) { try { q.fn(); } catch (e) { pushError(e); } }
}

// A page-turn between screens: the old page (a snapshot) folds away to the left over the new one.
const snap = document.createElement("canvas");
let lastName = null, turn = null;
const NO_TURN = new Set(["loading"]);

function render() {
  S.hits = [];
  const name = screenName(), still = S.settings.reduced || AUTO;
  if (name !== lastName) {
    if (lastName && !still && !NO_TURN.has(lastName) && !NO_TURN.has(name) && canvas.width > 4) {
      snap.width = canvas.width; snap.height = canvas.height;
      snap.getContext("2d").drawImage(canvas, 0, 0);
      turn = { t0: S.time, dur: 0.42 };
      audio.sfx("page");
    }
    lastName = name;
  }
  const k = V.k;
  ctx.setTransform(k, 0, 0, k, 0, 0); ctx.kk = k;
  ctx.globalAlpha = 1;
  ctx.fillStyle = "#0B0A14"; ctx.fillRect(0, 0, W, H);
  ctx.save();
  if (S.wob && !still) {           // big hits make the whole page wobble like shaken paper
    const age = S.time - S.wob.t0;
    if (age > 0.5) S.wob = null;
    else { const p = 1 - age / 0.5; ctx.translate(W / 2, H / 2); ctx.rotate(Math.sin(age * 38) * 0.011 * S.wob.amp * p); ctx.translate(-W / 2, -H / 2 + Math.sin(age * 31) * 1.3 * S.wob.amp * p); }
  }
  try { drawScreen(ctx); drawOverlays(ctx); drawKeywordTip(ctx, S.hover ? hitAt(S.hover) : null); } catch (e) { pushError(e); }
  ctx.restore();
  try { drawSettingsLayer(ctx); } catch (e) { pushError(e); }
  if (turn) {
    const age = S.time - turn.t0;
    if (age >= turn.dur || still) turn = null;
    else {
      const p = easeInOut(age / turn.dur), edge = W * (1 - p);
      ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.drawImage(snap, 0, 0, snap.width, snap.height, 0, 0, canvas.width * (1 - p), canvas.height);
      ctx.restore();
      const sh = ctx.createLinearGradient(0, 0, edge, 0);
      sh.addColorStop(0, rgba("night_0", 0.1 + p * 0.5)); sh.addColorStop(1, rgba("night_0", p * 0.2));
      ctx.fillStyle = sh; ctx.fillRect(0, 0, edge, H);
      const cast = ctx.createLinearGradient(edge, 0, edge + 16, 0);
      cast.addColorStop(0, "rgba(0,0,0,0.55)"); cast.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = cast; ctx.fillRect(edge, 0, 16, H);
      ctx.fillStyle = "rgba(255,255,255,0.25)"; ctx.fillRect(edge - 0.5, 0, 0.6, H);
    }
  }
}

function tick() {
  update();
  if (S.autoplay) { try { autoStep(); } catch (e) { pushError(e); } }
}

// ---------------------------------------------------------------------------
// scaling: the 180 x 320 page fills the window (letterboxed), drawn at the screen's real resolution
// ---------------------------------------------------------------------------
const MAX_K = 5.5;            // device pixels per logical unit: sharp, but not so many pixels that phones stutter
function resize() {
  const vw = window.innerWidth || 360, vh = window.innerHeight || 640;
  const cssH = Math.min(vh, (vw * H) / W), cssW = (cssH * W) / H;
  const dpr = Math.min(window.devicePixelRatio || 1, 3);
  const k = Math.max(1, Math.min(MAX_K, (cssH * dpr) / H));
  canvas.style.width = cssW + "px"; canvas.style.height = cssH + "px";
  const cw = Math.round(W * k), ch = Math.round(H * k);
  if (canvas.width !== cw || canvas.height !== ch) { canvas.width = cw; canvas.height = ch; }
  setScale(cw / W);
  turn = null;
}
let resizeTimer = null;
window.addEventListener("resize", () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(resize, 120); });

// ---------------------------------------------------------------------------
// input: tap, plus vertical drag for scrolling lists
// ---------------------------------------------------------------------------
function toLogical(ev) {
  const r = canvas.getBoundingClientRect();
  return { x: ((ev.clientX - r.left) * W) / r.width, y: ((ev.clientY - r.top) * H) / r.height };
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
  audio.unlock();
  const p = toLogical(ev);
  drag = { y: p.y, scroll0: S.ui.scroll, moved: false };
  const h = hitAt(p);
  // a press on a card in a fight may become a swipe: the card follows the finger (screens.js draws it)
  if (h && h.meta && h.meta.kind === "card" && S.view && S.view.state && S.view.state.phase === "fight") {
    drag.card = h.meta.slot;
    S.cardDrag = { slot: h.meta.slot, x: p.x, y: p.y, x0: p.x, y0: p.y, moved: false, vx: 0, vy: 0 };
  }
  S.pressed = h ? { x: h.x, y: h.y, w: h.w } : null;
  try { canvas.setPointerCapture(ev.pointerId); } catch (e) { /* ignore */ }
  ev.preventDefault();
});
canvas.addEventListener("pointermove", (ev) => {
  if (!drag) return;
  const p = toLogical(ev);
  const dg = S.cardDrag;
  if (drag.card !== undefined && dg) {
    if (Math.hypot(p.x - dg.x0, p.y - dg.y0) > 5) { dg.moved = drag.moved = true; S.pressed = null; }
    dg.vx = p.x - dg.x; dg.vy = p.y - dg.y; dg.x = p.x; dg.y = p.y;
    return;
  }
  if (Math.abs(p.y - drag.y) > 3 && S.scrollable) {
    drag.moved = true; S.pressed = null;
    S.ui.scroll = Math.max(0, Math.min(S.ui.maxScroll, drag.scroll0 - (p.y - drag.y)));
  }
});
const endPress = (ev, cancel) => {
  if (!drag) return;
  const p = toLogical(ev);
  const moved = drag.moved;
  const dg = S.cardDrag;
  if (drag.card !== undefined && dg) {
    S.cardDrag = null;
    if (moved) {
      drag = null; S.pressed = null;
      const up = dg.y0 - p.y, flick = dg.vy < -4 && up > 12;           // far enough up, or a quick flick up
      if (!cancel && (up >= S.swipeMin || flick)) { try { S.swipePlay(dg.slot, p.x, p.y); } catch (e) { pushError(e); } }
      else S.cardBack = { slot: dg.slot, x: p.x - 29, y: p.y - 45, t0: S.time };
      return;
    }
  }
  drag = null;
  const h = hitAt(p);
  const was = S.pressed;
  S.pressed = null;
  if (!cancel && !moved && h && was && was.x === h.x && was.y === h.y) {
    if (h.meta.kind !== "card" && h.meta.sfx !== "none") audio.sfx(h.meta.sfx || "click");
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
  try {
    const pal = await (await fetch("palette.json")).json();
    setPalette(pal);
    await loadManifest("art/manifest.json");
  } catch (e) { pushError(e); S.loadErr = "could not read the palette"; }
  resize();
  if (AUTO) closeBook(true);
  else { try { openBook(); } catch (e) { pushError(e); } }
  // handwriting and storybook fonts (open-licensed, see CREDITS.md); the game still works if they fail to load
  try {
    await Promise.race([
      Promise.all([document.fonts.load('16px "Patrick Hand"'), document.fonts.load('16px "IM Fell English SC"')]),
      new Promise((res) => setTimeout(res, 2500)),
    ]);
  } catch (e) { /* fall back to system fonts */ }
  clearTextCache();
  if (AUTO) setInterval(() => { S.time += 1 / 30; runQueue(); tick(); render(); }, 6);
  else {
    let last = performance.now(), acc = 0;
    const timer = params.has("timer");             // dev: ?timer=1 drives the loop with a timer (a hidden tab pauses rAF)
    const loop = (now) => {
      if (!timer) requestAnimationFrame(loop);
      if (now - last < 15) return;                 // at most ~60 pictures a second, even on a 120 Hz screen (battery)
      const dt = Math.min(0.1, (now - last) / 1000);
      last = now; acc += dt; S.time += dt;
      runQueue();
      let n = 0;
      while (acc >= 1 / 30 && n++ < 4) { tick(); acc -= 1 / 30; }
      if (acc > 0.2) acc = 0;
      render();
    };
    if (timer) setInterval(() => loop(performance.now()), 16); else requestAnimationFrame(loop);
  }
  try {
    let step = 0;
    S.game = await loadGame((m) => { S.loadMsg = m; step++; bookProgress(m, step / 4); });
    S.classes = S.game.classes();
    S.content = S.game.content();
    initPlaytest(params);
    bookProgress("The story begins…", 1);
    S.screen = "title";
    if (AUTO) initAutoplay(params);
    else if (!params.has("book")) closeBook(false, () => { S.titleT0 = null; });      // the cover opens onto the title page (?book=1 keeps it shut, dev)
  } catch (e) {
    S.loadErr = String(e && e.message ? e.message : e);
    bookProgress("The forest would not wake. This game needs an internet connection the first time.", 0.06);
    setTimeout(() => closeBook(true), 3500);
    pushError(e);
  }
}
window.WOLF = { S, audio };
// dev only (web/dev_server.py): save the canvas as reports/screenshots/<name>.png for the visual review loop
window.WOLF.shot = (name) => new Promise((res) => canvas.toBlob((b) => fetch("/__shot/" + name, { method: "POST", body: b }).then((r) => r.json()).then(res, () => res({ ok: false })), "image/png"));
boot();
