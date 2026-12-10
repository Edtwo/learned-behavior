// ui.js: shared UI state, the tap-target registry and reusable handcrafted widgets (felt buttons, paper panels,
// ribbon bars, card faces, stitched damage tags, thread sparks).
import { PIXEL_UI, pixelBox, drawPixelText } from "./pixelui.js";
import { pixelCardArt, mechArtKey, drawPixelCardArt, pixelCardsReady } from "./pixelworld.js";
import {
  cached, blit, paper, felt, satin, stitch, seam, cross, knot, hatch, text, textW, wrap, rr, ell, shade, mix, rgba, col, rng, hashStr,
  SIZE, clamp01, easeOut, backOut, glow,
} from "./craft.js";
import { getSprite, drawSprite, hasSprite, paint } from "./sprites.js";

export const W = 180, H = 320;

export const S = {
  t: 0,                    // game ticks (30 per second): rules of thumb, blink timers, autoplay
  time: 0,                 // seconds, smooth: every animation uses this
  screen: "loading", loadMsg: "Waking the forest...", loadStep: 0, loadErr: null,
  game: null, classes: null, content: null, view: null,
  settings: { reduced: false, quick: false, music: 0.5, sfx: 0.7, mute: false },
  settingsOpen: false,
  log: [], logT: -9, fx: [], sparks: [], cardFx: [], queue: [], notes: [],
  wob: null, flash: { wolf: 0, red: 0 }, anim: { wolf: null, red: null }, stamp: null, banner: null, dim: 0,
  intentKey: null, intentT0: -9, disp: {},
  inter: [],
  ui: { sel: null, pick: null, replace: null, scroll: 0, maxScroll: 0, confirmRestart: false, nope: null },
  hand: null, approach: null, wolfCard: null, slashes: [], help: null, lastIntent: null, turnTag: null,
  hits: [], pressed: null,
  seen: new Set(), errors: [],
  eyesShown: 0, eyeAnim: {}, blink: {},
  end: null, runCount: 0, autoplay: null,
};
export const PANEL = () => mix("night_0", "night_1", 0.55);        // near black, like the page
export const fast = () => !!S.autoplay;                 // autoplay: no waiting on animations
export const calm = () => S.settings.reduced;           // reduced motion: no wobble, flashes or flying things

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

// A felt patch with a stitched edge. o: {bg, edge, color, disabled, icon, ap, id, size}
export function button(g, label, x, y, w, h, fn, o = {}) {
  const disabled = o.disabled;
  const hh = !disabled ? hit(x, y, w, h, fn, { ap: o.ap ?? 1, id: o.id || label, sfx: o.sfx }) : null;
  const pressed = !!hh && isPressed(hh);
  if (PIXEL_UI) {                                   // pixel-art UI (pixelui.js)
    const fill = disabled ? mix("night_1", "night_0", 0.3) : (o.bg || "red_1");
    const down = pressed ? 1 : 0;
    if (!down) { g.fillStyle = rgba("night_0", 1); g.fillRect(Math.round(x) + 1, Math.round(y + h), Math.round(w) - 1, 1); }
    const edge = !disabled && o.edge && o.edge !== "red_2" ? o.edge : null;
    pixelBox(g, x, y + down, w, h, fill, shade(fill, 0.22), shade(fill, -0.35), edge && h >= 14 ? edge : null);
    const iw = o.icon ? 10 : 0;
    if (o.icon) drawSprite(g, o.icon, x + 4, y + (h - 8) / 2 + down);
    if (h >= 18 && !o.icon) {
      const size = Math.min(12, Math.round(h * 0.56));
      drawPixelText(g, label, x + w / 2, y + down + (h - size * 1.35) / 2 + 1.5, size,
        { top: disabled ? "wolf_1" : (o.color || "light_0"), bottom: disabled ? "wolf_0" : "light_1", outline: "night_0", maxW: w - 8 });
    } else {
      const size = o.size || (h < 15 ? 6.4 : SIZE);
      text(g, label, x + iw / 2 + w / 2, y + (h - size) / 2 - 0.7 + down, disabled ? "wolf_1" : (o.color || "light_0"), { align: "center", maxW: w - 7 - iw, size, outline: true });
    }
    return hh;
  }
  const bg = disabled ? mix("night_1", "night_0", 0.3) : (o.bg || "red_0"), edge = disabled ? "wolf_0" : (o.edge || "red_2");
  const c = cached(`btn|${w}|${h}|${bg}|${edge}|${pressed ? 1 : 0}`, w, h, 4, (q) => {
    felt(q, rr(0, pressed ? 0.7 : 0, w, h, Math.min(3.4, h * 0.32)), bg, {
      lift: pressed ? 0.2 : 1, blur: pressed ? 0.6 : 1.8, tone: 0.16, shadow: disabled ? 0.25 : 0.55,
      stitch: edge, inset: 1.5, st: { len: 1.5, gap: 1.1, width: 0.42 },
    });
  });
  blit(g, c, x, y);
  const size = o.size || (h < 15 ? 6.4 : SIZE), iw = o.icon ? 10 : 0;
  if (o.icon) drawSprite(g, o.icon, x + 4, y + (h - 8) / 2 + (pressed ? 0.7 : 0));
  text(g, label, x + iw / 2 + w / 2, y + (h - size) / 2 - 0.7 + (pressed ? 0.7 : 0), disabled ? "wolf_1" : (o.color || "light_0"), { align: "center", maxW: w - 7 - iw, size });
  return hh;
}

// A piece of dark paper with a sewn border. o: {bg, edge, sel (amber double stitch), r}
export function panel(g, x, y, w, h, o = {}) {
  if (PIXEL_UI) {                                   // pixel-art UI: a dark box, amber inner line when selected
    pixelBox(g, x, y, w, h, o.bg || PANEL(), "wolf_0", null, o.sel ? "wolf_eye_0" : (o.edge && o.edge !== "wolf_1" ? o.edge : null));
    return;
  }
  const bg = o.bg || PANEL(), edge = o.sel ? "wolf_eye_0" : (o.edge || "wolf_1");
  const c = cached(`pan|${w}|${h}|${bg}|${edge}|${o.sel ? 1 : 0}`, w, h, 4, (q) => {
    paper(q, rr(0, 0, w, h, o.r ?? 3), bg, { lift: 0.9, blur: 2, tone: 0.1, stitch: edge, inset: 1.6, st: { len: 1.7, gap: 1.2, width: o.sel ? 0.55 : 0.42 } });
    if (o.sel) stitch(q, rr(3.2, 3.2, w - 6.4, h - 6.4, 2), { color: "wolf_eye_1", len: 1, gap: 1.4, width: 0.32 });
  });
  blit(g, c, x, y);
}

// A ribbon bar: a dark felt strip with a satin-stitched fill.
export function bar(g, x, y, w, h, v, max, color, label, o = {}) {
  const base = cached(`barb|${w}|${h}`, w, h, 3, (q) => felt(q, rr(0, 0, w, h, h / 2), "night_0", { lift: 0.5, blur: 1.2, tone: 0.05, stitch: "wolf_0", inset: 0.9, st: { len: 1.2, gap: 1, width: 0.3 } }));
  blit(g, base, x, y);
  const f = max > 0 ? clamp01(v / max) : 0, fw = v > 0 ? Math.max(2.4, (w - 2.4) * f) : 0;
  if (fw > 0) {
    const fill = cached(`barf|${w}|${h}|${color}`, w, h, 0, (q) => satin(q, rr(1.2, 1.2, w - 2.4, h - 2.4, (h - 2.4) / 2), color, { angle: 1.25, spacing: 0.5, shadow: false, sheen: 0.4 }));
    g.save(); g.beginPath(); g.rect(x, y, 1.2 + fw, h); g.clip(); blit(g, fill, x, y); g.restore();
  }
  if (label) text(g, label, x + w / 2, y + (h - 6.4) / 2 - 0.6, "light_0", { align: "center", outline: true, size: 6.4, maxW: w - 4 });
}

export function icon(g, id, x, y, s = 1) { return drawSprite(g, id, x, y, s === 1 ? undefined : { s }); }

// ---------------------------------------------------------------------------
// Card faces (cached). 48x64: a felt backing in the type's color, a border sewn in the rarity's thread, the picture
// in a paper mount, the cost on an amber button, the name on a parchment strip. Full rules text is shown in Red's
// panel when the card is selected (it never fitted on the card).
// ---------------------------------------------------------------------------
const TYPE_COLOR = { strike: () => mix("red_0", "night_0", 0.2), technique: () => mix("block", "night_1", 0.66), ritual: () => mix("pounce", "night_1", 0.62),
                     curse: () => mix("night_0", "poison", 0.18) };      // A-049: curses, a sickly dark cloth
// A-049: "X" cards spend all your Energy (the engine stores X as -1); curses show no cost
export const costLabel = (cost, type) => (type === "curse" ? "" : cost < 0 ? "X" : String(cost));
const RARITY_THREAD = { common: "wolf_2", uncommon: "block", rare: "wolf_eye_0" };

export function cardInfo(id, o = {}) {      // build the display info for a card id from the engine's content dump
  const c = S.content.cards[id];
  const up = !!o.upgraded;
  return { id, name: o.name || c.name + (up ? "+" : ""), type: c.type, tag: c.tag, rarity: c.rarity,
           cost: o.cost ?? (up ? c.plus_cost : c.cost), text: o.text ?? (up ? c.plus_text : c.text), upgraded: up,
           arrows: c.arrows || 0, brew: (c.keywords || []).includes("brew"), owner: c.owner };     // A-054
}
export function cardArtId(info) {
  if (hasSprite("card_art_" + info.id)) return "card_art_" + info.id;
  return info.type === "ritual" ? "card_art_ritual" : "card_art_" + info.tag;
}

export const CARD_W = 56, CARD_H = 66;
function clipRR(g, x, y, w, h, r) { const a = rr(x, y, w, h, r); g.beginPath(); g.moveTo(a[0][0], a[0][1]); for (const p of a) g.lineTo(p[0], p[1]); g.closePath(); }
function cardFace(g, info, state, cd, nameW = 0) {
  const w = CARD_W, h = CARD_H, thread = RARITY_THREAD[info.rarity] || "wolf_2";
  const cloth = (TYPE_COLOR[info.type] || TYPE_COLOR.technique)();
  if (PIXEL_UI) {                     // pixel card: a type-coloured box, the rarity's inner line, a dark picture window
    pixelBox(g, 0, 0, w, h, cloth, shade(cloth, 0.25), shade(cloth, -0.4), info.rarity === "common" ? null : thread);
    pixelBox(g, 3, 3, 50, 23, "night_0", null, null);
  } else {
    felt(g, rr(0, 0, w, h, 3.6), cloth, { lift: 1, blur: 1.8, tone: 0.16, stitch: thread, inset: 1.5, st: { len: 1.6, gap: 1.1, width: info.rarity === "rare" ? 0.55 : 0.45 } });
    // the picture, in a paper mount (a wide strip cut from the 32x24 picture)
    paper(g, rr(3.4, 3.6, 49.2, 21.6, 2.2), "folk_0", { lift: 0.4, blur: 0.9, tone: 0.1, jitter: 0.12 });
  }
  g.save(); clipRR(g, 4.2, 4.4, 47.6, 20, 1.6); g.clip();
  // A-051: a card with its own paper picture keeps it; the rest get the pixel picture for their kind
  const px = mechArtKey(info) || (hasSprite("card_art_" + info.id) ? null : pixelCardArt(info));
  if (!(px && drawPixelCardArt(g, px, 4.2, 4.4 - 7.85, 47.6 / 32))) paint(g, cardArtId(info), 4.2, 4.4 - 7.85, 47.6 / 32);
  g.restore();
  // name and rules, handwritten on parchment
  if (PIXEL_UI) pixelBox(g, 3, 26, 50, 37, info.upgraded ? "folk_0" : mix("folk_0", "folk_1", 0.18), "light_0", "folk_1", info.upgraded ? "wolf_eye_0" : null);
  else paper(g, rr(3.4, 26.8, 49.2, 35.8, 2), info.upgraded ? "folk_0" : mix("folk_0", "folk_1", 0.18), { lift: 0.4, blur: 0.9, tone: 0, jitter: 0.14 });
  if (info.upgraded && !PIXEL_UI) stitch(g, rr(4.5, 27.9, 47, 33.6, 1.4), { color: "wolf_eye_0", len: 1.1, gap: 0.9, width: 0.34 });
  if (info.rarity === "rare") for (const x of [5.6, 50.4]) cross(g, x, 60.4, 0.8, "wolf_eye_0", { flat: true });
  if (nameW && nameW < 44) {
    // UI pass (2026-11-26): in a crowded hand only the card's left strip shows, so the name is written in that strip
    // (up to 2 lines, left-aligned) and the rules are left for the lifted card (tap to read it).
    const nsz = 6, lines = wrap(info.name, nameW - 4, { size: nsz }).slice(0, 3);
    const lh = nsz * 1.02, y0 = 27.4 + Math.max(0, (34 - lines.length * lh) / 2 - 3);
    lines.forEach((ln, i) => text(g, ln, 4.8, y0 + i * lh, info.upgraded ? "red_0" : "night_0", { size: nsz, maxW: nameW - 4 }));
  } else {
  text(g, info.name, 28, 27.4, info.upgraded ? "red_0" : "night_0", { align: "center", size: 6.3, maxW: 46 });
  seam(g, 8, 35.4, 48, 35.4, "folk_2", { len: 1.2, gap: 1, width: 0.28, flat: true });
  let body = String(info.text || "");
  if (info.type === "ritual" && !/\bRitual\b/.test(body)) body = "Ritual. " + body;   // say the keyword on the card so it can be explained
  let size = 5.3, lines = [];
  for (const sz of [6.6, 6, 5.5, 5.1, 4.8, 4.5, 4.2]) { size = sz; lines = wrap(bare(body), 45.6, { size }); if (lines.length * size * 1.1 <= 25.4) break; }
  if (/[«‹]/.test(body)) lines = rewrap(lines, body);              // put the live-number markers back into the wrapped lines
  const max = Math.floor(25.4 / (size * 1.1));
  if (lines.length > max) { lines = lines.slice(0, max); lines[max - 1] = lines[max - 1].replace(/[ ,.;:]*\S*$/, "") + "…"; }
  const y0 = 36.6 + Math.max(0, (25.4 - lines.length * size * 1.1) / 2 - 0.6);
  lines.forEach((ln, i) => richLine(g, ln, 28, y0 + i * size * 1.1, "folk_3", size));
  }
  // the cost, on an amber button
  if (info.type === "curse") {                                       // A-049: no cost, a dark wash over the picture
    g.save(); g.fillStyle = rgba("night_0", 0.55); g.fillRect(4.2, 4.4, 47.6, 20); g.restore();
    tag(g, "curse", 28, 14.6, "poison");
  } else {
    if (PIXEL_UI) {                 // a pixel gem for the cost
      g.save(); g.fillStyle = rgba("night_0", 1); g.fillRect(2, 3, 11, 9); g.fillRect(3, 2, 9, 11);
      g.fillStyle = rgba("wolf_eye_0", 1); g.fillRect(3, 4, 9, 7); g.fillRect(4, 3, 7, 9);
      g.fillStyle = rgba("wolf_eye_1", 1); g.fillRect(4, 4, 3, 1); g.fillRect(4, 4, 1, 3); g.restore();
    } else {
      felt(g, ell(7.4, 7.6, 5.8, 5.8), "wolf_eye_0", { lift: 0.6, blur: 1.2, tone: 0.25 });
      stitch(g, ell(7.4, 7.6, 4.5, 4.5), { color: "wolf_eye_1", len: 0.8, gap: 0.7, width: 0.28, flat: true });
    }
    text(g, costLabel(info.cost, info.type), 7.4, 2.5, "night_0", { align: "center", size: 9.2 });
    // what kind of move it is, on a dark tab
    if (PIXEL_UI) { g.save(); g.fillStyle = rgba("night_0", 1); g.fillRect(45, 3, 9, 9); g.restore(); }
    else felt(g, ell(49, 7.2, 4.6, 4.6), "night_0", { lift: 0.4, blur: 0.9, tone: 0.05 });
    drawSprite(g, "tag_" + (info.type === "ritual" ? "ritual" : info.tag), 45.7, 3.9, { s: 0.82 });
  }
  if (state) {
    g.save(); g.fillStyle = rgba("night_0", state === "dim" ? 0.42 : 0.62); clipRR(g, 0, 0, w, h, 3.6); g.fill(); g.restore();
    if (state === "used") { hatch(g, [[11, 12, 45, 54], [45, 12, 11, 54]], "wolf_1", 0.9); tag(g, "used up", 28, 14.6, "light_1"); }
    else if (state === "cd") tag(g, `ready in ${cd}`, 28, 14.6, "wolf_eye_0");
  }
}
// Keywords: drawn in their own colour on cards, and explained in a tip when the card is hovered (mouse) or selected (touch).
export const KEYWORDS = {
  Echo: "Stays in your hand after you play it, so you can play it again by paying its cost again.",
  Consume: "After you play it, it is gone for the rest of this fight.",
  Ritual: "Play it once: its effect lasts for the rest of the fight.",
  Keep: "Stays in your hand at the end of your turn instead of being discarded.",
  Unplayable: "A curse. It can never be played. The Peddler can take it out of your basket.",
  // A-046: the statuses, explained where they appear on cards
  Torn: "Takes 50% more damage from attacks. Lasts 2 turns.",
  Weary: "Deals 25% less damage with attacks. Lasts 2 turns.",
  Poison: "Loses that much HP at the start of its turn, then the Poison goes down by 1.",
  Fury: "Every attack deals that much more damage, for the rest of the fight.",
  Startled: "Takes 50% more damage until its next turn.",
  Block: "Stops that much damage. It goes away at the start of your next turn.",
  // A-054 class mechanics (design/CLASSES_V2.md)
  Grit: "Woodcutter: gain 1 whenever a blow costs you HP or you block all of it (up to 10). Cards spend it for a big bonus.",
  Brew: "Goes into your Cauldron instead of happening now, and goes off at the start of your next turn. Up to 3 can brew.",
  Shot: "An arrow: costs 1 Arrow as well as Energy (more if it says so). Your Aim adds to every hit, then Aim is used up.",
  Arrows: "The Huntsman starts each fight with 6 (at most 10). Shots spend them; Fletch cards make more.",
  Aim: "Adds that much damage to every hit of your next Shot.",
};
const KW_RE = /\b(Echo|Consume|Ritual|Keep|Unplayable|Brew|Shot)\b/g;
const kwColor = () => shade("pounce", -0.35);
// A-046: status words get their own colour, and live numbers (marked «N» higher / ‹N› lower by the engine) go green/red
const STATUS_COL = { Torn: "damage", Weary: "wolf_1", Poison: "poison", Poisoned: "poison", Fury: "red_1", Startled: "pounce", Block: "block",
  Grit: "damage", Aim: "wolf_eye_0", Arrow: "folk_2", Arrows: "folk_2" };     // A-054
const RICH_RE = /(\b(?:Echo|Consume|Ritual|Keep|Unplayable|Brew|Shot|Grit|Arrows|Arrow|Aim|Torn|Weary|Poisoned|Poison|Fury|Startled|Block)\b|«\d+»|‹\d+›)/g;
const bare = (s) => s.replace(/[«»‹›]/g, "");
// one centred line where keyword words get the keyword colour
function richLine(g, ln, cx, y, color, size) {
  const parts = ln.split(RICH_RE).filter((s) => s !== "");
  if (parts.length === 1 && !KEYWORDS[parts[0]] && !STATUS_COL[parts[0]] && !/[«‹]/.test(parts[0])) return text(g, ln, cx, y, color, { align: "center", size, maxW: 46.6 });
  const total = textW(bare(ln), { size });
  let x = cx - total / 2;
  for (const s of parts) {
    const c = s[0] === "«" ? shade("heal", -0.45) : s[0] === "‹" ? shade("damage", -0.35)
      : STATUS_COL[s] ? shade(STATUS_COL[s], -0.4) : KEYWORDS[s] ? kwColor() : color;
    text(g, bare(s), x, y, c, { size });
    x += textW(bare(s), { size });
  }
}
// the wrapped lines were measured without markers; walk the marked text alongside to put «» ‹› back in place
function rewrap(lines, marked) {
  let k = 0;
  return lines.map((ln) => {
    let out = "";
    for (const ch of ln) {
      while (k < marked.length && "«»‹›".includes(marked[k]) && marked[k] !== ch) { out += marked[k]; k++; }
      if (marked[k] === ch) { out += ch; k++; } else out += ch;
    }
    while (k < marked.length && "»›".includes(marked[k])) { out += marked[k]; k++; }
    while (k < marked.length && marked[k] === " ") k++;
    return out;
  });
}
function cardKeywords(cid) {
  const c = S.content && S.content.cards[cid];
  if (!c) return [];
  const found = new Set((String(c.text) + " " + String(c.plus_text)).match(RICH_RE) || []);
  if (found.has("Poisoned")) found.add("Poison");
  if (found.has("Arrow")) found.add("Arrows");
  if (c.type === "ritual") found.add("Ritual");
  return ["Unplayable", "Brew", "Shot", "Grit", "Aim", "Arrows", "Ritual", "Echo", "Consume", "Keep", "Torn", "Weary", "Poison", "Fury", "Startled"].filter((k) => found.has(k)).slice(0, 3);
}
// h: the card hit under the mouse, or null; falls back to the selected card in a fight or a draft
export function drawKeywordTip(g, h) {
  if (!h || !h.meta.cid) {
    const sel = S.ui && (S.ui.sel ?? null), pick = S.ui && (S.ui.pick ?? null);
    h = [...S.hits].reverse().find((q) => q.meta.cid && ((q.meta.kind === "card" && q.meta.slot === sel) || (q.meta.kind === "offer" && q.meta.slot === pick))) || null;
  }
  if (!h || !h.meta.cid) return;
  const kws = cardKeywords(h.meta.cid);
  if (!kws.length) return;
  const size = 6, lh = size * 1.15, w = 112;
  const blocks = kws.map((k) => wrap(KEYWORDS[k], w - 10, { size }));
  const bh = 6 + blocks.reduce((s, b) => s + lh + b.length * lh + 2, 0);
  const x = Math.max(4, Math.min(W - w - 4, h.x + h.w / 2 - w / 2));
  const y = h.y - bh - 3 >= 4 ? h.y - bh - 3 : Math.min(H - bh - 4, h.y + h.h + 3);
  paper(g, rr(x, y, w, bh, 2.4), "folk_0", { lift: 0.9, blur: 2, tone: 0.1, stitch: "pounce", inset: 1.2, st: { len: 1.2, gap: 1, width: 0.36 } });
  let yy = y + 3.5;
  kws.forEach((k, i) => {
    text(g, k, x + 5, yy, kwColor(), { size });
    yy += lh;
    for (const ln of blocks[i]) { text(g, ln, x + 5, yy, "folk_3", { size }); yy += lh; }
    yy += 2;
  });
}
// a small paper label, centred on (cx, cy)
export function tag(g, str, cx, cy, color = "damage", size = 6.4) {
  const tw = textW(str, { size }) + 6, th = size + 3.4;
  paper(g, rr(cx - tw / 2, cy - th / 2, tw, th, 1.6), "folk_0", { lift: 0.6, blur: 1.2, tone: 0.12, jitter: 0.1, stitch: color, inset: 0.9, st: { len: 0.9, gap: 0.8, width: 0.28 } });
  text(g, str, cx, cy - size / 2 - 0.9, shade(color, -0.55), { align: "center", size });
}
export function cardSprite(info, o = {}) {
  const state = o.state || "";
  const nameW = o.nameW && o.nameW < 44 ? Math.round(o.nameW) : 0;
  return cached(["card", info.id, info.upgraded, info.cost, info.name, info.text, state, o.cd || 0, nameW, pixelCardsReady()].join("|"), CARD_W, CARD_H, 4, (g) => cardFace(g, info, state, o.cd, nameW), 1.25);
}
// o: {w (h follows the card's shape), state, cd, selected, lift (0..1), rot, alpha, scale}
export function drawCard(g, info, x, y, o = {}) {
  const w = o.w || CARD_W, h = o.h || (w * CARD_H) / CARD_W, c = cardSprite(info, o), lift = o.lift || 0;
  g.save();
  g.translate(x + w / 2, y + h / 2 - lift * 4);
  if (o.rot) g.rotate(o.rot);
  const s = (1 + lift * 0.07) * (o.scale || 1);
  g.scale(s, s);
  if (o.alpha !== undefined) g.globalAlpha *= o.alpha;
  if (o.selected) {
    const halo = cached(`cardsel|${w}`, w, h, 5, (q) => { q.save(); q.shadowColor = col("wolf_eye_0"); q.shadowBlur = 3.4 * q.kk; q.fillStyle = col("wolf_eye_0"); clipRR(q, 0.4, 0.4, w - 0.8, h - 0.8, 3.6 * w / CARD_W); q.fill(); q.restore(); });
    blit(g, halo, -w / 2, -h / 2);
  }
  blit(g, c, -w / 2, -h / 2, { w, h });
  g.restore();
}

// ---------------------------------------------------------------------------
// Feedback: damage numbers are stitched paper tags; hits throw off loose threads.
// ---------------------------------------------------------------------------
export function float(x, y, str, color = "damage", ttl = 40, delay = 0) {
  S.fx.push({ x, y, str: String(str), color, t0: S.time + delay, life: ttl / 30, seed: (S.fx.length * 7 + S.t) % 97 });
}
export function burst(x, y, color, n = 8, delay = 0, speed = 1) {
  if (calm()) return;
  const r = rng(hashStr(color) + S.t + S.sparks.length);
  for (let i = 0; i < n; i++) {
    const a = r() * 6.28, v = (14 + r() * 26) * speed;
    S.sparks.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 12, color, t0: S.time + delay, life: 0.45 + r() * 0.35, rot: r() * 6.28, spin: (r() - 0.5) * 14, len: 1.2 + r() * 1.6 });
  }
  if (S.sparks.length > 160) S.sparks.splice(0, S.sparks.length - 160);
}
export function logLine(str) {
  S.log.push(str); S.logT = S.time;
  if (S.log.length > 60) S.log.shift();
}
export function drawFx(g) {
  S.sparks = S.sparks.filter((p) => S.time - p.t0 < p.life);
  for (const p of S.sparks) {
    const age = S.time - p.t0;
    if (age < 0) continue;
    const x = p.x + p.vx * age, y = p.y + p.vy * age + 40 * age * age, a = p.rot + p.spin * age, f = 1 - age / p.life;
    g.save(); g.globalAlpha *= Math.min(1, f * 2);
    hatch(g, [[x - Math.cos(a) * p.len, y - Math.sin(a) * p.len, x + Math.cos(a) * p.len, y + Math.sin(a) * p.len]], p.color, 0.5);
    g.restore();
  }
  S.fx = S.fx.filter((f) => S.time - f.t0 < f.life);
  for (const f of S.fx) {
    const age = S.time - f.t0;
    if (age < 0) continue;
    const size = f.str.length > 5 ? 6.2 : 7.6, tw = textW(f.str, { size }) + 6.4, th = size + 3.6;
    const c = cached(`float|${f.str}|${f.color}`, tw + 4, th, 3, (q) => {
      // a little luggage tag: paper, a punched hole, a loop of thread
      paper(q, [[4, 0], [tw + 4, 0], [tw + 4, th], [4, th], [0, th / 2]].map(([x, y]) => [x, y]), "folk_0", { lift: 0.7, blur: 1.3, tone: 0.12, jitter: 0.1, stitch: f.color, inset: 1, st: { len: 0.9, gap: 0.8, width: 0.3 } });
      q.fillStyle = col("night_0"); q.beginPath(); q.arc(3.4, th / 2, 0.7, 0, 6.3); q.fill();
      text(q, f.str, 4.6 + tw / 2, (th - size) / 2 - 0.8, shade(f.color, -0.5), { align: "center", size });
    });
    const pop = calm() ? 1 : backOut(age / 0.18), rise = calm() ? 0 : easeOut(age / f.life) * 13;
    const sway = calm() ? 0 : Math.sin(age * 7 + f.seed) * 0.07 + (f.seed % 2 ? 0.05 : -0.05);
    g.save();
    g.globalAlpha *= clamp01((f.life - age) / 0.25);
    g.translate(f.x, f.y - rise); g.rotate(sway); g.scale(pop, pop);
    blit(g, c, -(tw + 4) / 2, -th / 2);
    g.restore();
  }
}
// a soft dark veil over part of the page
export function veil(g, a, x = 0, y = 0, w = W, h = H) { if (a > 0) { g.fillStyle = rgba("night_0", a); g.fillRect(x, y, w, h); } }
export function wobble(amp = 1) { if (!calm()) S.wob = { t0: S.time, amp }; }

export function hpColor(v, max) { return v / max < 0.3 ? "damage" : "red_1"; }
export function statusName(k) { return (S.content.status_names[k] || k); }
export function fmtStatuses(d) { return Object.entries(d || {}).sort().map(([k, v]) => [k, v]); }
export function statusIconId(k) {
  return { exposed: "status_torn", sapped: "status_weary", might: "status_fury", venom: "status_poison", staggered: "status_startled" }[k] || "status_torn";
}
void getSprite; void knot; void glow;
