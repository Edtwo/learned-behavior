// screens.js: every screen. Immediate-mode: each frame the active screen draws itself from S.view and
// registers tap targets with hit(). A tap calls S.act(action) with one of the Python-provided legal_actions.
// All drawing goes through craft.js (paper, thread, fabric) and the cached pieces in ui.js / sprites.js.
import {
  cached, blit, paper, felt, stitch, seam, knot, cross, hatch, glow, fabric, vignette, text, textW, wrap, paragraph,
  rr, ell, smooth, zig, shade, mix, rgba, rng, SIZE, LH, clamp01, easeOut, easeInOut, backOut,
} from "./craft.js";
import { getSprite, getFlash, anchor, drawSprite, hasSprite, hasImage, silhouette } from "./sprites.js";
import {
  S, W, H, PANEL, CARD_W, CARD_H, hit, button, panel, bar, icon, cardInfo, drawCard, drawFx, statusName, statusIconId, isPressed, veil, calm, fast, tag, costLabel,
} from "./ui.js";
import { wolfCenter, redCenter } from "./events.js";
import { PT, drawConsent, drawSurvey, drawDelete, titleExtras } from "./playtest.js";
import { eyePair } from "./art/patterns/wolf.js";
import { bandOfRound } from "./art/patterns/scenes.js";
import { figure } from "./art/patterns/red.js";
import { audio } from "./audio.js";
import { drawComic } from "./comic.js";
import { pixelRedReady, drawPixelRed } from "./pixelred.js";
import { pixelWolfReady, drawPixelWolf, drawPixelCreature } from "./pixelwolf.js";
import { drawPixelForest, drawPixelFloor } from "./pixelworld.js";
import { pixelTitleReady, drawPixelTitleScene, pixelButton } from "./pixeltitle.js";
import { PIXEL_UI, drawPixelPage, drawPixelText, pixelRule, pixelBox, drawPixelPic } from "./pixelui.js";
import { bark, foeKey, drawBubbles, speech } from "./bubbles.js";
import { drawTrail } from "./trail.js";

const legal = () => (S.view && S.view.legal_actions) || [];
const findAct = (pred) => legal().find(pred);
const pathName = (r) => (S.content.path_names[r - 1] || `Round ${r}`);
const rnd = (a, b) => a + Math.floor(Math.random() * (b - a + 1));
const SMALL = { size: 6.6, lineHeight: 7.3 }, TINY = { size: 6.1 };     // UI pass 2026-11-26: was 6.2 / 5.6 (about 12px on a phone)
const cap = (s) => String(s).charAt(0).toUpperCase() + String(s).slice(1);

// ---------------------------------------------------------------------------
// Blinking: each eye pair has its own random timer. frames 0-1 half, 2-4 closed, 5-6 half.
// ---------------------------------------------------------------------------
function eyeState(key, lo = 70, hi = 240) {
  if (S.settings.reduced) return "open";
  let b = S.blink[key];
  if (!b) b = S.blink[key] = { next: S.t + rnd(lo, hi), f: -1, at: S.t };
  if (b.at !== S.t) {
    b.at = S.t;
    if (b.f >= 0) { b.f++; if (b.f >= 7) { b.f = -1; b.next = S.t + rnd(lo, hi); } }
    else if (S.t >= b.next) b.f = 0;
  }
  if (b.f < 0) return "open";
  return b.f < 2 || b.f > 4 ? "half" : "closed";
}
const OPEN = { open: 1, half: 0.45, closed: 0 };

// A pair of eyes in the dark at (cx, cy). A new pair is stitched in thread by thread (S.eyeAnim), then opens.
function habitPair(g, cx, cy, key, s = 1, since = null) {
  if (since !== null) {
    const age = S.time - since;
    if (age < 0) return;
    if (age < 0.9 && !calm()) { eyePair(g, cx, cy, 0.9, clamp01(age / 0.9), s * 1.5); return; }
    if (age < 1.2 && !calm()) { glow(g, cx, cy, 10 * s, "wolf_eye_1", 0.5 * (1 - (age - 0.9) / 0.3)); }
  }
  const st = eyeState(key, 50, 200);
  if (hasImage("eyes_dark_" + st) || s === 1) { const c = getSprite("eyes_dark_" + st); blit(g, c, cx - 4.5 * s, cy - 2 * s, s === 1 ? undefined : { w: 9 * s, h: 4 * s }); }
  else eyePair(g, cx, cy, OPEN[st], 1, s);
}
function drawHabitEyes(g, n, ox, oy) {
  const anchors = anchor("wolf_habit_eyes");
  for (let i = 0; i < Math.min(8, n); i++) {
    const [ax, ay] = anchors[i], a0 = S.eyeAnim[i];
    if (a0 !== undefined && S.time - a0 > 1.4) delete S.eyeAnim[i];
    habitPair(g, ox + ax, oy + ay, "h" + i, 1, a0 === undefined ? null : a0);
  }
}

// ---------------------------------------------------------------------------
// The Wolf: a layered paper puppet. It breathes, blinks, lunges, flinches and staggers.
// ---------------------------------------------------------------------------
// Greymaw grows up over the run: pup, yearling, grown wolf, old wolf (two rounds each in an 8-round run)
export const wolfStage = (round, rounds = 8) => Math.max(0, Math.min(3, Math.floor(((round - 1) * 4) / Math.max(1, rounds))));
const STAGE_SIZE = [0.84, 0.86, 0.95, 1.04];
// o: {stage (0 young .. 2 old), gown, jaws, eyes, dizzy, crouch (about to Pounce), lean, calm, alpha, grow}
function drawWolf(g, st, ox, oy, o = {}) {
  const t = S.time, still = calm(), stage = o.stage ?? 2, size = (o.grow ?? 1) * STAGE_SIZE[stage] * (1 + (o.lean || 0) * 0.012);
  let rot = 0, sx = size, sy = size * (still ? 1 : 1 + 0.012 * Math.sin(t * 1.7)), dx = 0, dy = 0, head = still ? 0 : 0.6 * Math.sin(t * 1.7 + 0.9);
  let tilt = still || o.calm ? 0 : 0.028 * Math.sin(t * 0.63) + 0.012 * Math.sin(t * 1.9);
  if (o.crouch && !still) { sy *= 0.955; dy += 1.5; head += 2.2 + 0.6 * Math.sin(t * 5.2); tilt *= 0.3; }      // coiled to spring
  const a = S.anim.wolf;
  if (a && !still && !o.calm) {
    const age = t - a.t0;
    if (a.type === "lunge" && age < 0.4) { const p = Math.sin(Math.PI * Math.min(1, age / 0.4)), snap = age < 0.12 ? -(age / 0.12) : 1; sx += 0.2 * size * p; sy += 0.2 * size * p; dy += 15 * p * Math.max(0, snap) - 3 * Math.max(0, -snap); head += 3 * p; }
    else if (a.type === "hurt" && age < 0.42) { const p = 1 - age / 0.42; rot = 0.07 * Math.sin(age * 42) * p; dx = -3 * Math.sin(age * 30) * p; dy -= 2.4 * p; sx *= 1 - 0.04 * p; }
    else if (a.type === "stagger" && age < 1.1) { const p = age / 1.1; rot = -0.13 * Math.sin(Math.PI * p) + 0.03 * Math.sin(age * 24) * (1 - p); dx = -5 * Math.sin(Math.PI * p); head -= 2 * Math.sin(Math.PI * p); }
  }
  g.save();
  if (o.alpha !== undefined) g.globalAlpha *= o.alpha;
  g.translate(ox + 48 + dx, oy + 96 + dy); g.rotate(rot); g.scale(sx, sy); g.translate(-48, -96);
  // pixel beasts, elites and rivals (art/pixel/creatures_sheet.png) stand in the Wolf's place, upright
  const creature = st && st.enemy === "rival" && st.rival ? "rival_" + st.rival.archetype : st && st.beast ? st.beast.id : null;
  if (creature) {
    g.restore(); g.save();
    if (o.alpha !== undefined) g.globalAlpha *= o.alpha;
    g.translate(ox + 48 + dx, oy + 96 + dy); g.scale(sx, sy); g.translate(-48, -96);
    const flash = S.flash.wolf > 0 && !still ? 0.75 : 0;
    const ok = drawPixelCreature(g, creature, head > 0.3, 0, 0, 1.5, { flash });
    if (ok) {
      if (o.dizzy && !still) for (let i = 0; i < 3; i++) { const an = t * 3.4 + i * 2.1; cross(g, 48 + Math.cos(an) * 20, 20 + Math.sin(an) * 5, 1.5, i === 1 ? "light_0" : "pounce"); }
      g.restore();
      return;
    }
    g.restore(); g.save();                // no pixel sprite: back to the old transform and drawing
    if (o.alpha !== undefined) g.globalAlpha *= o.alpha;
    g.translate(ox + 48 + dx, oy + 96 + dy); g.rotate(rot); g.scale(sx, sy); g.translate(-48, -96);
  }
  if (st && st.enemy === "rival" && st.rival) {        // a Hunt: one of the rivals, not the Wolf (design/RIVALS.md)
    const id = hasSprite("rival_" + st.rival.archetype) ? "rival_" + st.rival.archetype : "rival_gamekeeper";
    drawSprite(g, id, 0, 0);
    if (S.flash.wolf > 0 && !still) blit(g, getFlash(id), 0, 0, { alpha: 0.8 });
    g.restore();
    return;
  }
  if (pixelWolfReady()) {               // pixel Greymaw (art/pixel/wolf_sheet.png): frames and layers, no tilting
    g.restore(); g.save();
    if (o.alpha !== undefined) g.globalAlpha *= o.alpha;
    g.translate(ox + 48 + dx, oy + 96 + dy); g.scale(sx, sy); g.translate(-48, -96);
    const lunging = a && !still && !o.calm && a.type === "lunge" && t - a.t0 < 0.4;
    const pose = o.jaws || lunging ? "jaws" : head > 0.3 ? "idle2" : "idle1";
    const layers = [pose, "eyes_" + (o.eyes || eyeState("base", 90, 260))];
    if (o.gown) layers.push("nightcap");
    const flash = S.flash.wolf > 0 && !still && !o.calm ? 0.75 : 0;
    drawPixelWolf(g, layers, 0, 0, 1.5, { flash });
    if (o.crouch && !still) for (const ex of [38, 58]) glow(g, ex, 43.6, 9, "pounce", 0.3 + 0.2 * Math.sin(t * 5.2));
    if (o.dizzy && !still) for (let i = 0; i < 3; i++) { const an = t * 3.4 + i * 2.1; cross(g, 48 + Math.cos(an) * 20, 20 + Math.sin(an) * 5, 1.5, i === 1 ? "light_0" : "pounce"); }
    g.restore();
    return;
  }
  // a hand-made wolf_body / wolf_head image replaces every growth stage
  const own = (base) => (hasImage(base) || !hasSprite(base + "_" + stage) ? base : base + "_" + stage);
  const bodyId = own("wolf_body"), headId = own("wolf_head");
  drawSprite(g, bodyId, 0, 0);
  const ownHead = !hasImage("wolf_body") || hasImage("wolf_head");
  g.save(); g.translate(48, 60 + head); g.rotate(tilt); g.translate(-48, -60);
  if (ownHead) drawSprite(g, headId, 0, 0);
  if (o.gown) drawSprite(g, "wolf_gown", 0, 0);
  if (o.jaws) drawSprite(g, own("wolf_jaws"), 0, 0);
  if (o.crouch && !still) for (const ex of [38, 58]) glow(g, ex, 43.6, 9, "pounce", 0.3 + 0.2 * Math.sin(t * 5.2));
  drawSprite(g, own("wolf_eyes_" + (o.eyes || eyeState("base", 90, 260))), 0, 0);
  if (S.flash.wolf > 0 && !still && !o.calm) { blit(g, getFlash(bodyId), 0, -head, { alpha: 0.75 }); if (ownHead) blit(g, getFlash(headId), 0, 0, { alpha: 0.75 }); }
  g.restore();
  if (o.dizzy && !still) for (let i = 0; i < 3; i++) { const an = t * 3.4 + i * 2.1; cross(g, 48 + Math.cos(an) * 20, 20 + Math.sin(an) * 5, 1.5, i === 1 ? "light_0" : "pounce"); }
  g.restore();
}

// Red: a paper doll with a different way of standing for each upbringing; she recoils, hops and braces.
function drawRed(g, cls, x, y, o = {}) {
  const t = S.time, s = o.s || 1, still = calm() || o.still;
  let rot = 0, dx = 0, dy = 0, sx = 1, sy = 1;
  if (!still) {
    if (cls === "bastion") { rot = 0.014 * Math.sin(t * 1.1); sy = 1 + 0.01 * Math.sin(t * 1.5); }                     // planted, steady
    else if (cls === "hexweaver") { dy = 0.5 * Math.sin(t * 1.9); rot = 0.024 * Math.sin(t * 0.95); }                   // a gentle sway
    else { rot = 0.034 * Math.sin(t * 2.4) * (Math.sin(t * 0.7) > 0 ? 1 : 0.3); dx = 0.7 * Math.sin(t * 1.3); }           // restless, glancing
    const a = o.anim ? S.anim.red : null;
    if (a) {
      const age = t - a.t0;
      if (a.type === "hit" && age < 0.36) { const p = Math.sin(Math.PI * age / 0.36); dx -= 4 * p; rot -= 0.24 * p; }
      else if (a.type === "strike" && age < 0.26) { const p = Math.sin(Math.PI * age / 0.26); dx += 6 * p; dy -= 3.4 * p; rot += 0.2 * p; }
      else if (a.type === "heal" && age < 0.5) { const p = Math.sin(Math.PI * age / 0.5); dy -= 3.2 * p; sy += 0.05 * p; }
      else if (a.type === "block" && age < 0.3) { const p = Math.sin(Math.PI * age / 0.3); sy -= 0.07 * p; sx += 0.05 * p; }
    }
  }
  if (pixelRedReady()) {                // pixel Red (art/pixel/red_sheet.png): a frame per moment, no tilting
    const a = o.anim ? S.anim.red : null, age = a ? t - a.t0 : 9;
    let frame = still ? "idle1" : (Math.floor(t * 1.7) % 2 ? "idle2" : "idle1");
    if (a && age >= 0) {
      if (a.type === "strike" && age < 0.32) frame = "attack";
      else if (a.type === "hit" && age < 0.5) frame = "hurt";
      else if (a.type === "heal" && age < 0.7) frame = "heal";
      else if (a.type === "block" && age < 0.45) frame = "block";
    }
    if (o.mood === "hurt") frame = "hurt";
    const flash = o.anim && S.flash.red > 0 && !still ? 0.7 : 0;
    drawPixelRed(g, cls, frame, x + dx, y + dy, s, { flash });
    return;
  }
  const id = hasSprite("red_" + cls) ? "red_" + cls : "red_bastion";
  // her face shows what just happened
  const a2 = o.anim ? S.anim.red : null, age2 = a2 ? t - a2.t0 : 9;
  const mood = o.mood || (a2 && age2 >= 0 && age2 < 0.7 ? (a2.type === "hit" ? "hurt" : a2.type === "heal" ? "happy" : a2.type === "block" || a2.type === "strike" ? "angry" : "calm") : "calm");
  g.save();
  g.translate(x + 16 * s + dx, y + 31 * s + dy); g.rotate(rot); g.scale(sx, sy); g.translate(-16 * s, -31 * s);
  const mid = id + "_" + mood;
  drawSprite(g, mood !== "calm" && hasSprite(mid) && (hasImage(mid) || !hasImage(id)) ? mid : id, 0, 0, { s });
  if (o.anim && S.flash.red > 0 && !still) { const f = getFlash(id); blit(g, f, 0, 0, { w: 32 * s, h: 32 * s, alpha: 0.7 }); }
  g.restore();
}

// Red with a mood on her face, drawn sharp enough to be shown large (the conversation portraits)
export function redFigure(cls, mood = "calm", scale = 1) {
  const c = ["bastion", "hexweaver", "trickster"].includes(cls) ? cls : "bastion";
  return cached(`redfig|${c}|${mood}|${scale}`, 32, 32, 3, (q) => figure(q, c, mood), scale);
}

// Fireflies (twinkling cross-stitches) and drifting fog over the forest.
function ambient(g, band, top = 0, height = 128) {
  const still = calm(), t = still ? 0 : S.time, r = rng(31 + band);
  const fog = cached("fog", 130, 16, 0, (q) => {
    const gr = q.createRadialGradient(65, 8, 2, 65, 8, 65);
    gr.addColorStop(0, rgba("light_1", 0.2)); gr.addColorStop(1, rgba("light_1", 0));
    q.save(); q.scale(1, 0.25); q.fillStyle = gr; q.fillRect(0, 0, 130, 64); q.restore();
  });
  for (let i = 0; i < 3; i++) { const fx = ((r() * 300 + t * (4 + i * 2.2)) % 320) - 130, fy = top + height * (0.5 + i * 0.13); blit(g, fog, fx, fy, { alpha: 0.7 + band * 0.1 }); }
  for (let i = 0; i < 9; i++) {
    const bx = r() * 180, by = top + height * (0.3 + r() * 0.6), ph = r() * 6.28, sp = 0.4 + r() * 0.5;
    const x = bx + Math.sin(t * sp + ph) * 7, y = by + Math.cos(t * sp * 0.8 + ph) * 4, a = still ? 0.7 : 0.35 + 0.65 * Math.max(0, Math.sin(t * (1 + sp) + ph * 2));
    if (a < 0.05) continue;
    g.save(); g.globalAlpha *= a; glow(g, x, y, 3.2, "wolf_eye_1", 0.5); cross(g, x, y, 0.6, "wolf_eye_1", { flat: true }); g.restore();
  }
  if (!still) for (let i = 0; i < 5; i++) {            // a few leaves, always falling
    const sp = 5 + r() * 5, ph = r() * 40, life = ((t * sp + ph * 8) % (height + 20)), x = r() * 180 + Math.sin(t * 0.9 + ph) * 9, y = top - 8 + life, an = t * (1 + r()) + ph;
    hatch(g, [[x - Math.cos(an) * 1.5, y - Math.sin(an) * 0.9, x + Math.cos(an) * 1.5, y + Math.sin(an) * 0.9]], band >= 3 ? "forest_1" : "forest_2", 0.7);
  }
}

// ---------------------------------------------------------------------------
// Shared bits
// ---------------------------------------------------------------------------
function page(g) { if (!drawPixelPage(g)) blit(g, getSprite("scene_page"), 0, 0); }
function gear(g) {
  const hh = hit(160, 0, 20, 18, () => { S.settingsOpen = true; S.ui.confirmRestart = false; }, { ap: 0, id: "gear" });
  icon(g, "icon_gear", 166.5, 3.5 + (isPressed(hh) ? 0.6 : 0), 1.25);
}
function heading(g, title, sub) {
  page(g);
  if (PIXEL_UI) {                                   // pixel lettering and a pixel rule (pixelui.js)
    drawPixelText(g, title, 90, 3, 13, { top: "wolf_eye_1", bottom: "wolf_eye_0", outline: "night_0", shadow: "red_0", maxW: 150 });
    if (sub) text(g, sub, 90, 19.2, "light_1", { align: "center", size: 6, maxW: 164 });
    pixelRule(g, 14, 166, 27.5);
    return;
  }
  text(g, title, 90, 5, "wolf_eye_0", { align: "center", font: "title", size: 11.5, maxW: 150, shadow: true });
  if (sub) text(g, sub, 90, 18.4, "light_1", { align: "center", size: 6.2, maxW: 164 });
  seam(g, 14, 27.4, 166, 27.4, "wolf_1", { len: 2.2, gap: 1.5, width: 0.42 });
}
function chips(g, statuses, x, y, maxW) {
  let cx = x;
  for (const [k, v] of Object.entries(statuses || {}).sort()) {
    const label = `${statusName(k)} ${v}`, w = 10 + textW(label, SMALL) + 5;
    if (cx + w > x + maxW) break;
    icon(g, statusIconId(k), cx, y - 0.6);
    text(g, label, cx + 9.4, y, "light_0", SMALL);
    cx += w;
  }
  return cx > x;
}
function disc(g, cx, cy, r, c = "night_0") { blit(g, cached(`disc|${r}|${c}`, r * 2, r * 2, 3, (q) => felt(q, ell(r, r, r, r), c, { lift: 0.5, blur: 1.1, tone: 0.08, stitch: "wolf_1", inset: 1, st: { len: 1, gap: 0.9, width: 0.3 } })), cx - r, cy - r); }
function tween(key, target, rate = 0.25) {            // bars drain smoothly instead of jumping
  let v = S.disp[key];
  if (v === undefined || fast() || calm() || Math.abs(v - target) < 0.3) v = target; else v += (target - v) * rate;
  S.disp[key] = v;
  return v;
}

const INTENT_ICON = { attack: "intent_attack", defend: "intent_defend", buff: "intent_buff", debuff: "intent_debuff", heal: "intent_heal" };
const INTENT_COLOR = { attack: "damage", defend: "block", buff: "wolf_eye_0", debuff: "poison", heal: "heal", kairos: "pounce" };
const GAZE_WORD = ["lost", "guessing", "knows you", "certain"];      // from certainty 0..3

// The intent hangs from a thread on a paper tag; a new intent swings in.
// The Gaze in pixel art: a dark box with the Wolf's eye in it, shut (lost), half open (guessing), open (knows you),
// wide with a burning pupil (certain).
function pixelEye(g, cx, cy, level) {
  const x = Math.round(cx) - 11, y = Math.round(cy) - 11, R = (a, b, w, h, c) => { g.fillStyle = rgba(c, 1); g.fillRect(x + a, y + b, w, h); };
  pixelBox(g, x, y, 22, 22, "night_0", "wolf_0", null, level >= 3 ? "wolf_eye_0" : "wolf_0");
  if (level === 0) { R(5, 11, 12, 1, "wolf_2"); R(4, 10, 1, 1, "wolf_2"); R(17, 10, 1, 1, "wolf_2"); return; }
  const h = level === 1 ? 3 : level === 2 ? 6 : 8, top = 11 - Math.floor(h / 2);
  R(5, top + 1, 12, h - 2, "light_1"); R(7, top, 8, h, "light_1");               // the white of the eye
  R(8, top + (level === 1 ? 0 : 1), 6, Math.max(2, h - (level === 1 ? 0 : 2)), "wolf_eye_0");   // the amber iris
  R(10, top + (level === 1 ? 0 : 1), 2, Math.max(2, h - (level === 1 ? 0 : 2)), level >= 3 ? "damage" : "night_0");   // the slit
  R(8, top + 1, 1, 1, "wolf_eye_1");
  R(5, top - 1, 12, 1, "wolf_1");                                                 // the brow
}
function intentTag(g, kind, lbl, it) {
  const key = kind + "|" + lbl + "|" + (it.name || "");
  if (key !== S.intentKey) { S.intentKey = key; S.intentT0 = S.time; if (kind === "kairos") audio.sfx("charge"); }
  const age = S.time - S.intentT0, still = calm() || fast();
  const swing = still ? 0 : Math.exp(-age * 3.6) * Math.sin(age * 10) * 0.55, drop = still ? 1 : easeOut(age / 0.22);
  const color = INTENT_COLOR[kind] || "wolf_1", dark = kind === "kairos";
  const body = cached(`itag|${color}|${dark}`, 24, 39, 4, (q) => {
    seam(q, 12, 0, 12, 7, "folk_0", { len: 1.2, gap: 0.5, width: 0.4 });
    paper(q, [[5, 5], [19, 5], [24, 10], [24, 39], [0, 39], [0, 10]], dark ? mix("pounce", "night_0", 0.72) : "folk_0", { lift: 1, blur: 1.8, tone: 0.14, stitch: color, inset: 1.5, st: { len: 1.4, gap: 1, width: 0.42 } });
    q.fillStyle = "#0B0A14"; q.beginPath(); q.arc(12, 8.4, 1, 0, 6.3); q.fill();
  });
  const [ix, iy] = anchor("intent_icon");
  g.save();
  g.translate(ix + 12, iy - 4); g.rotate(swing); g.globalAlpha *= clamp01(drop * 1.5);
  g.translate(-12, (drop - 1) * 14);
  if (PIXEL_UI) {                                   // a pixel tag on a string, edged in the move's colour
    g.fillStyle = rgba("folk_0", 1); g.fillRect(11, -4, 1, 9);
    pixelBox(g, 0, 4, 24, 34, dark ? mix("pounce", "night_0", 0.72) : "folk_0", dark ? null : "light_0", dark ? null : "folk_1", color);
    g.fillStyle = rgba("night_0", 1); g.fillRect(11, 6, 2, 2);
  } else blit(g, body, 0, 0);
  if (kind === "kairos") {
    const pulse = calm() ? 0 : Math.sin(S.time * 5.2);
    g.save(); g.translate(12, 19.6); const sc = 1.06 + 0.07 * pulse; g.scale(sc, sc);
    drawSprite(g, pulse > 0 ? "intent_pounce_2" : "intent_pounce", -8, -8);
    g.restore();
  } else drawSprite(g, INTENT_ICON[kind] || "intent_attack", 4, 11.4);
  if (kind !== "kairos") text(g, lbl, 12, 28.4, shade(color, -0.52), { align: "center", size: lbl.length > 4 ? 6 : 8, maxW: 21 });
  else text(g, "pounce", 12, 30, "light_0", { align: "center", size: 6.2, maxW: 21 });
  g.restore();
}

// ---------------------------------------------------------------------------
// FIGHT
// ---------------------------------------------------------------------------
// The hand is fanned along the bottom of the forest picture, like cards held low (student's note 2026-11-17: the cards
// live IN the scene). Cards overlap; the chosen one is lifted up into the scene, straight and bigger (liftPos).
const FAN_Y = 239, CONTROLS_Y = 221;
function cardPos(i, n) {
  const cw = CARD_W, ch = CARD_H;
  const spread = n > 1 ? Math.min(46, (W - 6 - cw) / (n - 1)) : 0;
  const x0 = (W - (cw + spread * (n - 1))) / 2;
  const t = n > 1 ? (i / (n - 1)) * 2 - 1 : 0, k = Math.min(1, (n - 1) / 4);     // -1 left edge .. +1 right edge
  return { x: x0 + i * spread, y: FAN_Y + t * t * 7 * k, w: cw, h: ch, rot: t * 0.11 * k };
}
const LIFT_W = 72;
function liftPos(i, n) {
  const p = cardPos(i, n), h = (LIFT_W * CARD_H) / CARD_W;
  return { x: Math.max(40, Math.min(W - LIFT_W - 3, p.x + p.w / 2 - LIFT_W / 2)), y: FAN_Y - h - 8, w: LIFT_W, h, rot: 0 };   // x >= 40: never over Red
}
// on desktop the card under the mouse peeks up a little (phones: tap once to lift it)
function hoveredCard(n) {
  const q = S.hover;
  if (!q) return null;
  for (let i = n - 1; i >= 0; i--) { const p = cardPos(i, n); if (q.x >= p.x && q.x < p.x + p.w && q.y >= p.y - 8 && q.y < p.y + p.h) return i; }
  return null;
}
const TILT = [-0.012, 0.009, -0.006, 0.011, -0.009, 0.007, 0.004, -0.005];
function qmark(g, x, y) {            // "tap me and I explain myself"
  blit(g, cached("qmark", 7, 7, 2, (q) => { felt(q, ell(3.5, 3.5, 3.4, 3.4), "night_0", { lift: 0.3, blur: 0.8, stitch: "wolf_2", inset: 0.7, st: { len: 0.6, gap: 0.5, width: 0.2 } }); text(q, "?", 3.5, 0.3, "light_0", { align: "center", size: 6 }); }), x - 3.5, y - 3.5);
}
const HELP = {
  intent: ["The Wolf's next move", "This tag shows what the Wolf will do AFTER your turn. It decides before you act.\n\nA number is the damage coming at you (a blue number is Block it gains). Block it, or strike first.\n\nA violet eye with a ? is the Pounce."],
  gaze: ["The Gaze and the Pounce", "The eye shows how well the Wolf can guess you: lost, guessing, knows you, certain. It learns from your habits: do you attack, defend, heal or prepare?\n\n\"can pounce\" means it may Pounce: it bets on what you will do this turn and brings the perfect counter.\n\nGuessed right: PREDICTED, a critical hit. Guessed wrong: it misses and is Startled, so your hits hurt more. Break your habits and it misses."],
};

// A-054 (design/CLASSES_V2.md): each class's own resource, drawn in one small row above Red's HP bar.
// Woodcutter: Grit pips (0-10). Hedge Witch: the Cauldron's 3 pots (filled = a Brew is bubbling). Huntsman: the
// quiver's Arrows as little upright arrows, then Aim. A resource another class picked up from a card also shows.
function drawClassResource(g, p, x, y) {
  const label = (str, col, size = 6) => { const o = { size, outline: true }; text(g, str, x, y, col, o); return textW(str, o); };
  const parts = [];
  if (p.class === "bastion" || p.grit) parts.push("grit");
  if (p.class === "hexweaver" || (p.cauldron || []).length) parts.push("cauldron");
  if (p.class === "trickster" || p.arrows || p.aim) parts.push("arrows");
  for (const part of parts) {
    if (part === "grit") {
      x += label("Grit", "damage") + 2;
      for (let i = 0; i < (p.grit_max || 10); i++) {
        g.fillStyle = rgba("night_0", 0.9); g.fillRect(x + i * 4.2 - 0.4, y + 0.6, 3.6, 5);
        g.fillStyle = rgba(i < p.grit ? "damage" : "wolf_0", i < p.grit ? 1 : 0.6); g.fillRect(x + i * 4.2, y + 1, 2.8, 4.2);
      }
      x += (p.grit_max || 10) * 4.2 + 4;
    } else if (part === "cauldron") {
      const n = (p.cauldron || []).length, max = p.cauldron_max || 3;
      x += label("Cauldron", "poison") + 2;
      for (let i = 0; i < max; i++) {
        const cx = x + i * 7 + 3, cy = y + 3.6, on = i < n;
        g.fillStyle = rgba("night_0", 0.9); g.beginPath(); g.arc(cx, cy, 3, 0, Math.PI * 2); g.fill();
        g.fillStyle = rgba(on ? "poison" : "wolf_0", on ? 1 : 0.55); g.beginPath(); g.arc(cx, cy, 2.3, 0, Math.PI * 2); g.fill();
        if (on && !calm()) {          // a bubble rising from a brewing pot
          const t = (S.time * 0.9 + i * 0.37) % 1;
          g.fillStyle = rgba("light_0", 0.7 * (1 - t)); g.beginPath(); g.arc(cx + Math.sin(t * 9) * 0.8, cy - 3 - t * 4, 0.7, 0, Math.PI * 2); g.fill();
        }
      }
      x += max * 7 + 4;
      if (n) x += label(`${n} brewing`, "light_1", 5.6) + 4;
    } else {
      x += label("Arrows", "folk_0") + 2;
      const a = Math.min(10, p.arrows || 0);
      for (let i = 0; i < a; i++) {
        const ax = x + i * 3.2;
        g.fillStyle = rgba("night_0", 0.9); g.fillRect(ax - 0.3, y + 0.4, 1.8, 6.2);
        g.fillStyle = rgba("folk_1", 1); g.fillRect(ax, y + 2, 1.2, 4.4);           // the shaft
        g.fillStyle = rgba("light_0", 1); g.fillRect(ax - 0.2, y + 0.7, 1.6, 1.4);  // the head
      }
      if (!a) x += label("none", "wolf_1", 5.6);
      x += a * 3.2 + 4;
      if (p.aim) x += label(`Aim +${p.aim}`, "wolf_eye_1") + 4;
    }
  }
}

function drawFight(g) {
  const st = S.view.state, f = st.fight, p = f.player, m = f.mnemos, it = m.intent || {};
  const rival = st.enemy === "rival" && st.rival;
  const eyes = (st.intel && st.intel.eyes) || 0;
  if (eyes > S.eyesShown) {
    for (let i = S.eyesShown; i < Math.min(8, eyes); i++) { S.eyeAnim[i] = S.time + 0.25 + (i - S.eyesShown) * 0.5; audio.sfx("eye", 0.25 + (i - S.eyesShown) * 0.5); }
    if (!calm() && !fast() && S.t > 5) S.dim = 50;
  }
  S.eyesShown = eyes;
  // walking up to the Wolf: every fight opens with a short approach
  const fkey = S.runCount + "|" + st.round + "|" + (rival ? st.rival.name : "wolf");
  if (S.fightKey !== fkey) { S.fightKey = fkey; S.approach = fast() || calm() ? null : { t0: S.time }; S.hand = null; if (S.approach) audio.sfx("jaws", 0.35); }
  const ap = S.approach ? S.time - S.approach.t0 : 99;
  if (ap > 2.4) S.approach = null;
  // A-039: every fight opens with the foe saying something, once it has stepped out of the trees
  const bkey = S.runCount + "|" + st.round + "|" + foeKey() + "|" + (st.act || 0) + "|" + (st.row ?? "");
  if (S.barkKey !== bkey && f.turn <= 1) { S.barkKey = bkey; S.barked = {}; S.bubbles = null; S.barkCd = {}; bark("start", { force: true, d: S.approach ? 1.5 : 0.3 }); }
  const uiA = clamp01((ap - 1.05) / 0.4), near = easeOut((ap - 0.2) / 1.0);
  const kind = it.kind === "kairos" ? "kairos" : it.cat;

  // the scene: paper forest, the Wolf, eyes in the dark
  const band = bandOfRound(st.round, st.rounds), stage = wolfStage(st.round, st.rounds);
  g.save();
  if (ap < 1.4) { const z = 1 + 0.16 * (1 - easeOut(ap / 1.3)); g.translate(90, 100); g.scale(z, z); g.translate(-90, -100); }      // the trees slide past as she walks in
  if (!drawPixelForest(g, band, 0, 0, 1.5)) blit(g, getSprite(hasImage("bg_forest") ? "bg_forest" : "bg_forest_" + band), 0, 0);   // A-051
  if (!drawPixelFloor(g, band)) blit(g, getSprite("bg_floor_" + band), 0, 128);          // the forest keeps going under Red and the hand
  ambient(g, band);
  g.restore();
  const [ox, oy] = anchor("wolf_origin");
  if (ap < 1.3) veil(g, 0.7 * (1 - near), 0, 0, W, 128);
  drawWolf(g, st, ox, oy + (1 - near) * 10, { stage, gown: st.round === st.rounds, jaws: m.phase === 2, dizzy: !!(m.statuses && m.statuses.staggered), crouch: kind === "kairos" && !rival, lean: m.certainty || 0, grow: 0.62 + 0.38 * near, alpha: clamp01((ap - 0.1) / 0.5) });
  if (S.dim > 0) veil(g, Math.min(0.6, S.dim / 30), 0, 0, W, 128);
  if (!rival) drawHabitEyes(g, eyes, ox, oy);
  if (ap < 1.7) {                                    // the name of this stretch of the path
    g.save(); g.globalAlpha *= clamp01(ap / 0.3) * clamp01((1.7 - ap) / 0.4);
    text(g, pathName(st.round), 90, 15, "light_0", { align: "center", font: "title", size: 15, stitched: true, shadow: true, maxW: 170 });
    text(g, rival ? `${st.rival.display || st.rival.name} blocks the path` : st.beast ? `${st.beast.name} blocks the path` : stage === 0 ? "A young wolf is following you." : stage === 1 ? "The Wolf has grown. It remembers." : "Greymaw, old and sure, is waiting.", 90, 32, "wolf_eye_1", { align: "center", size: 6.6, outline: true, maxW: 170 });
    g.restore();
  }

  g.save(); g.globalAlpha *= uiA;
  // header
  text(g, pathName(st.round), 4, 1.6, "light_0", { outline: true, size: 6.6, maxW: 150 });
  text(g, `round ${st.round} of ${st.rounds}  ·  turn ${f.turn}` + (st.night ? `  ·  ${st.night.name}` : ""), 4, 8.6, "light_1", { outline: true, size: 6.1 });   // the night (A-032): text only until the sky

  // intent (left): tap it for an explanation
  let lbl = "";
  if (kind === "kairos") lbl = "?";
  else if (it.damage) lbl = String(it.damage_now ?? it.damage) + (it.hits > 1 ? "×" + it.hits : "");
  else if (it.block) lbl = "+" + it.block;
  else lbl = (it.name || "").split(" ")[0].slice(0, 7);
  intentTag(g, kind, lbl, it);
  const [ix, iy] = anchor("intent_icon");
  qmark(g, ix + 23.4, iy - 0.4);
  hit(ix - 2, iy - 6, 28, 46, () => { S.help = "intent"; }, { ap: 0, id: "help_intent" });
  let sy = iy + 42;
  for (const [k, v] of Object.entries(m.statuses || {}).sort()) {
    icon(g, statusIconId(k), 4, sy - 0.6);
    text(g, `${statusName(k)} ${v}`, 13.4, sy, "light_0", { outline: true, size: 6.2 });
    sy += 9;
  }

  // the Gaze (right): only the Wolf reads you; rivals show who they are instead
  const [gx, gy] = anchor("gaze_icon");
  if (rival) {
    const tags = [st.rival.epithet || st.rival.title || "", ...(st.rival.traits || [])].filter(Boolean).slice(0, 3);
    tags.forEach((tg, i) => text(g, String(tg), 177, gy + i * 8, "folk_0", { align: "right", outline: true, size: 6.2, maxW: 60 }));
  } else {
    const hoop = cached("hoop", 24, 24, 4, (q) => {
      felt(q, ell(12, 12, 12, 12), "folk_3", { lift: 0.9, blur: 1.8, tone: 0.2 });
      paper(q, ell(12, 12, 9.8, 9.8), mix("night_1", "night_0", 0.3), { shadow: false, kind: "linen", jitter: 0.05, tone: 0 });
      paper(q, rr(10.4, -1.6, 3.2, 3, 0.8), "folk_2", { lift: 0.3, blur: 0.6 });
    });
    const cx = gx + 5, cy = gy + 10;
    if (m.certainty >= 3 && !calm()) glow(g, cx, cy, 15 + Math.sin(S.time * 4) * 2, "wolf_eye_0", 0.3);
    if (PIXEL_UI) pixelEye(g, cx, cy, Math.max(0, Math.min(3, m.certainty)));
    else { blit(g, hoop, cx - 12, cy - 12); drawSprite(g, "gaze_" + Math.max(0, Math.min(3, m.certainty)), cx - 8, cy - 8); }
    qmark(g, cx - 10.4, cy + 9);
    hit(gx - 12, gy - 4, 32, 46, () => { S.help = "gaze"; }, { ap: 0, id: "help_gaze" });
    if (st.beast) {             // UI pass: a beast can't Pounce; the Wolf only watches from the trees (it still learns)
      text(g, "the Wolf", 177, gy + 23.4, "light_1", { align: "right", outline: true, size: 6.4 });
      text(g, "is watching", 177, gy + 30.4, "wolf_eye_1", { align: "right", outline: true, size: 6.4 });
    } else {
    text(g, GAZE_WORD[m.certainty] || "", 177, gy + 23.4, m.certainty >= 2 ? "wolf_eye_1" : "light_1", { align: "right", outline: true, size: 6.4 });
    if (m.kairos_ready_in === 0) text(g, "can pounce", 177, gy + 30.2, "pounce", { align: "right", outline: true, size: 6.2 });
    else text(g, `pounce in ${m.kairos_ready_in}`, 177, gy + 30.2, "light_1", { align: "right", outline: true, size: 6.2 });
    }
  }

  // the latest thing that happened, on a dark ribbon (it fades so the Wolf stays in view)
  if (S.log.length && !S.wolfCard) {
    const age = S.time - S.logT, a = fast() || calm() ? 1 : clamp01((4.2 - age) / 0.8);
    if (a > 0) {
      const ln = S.log[S.log.length - 1].split("\n")[0], tw = Math.min(170, textW(ln, SMALL) + 8);
      g.save(); g.globalAlpha *= a;
      g.fillStyle = rgba("night_0", 0.66); const b = rr(90 - tw / 2, 92.6, tw, 9.4, 3); g.beginPath(); g.moveTo(b[0][0], b[0][1]); for (const q of b) g.lineTo(q[0], q[1]); g.closePath(); g.fill();
      text(g, ln, 90, 93.2, "light_0", { align: "center", size: 6.2, maxW: 164 });
      g.restore();
    }
  }

  // the foe's HP ribbon and what its intent means
  const foe = rival ? st.rival.name : st.beast ? st.beast.name : "Greymaw";        // beasts showed "Greymaw" before A-039
  bar(g, 30, 103, 116, 9.4, tween("mhp", m.hp), m.max_hp, "wolf_1", `${foe}  ${m.hp} / ${m.max_hp}`);
  if (m.block > 0) { icon(g, "icon_block", 149, 103.6); text(g, String(m.block), 158.4, 103.6, "block", { outline: true, size: 7 }); }
  let itext;
  if (kind === "kairos") {
    itext = "The Pounce: it has guessed your move and is ready to lunge." + (it.prediction ? ` Read the Tracks: it expects you to ${it.prediction} → ${it.counter}` : " Do what it does not expect.");
  } else itext = it.name ? `Next: ${it.name}. ${it.text || ""}` : (it.text || "?");
  paragraph(g, itext, 5, 113.6, 170, kind === "kairos" ? shade("pounce", 0.3) : shade(INTENT_COLOR[kind] || "light_0", 0.25), { maxLines: 2, size: 6.2, lineHeight: 6.7, outline: true });
  g.restore();

  // Red stands in the same forest (no separate table any more)
  const [rx, ry] = anchor("red_origin");
  const walk = 1 - easeOut(ap / 0.9);
  drawRed(g, p.class, rx - walk * 44, ry - 8 - Math.abs(Math.sin(ap * 14)) * 1.6 * (walk > 0.02 ? 1 : 0), { anim: true, s: 1.25 });   // pixel Red reads small: a quarter bigger, feet in the same place
  g.save(); g.globalAlpha *= uiA;
  bar(g, 38, 153, 88, 9.4, tween("php", p.hp), p.max_hp, p.hp / p.max_hp < 0.3 ? "damage" : "red_1", `${p.hp} / ${p.max_hp}`);
  icon(g, "icon_block", 130, 153.6); text(g, String(p.block), 139.6, 153.4, p.block ? "block" : "wolf_1", { size: 7 });
  drawClassResource(g, p, 38, 143.4);   // A-054: Grit / the Cauldron / Arrows and Aim, just above the HP bar
  if (st.remedy_slots) {                // Red's pocket (A-042): tap a remedy to read it, tap again to use it
    for (let i = 0; i < st.remedy_slots; i++) {
      const r = (st.remedies || [])[i], x = 150 + i * 14, y = 150, on = S.ui.rem === i;
      g.fillStyle = rgba(on ? "wolf_eye_0" : "night_0", on ? 0.5 : 0.55); g.fillRect(x - 1, y - 1, 13, 15);
      g.strokeStyle = rgba(on ? "wolf_eye_1" : "wolf_1", 0.9); g.lineWidth = 0.5; g.strokeRect(x - 1, y - 1, 13, 15);
      if (!r) continue;
      bottle(g, x + 0.5, y + 0.5 + (on ? -1 : 0), r.id, 1);
      const act = findAct((q) => q.type === "remedy" && q.index === i);
      hit(x - 1, y - 1, 13, 15, () => {
        if (S.ui.rem === i && act) { S.ui.rem = null; audio.sfx("heal"); S.act(act); }
        else { S.ui.rem = i; S.ui.sel = null; audio.sfx("click"); }
      }, { ap: act ? 1 : 0, kind: "remedy", slot: i });
    }
  }
  const maxE = Math.max(3, p.energy);
  for (let i = 0; i < maxE; i++) icon(g, i < p.energy ? "icon_energy" : "icon_energy_off", 38 + i * 9.6, 164.6);
  text(g, `${p.energy} energy`, 38 + maxE * 9.6 + 2, 165, p.energy ? "wolf_eye_1" : "wolf_1", SMALL);
  p.relics.forEach((r, i) => icon(g, hasSprite("relic_" + r) ? "relic_" + r : "relic_unknown", 167 - (p.relics.length - 1 - i) * 10, 164, 0.6));
  // one line of context: statuses, else rituals, else what this turn counts as
  const sel = S.ui.sel;
  {
    const y = 175.4, rit = Object.entries(p.rituals || {});
    const rs = S.ui.rem !== null && S.ui.rem !== undefined ? (st.remedies || [])[S.ui.rem] : null;
    if (rs) text(g, `${rs.name}: ${rs.text} Tap again to use.`, 38, y, "wolf_eye_1", { ...SMALL, maxW: 138 });
    else if (sel !== null && p.cards[sel] && (p.cards[sel].used_up || p.cards[sel].cooldown_left || !p.cards[sel].playable)) {
      const c = p.cards[sel];
      text(g, c.type === "curse" ? "A curse: it can't be played." : c.used_up ? "Used up for this fight." : c.cooldown_left ? `Ready again in ${c.cooldown_left} turn${c.cooldown_left > 1 ? "s" : ""}.` : "Not enough energy for this one.", 38, y, "wolf_eye_0", SMALL);
    } else if (chips(g, p.statuses, 38, y, 138)) { /* drawn */ }
    else if (rit.length) text(g, "Rituals: " + rit.map(([k, v]) => `${(S.content.cards[k] ? S.content.cards[k].name : k)} ${v}`).join(", "), 38, y, "pounce", { ...SMALL, maxW: 138 });
    else if (f.turn_counts_as) text(g, f.cards_played_this_turn === 0 ? "An empty turn counts as: defend" : `The Wolf will remember this turn as: ${f.turn_counts_as}`, 38, y, "light_1", { ...SMALL, maxW: 138 });
  }
  g.restore();

  // the hand: dealt out of the basket at the start of every turn
  const n = p.cards.length, tkey = fkey + "|" + f.turn;
  if (!S.hand || S.hand.key !== tkey) {
    const wait = S.approach ? Math.max(0, 1.25 - ap) : 0.05;
    S.hand = { key: tkey, t0: S.time + wait };
    if (!fast() && !calm()) for (let i = 0; i < n; i++) audio.sfx("card", wait + i * 0.07 + (i % 2) * 0.031);
  }
  const dealt = (i) => (fast() || calm() ? 1 : easeOut((S.time - S.hand.t0 - i * 0.07) / 0.34));
  const hov = sel === null ? hoveredCard(n) : null;
  const drawOne = (c, i, top, peek) => {
    const fan = cardPos(i, n), d = dealt(i);
    const a = playAct(i), meta = { ap: a ? 2 + c.cost * 2 : 0.05, kind: "card", slot: i, playable: !!a, cid: c.id };
    // the fan slot is always tappable; the lifted card registers last, so it wins taps (and the keyword tip) over the fan
    const hh = top ? null : hit(fan.x, fan.y, fan.w, fan.h, () => onCard(i), meta);
    if (d <= 0 || (sel === i && !top) || (peek === false && hov === i)) return;
    if (S.cardDrag && S.cardDrag.moved && S.cardDrag.slot === i) return;          // in the player's fingers (drawn below)
    const pos = top ? liftPos(i, n) : fan;
    if (top) hit(pos.x, pos.y, pos.w, pos.h, () => onCard(i), meta);
    const info = cardInfo(c.id, { name: c.name, cost: c.cost, text: c.live_text || c.text, upgraded: c.name.endsWith("+") });   // A-046: live numbers
    const state = c.used_up ? "used" : c.cooldown_left ? "cd" : !c.playable ? "dim" : "";
    // the chosen card rises from its place in the fan into the scene
    const rise = top ? (calm() ? 1 : easeOut((S.time - (S.ui.selT || 0)) / 0.16)) : 0;
    const bx = rx + 6, by = ry + 14;                 // the basket the cards come out of
    let x = bx + (fan.x - bx) * d, y = by + (fan.y - by) * d - Math.sin(d * Math.PI) * 10, w = fan.w, rot = fan.rot + (1 - d) * -0.8;
    if (top) { x = fan.x + (pos.x - fan.x) * rise; y = fan.y + (pos.y - fan.y) * rise; w = fan.w + (pos.w - fan.w) * rise; rot = fan.rot * (1 - rise); }
    if (peek) { y -= 10; rot *= 0.3; }
    const back = S.cardBack;                         // let go too low: it slides back into the fan
    if (back && back.slot === i && !top) { const k = easeOut((S.time - back.t0) / 0.2); if (k < 1) { x = back.x + (x - back.x) * k; y = back.y + (y - back.y) * k; } else S.cardBack = null; }
    const no = S.ui.nope;
    if (no && no.slot === i && !calm()) { const age = S.time - no.t0; if (age < 0.32) rot += Math.sin(age * 44) * 0.05 * (1 - age / 0.32); else S.ui.nope = null; }
    const float = d < 1 || calm() || top ? 0 : Math.sin(S.time * 1.5 + i * 1.1) * 0.45;       // a held hand is never quite still
    const lift = top ? 0.6 : hh && isPressed(hh) ? 0.35 : 0;
    // a card half-covered by its right-hand neighbour writes its name in the strip that shows (UI pass 2026-11-26)
    const covered = !top && !peek && i < n - 1 && !(sel === i + 1) ? cardPos(i + 1, n).x - fan.x : 0;
    drawCard(g, info, x, y + float, { w, state, cd: c.cooldown_left, lift, rot, selected: top, scale: 0.3 + 0.7 * d, alpha: Math.min(1, d * 2.5), nameW: covered });
  };
  p.cards.forEach((c, i) => drawOne(c, i, false, false));
  if (hov !== null && p.cards[hov]) drawOne(p.cards[hov], hov, false, true);   // the peeking card sits on top of its neighbours
  if (sel !== null && p.cards[sel]) drawOne(p.cards[sel], sel, true, false);   // the lifted card goes on top of everything
  // swiping: the card follows the finger; past the line it glows, and letting go plays it
  const dg = S.cardDrag;
  if (dg && dg.moved && p.cards[dg.slot]) {
    const c = p.cards[dg.slot], a = playAct(dg.slot), w = 58, h = (w * CARD_H) / CARD_W;
    const info = cardInfo(c.id, { name: c.name, cost: c.cost, text: c.text, upgraded: c.name.endsWith("+") });
    const ready = !!a && dg.y0 - dg.y >= SWIPE_MIN;
    const rot = Math.max(-0.3, Math.min(0.3, (dg.vx || 0) * 0.04));
    if (ready) glow(g, dg.x, dg.y - h * 0.1, 46, info.tag === "attack" ? "damage" : "wolf_eye_0", 0.22);
    drawCard(g, info, dg.x - w / 2, dg.y - h * 0.55, { w, rot, lift: ready ? 0.9 : 0.4, selected: ready, state: a ? "" : "dim" });
    text(g, ready ? "Let go to play" : a ? "Swipe up to play" : "Can't play this now", 90, Math.max(36, dg.y - h * 0.55 - 10), ready ? "wolf_eye_1" : a ? "light_1" : "wolf_eye_0", { align: "center", size: 6.4, outline: true });
  }
  // bottom row
  g.save(); g.globalAlpha *= uiA;
  const end = findAct((q) => q.type === "end_turn");
  const helps = f.helps || [];
  if (sel !== null && p.cards[sel]) {
    const a = playAct(sel);
    text(g, a ? "Tap again or swipe up to play" : "Can't play this now", 5, CONTROLS_Y + 3, a ? "wolf_eye_1" : "wolf_eye_0", SMALL);
  } else if (helps.length) {
    helps.forEach((h, i) => {
      const a = findAct((q) => q.type === "help" && q.npc === h.npc);
      button(g, h.name, 4 + i * 36, CONTROLS_Y, 34, 14, () => a && S.act(a), { disabled: !a, ap: 1.5, bg: "forest_1", edge: "forest_2", size: 6.2 });
    });
  } else {
    const piles = p.piles;
    if (piles) {                                       // draw pile (the basket) and the cards already used
      [["basket", piles.draw, "forest_1"], ["used", piles.discard, "wolf_0"]].forEach(([lbl, cnt, c], k) => {
        const x = 5 + k * 42;
        for (let j = Math.min(2, Math.max(0, cnt - 1)); j >= 0; j--) blit(g, cached("pile|" + c, 6, 8, 2, (q) => paper(q, rr(0, 0, 6, 8, 1), c, { lift: 0.4, blur: 0.8, tone: 0.2, jitter: 0.06, stitch: "folk_1", inset: 0.9, st: { len: 0.8, gap: 0.7, width: 0.22 } })), x + j * 0.9, CONTROLS_Y - 1.6 - j * 0.7, cnt ? undefined : { alpha: 0.35 });
        text(g, `${cnt} ${lbl}`, x + 10, CONTROLS_Y - 1, cnt ? "light_0" : "wolf_1", TINY);
      });
      text(g, p.energy > 0 ? "Swipe a card up to play it" : "Out of energy: end your turn", 5, CONTROLS_Y + 7.6, "wolf_2", { size: 6 });
    } else text(g, p.energy > 0 ? "Swipe a card up to play it" : "Out of energy: end your turn", 5, CONTROLS_Y + 3, "wolf_2", SMALL);
  }
  if (end) button(g, "End turn", 112, CONTROLS_Y - 1, 64, 15, () => {
    if (!calm() && !fast() && p.piles) p.cards.forEach((c, i) => {          // the rest of the hand is put away
      const info = cardInfo(c.id, { name: c.name, cost: c.cost, text: c.text, upgraded: c.name.endsWith("+") });
      S.cardFx.push({ info, ...cardPos(i, n), tx: 14, ty: CONTROLS_Y + 2, t0: S.time + i * 0.035 });
    });
    S.ui.sel = null; S.act(end);
  }, { ap: 0.4, id: "end", bg: "red_0", edge: p.energy > 0 ? "red_2" : "wolf_eye_0", sfx: "page" });
  g.restore();
}

// Draw pile: a card's place in the hand (i) is not its slot in the deck. The engine's play actions name the deck slot.
function playAct(i) {
  const c = S.view.state.fight.player.cards[i];
  const slot = c && c.slot !== undefined ? c.slot : i;
  return findAct((q) => q.type === "play" && q.slot === slot);
}

// Swipe to play: a card dragged at least SWIPE_MIN up (or flicked up) and let go is played from where it is.
const SWIPE_MIN = 34;
S.swipeMin = SWIPE_MIN;
S.swipePlay = (slot, x, y) => {
  const a = playAct(slot), p = S.view.state.fight.player, c = p.cards[slot];
  const w = 58, h = (w * CARD_H) / CARD_W;
  if (!a || !c) {                                   // can't be played: shake, slide home
    S.cardBack = { slot, x: x - w / 2, y: y - h * 0.55, t0: S.time };
    S.ui.nope = { slot, t0: S.time }; audio.sfx("nope");
    return;
  }
  const info = cardInfo(c.id, { name: c.name, cost: c.cost, text: c.text, upgraded: c.name.endsWith("+") });
  const [tx, ty] = info.tag === "attack" ? wolfCenter() : redCenter();
  if (!calm() && !fast()) { S.cardFx.push({ info, x: x - w / 2, y: y - h * 0.55, w, h, rot: 0, tx, ty, t0: S.time }); if (info.tag === "attack") S.anim.red = { type: "strike", t0: S.time + 0.12 }; }
  audio.sfx("card");
  S.ui.sel = null; S.act(a);
};

function onCard(slot) {
  const a = playAct(slot);
  if (a && (S.settings.quick || S.ui.sel === slot)) {
    const p = S.view.state.fight.player, c = p.cards[slot], pos = cardPos(slot, p.cards.length);
    const info = cardInfo(c.id, { name: c.name, cost: c.cost, text: c.text, upgraded: c.name.endsWith("+") });
    const [tx, ty] = info.tag === "attack" ? wolfCenter() : redCenter();
    if (!calm() && !fast()) { S.cardFx.push({ info, ...pos, tx, ty, t0: S.time }); if (info.tag === "attack") S.anim.red = { type: "strike", t0: S.time + 0.16 }; }
    audio.sfx("card");
    S.ui.sel = null; S.act(a);
  } else if (!a && S.ui.sel === slot) S.ui.sel = null;
  else {
    S.ui.sel = slot; S.ui.selT = S.time; S.ui.rem = null;
    if (!a) { S.ui.nope = { slot, t0: S.time }; audio.sfx("nope"); } else audio.sfx("click");
  }
}

// Things drawn over the fight: flying cards, the Wolf's own card, claw marks, damage tags, the PREDICTED patch.
export function drawOverlays(g) {
  if (S.screen !== "run" || S.inter.length || S.settingsOpen || !S.view || S.view.state.phase !== "fight") { S.cardFx = []; S.wolfCard = null; S.slashes = []; return; }
  { const [wx, wy] = wolfCenter(), [rx, ry] = redCenter(); drawBubbles(g, [wx - 16, wy - 12], [rx, ry - 4]); }      // A-039 speech
  S.cardFx = S.cardFx.filter((c) => S.time - c.t0 < 0.3);
  for (const c of S.cardFx) {
    const p = (S.time - c.t0) / 0.3, e = p * p, sc = 1 - 0.62 * e;
    if (p < 0) continue;                               // staggered: not thrown yet
    const x = c.x + (c.tx - c.w / 2 - c.x) * e, y = c.y + (c.ty - c.h / 2 - c.y) * e - Math.sin(p * Math.PI) * 14;
    g.save(); g.translate(x + c.w / 2, y + c.h / 2); g.rotate((c.tx > 60 ? 1 : -1) * e * 0.5); g.scale(sc, sc); g.globalAlpha *= 1 - e * 0.7;
    drawCard(g, c.info, -c.w / 2, -c.h / 2, { w: c.w });
    g.restore();
  }
  // the Wolf plays its move like a card of its own: it pops up, is read, and is thrown at you
  if (S.wolfCard) {
    const wc = S.wolfCard, age = S.time - wc.t0, it = wc.it || {}, kind = it.kind === "kairos" ? "kairos" : (it.cat || "attack"), color = INTENT_COLOR[kind] || "wolf_2";
    if (age > 1.25) S.wolfCard = null;
    else if (age >= 0) {
      const face = cached(`wcard|${wc.name}|${it.text || ""}|${kind}`, 84, 40, 5, (q) => {
        felt(q, rr(0, 0, 84, 40, 3.6), kind === "kairos" ? mix("pounce", "night_0", 0.66) : mix("wolf_0", "night_0", 0.25), { lift: 1.6, blur: 2.6, tone: 0.16, stitch: color, inset: 1.6, st: { len: 1.6, gap: 1.1, width: 0.5 } });
        felt(q, ell(14, 14.6, 10.4, 10.4), "night_0", { lift: 0.4, blur: 1, tone: 0.05 });
        drawSprite(q, kind === "kairos" ? "intent_pounce" : (INTENT_ICON[kind] || "intent_attack"), 6, 6.6);
        text(q, "the Wolf plays", 28, 3, "wolf_2", { size: 5 });
        text(q, wc.name || it.name || "", 28, 8.6, "light_0", { font: "title", size: 10, maxW: 52 });
        paragraph(q, kind === "kairos" ? "It bet on your move." : (it.text || ""), 6, 26.4, 73, shade(color, 0.3), { maxLines: 2, size: 6, lineHeight: 5.9 });
      });
      const out = clamp01((age - 0.95) / 0.3), pop = calm() ? 1 : backOut(age / 0.2), [tx, ty] = redCenter(), atk = kind === "attack" || kind === "kairos";
      g.save(); g.globalAlpha *= 1 - out;
      g.translate(90 + (atk ? (tx - 90) * out * out : 0), 80 + (atk ? (ty - 80) * out * out : -8 * out)); g.rotate(-0.03 + out * (atk ? -0.5 : 0)); g.scale(pop * (1 - 0.5 * out), pop * (1 - 0.5 * out));
      blit(g, face, -42, -20);
      g.restore();
    }
  }
  // claw marks across Red, a bright cut across the Wolf
  S.slashes = S.slashes.filter((sl) => S.time - sl.t0 < 0.42);
  for (const sl of S.slashes) {
    const age = S.time - sl.t0;
    if (age < 0 || calm()) continue;
    const p = clamp01(age / 0.11), fade = clamp01((0.42 - age) / 0.26);
    g.save(); g.globalAlpha *= fade; g.lineCap = "round";
    if (sl.who === "red") {
      const [cx, cy] = redCenter();
      for (let i = -1; i <= 1; i++) for (const [c, w] of [["damage", 1.7], ["folk_0", 0.5]]) {
        g.strokeStyle = c === "damage" ? "#FF6B5E" : "#E9DFC7"; g.lineWidth = w; g.beginPath();
        g.moveTo(cx + 13 + i * 5, cy - 12); g.lineTo(cx + 13 + i * 5 - 24 * p, cy - 12 + 30 * p); g.stroke();
      }
    } else {
      const [cx, cy] = wolfCenter(), a0 = -2.5 + sl.seed * 0.5, a1 = a0 + 2.4 * p;
      for (const [c, w] of [["rgba(11,10,20,0.5)", 4.4], ["#DDE3EA", 2.6], ["#FFFFFF", 0.9]]) { g.strokeStyle = c; g.lineWidth = w * (0.5 + 0.5 * fade); g.beginPath(); g.ellipse(cx, cy + 6, 30, 22, 0.5, a0, a1); g.stroke(); }
    }
    g.restore();
  }
  drawFx(g);
  if (S.banner) {
    const age = S.time - S.banner.t0;
    if (age > S.banner.ttl) S.banner = null;
    else {
      const a = clamp01(age / 0.2) * clamp01((S.banner.ttl - age) / 0.4);
      g.save(); g.globalAlpha *= a;
      blit(g, cached("banner", 180, 30, 4, (q) => felt(q, [[-4, 2], [184, 0], [184, 30], [-4, 28]], mix("red_0", "night_0", 0.45), { lift: 1.4, blur: 2.4, stitch: "damage", inset: 2, st: { len: 2, gap: 1.4, width: 0.5 } })), 0, 68);
      text(g, S.banner.text, 90, 71, "light_0", { align: "center", font: "title", size: 13, stitched: true });
      text(g, S.banner.sub, 90, 86, "red_2", { align: "center", size: 6.4 });
      g.restore();
    }
  }
  if (S.stamp) {
    const st = S.stamp, age = S.time - st.t0;
    if (age > st.ttl) S.stamp = null;
    else {
      // an appliqué patch slapped onto the page, then sewn down stitch by stitch
      const w = st.hit ? 126 : 92, h = 26, gold = st.hit;
      const patch = cached(`stamp|${st.text}`, w, h, 5, (q) => {
        felt(q, rr(0, 0, w, h, 4), gold ? "wolf_eye_0" : mix("pounce", "night_0", 0.45), { lift: 1.6, blur: 2.6, tone: 0.2 });
        if (gold) for (const [x, y] of [[6, 6], [w - 6, 6], [6, h - 6], [w - 6, h - 6]]) cross(q, x, y, 1.6, "red_0");
        text(q, st.text, w / 2, 5.2, gold ? "red_0" : "light_0", { align: "center", font: "title", size: gold ? 15 : 13, stitched: true });
      });
      const still = calm(), pop = still ? 1 : age < 0.16 ? 2.3 - 1.3 * easeOut(age / 0.16) : 1, a = clamp01((st.ttl - age) / 0.3);
      g.save(); g.globalAlpha *= a;
      g.translate(90, 82); g.rotate(still ? -0.05 : -0.05 - (pop - 1) * 0.1); g.scale(pop, pop);
      blit(g, patch, -w / 2, -h / 2);
      stitch(g, rr(-w / 2 + 2.2, -h / 2 + 2.2, w - 4.4, h - 4.4, 3), { color: gold ? "red_0" : "pounce", len: 1.8, gap: 1.2, width: 0.5, progress: still ? 1 : clamp01((age - 0.16) / 0.55) });
      if (st.sub) text(g, st.sub, 0, h / 2 + 3, "light_0", { align: "center", size: 6.2, outline: true, maxW: 170 });
      g.restore();
      if (gold && !still && age > 0.14 && age < 0.22) { g.fillStyle = rgba("light_0", 0.5); g.fillRect(0, 0, W, H); }      // the one-frame flash
    }
  }
}

// A paper note that explains one of the fight's icons (tap the icon; tap anywhere to close).
function drawHelp(g) {
  const [title, body] = HELP[S.help] || HELP.intent;
  veil(g, 0.6);
  const lines = wrap(body, 138, SMALL), h = 30 + lines.length * 6.9 + 14;
  const y = Math.max(20, 140 - h / 2);
  blit(g, cached(`help|${Math.round(h)}`, 156, h, 5, (q) => paper(q, rr(0, 0, 156, h, 3), "folk_0", { lift: 1.6, blur: 3, tone: 0.12, stitch: "folk_2", inset: 2, st: { len: 1.8, gap: 1.3, width: 0.45 } })), 12, y);
  icon(g, S.help === "gaze" ? "gaze_2" : "intent_pounce", 20, y + 5);
  text(g, title, 40, y + 7, "red_0", { font: "title", size: 10.4, maxW: 122 });
  lines.forEach((ln, i) => text(g, ln, 21, y + 26 + i * 6.9, "night_0", SMALL));
  text(g, "tap to close", 90, y + h - 10, "folk_3", { align: "center", ...TINY });
  hit(0, 0, W, H, () => { S.help = null; }, { ap: 5, id: "help_close" });
}

// ---------------------------------------------------------------------------
// Interstitials: study + intel
// ---------------------------------------------------------------------------
function drawStudy(g, item) {
  if (item.t0 === null) { item.t0 = S.t; item.s0 = S.time; }
  const age = S.t - item.t0, dur = S.autoplay ? 8 : 110, t = calm() ? 0.9 : S.time - item.s0;
  page(g);
  vignette(g, 0, 0, W, H, 0.4);
  const cx = 90, cy = 132, a = 0.6 + t * 0.95, wx = cx + Math.cos(a) * 60, wy = cy + Math.sin(a) * 26;
  // eyes that have already learned something, watching from the dark
  for (let i = 0; i < 8; i++) habitPair(g, [22, 150, 40, 134, 14, 164, 64, 112][i], [52, 60, 30, 26, 108, 98, 16, 44][i], "s" + i, 1.2, calm() ? null : item.s0 + i * 0.22 - 2);
  blit(g, cached("studyhill", 96, 26, 4, (q) => felt(q, ell(48, 13, 48, 13), mix("forest_0", "night_0", 0.25), { lift: 0.6, blur: 2.4, tone: 0.2, stitch: "forest_1", inset: 2 })), cx - 48, cy + 6);
  // the scent trail: a line of stitches the Wolf sews around her as it circles
  const trail = [];
  for (let i = 0; i <= 44; i++) { const b = a - Math.min(t * 0.95 + 1.2, 5.6) * (1 - i / 44); trail.push([cx + Math.cos(b) * 60, cy + 9 + Math.sin(b) * 26]); }
  stitch(g, trail, { color: "wolf_eye_0", closed: false, len: 1.8, gap: 1.3, width: 0.5 });
  const wolf = () => {
    const left = -Math.sin(a) < 0, bob = calm() ? 0 : Math.sin(t * 9) * 0.6;
    g.save(); g.translate(wx, wy + bob); if (left) g.scale(-1, 1);
    drawSprite(g, "wolf_prowl", -22, -14);
    g.restore();
  };
  if (Math.sin(a) < 0) wolf();
  drawRed(g, S.view.state.class, cx - 16, cy - 20);
  if (Math.sin(a) >= 0) wolf();
  text(g, "The Wolf circles.", 90, 188, "light_0", { align: "center", font: "title", size: 13, shadow: true });
  const dots = ".".repeat(calm() ? 3 : Math.floor(S.time * 3) % 4);
  text(g, "It is learning your scent" + dots, 90 - textW("It is learning your scent...", { size: 7.4 }) / 2, 206, "wolf_eye_0", { size: 7.4 });
  if (item.turns) text(g, `${item.turns} of your turns, remembered`, 90, 218, "light_1", { align: "center", ...SMALL });
  text(g, "tap to continue", 90, 300, "wolf_1", { align: "center", ...SMALL });
  hit(0, 0, W, H, () => { if (age > 12) S.inter.shift(); }, { ap: 1, id: "study", sfx: "page" });
  if (age > dur) S.inter.shift();
}

function scrollArea(g, top, bottom, fn) {
  g.save();
  g.beginPath(); g.rect(0, top, W, bottom - top); g.clip();
  const h = fn(g, top - S.ui.scroll);
  g.restore();
  S.ui.maxScroll = Math.max(0, h - (bottom - top) + 6);
  S.ui.scroll = Math.max(0, Math.min(S.ui.maxScroll, S.ui.scroll));
  S.scrollable = true;
  if (S.ui.maxScroll > 0) {
    const th = Math.max(8, (bottom - top) * (bottom - top) / (h + 6));
    const ty = top + (bottom - top - th) * S.ui.scroll / S.ui.maxScroll;
    seam(g, 177, ty, 177, ty + th, "wolf_2", { len: 1.6, gap: 0.8, width: 0.6 });
    if (S.ui.scroll < S.ui.maxScroll - 1) { const b = calm() ? 0 : Math.sin(S.time * 4) * 1; hatch(g, [[86, bottom - 5 + b, 90, bottom - 2 + b], [94, bottom - 5 + b, 90, bottom - 2 + b]], "wolf_eye_0", 0.6); }
  }
}

function drawIntel(g, item) {
  if (item.t0 === null) { item.t0 = S.t; item.s0 = S.time; if (item.e.new && item.e.new.length) audio.sfx("eye", 0.3); }
  const e = item.e;
  heading(g, "What the Wolf Knows", e.eyes ? `${e.eyes} pair${e.eyes > 1 ? "s" : ""} of eyes in the dark` : "no eyes in the dark, yet");
  const ne = Math.min(8, e.eyes), fresh = Math.min(ne, (e.new || []).length);
  for (let i = 0; i < ne; i++) habitPair(g, 90 + (i - (ne - 1) / 2) * 19, 36, "i" + i, 1.5, i >= ne - fresh && !fast() ? item.s0 + 0.3 + (i - (ne - fresh)) * 0.45 : null);
  g.save(); g.globalAlpha *= 0.16; drawWolf(g, null, 42, 196, { eyes: e.eyes ? "open" : "closed", calm: true }); g.restore();      // he is always somewhere on the page
  let budget = calm() || fast() ? 1e9 : Math.floor((S.time - item.s0) * 70);
  const typed = (s) => { const t = s.slice(0, Math.max(0, budget)); budget -= s.length; return t; };
  scrollArea(g, 44, 288, (gg, y0) => {
    let y = y0 + 4;
    const para = (str, color, x = 9, w = 162, o = {}) => {
      for (const ln of wrap(str, w, o)) { text(gg, typed(ln), x, y, color, o); y += (o.lineHeight || LH); }
      y += 3;
    };
    if (!e.lines.length && !e.relearn.length) para("It has not caught your scent. Yet.", "light_1");
    for (const l of e.lines) {
      const isNew = e.new.includes(l.id);
      if (budget > 0) knot(gg, 6, y + 4, 1, isNew ? "wolf_eye_1" : "wolf_eye_0");
      para(`“${l.text}”`, "light_0", 11, 160);
      y -= 2.4;
      text(gg, typed(`${Math.round(l.rate * 100)}% of ${l.n}${isNew ? "  ·  new eyes open" : ""}`), 11, y, isNew ? "wolf_eye_0" : "wolf_2", TINY);
      y += 10;
    }
    for (const r of e.relearn) para(`“${r}”`, "pounce");
    if (item.prepared.length) {
      text(gg, typed("It has come prepared:"), 9, y, "damage"); y += 9;
      for (const h of item.prepared) para(`“${h}”`, "light_0", 11, 160);
    }
    if (e.recent_turns && e.recent_turns.length) para("Your last turns, as the Wolf remembers them: " + e.recent_turns.join(", "), "light_1", 9, 162, SMALL);
    for (const n of e.notices || []) para(`“${n.text}” (in ${n.n} fights)`, "light_0");
    for (const t of e.tells || []) para(t.text, "folk_1");
    return y - y0;
  });
  button(g, "Face the Wolf", 30, 294, 120, 20, () => S.inter.shift(), { ap: 3, id: "continue", edge: "wolf_eye_0", sfx: "page" });
}

// ---------------------------------------------------------------------------
// PATH / DRAFT / FORGE / RELIC / CLEARING
// ---------------------------------------------------------------------------
// The path between fights is the forest map in trail.js.
function drawPath(g) {
  drawTrail(g, S.view.state, { findAct, ambient, wolfStage, pathName });       // the forest map: web/src/trail.js
}

function deckGrid(g, y, o = {}) {
  const st = S.view.state, n = st.deck.length;
  const small = o.small, compact = o.compact || n > 6;
  const cw = small ? 38 : compact ? 43 : 48, ch = (cw * CARD_H) / CARD_W, cols = small || compact ? 4 : 3, gap = small || compact ? 2 : 4;
  const x0 = (W - (cols * cw + (cols - 1) * gap)) / 2;
  st.deck.forEach((c, i) => {
    const x = x0 + (i % cols) * (cw + gap), yy = y + Math.floor(i / cols) * (ch + 1.4);
    const ok = o.selectable ? o.selectable(i) : false;
    drawCard(g, cardInfo(c.id, { upgraded: c.upgraded }), x, yy, { w: cw, state: o.dimOthers && !ok ? "dim" : "", selected: o.selected === i, lift: o.selected === i ? 0.5 : 0 });
    if (o.clip && (yy + ch < o.clip[0] || yy > o.clip[1])) return;          // scrolled out of sight
    if (ok && (!o.clip || (yy + ch * 0.5 > o.clip[0] && yy + ch * 0.5 < o.clip[1]))) hit(x, yy, cw, ch, () => o.onTap(i), { ap: 1, kind: "deck", slot: i, cid: c.id });
  });
  return y + Math.ceil(n / cols) * (ch + 1.4);
}

function drawDraft(g) {
  const st = S.view.state, offers = st.offers;
  // Draw pile (A-015): no deck cap, a pick is always added; the opening draft (3 picks) has no Skip.
  const opening = st.opening_picks_left || 0;
  if (st.gift_pick) heading(g, "Mother's Gift", "choose 1 card to take");                            // A-053
  else heading(g, opening ? "Pack Your Basket" : "Draft a Card", opening ? `pick ${4 - opening} of 3` : `basket ${st.deck.length} cards`);
  const x0 = (W - (offers.length * 48 + (offers.length - 1) * 5)) / 2;
  offers.forEach((o, i) => {
    const x = x0 + i * 53;
    drawCard(g, cardInfo(o.id, { name: o.name, cost: o.cost, text: o.text, upgraded: o.upgraded }), x, 32, { selected: S.ui.pick === i, lift: S.ui.pick === i ? 0.6 : 0 });
    if (o.upgraded) text(g, "upgraded!", x + 24, 89.5, "heal", { size: 6, align: "center", outline: true });   // A-046
    hit(x, 32, 48, 57, () => { S.ui.pick = i; S.ui.replace = null; }, { ap: 1, kind: "offer", slot: i, cid: o.id });
  });
  const full = false;
  const pick = S.ui.pick;
  panel(g, 6, 100, 168, 46);
  if (pick === null) {
    paragraph(g, st.gift_pick ? "Tap a card to look at it. Mother lets you take one." : opening ? "Tap a card to look at it. Pick 3 cards to fill your basket before the first fight." : "Tap a card to look at it. Skipping is a real choice: +5 max HP, a bigger draft next time, and your best cards come up more often.", 11, 104, 158, "light_1", { maxLines: 5, ...SMALL });
  } else {
    const o = offers[pick], c = S.content.cards[o.id];
    text(g, o.name, 11, 103, "wolf_eye_1", { size: 7.4, maxW: 100 });
    text(g, `${o.rarity} ${c.type} · cost ${costLabel(o.cost, c.type)}`, 169, 104, "wolf_2", { ...TINY, align: "right" });
    paragraph(g, o.text, 11, 112.6, 158, "light_0", { maxLines: 4, ...SMALL });
  }
  let selectable = null;
  if (full && pick !== null) selectable = () => true;
  text(g, full && pick !== null ? "Replace which card?" : "Your basket", 90, 148.6, full && pick !== null ? "wolf_eye_0" : "wolf_2", { align: "center", ...SMALL });
  scrollArea(g, 155, 262, (gg, y0) => deckGrid(gg, y0 + 2, { small: true, selectable, selected: S.ui.replace, onTap: (i) => { S.ui.replace = i; }, clip: [155, 262] }) - y0);
  let take = null;
  if (pick !== null) take = findAct((q) => q.type === "draft" && q.pick === pick && q.replace === (full ? S.ui.replace : null) && !q.skip);
  const label = pick === null ? "Pick a card" : (full && S.ui.replace === null ? "Pick a card to replace" : `Take ${offers[pick].name}`);
  button(g, label, 8, 265, 164, 18, () => { if (take) S.act(take); }, { disabled: !take, ap: 3, id: "take", edge: "wolf_eye_0", sfx: "card" });
  const skip = findAct((q) => q.type === "draft" && q.skip);
  if (skip) button(g, "Skip  (+5 max HP)", 8, 290, 164, 18, () => S.act(skip), { ap: 0.7, id: "skip", bg: PANEL(), edge: "wolf_1", sfx: "page" });
}

function drawForge(g) {
  const st = S.view.state;
  heading(g, "The Forge", "Pick a card to upgrade");
  const ok = (i) => !!findAct((q) => q.type === "forge" && q.slot === i);
  const sel = S.ui.pick;
  let py = 166;
  if (st.deck.length > 8) scrollArea(g, 29, 196, (gg, y0) => deckGrid(gg, y0 + 3, { selectable: ok, dimOthers: true, selected: sel, onTap: (i) => { S.ui.pick = i; }, clip: [29, 196] }) - y0), py = 200;
  else py = Math.max(deckGrid(g, 32, { selectable: ok, dimOthers: true, selected: sel, onTap: (i) => { S.ui.pick = i; } }) + 3, 166);
  panel(g, 6, py, 168, 290 - py);
  if (sel === null) paragraph(g, "Tap a card, then forge it. An upgraded card is stronger or cheaper.", 11, py + 5, 158, "light_1", { maxLines: 4, ...SMALL });
  else {
    const c = st.deck[sel], d = S.content.cards[c.id];
    text(g, c.name, 11, py + 4, "wolf_eye_1", { size: 7.6 });
    text(g, "now", 11, py + 14.6, "wolf_2", SMALL);
    const n = paragraph(g, `(${costLabel(d.cost, d.type)}) ${d.text}`, 30, py + 14.6, 140, "light_0", { maxLines: 3, ...SMALL });
    const y2 = py + 17 + n * 6.9;
    text(g, "after", 11, y2, "wolf_eye_0", SMALL);
    paragraph(g, `(${d.plus_cost}) ${d.plus_text}`, 30, y2, 140, "wolf_eye_1", { maxLines: 3, ...SMALL });
  }
  const a = sel !== null ? findAct((q) => q.type === "forge" && q.slot === sel) : null;
  button(g, sel === null ? "Pick a card" : "Forge it", 8, 295, 164, 18, () => a && S.act(a), { disabled: !a, ap: 3, id: "forge_it", edge: "wolf_eye_0", sfx: "block" });
}

// Mother's Parting Gift (A-041, reworked A-053 like Slay the Spire's Neow): Mother in the lit doorway, Red on the step,
// and four gifts the engine rolls fresh every run (two small gifts, a trade, a gamble). Each row says exactly what Red
// gets (green) and what it costs (red). The gift Red looks at is held out in the scene (the card itself, the keepsake,
// or a wrapped parcel) and explained in full in the panel below.
const GIFT_STYLE = { small: { row: 0, col: "heal" }, trade: { row: 2, col: "wolf_eye_0" }, gamble: { row: 3, col: "damage" } };
const GIFT_COL = ["heal", "heal", "wolf_eye_0", "damage"];
function parcel(g, cx, cy, row, lift, s = 1) {
  const cloth = ["folk_0", "folk_0", "folk_2", "night_1"][row] || "folk_0", string = GIFT_COL[row] || "heal";
  const R = (x, y, w, h, c) => { g.fillStyle = rgba(c, 1); g.fillRect(Math.round(cx + x * s), Math.round(cy + (y - lift) * s), w * s, h * s); };
  R(-9, -6, 18, 13, "night_0");                          // outline
  R(-8, -5, 16, 11, cloth); R(-8, 3, 16, 3, mix(cloth, "night_0", 0.3));
  R(-1, -5, 2, 11, string); R(-8, -1, 16, 2, string);    // the string, tied in a bow
  R(-4, -8, 3, 3, string); R(1, -8, 3, 3, string); R(-1, -7, 2, 2, "night_0");
}
// The full words for the gift Red is looking at: every named card, keepsake, remedy and curse in it.
function giftDetail(o) {
  const out = [];
  for (const id of o.cards || []) { const c = S.content.cards[id]; out.push(`${c.name} (${c.rarity}, cost ${costLabel(c.cost, c.type)}): ${c.text}`); }
  for (const k of o.keepsakes || []) out.push(`${k.name}: ${k.text}`);
  for (const r of o.remedies || []) out.push(`${r.name}: ${r.text}`);
  for (const id of o.curses || []) { const c = S.content.cards[id]; out.push(`${c.name} (curse): ${c.text}`); }
  if (!out.length) return o.text;
  return out.join("  ") + ((o.cost || []).length ? `  Price: ${o.cost.join(", ")}.` : "");
}
// A keepsake with no picture of its own: a pixel pendant on a cord, its stone in the keepsake tier's colour.
function trinket(g, cx, cy, stone) {
  const R = (x, y, w, h, c) => { g.fillStyle = rgba(c, 1); g.fillRect(Math.round(cx + x), Math.round(cy + y), w, h); };
  for (let i = -7; i <= 7; i++) R(i, -14 + Math.round(Math.abs(i) * 0.9) - 6 + 6, 1, 1, "folk_1");    // the cord
  R(-7, -8, 1, 4, "folk_1"); R(6, -8, 1, 4, "folk_1");
  R(-6, -5, 12, 14, "night_0"); R(-7, -3, 14, 10, "night_0");       // the setting: outline, brass, stone
  R(-5, -4, 10, 12, "folk_2"); R(-6, -2, 12, 8, "folk_2");
  R(-3, -2, 6, 8, stone); R(-4, 0, 8, 4, stone);
  R(-2, -1, 2, 2, "light_0"); R(1, 4, 2, 2, mix(stone, "night_0", 0.4));
}
// What Mother holds out in the scene: the cards (and a curse that comes with them), else the keepsake, else a parcel.
function giftHeldOut(g, o) {
  const bob = calm() ? 0 : Math.sin(S.time * 2.2) * 1.2;
  const ids = [...(o.cards || []), ...(o.curses || [])];
  glow(g, 84, 88, 30, GIFT_STYLE[o.kind] ? GIFT_STYLE[o.kind].col : "wolf_eye_0", 0.35);
  if (ids.length) {
    const w = ids.length > 1 ? 32 : 38, h = (w * CARD_H) / CARD_W, gap = 4;
    const x0 = 84 - (ids.length * w + (ids.length - 1) * gap) / 2;
    ids.forEach((id, k) => drawCard(g, cardInfo(id), x0 + k * (w + gap), 108 - h + bob * (k % 2 ? -1 : 1), { w, rot: (k - (ids.length - 1) / 2) * 0.08 }));
  } else if (o.keepsakes && o.keepsakes.length) {
    const k = o.keepsakes[0];
    if (hasSprite("relic_" + k.id)) icon(g, "relic_" + k.id, 68, 70 + bob, 2);
    else trinket(g, 84, 86 + bob, { common: "wolf_2", uncommon: "block", rare: "wolf_eye_0", boss: "damage" }[k.tier] || "wolf_eye_0");
  } else parcel(g, 84, 90, (GIFT_STYLE[o.kind] || GIFT_STYLE.small).row, bob, 1.6);
}
function drawBlessing(g) {
  const st = S.view.state, gifts = st.gifts || [], cls = st.class, pick = S.ui.pick;
  const sel = pick !== null && gifts[pick] ? gifts[pick] : null;
  heading(g, "Mother's Parting Gift", "Take one thing for the road");
  // the scene: the cottage's plank wall and lit doorway on the right, Mother in it, Red on the step
  sceneBox(g, 8, 31, 164, 80, 0, (q) => {
    q.fillStyle = rgba("folk_3", 1); q.fillRect(122, 31, 50, 80);
    q.fillStyle = rgba("folk_2", 0.55); for (let y = 35; y < 111; y += 6) q.fillRect(122, y, 50, 1);
    glow(q, 143, 92, 34, "wolf_eye_0", 0.32);
    q.fillStyle = rgba("night_0", 1); q.fillRect(127, 52, 32, 59);
    q.fillStyle = rgba("wolf_eye_0", 0.85); q.fillRect(129, 54, 28, 57);
    q.fillStyle = rgba("wolf_eye_1", 0.55); q.fillRect(133, 58, 20, 53);
    q.fillStyle = rgba("night_0", 1); q.fillRect(162, 58, 9, 11);
    q.fillStyle = rgba("wolf_eye_0", 0.8); q.fillRect(163, 59, 7, 9);
    q.fillStyle = rgba("folk_3", 1); q.fillRect(166, 59, 1, 9); q.fillRect(163, 63, 7, 1);
    const breath = !calm() && Math.sin(S.time * 1.6) > 0.3;
    drawPixelCreature(q, "npc_mother", breath, 111, 47, 1);
    drawPixelRed(q, cls, breath ? "idle2" : "idle1", 14, 71, 1.25);
    if (sel) giftHeldOut(q, sel);
  });
  // what she says: a greeting, then a word about whichever gift Red looks at
  const say = sel ? sel.say : st.greeting;
  if (S.giftSay !== say) { S.giftSay = say; S.giftSayT0 = S.time; }
  speech(g, say, 12, 34, 106, [128, 66], S.giftSayT0, "Mother");
  // the four gifts: name, kind, what you get, what it costs
  gifts.forEach((o, i) => {
    const y = 115 + i * 31, on = pick === i, gs = GIFT_STYLE[o.kind] || GIFT_STYLE.small;
    panel(g, 8, y, 164, 29, { sel: on });
    parcel(g, 21, y + 16, gs.row, on && !calm() ? 1.5 + Math.sin(S.time * 4) * 0.8 : 0);
    text(g, o.name, 35, y + 3.6, "wolf_eye_1", { size: 6.8, maxW: 92 });
    text(g, o.label, 167, y + 4.4, gs.col, { ...TINY, align: "right" });
    const cost = (o.cost || []).join(", ");
    text(g, (o.gain || []).join(", "), 35, y + (cost ? 12.2 : 15), "heal", { ...TINY, maxW: 132 });
    if (cost) text(g, cost, 35, y + 19.8, "damage", { ...TINY, maxW: 132 });
    hit(8, y, 164, 29, () => { S.ui.pick = i; }, { ap: 1, kind: "offer", slot: i });
  });
  panel(g, 8, 241, 164, 36);
  if (sel) paragraph(g, giftDetail(sel), 13, 244.5, 154, "light_0", { maxLines: 5, size: 6.2, lineHeight: 6.3 });
  else paragraph(g, "Mother packs different gifts every time. Tap one to look at it. You can take only one.", 13, 248, 154, "light_1", { maxLines: 3, ...SMALL, align: "center" });
  const take = pick !== null ? findAct((q) => q.type === "blessing" && q.pick === pick) : null;
  button(g, take ? "Take it and go" : "Pick a gift", 8, 281, 164, 18, () => take && S.act(take), { disabled: !take, ap: 3, id: "take", edge: "wolf_eye_0", sfx: "heal" });
}

function drawRelic(g) {
  const st = S.view.state;
  // act mode (A-019): where the keepsake comes from. The boss offers 3 to choose from.
  const [title, sub] = {
    treasure: ["A Chest by the Path", "A keepsake lies inside."],
    elite: ["A Trophy", "The beast dropped something."],
    wolf: ["The Wolf Retreats", "It left something behind."],
    boss: ["Choose a Keepsake", "Strong, but each has a price."],
  }[st.relic_source] || ["A Kindness on the Path", "A keepsake is offered. Then you rest."];
  heading(g, title, sub);
  let y = 33;
  st.offers.forEach((o, i) => {
    const sel = S.ui.pick === i;
    panel(g, 8, y, 164, 64, { sel });
    disc(g, 26, y + 22, 14, sel ? mix("wolf_eye_0", "night_0", 0.7) : "night_0");
    icon(g, hasSprite("relic_" + o.id) ? "relic_" + o.id : "relic_unknown", 14, y + 10, 1.5);
    text(g, o.name + (o.owned ? `  (×${o.owned + 1})` : ""), 46, y + 5, "wolf_eye_1", { size: 7.6, maxW: 122 });
    paragraph(g, o.text, 46, y + 15, 122, "light_0", { maxLines: 6, ...SMALL });
    hit(8, y, 164, 64, () => { S.ui.pick = i; }, { ap: 1, kind: "offer", slot: i });
    y += 70;
  });
  const take = S.ui.pick !== null ? findAct((q) => q.type === "relic" && q.pick === S.ui.pick) : null;
  button(g, take ? "Take it" : "Pick a keepsake", 8, 268, 164, 18, () => take && S.act(take), { disabled: !take, ap: 3, id: "take", edge: "wolf_eye_0", sfx: "heal" });
  const skip = findAct((q) => q.type === "relic" && q.skip);
  button(g, "Leave it", 8, 292, 164, 18, () => skip && S.act(skip), { ap: 0.7, id: "skip", bg: PANEL(), edge: "wolf_1", sfx: "page" });
}

// A small stitched-in picture of the forest (the current stretch's background, darkened) with something drawn on top.
// Used by the act-mode stops (campfire, ? events) so they are scenes, not bare panels. Drawn 2026-11-18.
function sceneBox(g, x, y, w, h, band, fn, dark = 0.35) {
  g.save();
  const b = rr(x, y, w, h, 3); g.beginPath(); g.moveTo(b[0][0], b[0][1]); for (const q of b) g.lineTo(q[0], q[1]); g.closePath(); g.clip();
  const s = Math.max(w / 180, h / 128);
  blit(g, getSprite("bg_forest_" + band), x + (w - 180 * s) / 2, y + h - 128 * s, { w: 180 * s, h: 128 * s });
  veil(g, dark, x, y, w, h);
  fn(g);
  g.restore();
  stitch(g, rr(x + 1, y + 1, w - 2, h - 2, 2.6), { color: "folk_2", len: 1.4, gap: 1.1, width: 0.42 });
}
// a campfire: crossed logs, a ring of stones and a stitched flame that flickers (still when motion is reduced)
function campfireArt(g, cx, cy, s = 1) {
  const f = calm() ? 0 : Math.sin(S.time * 9) * 0.7 + Math.sin(S.time * 13.7) * 0.4;
  glow(g, cx, cy - 7 * s, (26 + f * 2) * s, "wolf_eye_0", 0.45);
  for (let i = 0; i < 9; i++) { const a = Math.PI * (i / 8), x = cx + Math.cos(a) * 12 * s, y = cy + 1 + Math.sin(a) * 3 * s; paper(g, ell(x, y, 2.2 * s, 1.5 * s), "light_1", { lift: 0.4, blur: 0.9, tone: 0.25 }); }
  paper(g, [[cx - 11 * s, cy], [cx + 10 * s, cy - 4 * s], [cx + 11 * s, cy - 1.6 * s], [cx - 10 * s, cy + 2.4 * s]], "folk_3", { lift: 0.4, blur: 0.9, tone: 0.2 });
  paper(g, [[cx + 11 * s, cy], [cx - 10 * s, cy - 4 * s], [cx - 11 * s, cy - 1.6 * s], [cx + 10 * s, cy + 2.4 * s]], "folk_2", { lift: 0.4, blur: 0.9, tone: 0.2 });
  felt(g, smooth([[cx, cy - (20 + f) * s], [cx + 6 * s, cy - 9 * s], [cx + 6.6 * s, cy - 3 * s], [cx, cy], [cx - 6.6 * s, cy - 3 * s], [cx - 5 * s, cy - 10 * s], [cx - 2 * s, cy - 7 * s]]), "damage", { lift: 0.3, blur: 1, tone: 0.15 });
  felt(g, smooth([[cx + f * 0.4, cy - (12 + f * 0.6) * s], [cx + 3.4 * s, cy - 5 * s], [cx, cy - 1 * s], [cx - 3.4 * s, cy - 5 * s]]), "wolf_eye_0", { lift: 0.2, blur: 0.8, tone: 0.1 });
  if (!calm()) for (let i = 0; i < 3; i++) { const p = (S.time * 0.6 + i / 3) % 1; cross(g, cx + Math.sin(p * 9 + i) * 5 * s, cy - (16 + p * 26) * s, 0.5, "wolf_eye_1", { flat: true }); }
}

// The campfire (act mode, A-019): rest OR forge, like Slay the Spire.
function drawCampfire(g) {
  const st = S.view.state, c = st.campfire || {};
  heading(g, "A Campfire", "Rest a while, or sharpen a card.");
  sceneBox(g, 8, 34, 164, 80, bandOfRound(st.round, st.rounds), (q) => {
    campfireArt(q, 104, 100, 1.1);
    drawRed(q, st.class, 44, 74, { anim: true });          // Red sits by the fire
  }, 0.45);
  panel(g, 8, 118, 164, 52);
  paragraph(g, "The fire crackles. The Wolf will not come near the light tonight. You have time for one thing.", 14, 123, 152, "light_0", { maxLines: 3, ...SMALL });
  bar(g, 30, 154, 120, 9.4, st.hp, st.max_hp, st.hp / st.max_hp < 0.3 ? "damage" : "red_1", `Red  ${st.hp} / ${st.max_hp}`);
  const rest = findAct((q) => q.type === "campfire" && q.choice === "rest");
  const forge = findAct((q) => q.type === "campfire" && q.choice === "forge");
  button(g, rest ? `Rest  (+${c.rest_heal} HP)` : "Rest  (not allowed)", 20, 176, 140, 22, () => rest && S.act(rest), { disabled: !rest, ap: 3, id: "rest", edge: "heal", sfx: "heal" });
  button(g, forge ? "Forge a card" : "Nothing to forge", 20, 206, 140, 22, () => forge && S.act(forge), { disabled: !forge, ap: 2, id: "forge", edge: "wolf_eye_0", sfx: "block" });
}

// The Peddler (act mode, A-027): a shop like Slay the Spire's. 5 cards, 3 keepsakes, removing a card, all paid in
// thread. PLACEHOLDER layout built from the existing widgets; the stall, the Peddler and the thread icon are still to draw
// (design/AUTONOMOUS_PROGRESS.md "Art to-do"). Tap an item to read it, then Buy. "Remove a card" switches the
// lower half to your basket (S.ui.replace = "remove": applyView clears it after every action).
// A remedy (A-042): a little pixel bottle, its liquid coloured by what it does.
const REMEDY_COL = { elderberry_tonic: "heal", bramble_oil: "damage", bark_poultice: "block", nettle_tea: "wolf_eye_0",
  smelling_salts: "light_0", wolfsbane_drops: "poison", ash_powder: "wolf_2", clear_water: "light_1", moon_water: "pounce" };
export function bottle(g, x, y, id, s = 1) {
  const R = (bx, by, w, h, c, a = 1) => { g.fillStyle = rgba(c, a); g.fillRect(x + bx * s, y + by * s, w * s, h * s); };
  R(3, 0, 4, 2, "folk_2"); R(3, 2, 4, 2, "night_0");             // cork, neck
  R(1, 4, 8, 8, "night_0"); R(2, 5, 6, 6, "light_1", 0.5);       // glass
  R(2, 7, 6, 4, REMEDY_COL[id] || "heal"); R(2, 5, 1, 2, "light_0");   // the liquid, a glint
}

function drawPeddler(g) {
  const st = S.view.state, p = st.peddler;
  heading(g, "The Peddler", `You have ${p.thread} thread`);
  icon(g, "path_peddler", 6, 4);                          // the spool of red thread: what the Peddler takes
  drawPixelCreature(g, "npc_peddler", !calm() && Math.sin(S.time * 1.3) > 0.4, 146, 0, 0.44);   // A-051: the Peddler himself
  const removing = S.ui.replace === "remove";
  if (removing) {
    text(g, `Remove which card? (${p.remove.price} thread)`, 90, 33, "wolf_eye_0", { align: "center", ...SMALL });
    const ok = (i) => !!findAct((q) => q.type === "remove" && q.slot === i);
    scrollArea(g, 42, 262, (gg, y0) => deckGrid(gg, y0 + 2, { small: true, selectable: ok, onTap: (i) => { const a = findAct((q) => q.type === "remove" && q.slot === i); if (a) S.act(a); }, clip: [42, 262] }) - y0);
    button(g, "Back to the wares", 8, 292, 164, 18, () => { S.ui.replace = null; }, { ap: 0, id: "back", bg: PANEL(), edge: "wolf_1", sfx: "page" });
    return;
  }
  // the cards on the blanket, each with its price underneath
  const cw = 32, chh = (cw * CARD_H) / CARD_W, gap = 2, x0 = (W - (p.cards.length * cw + (p.cards.length - 1) * gap)) / 2;
  p.cards.forEach((o, i) => {
    const x = x0 + i * (cw + gap), sel = S.ui.pick === "c" + i;
    drawCard(g, cardInfo(o.id, {}), x, 31, { w: cw, state: o.sold || !o.can_buy ? "dim" : "", selected: sel, lift: sel ? 0.5 : 0 });
    text(g, o.sold ? "sold" : `${o.price}${o.sale ? " sale" : ""}`, x + cw / 2, 33 + chh, o.sold ? "wolf_1" : o.sale ? "heal" : o.can_buy ? "wolf_eye_1" : "damage", { align: "center", ...TINY });
    if (!o.sold) hit(x, 31, cw, chh, () => { S.ui.pick = "c" + i; }, { ap: o.can_buy ? 1 : 0, kind: "offer", slot: "c" + i, cid: o.id });
  });
  // the keepsakes hanging from the cart
  let y = 44 + chh;
  p.keepsakes.forEach((o, i) => {
    const sel = S.ui.pick === "k" + i;
    panel(g, 8, y, 164, 20, { sel });
    icon(g, hasSprite("relic_" + o.id) ? "relic_" + o.id : "relic_unknown", 12, y + 2);
    text(g, o.name + (o.owned ? `  (×${o.owned + 1})` : ""), 32, y + 6.4, o.sold ? "wolf_1" : "light_0", { size: 6.4, maxW: 100 });
    text(g, o.sold ? "sold" : `${o.price}`, 166, y + 6.4, o.sold ? "wolf_1" : o.can_buy ? "wolf_eye_1" : "damage", { align: "right", size: 6.4 });
    if (!o.sold) hit(8, y, 164, 20, () => { S.ui.pick = "k" + i; }, { ap: o.can_buy ? 1 : 0, kind: "offer", slot: "k" + i });
    y += 22;
  });
  // remedies on a little shelf (A-042)
  (p.remedies || []).forEach((o, i) => {
    const sel = S.ui.pick === "r" + i, x = 8 + i * 83;
    panel(g, x, y, 81, 20, { sel });
    bottle(g, x + 4, y + 4, o.id);
    text(g, o.name, x + 17, y + 3, o.sold ? "wolf_1" : "light_0", { size: 6.1, maxW: 62 });
    text(g, o.sold ? "sold" : `${o.price}`, x + 17, y + 11, o.sold ? "wolf_1" : o.can_buy ? "wolf_eye_1" : "damage", { size: 6.1 });
    if (!o.sold) hit(x, y, 81, 20, () => { S.ui.pick = "r" + i; }, { ap: o.can_buy ? 1 : 0, kind: "offer", slot: "r" + i });
  });
  if ((p.remedies || []).length) y += 22;
  // what the selected item does
  const top = y + 2;
  panel(g, 6, top, 168, 238 - top);
  const LIST = { c: "cards", k: "keepsakes", r: "remedies" }, ITEM = { c: "card", k: "keepsake", r: "remedy" };
  const pk = S.ui.pick, item = pk ? (p[LIST[pk[0]]] || [])[+pk.slice(1)] : null;
  if (!item) paragraph(g, "Tap a card or a keepsake to look at it. You can buy as much as your thread allows, or nothing at all.", 11, top + 5, 158, "light_1", { maxLines: 5, ...SMALL });
  else {
    text(g, item.name, 11, top + 4, "wolf_eye_1", { size: 7.4, maxW: 110 });
    text(g, pk[0] === "c" ? `${item.rarity} · cost ${costLabel(item.cost)}` : pk[0] === "r" ? "remedy (one use)" : `${item.tier} keepsake`, 169, top + 5, "wolf_2", { ...TINY, align: "right" });
    paragraph(g, item.text, 11, top + 14, 158, "light_0", { maxLines: 5, ...SMALL });
  }
  const buy = item ? findAct((q) => q.type === "buy" && q.item === ITEM[pk[0]] && q.index === +pk.slice(1)) : null;
  const full = item && pk[0] === "r" && (st.remedies || []).length >= (st.remedy_slots || 2);
  button(g, !item ? "Pick something" : buy ? `Buy for ${item.price} thread` : full ? "Your pockets are full" : "Not enough thread", 8, 242, 164, 18, () => buy && S.act(buy), { disabled: !buy, ap: 2, id: "buy", edge: "wolf_eye_0", sfx: "card" });
  const r = p.remove;
  button(g, r.used ? "A card was removed" : `Remove a card  (${r.price})`, 8, 265, 164, 18, () => { S.ui.replace = "remove"; S.ui.pick = null; }, { disabled: !r.can_remove, ap: 1, id: "remove", bg: PANEL(), edge: "damage", sfx: "page" });
  button(g, "Leave the Peddler", 8, 292, 164, 18, () => { const a = findAct((q) => q.type === "leave"); if (a) S.act(a); }, { ap: 0.5, id: "leave", bg: PANEL(), edge: "wolf_1", sfx: "page" });
}

// A ? event (act mode, A-031): the story text and one button per choice; a locked choice (Red cannot pay) is shown
// greyed. If the choice asks for a card (remove / upgrade / transform) the lower half becomes her basket.
// Layout from the existing widgets plus a small scene (sceneBox).
function drawMystery(g) {
  const st = S.view.state, m = st.mystery;
  heading(g, m.title, st.night ? `${st.night.name}  ·  ${st.thread} thread` : `${st.thread} thread`);
  if (m.card_op) {
    const verb = { remove: "remove", upgrade: "upgrade", transform: "transform" }[m.card_op];
    paragraph(g, (m.so_far || "") + ` Choose a card to ${verb}.`, 11, 32, 158, "light_0", { maxLines: 4, ...SMALL });
    const ok = (i) => !!findAct((q) => q.type === "mystery" && q.slot === i);
    scrollArea(g, 62, 300, (gg, y0) => deckGrid(gg, y0 + 2, { small: true, selectable: ok, dimOthers: true, onTap: (i) => { const a = findAct((q) => q.type === "mystery" && q.slot === i); if (a) S.act(a); }, clip: [62, 300] }) - y0);
    return;
  }
  // a glimpse of where it happens: the dark between the trees, and something watching from it
  sceneBox(g, 8, 30, 164, 42, bandOfRound(st.round, st.rounds), (q) => {
    const r = rng(m.title.length * 7 + st.round);
    for (let i = 0; i < 3; i++) eyePair(q, 22 + r() * 136, 40 + r() * 22, calm() ? 1 : ((S.time * 0.4 + i) % 3) < 0.08 ? 0.1 : 1, 0.8, 0.7);
  }, 0.55);
  panel(g, 8, 76, 164, 80);
  paragraph(g, m.text, 14, 81, 152, "light_0", { maxLines: 10, ...SMALL });
  let y = 160;
  m.choices.forEach((c) => {
    const a = c.available ? findAct((q) => q.type === "mystery" && q.choice === c.index) : null;
    button(g, c.label, 8, y, 164, 18, () => a && S.act(a), { disabled: !a, ap: a ? 2 : 0, id: "choice_" + c.index, edge: a ? "wolf_eye_0" : "wolf_1", sfx: "page" });
    text(g, c.available ? c.hint : `${c.hint} (you cannot pay)`, 90, y + 20, c.available ? "light_1" : "wolf_1", { align: "center", ...TINY, maxW: 160 });
    y += 36;
  });
}

// A conversation, the way a storybook stages one: Red steps in from the left, whoever she is talking to from the
// right, large; the one speaking is lit, and their words are written out underneath.
function portraitStage(g, key, cls, mood, other, redSpeaks) {
  if (!S.talk || S.talk.key !== key) S.talk = { key, t0: S.time };
  const age = calm() || fast() ? 9 : S.time - S.talk.t0, inL = easeOut(age / 0.45), inR = easeOut((age - 0.15) / 0.45), bob = calm() ? 0 : Math.sin(S.time * 1.6);
  g.save(); g.beginPath(); g.rect(0, 28, W, 166); g.clip();
  // Red, from the knees up
  g.save(); g.globalAlpha *= inL; if (!redSpeaks) g.filter = "brightness(0.62)";
  if (!drawPixelRed(g, cls, mood === "hurt" ? "hurt" : "idle1", -14 - (1 - inL) * 40, 78 + bob * 0.6, 3.5))
    blit(g, redFigure(cls, mood, 3), -14 - (1 - inL) * 40, 78 + bob * 0.6, { w: 32 * 3.5, h: 32 * 3.5 });
  g.restore();
  // the other one
  g.save(); g.globalAlpha *= inR; if (redSpeaks) g.filter = "brightness(0.62)";
  other(96 + (1 - inR) * 40, 92 - bob * 0.8);
  g.restore();
  g.restore();
  return age;
}
function nameTag(g, name, x, y, right) {
  const tw = Math.max(34, textW(name, { size: 7.6 }) + 12), x0 = right ? x - tw : x;
  blit(g, cached(`ntag|${name}|${right ? 1 : 0}`, tw, 13, 3, (q) => {
    paper(q, [[0.6, 1.4], [tw - 1, 0], [tw, 11.4], [1.4, 13]], "folk_0", { tone: 0.1, jitter: 0.12 });
    text(q, name, tw / 2, 1.6, "night_0", { align: "center", size: 7.6, maxW: tw - 6 });
  }), x0, y);
}
// which picture of a friend to show: they warm to her as rapport grows
function folkId(n) {
  const base = hasSprite("folk_" + n.id) ? "folk_" + n.id : "folk_unknown", mood = n.rapport >= n.max_rapport ? "happy" : n.rapport > 0 ? "calm" : "worried";
  const first = n.rapport === 0 && S.talk && S.time - S.talk.t0 < 1.4 && !calm() && !fast();       // a start, the first time she steps out of the trees
  const id = base + "_" + (first ? "surprised" : mood);
  return hasSprite(id) && (hasImage(id) || !hasImage(base)) ? id : base;
}
function drawClearing(g) {
  const st = S.view.state, c = st.clearing || { name: "A Clearing", text: "", folk: [] };
  heading(g, c.name, c.text);
  if (!c.folk.length) return;
  const who = Math.min(S.ui.speaker || 0, c.folk.length - 1), n = c.folk[who];
  if (!calm()) glow(g, 90, 190, 70 + Math.sin(S.time * 6) * 3, "wolf_eye_0", 0.12);        // firelight between them
  const age = portraitStage(g, "clear|" + st.round + "|" + n.id, st.class, n.rapport > 0 ? "happy" : "calm", (x, y) => drawPixelCreature(g, "npc_" + n.id, !calm() && Math.sin(S.time * 1.7) > 0.3, x - 20, y - 12, 0.8) || drawSprite(g, folkId(n), x - 20, y - 12, { s: 3.2 }), false);   // A-051: pixel folk
  // who else is at the fire: tap to turn to them
  c.folk.forEach((f, i) => {
    if (c.folk.length < 2) return;
    const x = 150 - (c.folk.length - 1 - i) * 22, hh = hit(x - 2, 30, 20, 20, () => { S.ui.speaker = i; }, { ap: 0, id: "speaker" + i, sfx: "click" });
    g.save(); if (i !== who) g.globalAlpha *= 0.55;
    disc(g, x + 8, 40 + (isPressed(hh) ? 0.6 : 0), 9, "night_0");
    if (!drawPixelCreature(g, "npc_" + f.id, false, x - 1, 29, 0.32)) drawSprite(g, hasSprite("folk_" + f.id) ? "folk_" + f.id : "folk_unknown", x, 32, { s: 0.5 });
    g.restore();
  });
  const acts = legal().filter((a) => a.npc === n.id), others = legal().filter((a) => a.npc !== n.id);
  const by0 = 296 - (acts.length + others.length - 1) * 21, top = Math.min(196, by0 - 78);
  panel(g, 6, top, 168, by0 - top - 4);
  nameTag(g, cap(n.name), 168, top - 8, true);
  text(g, n.title, 12, top + 4, "wolf_2", { ...TINY, maxW: 100 });
  for (let i = 0; i < n.max_rapport; i++) { if (i < n.rapport) knot(g, 14 + i * 6, top + 15, 1.7, "wolf_eye_0"); else stitch(g, ell(14 + i * 6, top + 15, 1.7, 1.7), { color: "wolf_1", width: 0.3 }); }
  text(g, "rapport", 14 + n.max_rapport * 6, top + 11.8, "wolf_2", TINY);
  const said = calm() || fast() ? n.greeting : n.greeting.slice(0, Math.max(0, Math.floor((age - 0.5) * 48)));        // written out as it is said
  paragraph(g, said, 12, top + 21, 156, "light_0", { maxLines: 4, ...SMALL });
  paragraph(g, `${n.help.name}: ${n.help.text}`, 12, by0 - 26, 156, "folk_1", { maxLines: 3, size: 6.2, lineHeight: 6.3 });
  let by = by0;
  [...acts, ...others].forEach((a) => {
    const f = c.folk.find((x) => x.id === a.npc);
    button(g, `Visit ${f.name}${a.gift ? " + give" : ""}`, 8, by, 164, 18, () => S.act(a), { ap: 1, bg: a.npc === n.id ? "forest_1" : PANEL(), edge: "wolf_eye_0", sfx: "page" });
    by += 21;
  });
}

function drawLoading(g) {
  // the pop-up book (book.js) covers the canvas while Python loads; this is what shows if it could not load
  page(g);
  if (S.loadErr) {
    text(g, "The forest would not wake", 90, 100, "damage", { align: "center", font: "title", size: 11 });
    paragraph(g, S.loadErr, 12, 122, 156, "light_0", { maxLines: 8, ...SMALL });
    paragraph(g, "This game needs an internet connection the first time (it loads Python from a CDN).", 12, 200, 156, "light_1", { maxLines: 4, ...SMALL });
  }
}

function beginRun() {
  let seen = false;
  try { seen = localStorage.getItem("wolf_howto") === "1"; } catch (e) { /* storage blocked: show it */ }
  const next = seen && !(S.autoplay && S.runCount === 0) ? "class" : "howto";
  S.ui.pick = null; PT.back = next;
  const after = (PT.on && PT.choice === null) ? "consent" : next;
  if (S.autoplay) S.screen = after;                // A-045: the opening comic plays after every Begin (not in autoplay)
  else { S.comicAfter = after; S.comic = null; S.screen = "comic"; }
}

// The title page in pixel art (pixeltitle.js): the scene, pixel lettering, pixel buttons on the rock ledge.
function drawPixelTitle(g, t) {
  drawPixelTitleScene(g, t);
  const rise = calm() ? 0 : Math.round((1 - easeOut(Math.min(1, t / 0.9))) * 8);
  g.save(); g.globalAlpha *= easeOut(Math.min(1, t / 0.9));
  drawPixelText(g, "The Wolf", 90, 15 + rise, 27, { top: "light_0", bottom: "light_1", outline: "night_0", shadow: "red_0" });
  drawPixelText(g, "That Remembers", 90, 48 + rise, 15, { top: "wolf_eye_1", bottom: "wolf_eye_0", outline: "night_0", shadow: "red_0" });
  g.restore();
  if (t > 1.6) text(g, "Greymaw watches. Greymaw learns.", 90, 72, "light_1", { align: "center", ...SMALL, outline: true, alpha: Math.min(1, (t - 1.6) * 2) });
  pixelButton(g, "Begin", 50, 252, 80, 20, beginRun, { ap: 3, id: "begin", sfx: "begin", size: 12 });
  if (!PT.on) pixelButton(g, "How it works", 46, 279, 88, 17, () => { S.screen = "howto"; }, { ap: 0, id: "howto", quiet: true, size: 11 });
  titleExtras(g);
  text(g, "v0.4", 176, 311, "wolf_1", { align: "right", ...TINY });
}

function drawTitle(g) {
  if (S.titleT0 === undefined || S.titleT0 === null) S.titleT0 = S.time;
  const t = calm() || fast() ? 99 : S.time - S.titleT0;
  if (pixelTitleReady()) { drawPixelTitle(g, t); return; }
  blit(g, getSprite("scene_title"), 0, 0);
  ambient(g, 1, 110, 150);
  // the Wolf's eyes open slowly in the dark between the trees; then more eyes, one pair after another
  if (!S.titleWolf || S.titleWolf.k !== g.kk) { S.titleWolf = silhouette(["wolf_body", "wolf_head"], mix("night_0", "night_1", 0.18), 1.6); S.titleWolf.k = g.kk; }
  blit(g, S.titleWolf, 13.2, 72, { w: 153.6, h: 153.6 });
  blit(g, cached("titlehill", 180, 110, 0, (q) => {            // the hill hides his paws: he is behind it
    paper(q, smooth([[-10, 22], [40, 4], [90, -2], [140, 4], [190, 20], [190, 120], [-10, 120]], true, 8), mix("forest_0", "night_0", 0.3), { lift: -1, blur: 3, tone: 0.2 });
    paper(q, smooth([[86, 0], [94, 0], [100, 22], [92, 48], [112, 82], [130, 116], [52, 116], [72, 82], [70, 48], [82, 22]], true, 6), mix("folk_3", "night_0", 0.3), { lift: 0.3, blur: 1.2, tone: 0.2 });
    stitch(q, smooth([[85, 2], [80, 22], [68, 48], [70, 82], [54, 112]], false), { color: "folk_3", closed: false, len: 2, gap: 1.5, width: 0.45 });
    stitch(q, smooth([[95, 2], [102, 22], [94, 48], [114, 82], [128, 112]], false), { color: "folk_3", closed: false, len: 2, gap: 1.5, width: 0.45 });
    paper(q, [[-6, 52], ...zig([-6, 50], [60, 66], 12, -8, rng(3)), [60, 120], [-6, 120]], mix("forest_1", "night_0", 0.45), { lift: -0.6, blur: 2 });
    paper(q, [[124, 68], ...zig([124, 66], [186, 48], 12, -8, rng(4)), [186, 120], [124, 120]], mix("forest_1", "night_0", 0.45), { lift: -0.6, blur: 2 });
    vignette(q, -40, -210, 260, 330, 0.6);
  }), 0, 210);
  // the night garden crowds the foot of the page and hangs from its top corners
  blit(g, getSprite("garden_band"), 0, 288);
  for (const [fx, fy] of [[1, 1], [-1, 1]]) { g.save(); g.translate(fx < 0 ? W : 0, fy < 0 ? H : 0); g.scale(fx, fy); blit(g, getSprite("garden_corner"), -2, -2); g.restore(); }
  // the first page of the book: the gutter's shadow on the left, and a gold border sewn in as the cover opens
  const gut = g.createLinearGradient(0, 0, 14, 0);
  gut.addColorStop(0, rgba("night_0", 0.6)); gut.addColorStop(1, rgba("night_0", 0));
  g.fillStyle = gut; g.fillRect(0, 0, 14, H);
  stitch(g, rr(5, 5, 170, 310, 5), { color: "wolf_eye_0", len: 2.6, gap: 1.5, width: 0.55, progress: easeInOut((t - 0.5) / 2.2) });
  if (t > 2.4) for (const [x, y] of [[11, 11], [11, 309], [169, 309]]) cross(g, x, y, 1.5, "wolf_eye_1");      // (the settings button sits in the fourth corner)
  const est = t < 0.6 ? null : t < 1.1 ? "closed" : t < 1.7 ? "half" : eyeState("base", 90, 260);
  if (est) { if (est !== "closed") glow(g, 90, 141, 30, "wolf_eye_0", est === "half" ? 0.1 : 0.2); drawSprite(g, "wolf_eyes_" + est, 13.2, 72, { s: 1.6 }); }
  const spots = [[20, 150], [160, 140], [34, 112], [146, 122], [12, 186], [168, 180], [22, 84], [158, 74]];
  spots.forEach(([x, y], i) => { const born = S.titleT0 + 2.2 + i * 0.5; if (t > 2.2 + i * 0.5) habitPair(g, x, y, "t" + i, 1.25, calm() || fast() ? null : born); });
  drawRed(g, "hexweaver", 74, 198);
  const rise = easeOut(t / 0.9);
  g.save(); g.globalAlpha *= rise;
  text(g, "The Wolf", 90, 24 + (1 - rise) * 6, "light_0", { align: "center", font: "title", size: 25, stitched: true, shadow: true });
  text(g, "That Remembers", 90, 50 + (1 - rise) * 6, "wolf_eye_0", { align: "center", font: "title", size: 15.4, stitched: true, shadow: true });
  paragraph(g, "Red walks the long path to Grandmother’s cottage. Greymaw watches. Greymaw learns.", 22, 70, 136, "light_1", { maxLines: 3, align: "center", ...SMALL, outline: true });
  g.restore();
  button(g, "Begin", 44, 238, 92, 22, beginRun, { ap: 3, id: "begin", edge: "wolf_eye_0", size: 8.4, sfx: "begin" });
  if (!PT.on) button(g, "How it works", 56, 266, 68, 14, () => { S.screen = "howto"; }, { ap: 0, id: "howto", bg: PANEL(), edge: "wolf_1", size: 6 });
  titleExtras(g);
  text(g, "v0.4", 176, 311, "wolf_1", { align: "right", ...TINY });
}

// One page, before the first run: what kind of game this is.
function drawHowto(g) {
  heading(g, "How the Wolf Hunts", "");
  const rows = [
    ["eyes", "It learns you", "Greymaw studies how you play."],
    ["intent_attack", "You see its move", "Strike, block or mend first."],
    ["intent_pounce", "Surprise the Pounce", "Do the unexpected."],
  ];
  rows.forEach(([ic, title, body], i) => {
    const y = 62 + i * 66;
    panel(g, 14, y, 152, 54);
    disc(g, 40, y + 27, 15);
    if (ic === "eyes") { eyePair(g, 40, y + 27, calm() ? 1 : OPEN[eyeState("how", 60, 160)], 1, 2.3); }
    else if (ic === "intent_pounce") drawSprite(g, !calm() && Math.sin(S.time * 5.2) > 0 ? "intent_pounce_2" : "intent_pounce", 32, y + 19);
    else icon(g, ic, 32, y + 19);
    text(g, title, 62, y + 12, "wolf_eye_1", { font: "title", size: 9.6, maxW: 100 });
    paragraph(g, body, 62, y + 27, 100, "light_0", { maxLines: 2, size: 7.2, lineHeight: 8 });
  });
  button(g, "Into the woods", 20, 292, 140, 20, () => { try { localStorage.setItem("wolf_howto", "1"); } catch (e) { /* ignore */ } S.screen = "class"; }, { ap: 3, id: "howto_ok", edge: "wolf_eye_0", sfx: "begin" });
}

// UI pass (2026-11-26, A-054 classes): what each class is in two plain lines; the full passive shows once it is picked
const CLASS_UI = {
  bastion: { role: "Fighter", mech: "Grit", col: "damage", diff: 1,
    lines: ["Taking hits builds Grit.", "Spend Grit on huge axe swings."] },
  hexweaver: { role: "Mage", mech: "Brews", col: "poison", diff: 2,
    lines: ["Brew spells that go off next turn.", "Poison and hexes wear the foe down."] },
  trickster: { role: "Archer", mech: "Arrows & Aim", col: "wolf_eye_1", diff: 3,
    lines: ["Shots cost Arrows; Aim makes them hit.", "Hide and fool the Wolf's guesses."] },
};

function drawClass(g) {
  heading(g, "How Will Red Fight?", "Choose a playstyle");
  if (!S.unlockInfo) {                // unlocks between runs (A-035): tiers open and the next goal
    let saved = null;
    try { saved = localStorage.getItem("wolf_unlocks"); } catch (e) { /* storage blocked */ }
    try { S.unlockInfo = S.game.unlockInfo(saved); } catch (e) { S.unlockInfo = { tiers: [0], next: null }; }
  }
  const info = S.unlockInfo;
  const ids = Object.keys(S.classes);
  ids.forEach((id, i) => {
    const c = S.classes[id], y = 30 + i * 79, sel = S.ui.pick === id;
    panel(g, 6, y, 168, 75, { sel });
    disc(g, 30, y + 34, 23, sel ? mix("red_0", "night_0", 0.55) : mix("night_1", "night_0", 0.4));
    drawRed(g, id, 8, y + 9, { s: 1.4, still: !sel });
    const ui = CLASS_UI[id] || { role: "", mech: "", col: "light_1", lines: [c.title], diff: 2 };
    g.fillStyle = rgba(ui.col, sel ? 1 : 0.7); g.fillRect(6.6, y + 3, 1.6, 69);        // the class colour, down the left edge
    text(g, c.name, 58, y + 4, "wolf_eye_1", { font: "title", size: 9.4, maxW: 84 });
    icon(g, "icon_heart", 146, y + 5.4); text(g, String(c.hp), 155.6, y + 5, "red_2", { size: 7 });
    // role and mechanic, as a small tag: what kind of fighter this is and the one thing to learn
    const chip = `${ui.role} · ${ui.mech}`, cw = textW(chip, { size: 6.2 }) + 6;
    g.fillStyle = rgba(ui.col, 0.22); g.fillRect(58, y + 15.4, cw, 9);
    g.fillStyle = rgba(ui.col, 0.9); g.fillRect(58, y + 15.4, 1, 9);
    text(g, chip, 61, y + 16.6, ui.col, { size: 6.2 });
    if (sel) paragraph(g, c.passive, 58, y + 28, 111, "light_0", { maxLines: 6, size: 6.3, lineHeight: 6.9 });   // the full rule once chosen
    else {
      ui.lines.forEach((ln, k) => text(g, "• " + ln, 58, y + 28 + k * 8, "light_0", { size: 6.4, maxW: 112 }));
      text(g, "Tap to read its gift", 58, y + 46.6, "wolf_2", { size: 6 });
    }
    // how hard it is to play well, as three dots
    text(g, ["", "Easy", "Medium", "Tricky"][ui.diff], 170, y + 64, "wolf_2", { size: 6, align: "right" });
    for (let k = 0; k < 3; k++) { g.fillStyle = rgba(k < ui.diff ? ui.col : "wolf_0", k < ui.diff ? 0.95 : 0.5); g.fillRect(132 - (2 - k) * 5, y + 66, 3.4, 3.4); }
    hit(6, y, 168, 75, () => { S.ui.pick = id; }, { ap: 1, kind: "class", id });
  });
  // the Wolf's Hunger (difficulty tiers): Hunger N+1 opens after a won run at Hunger N
  const tiers = PT.on ? [0] : info.tiers || [0];
  if (!tiers.includes(S.ui.tier)) S.ui.tier = tiers[tiers.length - 1];
  if (tiers.length > 1 || (info.next && !PT.on)) panel(g, 6, 264, 168, tiers.length > 1 ? 26 : 18);
  if (tiers.length > 1) {
    text(g, "Hunger", 11, 270, "wolf_2", { size: 6.4 });
    tiers.forEach((t) => {
      const on = S.ui.tier === t, x = 40 + t * 20;
      button(g, String(t), x, 267, 17, 12, () => { S.ui.tier = t; }, { ap: 0, id: "tier" + t, bg: on ? mix("red_0", "night_0", 0.4) : PANEL(), edge: on ? "wolf_eye_0" : "wolf_1", size: 6.4 });
    });
    if (S.ui.tier > 0) text(g, "the Wolf hits harder", 170, 270, "damage", { size: 6.1, align: "right" });
  }
  if (info.next && !PT.on) {
    const n = info.next, what = { runs: "nights walked", best_act: "act reached", elites: "elites slain" }[n.need] || n.need;
    text(g, `Next to find: ${n.name}  (${what} ${n.have}/${n.goal})`, 90, tiers.length > 1 ? 282 : 274, "wolf_eye_1", { size: 6.1, align: "center", maxW: 166 });
  }
  button(g, S.ui.pick ? "Set out" : "Choose one", 20, 292, 140, 20, () => S.ui.pick && S.start(S.ui.pick), { disabled: !S.ui.pick, ap: 3, id: "setout", edge: "wolf_eye_0", sfx: "begin" });
}

function drawEnd(g) {
  const sm = S.end;
  let top;
  if (sm.won && PIXEL_UI && drawPixelPage(g) && drawPixelPic(g, "end_victory", 0, 0, 180, 160)) {
    drawRed(g, sm.class, 74, 112);                                // home: Red at Grandmother's open door, at dawn
    drawPixelText(g, "Home Safe", 90, 6, 22, { top: "wolf_eye_1", bottom: "wolf_eye_0", outline: "night_0", shadow: "red_0" });
    top = 164;
  } else if (sm.won) {
    page(g);
    blit(g, getSprite("scene_victory"), 0, 0);
    ambient(g, 0, 20, 100);
    drawRed(g, sm.class, 85, 80);
    text(g, "Home Safe", 90, 4, "light_0", { align: "center", font: "title", size: 17, stitched: true, shadow: true });
    top = 156;
  } else {
    if (!(PIXEL_UI && drawPixelPage(g) && drawPixelPic(g, "end_defeat", 0, 0, 180, 160)))
      blit(g, cached("defeatbg", 180, 320, 0, (q) => { fabric(q, 0, 0, 180, 320, "night_0", "linen"); vignette(q, 0, 0, 180, 320, 0.5, "red_0"); }), 0, 0);
    const [ox] = anchor("wolf_origin");
    for (let i = 0; i < 8; i++) habitPair(g, ox + anchor("wolf_habit_eyes")[i][0], 10 + anchor("wolf_habit_eyes")[i][1], "d" + i, 1.1);
    drawWolf(g, null, ox, 6, { jaws: true, eyes: "open", calm: true });
    if (PIXEL_UI) drawPixelText(g, "The Wolf Remembers You", 90, 110, 14, { top: "damage", bottom: "red_1", outline: "night_0", shadow: "night_1", maxW: 168 });
    else text(g, "The Wolf Remembers You", 90, 110, "damage", { align: "center", font: "title", size: 12.4, stitched: true, shadow: true });
    top = 132;
  }
  scrollArea(g, top, 288, (gg, y0) => {
    let y = y0;
    const para = (s, c, o = SMALL) => { y += (o.lineHeight || LH) * paragraph(gg, s, 10, y, 160, c, o) + 3; };
    if (sm.won) para("You reach Grandmother’s cottage. The Wolf forgets you… for now.", "light_0", {});
    const un = sm.unlocks;
    if (un && un.new && un.new.length) {        // unlocks between runs (A-035): what this run opened up
      for (const m of un.new) {
        const items = [...m.cards.map((c) => (S.content.cards[c] || { name: c }).name), ...m.keepsakes.map((r) => (S.content.relics[r] || { name: r }).name)];
        para(`New in the woods: ${m.name}`, "wolf_eye_0", {});
        para(items.join(", ") + " can now be found.", "light_0");
      }
    }
    if (un && sm.won && un.tiers && un.tiers.includes(sm.tier + 1)) para(`Hunger ${sm.tier + 1} is open: the Wolf grows hungrier.`, "damage", {});
    para(`Rounds cleared: ${sm.rounds_cleared} of ${S.content.rounds}`, "wolf_eye_1", {});
    if (!sm.won && sm.fights && sm.fights.length) para(`You fell at ${pathName(sm.fights[sm.fights.length - 1].round)}.`, "light_1");
    para(`Eyes in the dark: ${sm.eyes}` + (sm.intel_lines && sm.intel_lines.length ? `   ·   habits the Wolf learned: ${sm.intel_lines.length}` : ""), "wolf_eye_0");
    const kair = sm.fights.reduce((a, f) => [a[0] + f.kairos_attempts, a[1] + f.kairos_hits], [0, 0]);
    para(`The Pounce: ${kair[1]} hit${kair[1] === 1 ? "" : "s"} of ${kair[0]} tr${kair[0] === 1 ? "y" : "ies"}`, "pounce");
    para("Your basket: " + sm.final_deck.map((id) => { const up = id.endsWith("+"); const b = up ? id.slice(0, -1) : id; return (S.content.cards[b] ? S.content.cards[b].name : b) + (up ? "+" : ""); }).join(", "), "light_0");
    if (sm.relics.length) para("Keepsakes: " + sm.relics.map((r) => (S.content.relics[r] ? S.content.relics[r].name : r)).join(", "), "wolf_eye_0");
    return y - y0;
  });
  button(g, "Walk the path again", 20, 294, 140, 20, () => { S.end = null; S.screen = "class"; S.ui.pick = null; }, { ap: 3, id: "again", edge: "wolf_eye_0", sfx: "begin" });
}

function drawSettings(g) {
  veil(g, 0.72);
  panel(g, 10, 34, 160, 250, { edge: "wolf_eye_0" });
  text(g, "Paused", 90, 40, "wolf_eye_0", { align: "center", font: "title", size: 14 });
  const tog = (label, id, on, y, fn) => button(g, `${label}: ${on ? "on" : "off"}`, 20, y, 140, 17, fn, { ap: 0, id, bg: on ? "forest_1" : mix("night_1", "night_0", 0.4), edge: on ? "heal" : "wolf_1" });
  tog("Reduced motion", "REDUCED MOTION", S.settings.reduced, 60, () => { S.settings.reduced = !S.settings.reduced; S.saveSettings(); });
  tog("One-tap play", "ONE-TAP PLAY", S.settings.quick, 81, () => { S.settings.quick = !S.settings.quick; S.saveSettings(); });
  paragraph(g, "One-tap play: a tap plays the card at once. Off: tap once to read, tap again to play.", 21, 100.6, 138, "wolf_2", { maxLines: 3, size: 6.2, lineHeight: 6.3 });
  // volume: five amber buttons per row (the first one is "off")
  const vol = (label, key, y, test) => {
    text(g, label, 21, y + 2, "light_0", SMALL);
    for (let i = 0; i < 5; i++) {
      const x = 62 + i * 19, on = Math.round((S.settings[key] ?? 0.5) * 4) >= i && i > 0, cur = Math.round((S.settings[key] ?? 0.5) * 4) === i;
      hit(x - 2, y - 3, 18, 17, () => { S.settings[key] = i / 4; S.saveSettings(); audio.apply(); if (test) audio.sfx(test); }, { ap: 0, id: key + i, sfx: "none" });
      if (i === 0) { stitch(g, ell(x + 7, y + 5.6, 4, 4), { color: cur ? "damage" : "wolf_1", len: 0.9, gap: 0.8, width: 0.34 }); cross(g, x + 7, y + 5.6, 1.6, cur ? "damage" : "wolf_1", { flat: true }); }
      else if (on) icon(g, "icon_energy", x + 1.6, y + 0.4, 1.35);
      else { stitch(g, ell(x + 7, y + 5.6, 4, 4), { color: "wolf_1", len: 0.9, gap: 0.8, width: 0.34 }); knot(g, x + 7, y + 5.6, 0.7, "wolf_1"); }
    }
  };
  vol("Music", "music", 124, null);
  vol("Sound", "sfx", 144, "predicted");
  tog("Mute everything", "MUTE", S.settings.mute, 164, () => { S.settings.mute = !S.settings.mute; S.saveSettings(); audio.apply(); });
  button(g, "Resume", 20, 192, 140, 20, () => { S.settingsOpen = false; }, { ap: 2, id: "resume", edge: "wolf_eye_0" });
  button(g, S.ui.confirmRestart ? "Tap again to restart" : "Restart run", 20, 218, 140, 18, () => {
    if (S.ui.confirmRestart) { S.settingsOpen = false; S.restart(); } else S.ui.confirmRestart = true;
  }, { ap: 0, id: "restart", bg: mix("night_1", "night_0", 0.4), edge: "damage" });
  text(g, "The Wolf That Remembers", 90, 246, "wolf_1", { align: "center", font: "title", size: 7.4 });
  text(g, "music by the developer (MusicGPT) · sound made in code · fonts: Patrick Hand, IM Fell English SC (OFL)", 90, 258, "wolf_1", { align: "center", size: 5.2, maxW: 160 });
}

// ---------------------------------------------------------------------------
// Which screen is showing (used for page-turn transitions and by autoplay's "screens seen").
export function screenName() {
  if (S.screen === "run") {
    if (S.inter.length) return S.inter[0].type;
    return S.view ? S.view.state.phase : "run";
  }
  if (S.screen === "end") return S.end && S.end.won ? "victory" : "defeat";
  return S.screen;
}

export function drawScreen(g) {
  S.scrollable = false;
  const name = screenName();
  if (S.screen === "run") {
    if (S.inter.length) { if (name === "study") drawStudy(g, S.inter[0]); else drawIntel(g, S.inter[0]); }
    else ({ fight: drawFight, path: drawPath, draft: drawDraft, forge: drawForge, relic: drawRelic, blessing: drawBlessing, clearing: drawClearing, campfire: drawCampfire, peddler: drawPeddler, mystery: drawMystery }[name] || (() => {}))(g);
    if (name !== "study" && name !== "intel") gear(g);
  } else if (S.screen === "loading") drawLoading(g);
  else if (S.screen === "title") { drawTitle(g); gear(g); }
  else if (S.screen === "class") { drawClass(g); gear(g); }
  else if (S.screen === "howto") drawHowto(g);
  else if (S.screen === "comic") drawComic(g, () => { S.screen = S.comicAfter || "class"; });
  else if (S.screen === "consent") drawConsent(g);
  else if (S.screen === "survey") drawSurvey(g);
  else if (S.screen === "delete") drawDelete(g);
  else if (S.screen === "end") drawEnd(g);
  if (S.screen !== "title") S.titleT0 = null;
  S.seen.add(name);
  audio.music(S.screen === "loading" ? "none" : name === "fight" ? "fight" : "forest");
  return name;
}
export function drawSettingsLayer(g) {
  if (S.help && (S.screen !== "run" || S.inter.length || !S.view || S.view.state.phase !== "fight")) S.help = null;
  if (S.settingsOpen) { S.hits = []; drawSettings(g); S.seen.add("settings"); }
  else if (S.help) { S.hits = []; drawHelp(g); }
}
void smooth; void backOut; void SIZE; void tag; void H;
