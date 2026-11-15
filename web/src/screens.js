// screens.js: every screen. Immediate-mode: each frame the active screen draws itself from S.view and
// registers tap targets with hit(). A tap calls S.act(action) with one of the Python-provided legal_actions.
// All drawing goes through craft.js (paper, thread, fabric) and the cached pieces in ui.js / sprites.js.
import {
  cached, blit, paper, felt, stitch, seam, knot, cross, hatch, glow, fabric, vignette, text, textW, wrap, paragraph,
  rr, ell, smooth, shade, mix, rgba, rng, SIZE, LH, clamp01, easeOut, easeInOut, backOut,
} from "./craft.js";
import { getSprite, getFlash, anchor, drawSprite, hasSprite, hasImage } from "./sprites.js";
import {
  S, W, H, PANEL, hit, button, panel, bar, icon, cardInfo, drawCard, drawFx, statusName, statusIconId, isPressed, veil, calm, fast, tag,
} from "./ui.js";
import { wolfCenter, redCenter } from "./events.js";
import { PT, drawConsent, drawSurvey, drawDelete, titleExtras } from "./playtest.js";
import { eyePair } from "./art/patterns/wolf.js";
import { bandOfRound } from "./art/patterns/scenes.js";
import { audio } from "./audio.js";

const legal = () => (S.view && S.view.legal_actions) || [];
const findAct = (pred) => legal().find(pred);
const pathName = (r) => (S.content.path_names[r - 1] || `Round ${r}`);
const rnd = (a, b) => a + Math.floor(Math.random() * (b - a + 1));
const SMALL = { size: 6.2, lineHeight: 6.9 }, TINY = { size: 5.6 };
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
    if (age < 0.9 && !calm()) { eyePair(g, cx, cy, 0.9, clamp01(age / 0.9), s * 1.15); return; }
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
function drawWolf(g, st, ox, oy, o = {}) {
  const t = S.time, still = calm();
  let rot = 0, sx = 1, sy = still ? 1 : 1 + 0.012 * Math.sin(t * 1.7), dx = 0, dy = 0, head = still ? 0 : 0.6 * Math.sin(t * 1.7 + 0.9);
  const a = S.anim.wolf;
  if (a && !still && !o.calm) {
    const age = t - a.t0;
    if (a.type === "lunge" && age < 0.42) { const p = Math.sin(Math.PI * age / 0.42); sx += 0.13 * p; sy += 0.13 * p; dy += 9 * p; head += 2 * p; }
    else if (a.type === "hurt" && age < 0.4) { const p = 1 - age / 0.4; rot = 0.05 * Math.sin(age * 42) * p; dx = -2 * Math.sin(age * 30) * p; dy -= 1.5 * p; }
    else if (a.type === "stagger" && age < 1.1) { const p = age / 1.1; rot = -0.13 * Math.sin(Math.PI * p) + 0.03 * Math.sin(age * 24) * (1 - p); dx = -5 * Math.sin(Math.PI * p); head -= 2 * Math.sin(Math.PI * p); }
  }
  g.save();
  g.translate(ox + 48 + dx, oy + 96 + dy); g.rotate(rot); g.scale(sx, sy); g.translate(-48, -96);
  if (st && st.enemy === "rival" && st.rival) {        // a Hunt: one of the rivals, not the Wolf (design/RIVALS.md)
    const id = hasSprite("rival_" + st.rival.archetype) ? "rival_" + st.rival.archetype : "rival_gamekeeper";
    drawSprite(g, id, 0, 0);
    if (S.flash.wolf > 0 && !still) blit(g, getFlash(id), 0, 0, { alpha: 0.8 });
    g.restore();
    return;
  }
  drawSprite(g, "wolf_body", 0, 0);
  const ownHead = !hasImage("wolf_body") || hasImage("wolf_head");
  g.save(); g.translate(0, head);
  if (ownHead) drawSprite(g, "wolf_head", 0, 0);
  if (o.gown) drawSprite(g, "wolf_gown", 0, 0);
  if (o.jaws) drawSprite(g, "wolf_jaws", 0, 0);
  drawSprite(g, "wolf_eyes_" + (o.eyes || eyeState("base", 90, 260)), 0, 0);
  if (S.flash.wolf > 0 && !still && !o.calm) { blit(g, getFlash("wolf_body"), 0, -head, { alpha: 0.75 }); if (ownHead) blit(g, getFlash("wolf_head"), 0, 0, { alpha: 0.75 }); }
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
      if (a.type === "hit" && age < 0.36) { const p = Math.sin(Math.PI * age / 0.36); dx -= 3 * p; rot -= 0.2 * p; }
      else if (a.type === "heal" && age < 0.5) { const p = Math.sin(Math.PI * age / 0.5); dy -= 3.2 * p; sy += 0.05 * p; }
      else if (a.type === "block" && age < 0.3) { const p = Math.sin(Math.PI * age / 0.3); sy -= 0.07 * p; sx += 0.05 * p; }
    }
  }
  const id = hasSprite("red_" + cls) ? "red_" + cls : "red_bastion";
  g.save();
  g.translate(x + 16 * s + dx, y + 31 * s + dy); g.rotate(rot); g.scale(sx, sy); g.translate(-16 * s, -31 * s);
  drawSprite(g, id, 0, 0, { s });
  if (o.anim && S.flash.red > 0 && !still) { const f = getFlash(id); blit(g, f, 0, 0, { w: 32 * s, h: 32 * s, alpha: 0.7 }); }
  g.restore();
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
}

// ---------------------------------------------------------------------------
// Shared bits
// ---------------------------------------------------------------------------
function page(g) { blit(g, getSprite("scene_page"), 0, 0); }
function gear(g) {
  const hh = hit(160, 0, 20, 18, () => { S.settingsOpen = true; S.ui.confirmRestart = false; }, { ap: 0, id: "gear" });
  icon(g, "icon_gear", 166.5, 3.5 + (isPressed(hh) ? 0.6 : 0), 1.25);
}
function heading(g, title, sub) {
  page(g);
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
  blit(g, body, 0, 0);
  if (kind === "kairos") {
    const pulse = calm() ? 0 : Math.sin(S.time * 5.2);
    g.save(); g.translate(12, 19.6); const sc = 1.06 + 0.07 * pulse; g.scale(sc, sc);
    drawSprite(g, pulse > 0 ? "intent_pounce_2" : "intent_pounce", -8, -8);
    g.restore();
  } else drawSprite(g, INTENT_ICON[kind] || "intent_attack", 4, 11.4);
  if (kind !== "kairos") text(g, lbl, 12, 28.4, shade(color, -0.52), { align: "center", size: lbl.length > 4 ? 6 : 8, maxW: 21 });
  else text(g, "pounce", 12, 30, "light_0", { align: "center", size: 5.8, maxW: 21 });
  g.restore();
}

// ---------------------------------------------------------------------------
// FIGHT
// ---------------------------------------------------------------------------
const HAND_Y = 173;
function cardPos(i, n) {
  const compact = n > 6, cw = compact ? 43 : 48, ch = compact ? 57.4 : 64, cols = compact ? 4 : 3, gap = compact ? 2 : 4;
  const x0 = (W - (cols * cw + (cols - 1) * gap)) / 2;
  return { x: x0 + (i % cols) * (cw + gap), y: HAND_Y + Math.floor(i / cols) * (ch + 1), w: cw, h: ch };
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

  // the scene: paper forest, the Wolf, eyes in the dark
  const band = bandOfRound(st.round, st.rounds);
  blit(g, getSprite(hasImage("bg_forest") ? "bg_forest" : "bg_forest_" + band), 0, 0);
  ambient(g, band);
  const [ox, oy] = anchor("wolf_origin");
  drawWolf(g, st, ox, oy, { gown: st.round === st.rounds, jaws: m.phase === 2, dizzy: !!(m.statuses && m.statuses.staggered) });
  if (S.dim > 0) veil(g, Math.min(0.6, S.dim / 30), 0, 0, W, 128);
  if (!rival) drawHabitEyes(g, eyes, ox, oy);

  // header
  text(g, pathName(st.round), 4, 1.6, "light_0", { outline: true, size: 6.6, maxW: 150 });
  text(g, `round ${st.round} of ${st.rounds}  ·  turn ${f.turn}`, 4, 8.6, "light_1", { outline: true, size: 5.6 });

  // intent (left)
  const kind = it.kind === "kairos" ? "kairos" : it.cat;
  let lbl = "";
  if (kind === "kairos") lbl = "?";
  else if (it.damage) lbl = String(it.damage_now ?? it.damage) + (it.hits > 1 ? "×" + it.hits : "");
  else if (it.block) lbl = "+" + it.block;
  else lbl = (it.name || "").split(" ")[0].slice(0, 7);
  intentTag(g, kind, lbl, it);
  let sy = anchor("intent_icon")[1] + 42;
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
    blit(g, hoop, cx - 12, cy - 12);
    if (m.certainty >= 3 && !calm()) glow(g, cx, cy, 15 + Math.sin(S.time * 4) * 2, "wolf_eye_0", 0.3);
    drawSprite(g, "gaze_" + Math.max(0, Math.min(3, m.certainty)), cx - 8, cy - 8);
    text(g, GAZE_WORD[m.certainty] || "", 177, gy + 23.4, m.certainty >= 2 ? "wolf_eye_1" : "light_1", { align: "right", outline: true, size: 6.2 });
    if (m.kairos_ready_in === 0) text(g, "can pounce", 177, gy + 30.2, "pounce", { align: "right", outline: true, size: 5.8 });
    else text(g, `pounce in ${m.kairos_ready_in}`, 177, gy + 30.2, "light_1", { align: "right", outline: true, size: 5.8 });
  }

  // the latest thing that happened, on a dark ribbon (it fades so the Wolf stays in view)
  if (S.log.length) {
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
  const foe = rival ? st.rival.name : "Greymaw";
  bar(g, 30, 103, 116, 9.4, tween("mhp", m.hp), m.max_hp, "wolf_1", `${foe}  ${m.hp} / ${m.max_hp}`);
  if (m.block > 0) { icon(g, "icon_block", 149, 103.6); text(g, String(m.block), 158.4, 103.6, "block", { outline: true, size: 7 }); }
  let itext;
  if (kind === "kairos") {
    itext = "The Pounce: it has guessed your move and is ready to lunge." + (it.prediction ? ` Read the Tracks: it expects you to ${it.prediction} → ${it.counter}` : "");
  } else itext = it.name ? `${it.name}: ${it.text || "?"}` : (it.text || "?");
  paragraph(g, itext, 5, 113.6, 170, kind === "kairos" ? shade("pounce", 0.3) : shade(INTENT_COLOR[kind] || "light_0", 0.25), { maxLines: 2, size: 6.2, lineHeight: 6.7, outline: true });

  // Red's side of the table
  blit(g, cached("table", 180, 192, 0, (q) => {
    fabric(q, 0, 0, 180, 192, mix("night_1", "night_0", 0.5), "linen");
    vignette(q, 0, 0, 180, 192, 0.5);
    const gr = q.createLinearGradient(0, 0, 0, 5); gr.addColorStop(0, "rgba(0,0,0,0.5)"); gr.addColorStop(1, "rgba(0,0,0,0)"); q.fillStyle = gr; q.fillRect(0, 0, 180, 5);
    seam(q, 2, 1.6, 178, 1.6, "wolf_0", { len: 2.2, gap: 1.5, width: 0.45 });
  }), 0, 128);
  const [rx, ry] = anchor("red_origin");
  drawRed(g, p.class, rx, ry, { anim: true });
  bar(g, 38, 131, 88, 9.4, tween("php", p.hp), p.max_hp, p.hp / p.max_hp < 0.3 ? "damage" : "red_1", `${p.hp} / ${p.max_hp}`);
  icon(g, "icon_block", 130, 131.6); text(g, String(p.block), 139.6, 131.4, p.block ? "block" : "wolf_1", { size: 7 });
  const maxE = Math.max(3, p.energy);
  for (let i = 0; i < maxE; i++) icon(g, i < p.energy ? "icon_energy" : "icon_energy_off", 38 + i * 9.6, 142.6);
  text(g, `${p.energy} energy`, 38 + maxE * 9.6 + 2, 143, p.energy ? "wolf_eye_1" : "wolf_1", SMALL);
  p.relics.forEach((r, i) => icon(g, hasSprite("relic_" + r) ? "relic_" + r : "relic_unknown", 167 - (p.relics.length - 1 - i) * 10, 142, 0.6));
  // context lines: the selected card's full text, else statuses / rituals / what this turn counts as
  const sel = S.ui.sel;
  if (sel !== null && p.cards[sel]) {
    const c = p.cards[sel];
    let status = "";
    if (c.used_up) status = "Used up. ";
    else if (c.cooldown_left) status = `Ready in ${c.cooldown_left} turn${c.cooldown_left > 1 ? "s" : ""}. `;
    else if (!c.playable) status = "Not enough energy. ";
    paragraph(g, status + c.text, 38, 152, 138, status ? "wolf_eye_0" : "light_0", { maxLines: 3, ...SMALL });
  } else {
    let y = 152;
    if (chips(g, p.statuses, 38, y, 138)) y += 7;
    const rit = Object.entries(p.rituals || {});
    if (rit.length) { text(g, "Rituals: " + rit.map(([k, v]) => `${(S.content.cards[k] ? S.content.cards[k].name : k)} ${v}`).join(", "), 38, y, "pounce", { ...SMALL, maxW: 138 }); y += 7; }
    if (f.turn_counts_as && y < 166) {
      const msg = f.cards_played_this_turn === 0 ? "An empty turn counts as: defend" : `This turn counts as: ${f.turn_counts_as}`;
      text(g, msg, 38, y, "light_1", { ...SMALL, maxW: 138 });
    }
  }

  // the hand
  const n = p.cards.length;
  p.cards.forEach((c, i) => {
    const { x, y, w, h } = cardPos(i, n);
    const info = cardInfo(c.id, { name: c.name, cost: c.cost, text: c.text, upgraded: c.name.endsWith("+") });
    const state = c.used_up ? "used" : c.cooldown_left ? "cd" : !c.playable ? "dim" : "";
    const a = findAct((q) => q.type === "play" && q.slot === i);
    const hh = hit(x, y, w, h, () => onCard(i), { ap: a ? 2 + c.cost * 2 : 0.05, kind: "card", slot: i, playable: !!a });
    let lift = sel === i ? (calm() ? 1 : easeOut((S.time - (S.ui.selT || 0)) / 0.14)) : isPressed(hh) ? 0.35 : 0, rot = 0;
    const no = S.ui.nope;
    if (no && no.slot === i && !calm()) { const age = S.time - no.t0; if (age < 0.32) rot = Math.sin(age * 44) * 0.05 * (1 - age / 0.32); else S.ui.nope = null; }
    if (sel === i) return;                         // the lifted card is drawn last, on top
    drawCard(g, info, x, y, { w, h, state, cd: c.cooldown_left, lift, rot });
  });
  if (sel !== null && p.cards[sel]) {
    const c = p.cards[sel], { x, y, w, h } = cardPos(sel, n), no = S.ui.nope;
    let rot = 0;
    if (no && no.slot === sel && !calm()) { const age = S.time - no.t0; if (age < 0.32) rot = Math.sin(age * 44) * 0.05 * (1 - age / 0.32); else S.ui.nope = null; }
    const info = cardInfo(c.id, { name: c.name, cost: c.cost, text: c.text, upgraded: c.name.endsWith("+") });
    drawCard(g, info, x, y, { w, h, state: c.used_up ? "used" : c.cooldown_left ? "cd" : !c.playable ? "dim" : "", cd: c.cooldown_left, selected: true, lift: calm() ? 1 : easeOut((S.time - (S.ui.selT || 0)) / 0.14), rot });
  }
  // bottom row
  const end = findAct((q) => q.type === "end_turn");
  const helps = f.helps || [];
  if (sel !== null && p.cards[sel]) {
    const a = findAct((q) => q.type === "play" && q.slot === sel);
    text(g, a ? "Tap again to play" : "Can't play this now", 5, 307.4, a ? "wolf_eye_1" : "wolf_eye_0", SMALL);
  } else if (helps.length) {
    helps.forEach((h, i) => {
      const a = findAct((q) => q.type === "help" && q.npc === h.npc);
      button(g, h.name, 4 + i * 45, 304, 43, 14, () => a && S.act(a), { disabled: !a, ap: 1.5, bg: "forest_1", edge: "forest_2", size: 5.8 });
    });
  } else {
    text(g, "Tap a card to read it", 5, 307.4, "wolf_2", SMALL);
  }
  if (end) button(g, "End turn", 98, 304, 78, 14, () => { S.ui.sel = null; S.act(end); }, { ap: 0.4, id: "end", bg: "red_0", edge: "wolf_eye_0", sfx: "page" });
}

function onCard(slot) {
  const a = findAct((q) => q.type === "play" && q.slot === slot);
  if (a && (S.settings.quick || S.ui.sel === slot)) {
    const p = S.view.state.fight.player, c = p.cards[slot], pos = cardPos(slot, p.cards.length);
    const info = cardInfo(c.id, { name: c.name, cost: c.cost, text: c.text, upgraded: c.name.endsWith("+") });
    const [tx, ty] = info.tag === "attack" ? wolfCenter() : redCenter();
    if (!calm() && !fast()) S.cardFx.push({ info, ...pos, tx, ty, t0: S.time });
    audio.sfx("card");
    S.ui.sel = null; S.act(a);
  } else if (!a && S.ui.sel === slot) S.ui.sel = null;
  else {
    S.ui.sel = slot; S.ui.selT = S.time;
    if (!a) { S.ui.nope = { slot, t0: S.time }; audio.sfx("nope"); } else audio.sfx("click");
  }
}

// Things drawn over the fight: flying cards, damage tags, the PREDICTED patch, the Jaws banner.
export function drawOverlays(g) {
  if (S.screen !== "run" || S.inter.length || S.settingsOpen || !S.view || S.view.state.phase !== "fight") { S.cardFx = []; return; }
  S.cardFx = S.cardFx.filter((c) => S.time - c.t0 < 0.3);
  for (const c of S.cardFx) {
    const p = (S.time - c.t0) / 0.3, e = p * p, sc = 1 - 0.62 * e;
    const x = c.x + (c.tx - c.w / 2 - c.x) * e, y = c.y + (c.ty - c.h / 2 - c.y) * e - Math.sin(p * Math.PI) * 14;
    g.save(); g.translate(x + c.w / 2, y + c.h / 2); g.rotate((c.tx > 60 ? 1 : -1) * e * 0.5); g.scale(sc, sc); g.globalAlpha *= 1 - e * 0.7;
    drawCard(g, c.info, -c.w / 2, -c.h / 2, { w: c.w, h: c.h });
    g.restore();
  }
  drawFx(g);
  if (S.banner) {
    const age = S.time - S.banner.t0;
    if (age > S.banner.ttl) S.banner = null;
    else {
      const a = clamp01(age / 0.2) * clamp01((S.banner.ttl - age) / 0.4);
      g.save(); g.globalAlpha *= a;
      blit(g, cached("banner", 180, 30, 4, (q) => felt(q, [[-4, 2], [184, 0], [184, 30], [-4, 28]], mix("red_0", "night_0", 0.45), { lift: 1.4, blur: 2.4, stitch: "damage", inset: 2, st: { len: 2, gap: 1.4, width: 0.5 } })), 0, 56);
      text(g, S.banner.text, 90, 59, "light_0", { align: "center", font: "title", size: 13, stitched: true });
      text(g, S.banner.sub, 90, 74, "red_2", { align: "center", size: 6.4 });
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
      g.translate(90, 64); g.rotate(still ? -0.05 : -0.05 - (pop - 1) * 0.1); g.scale(pop, pop);
      blit(g, patch, -w / 2, -h / 2);
      stitch(g, rr(-w / 2 + 2.2, -h / 2 + 2.2, w - 4.4, h - 4.4, 3), { color: gold ? "red_0" : "pounce", len: 1.8, gap: 1.2, width: 0.5, progress: still ? 1 : clamp01((age - 0.16) / 0.55) });
      g.restore();
      if (gold && !still && age > 0.14 && age < 0.22) { g.fillStyle = rgba("light_0", 0.5); g.fillRect(0, 0, W, H); }      // the one-frame flash
    }
  }
}

// ---------------------------------------------------------------------------
// Interstitials: study + intel
// ---------------------------------------------------------------------------
function drawStudy(g, item) {
  if (item.t0 === null) { item.t0 = S.t; item.s0 = S.time; }
  const age = S.t - item.t0, dur = S.autoplay ? 8 : 110, t = calm() ? 0.9 : S.time - item.s0;
  page(g);
  vignette(g, 0, 0, W, H, 0.4);
  const cx = 90, cy = 126, a = 0.6 + t * 0.95, wx = cx + Math.cos(a) * 60, wy = cy + Math.sin(a) * 26;
  // eyes that have already learned something, watching from the dark
  for (let i = 0; i < 8; i++) habitPair(g, [22, 150, 40, 134, 14, 164, 64, 112][i], [52, 60, 30, 26, 108, 98, 16, 44][i], "s" + i, 1.2, calm() ? null : item.s0 + i * 0.22 - 2);
  blit(g, cached("studyhill", 96, 26, 4, (q) => felt(q, ell(48, 13, 48, 13), mix("forest_0", "night_0", 0.25), { lift: 0.6, blur: 2.4, tone: 0.2, stitch: "forest_1", inset: 2 })), cx - 48, cy + 6);
  // the scent trail: a line of stitches the Wolf sews around her as it circles
  const trail = [];
  for (let i = 0; i <= 44; i++) { const b = a - Math.min(t * 0.95, 5.6) * (1 - i / 44); trail.push([cx + Math.cos(b) * 60, cy + 9 + Math.sin(b) * 26]); }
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
  text(g, "The Wolf circles.", 90, 180, "light_0", { align: "center", font: "title", size: 13, shadow: true });
  const dots = ".".repeat(calm() ? 3 : Math.floor(S.time * 3) % 4);
  text(g, "It is learning your scent" + dots, 90 - textW("It is learning your scent...", { size: 7.4 }) / 2, 198, "wolf_eye_0", { size: 7.4 });
  if (item.turns) text(g, `${item.turns} of your turns, remembered`, 90, 210, "light_1", { align: "center", ...SMALL });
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
function hpLine(g, y) {
  const st = S.view.state;
  bar(g, 30, y, 120, 9.4, st.hp, st.max_hp, st.hp / st.max_hp < 0.3 ? "damage" : "red_1", `Red  ${st.hp} / ${st.max_hp}`);
}

function drawPath(g) {
  const st = S.view.state;
  heading(g, `After ${pathName(st.round)}`, "Choose your path");
  hpLine(g, 31);
  let y = 43;
  for (const n of S.notes) { y += 6.9 * paragraph(g, n, 9, y, 162, "light_1", { maxLines: 2, ...SMALL }); }
  y = Math.max(y + 1, 58);
  text(g, `Next: ${pathName(st.round + 1)}`, 90, y - 1, "light_0", { align: "center", ...SMALL });
  y += 9;
  const choices = {
    draft: ["path_draft", "Draft", "Add a new card to your basket."],
    forge: ["path_forge", "Forge", "Upgrade one of your cards."],
    sanctum: ["path_sanctum", "Sanctum", "Rest by the candle and heal."],
    clearing: ["path_clearing", "A Clearing", "Spend the evening with a friend."],
    hunt: ["path_hunt", "The Hunt", st.hunt ? `${st.hunt.display}${st.hunt.new ? "" : ` (met ${st.hunt.encounters}×)`}. Win: a Draft.` : ""],
  };
  const keys = ["draft", "forge", "sanctum", "clearing", "hunt"];
  const shown = keys.filter((k) => k === "forge" || findAct((q) => q.type === "path" && q.choice === k)).length;
  const bh = shown > 4 ? 33 : 38, step = bh + (shown > 4 ? 3 : 5);
  for (const key of keys) {
    const a = findAct((q) => q.type === "path" && q.choice === key);
    if (!a && key !== "forge") continue;
    const [ic, title, desc] = choices[key];
    const dis = !a;
    const hh = dis ? null : hit(8, y, 164, bh, () => S.act(a), { ap: key === "sanctum" ? 1.2 : 1, id: "path_" + key, sfx: "page" });
    const press = hh && isPressed(hh) ? 0.7 : 0;
    g.save(); if (dis) g.globalAlpha *= 0.55;
    panel(g, 8, y + press, 164, bh, { sel: !!press });
    disc(g, 23, y + bh / 2 + press, 11.5);
    icon(g, ic, 15, y + bh / 2 - 8 + press);
    text(g, title, 40, y + 4.6 + press, dis ? "wolf_2" : "wolf_eye_1", { size: 8 });
    paragraph(g, dis ? "Everything is already sharpened." : desc, 40, y + 14.4 + press, 128, "light_0", { maxLines: 2, ...SMALL });
    g.restore();
    y += step;
  }
  y = Math.max(y + 1, 262);
  seam(g, 14, y - 2, 166, y - 2, "wolf_0", { len: 2.2, gap: 1.5, width: 0.42 });
  text(g, "Your basket", 9, y + 1, "wolf_2", SMALL);
  paragraph(g, st.deck.map((c) => c.name).join(", "), 9, y + 8.4, 162, "light_0", { maxLines: 4, size: 6, lineHeight: 6.6 });
  if (st.relics.length) text(g, "Keepsakes: " + st.relics.map((r) => (S.content.relics[r] ? S.content.relics[r].name : r)).join(", "), 9, 307, "wolf_eye_0", { size: 6, maxW: 162 });
}

function deckGrid(g, y, o = {}) {
  const st = S.view.state, n = st.deck.length;
  const small = o.small, compact = o.compact || n > 6;
  const cw = small ? 38 : compact ? 43 : 48, ch = cw * 64 / 48, cols = small || compact ? 4 : 3, gap = small || compact ? 2 : 4;
  const x0 = (W - (cols * cw + (cols - 1) * gap)) / 2;
  st.deck.forEach((c, i) => {
    const x = x0 + (i % cols) * (cw + gap), yy = y + Math.floor(i / cols) * (ch + 1.4);
    const ok = o.selectable ? o.selectable(i) : false;
    drawCard(g, cardInfo(c.id, { upgraded: c.upgraded }), x, yy, { w: cw, h: ch, state: o.dimOthers && !ok ? "dim" : "", selected: o.selected === i, lift: o.selected === i ? 0.5 : 0 });
    if (ok) hit(x, yy, cw, ch, () => o.onTap(i), { ap: 1, kind: "deck", slot: i });
  });
  return y + Math.ceil(n / cols) * (ch + 1.4);
}

function drawDraft(g) {
  const st = S.view.state, offers = st.offers;
  heading(g, "Draft a Card", `basket ${st.deck.length} of ${st.max_slots}`);
  const x0 = (W - (offers.length * 48 + (offers.length - 1) * 5)) / 2;
  offers.forEach((o, i) => {
    const x = x0 + i * 53;
    drawCard(g, cardInfo(o.id, {}), x, 32, { selected: S.ui.pick === i, lift: S.ui.pick === i ? 0.6 : 0 });
    hit(x, 32, 48, 64, () => { S.ui.pick = i; S.ui.replace = null; }, { ap: 1, kind: "offer", slot: i });
  });
  const full = st.deck.length >= st.max_slots;
  const pick = S.ui.pick;
  panel(g, 6, 100, 168, 46);
  if (pick === null) {
    paragraph(g, "Tap a card to look at it. Skipping is a real choice: +5 max HP and a bigger draft next time.", 11, 104, 158, "light_1", { maxLines: 5, ...SMALL });
  } else {
    const o = offers[pick], c = S.content.cards[o.id];
    text(g, o.name, 11, 103, "wolf_eye_1", { size: 7.4, maxW: 100 });
    text(g, `${o.rarity} ${c.type} · cost ${o.cost}`, 169, 104, "wolf_2", { ...TINY, align: "right" });
    paragraph(g, o.text, 11, 112.6, 158, "light_0", { maxLines: 4, ...SMALL });
  }
  let selectable = null;
  if (full && pick !== null) selectable = () => true;
  text(g, full && pick !== null ? "Replace which card?" : "Your basket", 90, 148.6, full && pick !== null ? "wolf_eye_0" : "wolf_2", { align: "center", ...SMALL });
  deckGrid(g, 157, { small: true, selectable, selected: S.ui.replace, onTap: (i) => { S.ui.replace = i; } });
  let take = null;
  if (pick !== null) take = findAct((q) => q.type === "draft" && q.pick === pick && q.replace === (full ? S.ui.replace : null) && !q.skip);
  const label = pick === null ? "Pick a card" : (full && S.ui.replace === null ? "Pick a card to replace" : `Take ${offers[pick].name}`);
  button(g, label, 8, 265, 164, 18, () => { if (take) S.act(take); }, { disabled: !take, ap: 3, id: "take", edge: "wolf_eye_0", sfx: "card" });
  const skip = findAct((q) => q.type === "draft" && q.skip);
  button(g, "Skip  (+5 max HP)", 8, 290, 164, 18, () => skip && S.act(skip), { ap: 0.7, id: "skip", bg: PANEL(), edge: "wolf_1", sfx: "page" });
}

function drawForge(g) {
  const st = S.view.state;
  heading(g, "The Forge", "Pick a card to upgrade");
  const ok = (i) => !!findAct((q) => q.type === "forge" && q.slot === i);
  const sel = S.ui.pick;
  const yEnd = deckGrid(g, 32, { selectable: ok, dimOthers: true, selected: sel, onTap: (i) => { S.ui.pick = i; } });
  const py = Math.max(yEnd + 3, 166);
  panel(g, 6, py, 168, 290 - py);
  if (sel === null) paragraph(g, "Tap a card, then forge it. An upgraded card is stronger or cheaper.", 11, py + 5, 158, "light_1", { maxLines: 4, ...SMALL });
  else {
    const c = st.deck[sel], d = S.content.cards[c.id];
    text(g, c.name, 11, py + 4, "wolf_eye_1", { size: 7.6 });
    text(g, "now", 11, py + 14.6, "wolf_2", SMALL);
    const n = paragraph(g, `(${d.cost}) ${d.text}`, 30, py + 14.6, 140, "light_0", { maxLines: 3, ...SMALL });
    const y2 = py + 17 + n * 6.9;
    text(g, "after", 11, y2, "wolf_eye_0", SMALL);
    paragraph(g, `(${d.plus_cost}) ${d.plus_text}`, 30, y2, 140, "wolf_eye_1", { maxLines: 3, ...SMALL });
  }
  const a = sel !== null ? findAct((q) => q.type === "forge" && q.slot === sel) : null;
  button(g, sel === null ? "Pick a card" : "Forge it", 8, 295, 164, 18, () => a && S.act(a), { disabled: !a, ap: 3, id: "forge_it", edge: "wolf_eye_0", sfx: "block" });
}

function drawRelic(g) {
  const st = S.view.state;
  heading(g, "A Kindness on the Path", "A keepsake is offered. Then you rest.");
  let y = 33;
  st.offers.forEach((o, i) => {
    const sel = S.ui.pick === i;
    panel(g, 8, y, 164, 64, { sel });
    disc(g, 26, y + 22, 14, sel ? mix("wolf_eye_0", "night_0", 0.7) : "night_0");
    icon(g, hasSprite("relic_" + o.id) ? "relic_" + o.id : "relic_unknown", 14, y + 10, 1.5);
    text(g, o.name, 46, y + 5, "wolf_eye_1", { size: 7.6, maxW: 122 });
    paragraph(g, o.text, 46, y + 15, 122, "light_0", { maxLines: 6, ...SMALL });
    hit(8, y, 164, 64, () => { S.ui.pick = i; }, { ap: 1, kind: "offer", slot: i });
    y += 70;
  });
  const take = S.ui.pick !== null ? findAct((q) => q.type === "relic" && q.pick === S.ui.pick) : null;
  button(g, take ? "Take it" : "Pick a keepsake", 8, 268, 164, 18, () => take && S.act(take), { disabled: !take, ap: 3, id: "take", edge: "wolf_eye_0", sfx: "heal" });
  const skip = findAct((q) => q.type === "relic" && q.skip);
  button(g, "Leave it", 8, 292, 164, 18, () => skip && S.act(skip), { ap: 0.7, id: "skip", bg: PANEL(), edge: "wolf_1", sfx: "page" });
}

function drawClearing(g) {
  const st = S.view.state, c = st.clearing || { name: "A Clearing", text: "", folk: [] };
  heading(g, c.name, c.text);
  // a small fire between friends
  if (!calm()) glow(g, 90, 300, 60 + Math.sin(S.time * 6) * 3, "wolf_eye_0", 0.1);
  let y = 32;
  for (const n of c.folk) {
    panel(g, 6, y, 168, 80);
    drawSprite(g, hasSprite("folk_" + n.id) ? "folk_" + n.id : "folk_unknown", 10, y + 5);
    text(g, cap(n.name), 46, y + 4, "wolf_eye_1", { size: 7.6, maxW: 124 });
    text(g, n.title, 46, y + 13.4, "wolf_2", { ...TINY, maxW: 124 });
    for (let i = 0; i < n.max_rapport; i++) { if (i < n.rapport) knot(g, 49 + i * 6, y + 25.6, 1.7, "wolf_eye_0"); else stitch(g, ell(49 + i * 6, y + 25.6, 1.7, 1.7), { color: "wolf_1", len: 0.7, gap: 0.6, width: 0.26, flat: true }); }
    text(g, "rapport", 49 + n.max_rapport * 6, y + 22.4, "wolf_2", TINY);
    paragraph(g, n.greeting, 11, y + 38, 158, "light_0", { maxLines: 3, ...SMALL });
    paragraph(g, `${n.help.name}: ${n.help.text}`, 11, y + 59.6, 158, "folk_1", { maxLines: 3, size: 5.8, lineHeight: 6.3 });
    y += 84;
  }
  let by = 296 - (legal().length - 1) * 21;
  legal().forEach((a) => {
    const n = c.folk.find((x) => x.id === a.npc);
    button(g, `Visit ${n.name}${a.gift ? " + give" : ""}`, 8, by, 164, 18, () => S.act(a), { ap: 1, bg: "forest_1", edge: "wolf_eye_0", sfx: "page" });
    by += 21;
  });
}

// ---------------------------------------------------------------------------
// TITLE / CLASS / END / LOADING / SETTINGS
// ---------------------------------------------------------------------------
function drawLoading(g) {
  // the pop-up book (book.js) covers the canvas while Python loads; this is what shows if it could not load
  page(g);
  if (S.loadErr) {
    text(g, "The forest would not wake", 90, 100, "damage", { align: "center", font: "title", size: 11 });
    paragraph(g, S.loadErr, 12, 122, 156, "light_0", { maxLines: 8, ...SMALL });
    paragraph(g, "This game needs an internet connection the first time (it loads Python from a CDN).", 12, 200, 156, "light_1", { maxLines: 4, ...SMALL });
  }
}

function drawTitle(g) {
  if (S.titleT0 === undefined || S.titleT0 === null) S.titleT0 = S.time;
  const t = calm() || fast() ? 99 : S.time - S.titleT0;
  blit(g, getSprite("scene_title"), 0, 0);
  ambient(g, 1, 110, 150);
  // the Wolf's eyes open slowly in the dark between the trees; then more eyes, one pair after another
  const open = easeInOut((t - 0.5) / 1.6) * OPEN[eyeState("base", 90, 260)];
  if (t > 0.5) { glow(g, 90, 127, 26, "wolf_eye_0", 0.16 * open); eyePair(g, 90, 127, Math.max(0.02, open), 1, 3.1); }
  const spots = [[24, 150], [158, 142], [50, 118], [134, 116], [14, 184], [168, 178], [36, 96], [150, 92]];
  spots.forEach(([x, y], i) => { const born = S.titleT0 + 2.2 + i * 0.5; if (t > 2.2 + i * 0.5) habitPair(g, x, y, "t" + i, 1.25, calm() || fast() ? null : born); });
  drawRed(g, "hexweaver", 74, 198);
  const rise = easeOut(t / 0.9);
  g.save(); g.globalAlpha *= rise;
  text(g, "The Wolf", 90, 24 + (1 - rise) * 6, "light_0", { align: "center", font: "title", size: 25, stitched: true, shadow: true });
  text(g, "That Remembers", 90, 50 + (1 - rise) * 6, "wolf_eye_0", { align: "center", font: "title", size: 15.4, stitched: true, shadow: true });
  paragraph(g, "Red walks the long path to Grandmother’s cottage. Greymaw watches. Greymaw learns.", 22, 70, 136, "light_1", { maxLines: 3, align: "center", ...SMALL, outline: true });
  g.restore();
  button(g, "Begin", 44, 238, 92, 22, () => { S.ui.pick = null; PT.back = "class"; S.screen = (PT.on && PT.choice === null) ? "consent" : "class"; }, { ap: 3, id: "begin", edge: "wolf_eye_0", size: 8.4, sfx: "begin" });
  titleExtras(g);
  text(g, "v0.4", 176, 311, "wolf_1", { align: "right", ...TINY });
}

function drawClass(g) {
  heading(g, "Who Raised Red?", "Choose her upbringing");
  const ids = Object.keys(S.classes);
  ids.forEach((id, i) => {
    const c = S.classes[id], y = 32 + i * 85, sel = S.ui.pick === id;
    panel(g, 6, y, 168, 80, { sel });
    disc(g, 30, y + 34, 23, sel ? mix("red_0", "night_0", 0.55) : mix("night_1", "night_0", 0.4));
    drawRed(g, id, 8, y + 9, { s: 1.4, still: !sel });
    text(g, c.name, 58, y + 4, "wolf_eye_1", { font: "title", size: 9.4, maxW: 84 });
    icon(g, "icon_heart", 146, y + 5.4); text(g, String(c.hp), 155.6, y + 5, "red_2", { size: 7 });
    paragraph(g, c.title, 58, y + 15, 110, "wolf_2", { maxLines: 2, size: 5.8, lineHeight: 6.3 });
    paragraph(g, c.passive, 58, y + 29.4, 111, "light_0", { maxLines: 7, size: 6, lineHeight: 6.6 });
    hit(6, y, 168, 80, () => { S.ui.pick = id; }, { ap: 1, kind: "class", id });
  });
  button(g, S.ui.pick ? "Set out" : "Choose one", 20, 292, 140, 20, () => S.ui.pick && S.start(S.ui.pick), { disabled: !S.ui.pick, ap: 3, id: "setout", edge: "wolf_eye_0", sfx: "begin" });
}

function drawEnd(g) {
  const sm = S.end;
  let top;
  if (sm.won) {
    page(g);
    blit(g, getSprite("scene_victory"), 0, 0);
    ambient(g, 0, 20, 100);
    drawRed(g, sm.class, 85, 80);
    text(g, "Home Safe", 90, 4, "light_0", { align: "center", font: "title", size: 17, stitched: true, shadow: true });
    top = 156;
  } else {
    blit(g, cached("defeatbg", 180, 320, 0, (q) => { fabric(q, 0, 0, 180, 320, "night_0", "linen"); vignette(q, 0, 0, 180, 320, 0.5, "red_0"); }), 0, 0);
    const [ox] = anchor("wolf_origin");
    for (let i = 0; i < 8; i++) habitPair(g, ox + anchor("wolf_habit_eyes")[i][0], 10 + anchor("wolf_habit_eyes")[i][1], "d" + i, 1.1);
    drawWolf(g, null, ox, 6, { jaws: true, eyes: "open", calm: true });
    text(g, "The Wolf Remembers You", 90, 110, "damage", { align: "center", font: "title", size: 12.4, stitched: true, shadow: true });
    top = 132;
  }
  scrollArea(g, top, 288, (gg, y0) => {
    let y = y0;
    const para = (s, c, o = SMALL) => { y += (o.lineHeight || LH) * paragraph(gg, s, 10, y, 160, c, o) + 3; };
    if (sm.won) para("You reach Grandmother’s cottage. The Wolf forgets you… for now.", "light_0", {});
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
  paragraph(g, "One-tap play: a tap plays the card at once. Off: tap once to read, tap again to play.", 21, 100.6, 138, "wolf_2", { maxLines: 3, size: 5.8, lineHeight: 6.3 });
  // volume: five amber buttons per row (the first one is "off")
  const vol = (label, key, y, test) => {
    text(g, label, 21, y + 2, "light_0", SMALL);
    for (let i = 0; i < 5; i++) {
      const x = 62 + i * 19, on = Math.round((S.settings[key] ?? 0.5) * 4) >= i && i > 0, cur = Math.round((S.settings[key] ?? 0.5) * 4) === i;
      hit(x - 2, y - 3, 18, 17, () => { S.settings[key] = i / 4; S.saveSettings(); audio.apply(); if (test) audio.sfx(test); }, { ap: 0, id: key + i, sfx: "none" });
      if (i === 0) { stitch(g, ell(x + 7, y + 5.6, 4, 4), { color: cur ? "damage" : "wolf_1", len: 0.9, gap: 0.8, width: 0.34 }); cross(g, x + 7, y + 5.6, 1.6, cur ? "damage" : "wolf_1", { flat: true }); }
      else icon(g, on ? "icon_energy" : "icon_energy_off", x + 1.6, y + 0.4, 1.35);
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
  text(g, "sound and music are made in code · fonts: Patrick Hand, IM Fell English SC (OFL)", 90, 258, "wolf_1", { align: "center", size: 4.6, maxW: 150 });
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
    else ({ fight: drawFight, path: drawPath, draft: drawDraft, forge: drawForge, relic: drawRelic, clearing: drawClearing }[name] || (() => {}))(g);
    if (name !== "study" && name !== "intel") gear(g);
  } else if (S.screen === "loading") drawLoading(g);
  else if (S.screen === "title") { drawTitle(g); gear(g); }
  else if (S.screen === "class") { drawClass(g); gear(g); }
  else if (S.screen === "consent") drawConsent(g);
  else if (S.screen === "survey") drawSurvey(g);
  else if (S.screen === "delete") drawDelete(g);
  else if (S.screen === "end") drawEnd(g);
  if (S.screen !== "title") S.titleT0 = null;
  S.seen.add(name);
  audio.music(S.screen === "loading" ? "none" : name === "fight" ? "fight" : "forest");
  return name;
}
export function drawSettingsLayer(g) { if (S.settingsOpen) { S.hits = []; drawSettings(g); S.seen.add("settings"); } }
void smooth; void backOut; void SIZE; void tag; void H;
