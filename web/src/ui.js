// ui.js: shared UI state, tap-target registry and reusable widgets (buttons, bars, card faces, floaters).
import { mk, rect, px, frame, ellipse, text, wrap, paragraph, dither, col } from "./gfx.js";
import { getSprite, hasSprite } from "./sprites.js";

export const W = 180, H = 320;

export const S = {
  t: 0,
  screen: "loading", loadMsg: "Waking the forest...", loadErr: null,
  game: null, classes: null, content: null, view: null,
  settings: { reduced: false, quick: false },
  settingsOpen: false,
  log: [], fx: [], notes: [],
  shake: 0, flash: { wolf: 0, red: 0 }, stamp: null, banner: null, dim: 0,
  inter: [],
  ui: { sel: null, pick: null, replace: null, scroll: 0, maxScroll: 0, confirmRestart: false },
  hits: [], pressed: null,
  seen: new Set(), errors: [],
  eyesShown: 0, eyeAnim: {}, blink: {},
  end: null, runCount: 0, autoplay: null,
};

// ---------------------------------------------------------------------------
// Tap targets. Screens call hit() while drawing; the pointer handler finds the topmost one under the finger.
// meta.ap = weight used by ?autoplay to pick this target.
// ---------------------------------------------------------------------------
export function hit(x, y, w, h, fn, meta = {}) {
  const hh = { x: Math.floor(x), y: Math.floor(y), w, h, fn, meta };
  S.hits.push(hh);
  return hh;
}
export const isPressed = (hh) => !!S.pressed && S.pressed.x === hh.x && S.pressed.y === hh.y && S.pressed.w === hh.w;

export function button(g, label, x, y, w, h, fn, o = {}) {
  const disabled = o.disabled;
  const hh = !disabled ? hit(x, y, w, h, fn, { ap: o.ap ?? 1, id: o.id || label }) : null;
  const pressed = hh && isPressed(hh);
  const bg = disabled ? "night_1" : pressed ? "red_2" : (o.bg || "red_0");
  const edge = disabled ? "wolf_0" : (o.edge || "red_2");
  rect(g, x, y, w, h, bg);
  frame(g, x, y, w, h, edge);
  rect(g, x + 1, y + 1, w - 2, 1, disabled ? "night_1" : (o.hi || "red_1"));
  const ty = y + Math.floor((h - 5) / 2) + (pressed ? 1 : 0);
  if (o.icon) {
    const ic = getSprite(o.icon);
    if (ic) g.drawImage(ic, x + 3, y + Math.floor((h - ic.height) / 2));
  }
  const tx = x + (o.icon ? 11 + 4 : 0) + Math.floor((w - (o.icon ? 22 : 0)) / 2);
  text(g, label, o.icon ? x + 22 + Math.floor((w - 22) / 2) : x + Math.floor(w / 2), ty, disabled ? "wolf_1" : (o.color || "light_0"), { align: "center" });
  return hh;
}

export function panel(g, x, y, w, h, o = {}) {
  rect(g, x, y, w, h, o.bg || "night_1");
  frame(g, x, y, w, h, o.edge || "wolf_0");
}

export function bar(g, x, y, w, h, v, max, color, label, o = {}) {
  rect(g, x, y, w, h, "night_0");
  const fw = max > 0 ? Math.max(v > 0 ? 1 : 0, Math.round((w - 2) * Math.min(1, v / max))) : 0;
  rect(g, x + 1, y + 1, fw, h - 2, color);
  if (fw > 1) rect(g, x + 1, y + 1, fw, 1, o.hi || "light_0");
  frame(g, x, y, w, h, o.edge || "wolf_0");
  if (label) text(g, label, x + Math.floor(w / 2), y + Math.floor((h - 5) / 2), "light_0", { align: "center", outline: "night_0" });
}

export function icon(g, id, x, y) { const s = getSprite(id); if (s) g.drawImage(s, x | 0, y | 0); return s; }
export function iconHalf(g, id, x, y) { const s = getSprite(id); if (s) g.drawImage(s, 0, 0, s.width, s.height, x | 0, y | 0, s.width >> 1, s.height >> 1); }

// ---------------------------------------------------------------------------
// Card faces (cached). 48x64 normal, 42x56 compact. Frame color by type, border by rarity, cost gem top-left.
// ---------------------------------------------------------------------------
const TYPE_COLOR = { strike: "red_1", technique: "block", ritual: "pounce" };
const RARITY_COLOR = { common: "wolf_1", uncommon: "block", rare: "wolf_eye_0" };
const TAG_LABEL = { attack: "ATK", defend: "DEF", heal: "HEAL", setup: "SETUP" };
const cardCache = new Map();

export function cardInfo(id, o = {}) {      // build the display info for a card id from the engine's content dump
  const c = S.content.cards[id];
  const up = !!o.upgraded;
  return { id, name: o.name || c.name + (up ? "+" : ""), type: c.type, tag: c.tag, rarity: c.rarity,
           cost: o.cost ?? (up ? c.plus_cost : c.cost), text: o.text ?? (up ? c.plus_text : c.text), upgraded: up };
}

export function cardSprite(info, o = {}) {
  const w = o.w || 48, h = o.h || 64, state = o.state || "";
  const key = [info.id, info.upgraded, info.cost, info.name, w, state, o.cd || 0].join("|");
  let c = cardCache.get(key);
  if (c) return c;
  const cv = mk(w, h), g = cv.g;
  rect(g, 0, 0, w, h, "night_0");
  frame(g, 0, 0, w, h, RARITY_COLOR[info.rarity] || "wolf_1");
  rect(g, 1, 1, w - 2, h - 2, TYPE_COLOR[info.type] || "wolf_1");
  rect(g, 3, 3, w - 6, h - 6, "night_1");
  // cost gem
  ellipse(g, 7, 7, 5, 5, "night_0"); ellipse(g, 7, 7, 4, 4, "wolf_eye_0"); px(g, 5, 5, "wolf_eye_1");
  text(g, String(info.cost), 7, 5, "night_0", { align: "center" });
  const tag = info.type === "ritual" ? "RITUAL" : (TAG_LABEL[info.tag] || info.tag);
  text(g, tag, w - 5, 5, "light_1", { align: "right" });
  if (h >= 60) {
    const art = hasSprite("card_art_" + info.id) ? "card_art_" + info.id : (info.type === "ritual" ? "card_art_ritual" : "card_art_" + info.tag);
    const a = getSprite(art);
    if (a) g.drawImage(a, Math.floor((w - 32) / 2), 11);
    const nm = wrap(info.name, w - 8).slice(0, 2);
    nm.forEach((ln, i) => text(g, ln, w / 2, 37 + i * 6, info.upgraded ? "wolf_eye_1" : "light_0", { align: "center" }));
    paragraph(g, info.text, 5, 50, w - 8, "light_1", { maxLines: 2 });
  } else {
    const nm = wrap(info.name, w - 4).slice(0, 4);
    nm.forEach((ln, i) => text(g, ln, w / 2, 14 + i * 6, info.upgraded ? "wolf_eye_1" : "light_0", { align: "center" }));
  }
  if (state === "used") {
    dither(g, 1, 1, w - 2, h - 2, "night_0", 0);
    rect(g, 4, Math.floor(h / 2) - 4, w - 8, 9, "night_0"); text(g, "USED UP", w / 2, Math.floor(h / 2) - 2, "light_1", { align: "center" });
  } else if (state === "cd") {
    dither(g, 1, 1, w - 2, h - 2, "night_0", 0);
    rect(g, 4, Math.floor(h / 2) - 4, w - 8, 9, "night_0"); text(g, "WAIT " + o.cd, w / 2, Math.floor(h / 2) - 2, "wolf_eye_0", { align: "center" });
  } else if (state === "dim") {
    dither(g, 1, 1, w - 2, h - 2, "night_0", 1);
  }
  cardCache.set(key, cv.c);
  return cv.c;
}
export function drawCard(g, info, x, y, o = {}) {
  g.drawImage(cardSprite(info, o), x, y);
  if (o.selected) { frame(g, x, y, o.w || 48, o.h || 64, "wolf_eye_1"); frame(g, x + 1, y + 1, (o.w || 48) - 2, (o.h || 64) - 2, "wolf_eye_1"); }
}

// ---------------------------------------------------------------------------
// Floating numbers, stamps, log
// ---------------------------------------------------------------------------
export function float(x, y, str, color = "damage", ttl = 40) {
  S.fx.push({ x, y, str, color, t0: S.t, ttl });
}
export function logLine(str) {
  S.log.push(str);
  if (S.log.length > 60) S.log.shift();
}
export function drawFx(g) {
  S.fx = S.fx.filter((f) => S.t - f.t0 < f.ttl);
  for (const f of S.fx) {
    const age = S.t - f.t0;
    const rise = S.settings.reduced ? 0 : Math.floor(age * 0.5);
    const blink = age > f.ttl - 8 && (age & 1);
    if (blink) continue;
    text(g, f.str, f.x, f.y - rise, f.color, { align: "center", outline: "night_0" });
  }
}

export function hpColor(v, max) { return v / max < 0.3 ? "damage" : "red_1"; }
export function statusName(k) { return (S.content.status_names[k] || k).toUpperCase(); }
export function fmtStatuses(d) {
  return Object.entries(d || {}).sort().map(([k, v]) => [k, v]);
}
export function statusIconId(k) {
  return { exposed: "status_torn", sapped: "status_weary", might: "status_fury", venom: "status_poison", staggered: "status_startled" }[k] || "status_torn";
}
