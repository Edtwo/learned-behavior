// screens.js: every screen. Immediate-mode: each frame the active screen draws itself from S.view and
// registers tap targets with hit(). A tap calls S.act(action) with one of the Python-provided legal_actions.
import { rect, px, frame, ellipse, line, text, wrap, paragraph, dither, textW } from "./gfx.js";
import { getSprite, getFlash, anchor } from "./sprites.js";
import {
  S, W, H, hit, button, panel, bar, icon, iconHalf, cardInfo, drawCard, drawFx, statusName, statusIconId, isPressed,
} from "./ui.js";
import { wolfCenter } from "./events.js";
import { PT, drawConsent, drawSurvey, drawDelete, titleExtras } from "./playtest.js";

const legal = () => (S.view && S.view.legal_actions) || [];
const findAct = (pred) => legal().find(pred);
const pathName = (r) => (S.content.path_names[r - 1] || `Round ${r}`);
const rnd = (a, b) => a + Math.floor(Math.random() * (b - a + 1));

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

function drawHabitEyes(g, n, ox, oy, always = false) {
  const anchors = anchor("wolf_habit_eyes");
  for (let i = 0; i < Math.min(8, n); i++) {
    const [ax, ay] = anchors[i];
    let st = eyeState("h" + i, 50, 200);
    const a0 = S.eyeAnim[i];
    if (a0 !== undefined) {
      const age = S.t - a0;
      if (age < 0) continue;
      st = age < 7 ? "closed" : age < 14 ? "half" : "open";
      if (age >= 21) delete S.eyeAnim[i];
    }
    const s = getSprite("eyes_dark_" + st);
    if (s) g.drawImage(s, ox + ax - 4, oy + ay - 2);
  }
}

function drawWolf(g, st, withFlash = true) {
  const [ox, oy0] = anchor("wolf_origin");
  const oy = oy0 + (S.settings.reduced ? 0 : ((S.t >> 4) & 1));
  const m = st.fight.mnemos;
  if (st.enemy === "rival" && st.rival) {        // a Hunt: one of the rivals, not the Wolf (design/RIVALS.md)
    const id = "rival_" + st.rival.archetype;
    g.drawImage(getSprite(id), ox, oy);
    if (withFlash && S.flash.wolf > 1) g.drawImage(getFlash(id), ox, oy);
    return;
  }
  g.drawImage(getSprite("wolf_body"), ox, oy);
  if (st.round === st.rounds) g.drawImage(getSprite("wolf_gown"), ox, oy);
  if (m.phase === 2) g.drawImage(getSprite("wolf_jaws"), ox, oy);
  g.drawImage(getSprite("wolf_eyes_" + eyeState("base", 90, 260)), ox, oy);
  if (withFlash && S.flash.wolf > 1) g.drawImage(getFlash("wolf_body"), ox, oy);
}

// ---------------------------------------------------------------------------
// Shared bits
// ---------------------------------------------------------------------------
function gear(g) {
  const hh = hit(162, 0, 18, 16, () => { S.settingsOpen = true; S.ui.confirmRestart = false; }, { ap: 0, id: "gear" });
  icon(g, "icon_gear", 168, 3);
  if (isPressed(hh)) frame(g, 163, 0, 17, 15, "wolf_eye_0");
}

function chips(g, statuses, x, y, maxW) {
  let cx = x;
  for (const [k, v] of Object.entries(statuses || {}).sort()) {
    const label = `${statusName(k)} ${v}`;
    const w = 9 + textW(label) + 4;
    if (cx + w > x + maxW) break;
    icon(g, statusIconId(k), cx, y - 1);
    text(g, label, cx + 9, y, "light_0");
    cx += w;
  }
}

function dimLayer(g, strength) {
  if (strength > 0) dither(g, 0, 0, W, H, "night_0", S.t & 1);
}

const INTENT_ICON = { attack: "intent_attack", defend: "intent_defend", buff: "intent_buff", debuff: "intent_debuff", heal: "intent_heal" };
const INTENT_COLOR = { attack: "damage", defend: "block", buff: "wolf_eye_0", debuff: "poison", heal: "heal", kairos: "pounce" };
const GAZE_WORD = ["LOST", "GUESS", "KNOWS", "SURE"];

// ---------------------------------------------------------------------------
// FIGHT
// ---------------------------------------------------------------------------
function drawFight(g) {
  const st = S.view.state, f = st.fight, p = f.player, m = f.mnemos, it = m.intent || {};
  const eyes = (st.intel && st.intel.eyes) || 0;
  if (eyes > S.eyesShown) {
    for (let i = S.eyesShown; i < Math.min(8, eyes); i++) S.eyeAnim[i] = S.t + 6 + (i - S.eyesShown) * 10;
    if (!S.settings.reduced && S.eyesShown >= 0 && S.t > 5) S.dim = 26;
  }
  S.eyesShown = eyes;

  // scene
  icon(g, "bg_forest", 0, 0);
  rect(g, 0, 128, W, H - 128, "night_0");
  line(g, 0, 127, W, 127, "forest_1");
  const [ox, oy] = anchor("wolf_origin");
  drawHabitEyes(g, eyes, ox, oy);
  drawWolf(g, S.view.state);

  // header
  text(g, pathName(st.round), 3, 2, "light_0", { outline: "night_0" });
  text(g, `ROUND ${st.round}/${st.rounds}  TURN ${f.turn}`, 3, 9, "light_1", { outline: "night_0" });

  // intent (left)
  const [ix, iy] = anchor("intent_icon");
  const kind = it.kind === "kairos" ? "kairos" : it.cat;
  const ic = kind === "kairos" ? ((S.t >> 4) & 1 ? "intent_pounce_2" : "intent_pounce") : (INTENT_ICON[kind] || "intent_attack");
  rect(g, ix - 2, iy - 2, 20, 20, "night_0"); frame(g, ix - 2, iy - 2, 20, 20, INTENT_COLOR[kind] || "wolf_1");
  icon(g, ic, ix, iy);
  let lbl = "";
  if (kind === "kairos") lbl = "?";
  else if (it.damage) lbl = String(it.damage_now ?? it.damage) + (it.hits > 1 ? "X" + it.hits : "");
  else if (it.block) lbl = "+" + it.block;
  else lbl = (it.name || "").slice(0, 5);
  text(g, lbl, ix + 8, iy + 20, INTENT_COLOR[kind] || "light_0", { align: "center", outline: "night_0" });
  // wolf statuses (left column under the intent)
  let sy = iy + 30;
  for (const [k, v] of Object.entries(m.statuses || {}).sort()) {
    icon(g, statusIconId(k), 3, sy - 1);
    text(g, `${statusName(k)} ${v}`, 13, sy, "light_0", { outline: "night_0" });
    sy += 9;
  }

  // gaze (right) - only the Wolf reads you; rivals show who they are instead
  const [gx, gy] = anchor("gaze_icon");
  if (st.enemy === "rival" && st.rival) {
    const tags = [st.rival.epithet || st.rival.title || "", ...(st.rival.traits || [])].filter(Boolean).slice(0, 3);
    // right-aligned to the screen edge, cut to fit (titles like "the Hedge-Witch" are long)
    tags.forEach((t, i) => text(g, String(t).toUpperCase().slice(0, 14), 178, gy + i * 8, "folk_0", { align: "right", outline: "night_0" }));
  } else {
  rect(g, gx - 2, gy - 2, 20, 20, "night_0"); frame(g, gx - 2, gy - 2, 20, 20, m.certainty >= 2 ? "wolf_eye_0" : "wolf_0");
  icon(g, "gaze_" + m.certainty, gx, gy);
  text(g, "GAZE", gx + 8, gy + 20, "light_1", { align: "center", outline: "night_0" });
  text(g, GAZE_WORD[m.certainty] || "", gx + 8, gy + 27, m.certainty >= 2 ? "wolf_eye_1" : "light_1", { align: "center", outline: "night_0" });
  if (m.kairos_ready_in === 0) text(g, "POUNCE", gx + 8, gy + 36, "pounce", { align: "center", outline: "night_0" });
  else text(g, `WAIT ${m.kairos_ready_in}`, gx + 8, gy + 36, "light_1", { align: "center", outline: "night_0" });
  }

  // ticker over the scene
  const recent = S.log.slice(-2);
  recent.forEach((ln, i) => {
    const w = wrap(ln, 172);
    const shown = w.length > 1 ? w[0].slice(0, Math.max(0, w[0].length - 2)) + ".." : w[0];
    text(g, shown, 90, 88 + i * 7 + (recent.length < 2 ? 7 : 0), i === recent.length - 1 ? "light_0" : "light_1", { align: "center", outline: "night_0" });
  });

  // wolf HP + intent text
  const foe = st.enemy === "rival" && st.rival ? st.rival.name.toUpperCase() : "GREYMAW";
  bar(g, 30, 106, 112, 9, m.hp, m.max_hp, "wolf_1", `${foe} ${m.hp}/${m.max_hp}`, { hi: "wolf_2" });
  if (m.block > 0) { icon(g, "icon_block", 146, 106); text(g, String(m.block), 156, 107, "block"); }
  let itext;
  if (kind === "kairos") {
    itext = "THE POUNCE: it has guessed your move and is ready to lunge." + (it.prediction ? ` READ THE TRACKS: it expects you to ${it.prediction.toUpperCase()} -> ${it.counter}` : "");
  } else itext = it.name ? `${it.name}: ${it.text || "?"}` : (it.text || "?");
  paragraph(g, itext, 4, 117, 172, INTENT_COLOR[kind] || "light_0", { maxLines: 2 });

  // Red
  const [rx, ry] = anchor("red_origin");
  g.drawImage(getSprite("red_" + p.class), rx, ry);
  if (S.flash.red > 1) g.drawImage(getFlash("red_" + p.class), rx, ry);
  bar(g, 36, 129, 86, 9, p.hp, p.max_hp, p.hp / p.max_hp < 0.3 ? "damage" : "red_1", `HP ${p.hp}/${p.max_hp}`, { hi: "red_2" });
  icon(g, "icon_block", 126, 129); text(g, String(p.block), 136, 130, p.block ? "block" : "light_1");
  const maxE = Math.max(3, p.energy);
  for (let i = 0; i < maxE; i++) {
    if (i < p.energy) icon(g, "icon_energy", 36 + i * 9, 140);
    else { ellipse(g, 36 + i * 9 + 4, 144, 3, 3, "wolf_0"); ellipse(g, 36 + i * 9 + 4, 144, 2, 2, "night_0"); }
  }
  text(g, `ENERGY ${p.energy}`, 36 + maxE * 9 + 3, 141, p.energy ? "wolf_eye_1" : "light_1");
  p.relics.forEach((r, i) => iconHalf(g, "relic_" + r, 168 - (p.relics.length - 1 - i) * 10, 140));
  // context line(s): selected card, else statuses / rituals / what this turn counts as
  const sel = S.ui.sel;
  if (sel !== null && p.cards[sel]) {
    const c = p.cards[sel];
    let status = "";
    if (c.used_up) status = "USED UP. ";
    else if (c.cooldown_left) status = `WAIT ${c.cooldown_left} TURN${c.cooldown_left > 1 ? "S" : ""}. `;
    else if (!c.playable) status = "NOT ENOUGH ENERGY. ";
    paragraph(g, status + c.text, 36, 149, 142, status ? "wolf_eye_0" : "light_0", { maxLines: 3 });
  } else {
    chips(g, p.statuses, 36, 150, 142);
    const rit = Object.entries(p.rituals || {});
    if (rit.length) text(g, "RITUALS: " + rit.map(([k, v]) => `${(S.content.cards[k] ? S.content.cards[k].name : k)} ${v}`).join(", ").slice(0, 28), 36, 156, "pounce");
    if (f.turn_counts_as) {
      const msg = f.cards_played_this_turn === 0 ? "EMPTY TURN COUNTS AS DEFEND" : `THIS TURN COUNTS AS: ${f.turn_counts_as.toUpperCase()}`;
      text(g, msg.slice(0, 35), 36, 162, "light_1");
    }
  }

  // hand
  const n = p.cards.length, compact = n > 6;
  const cw = compact ? 43 : 48, ch = compact ? 56 : 64, cols = compact ? 4 : 3;
  const gap = compact ? 2 : 4, gx0 = Math.floor((W - (cols * cw + (cols - 1) * gap)) / 2);
  p.cards.forEach((c, i) => {
    const col = i % cols, row = Math.floor(i / cols);
    const x = gx0 + col * (cw + gap), y = 170 + row * (ch + 2);
    const info = cardInfo(c.id, { name: c.name, cost: c.cost, text: c.text, upgraded: c.name.endsWith("+") });
    const state = c.used_up ? "used" : c.cooldown_left ? "cd" : !c.playable ? "dim" : "";
    drawCard(g, info, x, y, { w: cw, h: ch, state, cd: c.cooldown_left, selected: sel === i });
    const a = findAct((q) => q.type === "play" && q.slot === i);
    const hh = hit(x, y, cw, ch, () => onCard(i), { ap: a ? 2 + c.cost * 2 : 0.05, kind: "card", slot: i, playable: !!a });
    if (isPressed(hh)) frame(g, x, y, cw, ch, "light_0");
  });
  // bottom buttons
  const end = findAct((q) => q.type === "end_turn");
  const helps = f.helps || [];
  if (sel !== null && p.cards[sel]) {
    const a = findAct((q) => q.type === "play" && q.slot === sel);
    text(g, a ? "TAP AGAIN TO PLAY" : "CANNOT PLAY THIS NOW", 4, 307, a ? "wolf_eye_1" : "wolf_eye_0");
  } else if (helps.length) {
    helps.forEach((h, i) => {
      const a = findAct((q) => q.type === "help" && q.npc === h.npc);
      button(g, h.name.slice(0, 11), 4 + i * 45, 302, 43, 16, () => a && S.act(a), { disabled: !a, ap: 1.5, bg: "forest_1", edge: "forest_2", hi: "forest_2" });
    });
  } else {
    text(g, "TAP A CARD TO READ IT", 4, 307, "light_1");
  }
  if (end) button(g, "END TURN", 96, 302, 80, 16, () => { S.ui.sel = null; S.act(end); }, { ap: 0.4, id: "end", bg: "red_0", edge: "wolf_eye_0", hi: "red_1" });
}

function onCard(slot) {
  const a = findAct((q) => q.type === "play" && q.slot === slot);
  if (a && (S.settings.quick || S.ui.sel === slot)) { S.ui.sel = null; S.act(a); }
  else S.ui.sel = S.ui.sel === slot && !a ? null : slot;
}

// ---------------------------------------------------------------------------
// Interstitials: study + intel
// ---------------------------------------------------------------------------
function drawStudy(g, item) {
  if (item.t0 === null) item.t0 = S.t;
  const age = S.t - item.t0, dur = S.autoplay ? 8 : 90;
  rect(g, 0, 0, W, H, "night_0");
  for (let i = 0; i < 8; i++) {
    const a = S.t * 0.03 * (S.settings.reduced ? 0 : 1) + i * 0.785, cx = 90 + Math.cos(a) * 68, cy = 120 + Math.sin(a) * 46;
    const s = getSprite("eyes_dark_" + eyeState("s" + i, 30, 120));
    g.drawImage(s, Math.round(cx) - 4, Math.round(cy) - 2);
  }
  g.drawImage(getSprite("red_" + S.view.state.class), 74, 108);
  text(g, "THE WOLF CIRCLES.", 90, 188, "light_0", { align: "center" });
  const dots = ".".repeat((S.settings.reduced ? 3 : Math.floor(S.t / 10) % 4));
  text(g, "IT IS LEARNING YOUR SCENT" + dots, 90, 198, "wolf_eye_0", { align: "center" });
  if (item.turns) text(g, `(${item.turns} OF YOUR TURNS)`, 90, 210, "light_1", { align: "center" });
  text(g, "TAP TO CONTINUE", 90, 300, "wolf_1", { align: "center" });
  hit(0, 0, W, H, () => { if (age > 12) S.inter.shift(); }, { ap: 1, id: "study" });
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
    const th = Math.max(8, Math.floor((bottom - top) * (bottom - top) / (h + 6)));
    const ty = top + Math.floor((bottom - top - th) * S.ui.scroll / S.ui.maxScroll);
    rect(g, 177, ty, 2, th, "wolf_1");
    if (S.ui.scroll < S.ui.maxScroll) text(g, "v", 90, bottom - 7, "wolf_eye_0", { align: "center" });
  }
}

function drawIntel(g, item) {
  if (item.t0 === null) item.t0 = S.t;
  const e = item.e;
  rect(g, 0, 0, W, H, "night_0");
  for (let i = 0; i < Math.min(8, e.eyes); i++) {
    const a = anchor("wolf_habit_eyes")[i];
    const s = getSprite("eyes_dark_" + eyeState("i" + i, 40, 160));
    g.drawImage(s, 4 + i * 11, 20);
  }
  text(g, "WHAT THE WOLF KNOWS", 90, 6, "wolf_eye_0", { align: "center", scale: 1 });
  line(g, 20, 14, 160, 14, "wolf_0");
  let budget = S.settings.reduced ? 1e9 : Math.floor((S.t - item.t0) * 2.2);
  const typed = (s) => { const t = s.slice(0, Math.max(0, budget)); budget -= s.length; return t; };
  scrollArea(g, 28, 286, (gg, y0) => {
    let y = y0 + 4;
    const para = (str, color, x = 8, w = 164) => {
      const lines = wrap(str, w);
      for (const ln of lines) { text(gg, typed(ln), x, y, color); y += 6; }
      y += 3;
    };
    if (!e.lines.length && !e.relearn.length) para("It has not caught your scent. Yet.", "light_1");
    for (const l of e.lines) {
      const isNew = e.new.includes(l.id);
      px(gg, 3, y + 2, isNew ? "wolf_eye_1" : "wolf_eye_0"); px(gg, 4, y + 2, isNew ? "wolf_eye_1" : "wolf_eye_0");
      para(`"${l.text}"`, "light_0", 10, 162);
      y -= 2;
      text(gg, typed(`${Math.round(l.rate * 100)}% OF ${l.n}${isNew ? "  NEW EYES OPEN" : ""}`), 10, y, isNew ? "wolf_eye_0" : "wolf_1");
      y += 10;
    }
    for (const r of e.relearn) para(`"${r}"`, "pounce");
    if (item.prepared.length) {
      text(gg, "IT HAS COME PREPARED:", 8, y, "damage"); y += 8;
      for (const h of item.prepared) para(`"${h}"`, "light_0", 10, 162);
    }
    if (e.recent_turns && e.recent_turns.length) para("YOUR LAST TURNS, AS THE WOLF REMEMBERS THEM: " + e.recent_turns.join(", ").toUpperCase(), "light_1");
    para(`EYES IN THE DARK (HABITS LEARNED): ${e.eyes}`, "wolf_eye_0");
    for (const n of e.notices || []) para(`"${n.text}" [IN ${n.n} FIGHTS]`, "light_0");
    for (const t of e.tells || []) para(t.text, "folk_1");
    return y - y0;
  });
  button(g, "FACE THE WOLF", 30, 294, 120, 20, () => S.inter.shift(), { ap: 3, id: "continue", edge: "wolf_eye_0" });
}

// ---------------------------------------------------------------------------
// PATH / DRAFT / FORGE / RELIC / CLEARING
// ---------------------------------------------------------------------------
function header(g, title, sub) {
  rect(g, 0, 0, W, H, "night_0");
  text(g, title, 90, 5, "wolf_eye_0", { align: "center" });
  if (sub) text(g, sub, 90, 14, "light_1", { align: "center" });
  line(g, 10, 22, 170, 22, "wolf_0");
}

function hpLine(g, y) {
  const st = S.view.state;
  bar(g, 30, y, 120, 9, st.hp, st.max_hp, st.hp / st.max_hp < 0.3 ? "damage" : "red_1", `RED  HP ${st.hp}/${st.max_hp}`, { hi: "red_2" });
}

function drawPath(g) {
  const st = S.view.state;
  header(g, `AFTER ${pathName(st.round).toUpperCase()}`, "CHOOSE YOUR PATH");
  hpLine(g, 28);
  let y = 40;
  for (const n of S.notes) { y += 6 * paragraph(g, n, 8, y, 164, "light_1", { maxLines: 2 }); }
  y = Math.max(y + 2, 56);
  text(g, `NEXT: ${pathName(st.round + 1).toUpperCase()}`, 90, y - 2, "light_1", { align: "center" });
  y += 8;
  const choices = {
    draft: ["path_draft", "DRAFT", "Add a new card to your basket."],
    forge: ["path_forge", "FORGE", "Upgrade one of your cards."],
    sanctum: ["path_sanctum", "SANCTUM", "Rest by the candle and heal."],
    clearing: ["path_clearing", "A CLEARING", "Spend the evening with a friend."],
    hunt: ["path_hunt", "THE HUNT", st.hunt ? `${st.hunt.display}${st.hunt.new ? "" : ` (met ${st.hunt.encounters}x)`}. Win: a Draft.` : ""],
  };
  const keys = ["draft", "forge", "sanctum", "clearing", "hunt"];
  const shown = keys.filter((k) => k === "forge" || findAct((q) => q.type === "path" && q.choice === k)).length;
  const bh = shown > 4 ? 34 : 40, step = bh + (shown > 4 ? 4 : 6);      // five options must still fit above y=258
  for (const key of keys) {
    const a = findAct((q) => q.type === "path" && q.choice === key);
    if (!a && key !== "forge") continue;
    const [ic, title, desc] = choices[key];
    const dis = !a;
    rect(g, 8, y, 164, bh, "night_1");
    frame(g, 8, y, 164, bh, dis ? "wolf_0" : "wolf_1");
    icon(g, ic, 14, y + (bh - 16) / 2 | 0);
    text(g, title, 36, y + 8, dis ? "wolf_1" : "wolf_eye_1");
    paragraph(g, dis ? "Everything is already sharpened." : desc, 36, y + 18, 132, dis ? "wolf_1" : "light_0", { maxLines: 2 });
    if (!dis) {
      const hh = hit(8, y, 164, bh, () => S.act(a), { ap: key === "sanctum" ? 1.2 : 1, id: "path_" + key });
      if (isPressed(hh)) frame(g, 8, y, 164, bh, "wolf_eye_0");
    }
    y += step;
  }
  y = Math.max(y, 258);
  line(g, 10, y - 2, 170, y - 2, "wolf_0");
  text(g, "YOUR BASKET", 8, y + 2, "light_1");
  paragraph(g, st.deck.map((c) => c.name).join(", "), 8, y + 10, 164, "light_0", { maxLines: 4 });
  if (st.relics.length) text(g, "KEEPSAKES: " + st.relics.map((r) => (S.content.relics[r] ? S.content.relics[r].name : r)).join(", ").slice(0, 32), 8, 306, "wolf_eye_0");
}

function deckGrid(g, y, o = {}) {
  const st = S.view.state, n = st.deck.length;
  const compact = o.compact || n > 6;
  const cw = compact ? 43 : 48, ch = compact ? 56 : 64, cols = compact ? 4 : 3, gap = compact ? 2 : 4;
  const x0 = Math.floor((W - (cols * cw + (cols - 1) * gap)) / 2);
  st.deck.forEach((c, i) => {
    const x = x0 + (i % cols) * (cw + gap), yy = y + Math.floor(i / cols) * (ch + 2);
    const ok = o.selectable ? o.selectable(i) : false;
    drawCard(g, cardInfo(c.id, { upgraded: c.upgraded }), x, yy, { w: cw, h: ch, state: o.dimOthers && !ok ? "dim" : "", selected: o.selected === i });
    if (ok) hit(x, yy, cw, ch, () => o.onTap(i), { ap: 1, kind: "deck", slot: i });
  });
  return y + Math.ceil(n / cols) * (ch + 2);
}

function drawDraft(g) {
  const st = S.view.state, offers = st.offers;
  header(g, "DRAFT A CARD", `BASKET ${st.deck.length}/${st.max_slots}`);
  const x0 = Math.floor((W - (offers.length * 48 + (offers.length - 1) * 4)) / 2);
  offers.forEach((o, i) => {
    const x = x0 + i * 52;
    drawCard(g, cardInfo(o.id, {}), x, 26, { selected: S.ui.pick === i });
    hit(x, 26, 48, 64, () => { S.ui.pick = i; S.ui.replace = null; }, { ap: 1, kind: "offer", slot: i });
  });
  const full = st.deck.length >= st.max_slots;
  const pick = S.ui.pick;
  panel(g, 6, 94, 168, 50);
  if (pick === null) {
    paragraph(g, "Tap a card to look at it. Skipping is a real choice: +5 max HP and a bigger draft next time.", 10, 98, 160, "light_1", { maxLines: 6 });
  } else {
    const o = offers[pick], c = S.content.cards[o.id];
    text(g, o.name, 10, 98, "wolf_eye_1");
    text(g, `${o.rarity.toUpperCase()} ${c.type.toUpperCase()}  COST ${o.cost}`, 10, 105, "light_1");
    paragraph(g, o.text, 10, 113, 160, "light_0", { maxLines: 5 });
  }
  let selectable = null;
  if (full && pick !== null) selectable = () => true;
  text(g, full && pick !== null ? "REPLACE WHICH CARD?" : "YOUR BASKET", 90, 148, full && pick !== null ? "wolf_eye_0" : "light_1", { align: "center" });
  deckGrid(g, 156, { compact: true, selectable, selected: S.ui.replace, onTap: (i) => { S.ui.replace = i; } });
  // confirm
  let take = null;
  if (pick !== null) take = findAct((q) => q.type === "draft" && q.pick === pick && q.replace === (full ? S.ui.replace : null) && !q.skip);
  const label = pick === null ? "PICK A CARD" : (full && S.ui.replace === null ? "PICK A CARD TO REPLACE" : `TAKE ${offers[pick].name}`.slice(0, 28));
  button(g, label, 8, 274, 164, 16, () => { if (take) S.act(take); }, { disabled: !take, ap: 3, id: "take" });
  const skip = findAct((q) => q.type === "draft" && q.skip);
  button(g, "SKIP  (+5 MAX HP)", 8, 296, 164, 16, () => skip && S.act(skip), { ap: 0.7, id: "skip", bg: "night_1", edge: "wolf_1", hi: "wolf_0" });
}

function drawForge(g) {
  const st = S.view.state;
  header(g, "THE FORGE", "PICK A CARD TO UPGRADE");
  const ok = (i) => !!findAct((q) => q.type === "forge" && q.slot === i);
  const sel = S.ui.pick;
  const yEnd = deckGrid(g, 26, { selectable: ok, dimOthers: true, selected: sel, onTap: (i) => { S.ui.pick = i; } });
  panel(g, 6, Math.max(yEnd + 2, 160), 168, 90);
  const py = Math.max(yEnd + 2, 160);
  if (sel === null) paragraph(g, "Tap a card, then forge it. An upgraded card is stronger or cheaper.", 10, py + 4, 160, "light_1", { maxLines: 4 });
  else {
    const c = st.deck[sel], d = S.content.cards[c.id];
    text(g, c.name, 10, py + 4, "wolf_eye_1");
    text(g, "NOW:", 10, py + 12, "light_1");
    let n = paragraph(g, `(${d.cost}) ${d.text}`, 30, py + 12, 140, "light_0", { maxLines: 3 });
    const y2 = py + 14 + n * 6;
    text(g, "AFTER:", 10, y2, "wolf_eye_0");
    paragraph(g, `(${d.plus_cost}) ${d.plus_text}`, 40, y2, 130, "wolf_eye_1", { maxLines: 3 });
  }
  const a = sel !== null ? findAct((q) => q.type === "forge" && q.slot === sel) : null;
  button(g, sel === null ? "PICK A CARD" : "FORGE IT", 8, 296, 164, 16, () => a && S.act(a), { disabled: !a, ap: 3, id: "forge_it" });
}

function drawRelic(g) {
  const st = S.view.state;
  header(g, "A KINDNESS ON THE PATH", "A KEEPSAKE IS OFFERED. THEN YOU REST.");
  let y = 32;
  st.offers.forEach((o, i) => {
    const sel = S.ui.pick === i;
    rect(g, 8, y, 164, 64, "night_1"); frame(g, 8, y, 164, 64, sel ? "wolf_eye_1" : "wolf_1");
    if (sel) frame(g, 9, y + 1, 162, 62, "wolf_eye_1");
    rect(g, 14, y + 8, 20, 20, "night_0"); frame(g, 14, y + 8, 20, 20, "wolf_eye_0");
    icon(g, getSprite("relic_" + o.id) ? "relic_" + o.id : "relic_unknown", 16, y + 10);
    text(g, o.name, 40, y + 8, "wolf_eye_1");
    paragraph(g, o.text, 40, y + 18, 128, "light_0", { maxLines: 7 });
    hit(8, y, 164, 64, () => { S.ui.pick = i; }, { ap: 1, kind: "offer", slot: i });
    y += 70;
  });
  const take = S.ui.pick !== null ? findAct((q) => q.type === "relic" && q.pick === S.ui.pick) : null;
  button(g, take ? "TAKE IT" : "PICK A KEEPSAKE", 8, 274, 164, 16, () => take && S.act(take), { disabled: !take, ap: 3, id: "take" });
  const skip = findAct((q) => q.type === "relic" && q.skip);
  button(g, "LEAVE IT", 8, 296, 164, 16, () => skip && S.act(skip), { ap: 0.7, id: "skip", bg: "night_1", edge: "wolf_1", hi: "wolf_0" });
}

function drawClearing(g) {
  const st = S.view.state, c = st.clearing || { name: "A Clearing", text: "", folk: [] };
  header(g, c.name.toUpperCase(), "");
  let y = 26;
  y += 6 * paragraph(g, c.text, 8, y, 164, "light_1", { maxLines: 3 }) + 4;
  for (const n of c.folk) {
    panel(g, 6, y, 168, 78);
    text(g, `${n.name} - ${n.title}`.slice(0, 40), 10, y + 4, "wolf_eye_1");
    text(g, `RAPPORT ${n.rapport}/${n.max_rapport}`, 10, y + 11, "light_1");
    paragraph(g, n.greeting, 10, y + 19, 160, "light_0", { maxLines: 3 });
    paragraph(g, `${n.help.name}: ${n.help.text}`.slice(0, 120), 10, y + 40, 160, "folk_1", { maxLines: 4 });
    y += 82;
  }
  let by = 296 - (legal().length - 1) * 20;
  legal().forEach((a) => {
    const n = c.folk.find((x) => x.id === a.npc);
    button(g, `VISIT ${n.name}${a.gift ? " + GIVE" : ""}`.slice(0, 30), 8, by, 164, 16, () => S.act(a), { ap: 1 });
    by += 20;
  });
}

// ---------------------------------------------------------------------------
// TITLE / CLASS / END / LOADING / SETTINGS
// ---------------------------------------------------------------------------
function backdrop(g) {
  icon(g, "bg_forest", 0, 0);
  rect(g, 0, 128, W, H - 128, "night_0");
  dither(g, 0, 118, W, 10, "night_0", 0);
}

function drawLoading(g) {
  rect(g, 0, 0, W, H, "night_0");
  for (let i = 0; i < 4; i++) {
    const s = getSprite("eyes_dark_" + eyeState("l" + i, 20, 90));
    g.drawImage(s, 30 + (i % 2) * 90 + (i * 7) % 11, 70 + Math.floor(i / 2) * 50 + (i * 5) % 9);
  }
  text(g, "THE WOLF THAT", 90, 120, "light_0", { align: "center", scale: 1 });
  text(g, "REMEMBERS", 90, 130, "wolf_eye_0", { align: "center", scale: 2 });
  if (S.loadErr) {
    paragraph(g, "The forest would not wake: " + S.loadErr, 10, 190, 160, "damage", { maxLines: 8 });
    paragraph(g, "This game needs an internet connection the first time (it loads Python from a CDN).", 10, 250, 160, "light_1", { maxLines: 4 });
  } else {
    paragraph(g, S.loadMsg, 10, 200, 160, "light_1", { align: "left", maxLines: 3 });
    const k = Math.floor(S.t / 8) % 4;
    for (let i = 0; i < 4; i++) rect(g, 66 + i * 12, 240, 8, 3, i === k ? "wolf_eye_0" : "wolf_0");
  }
}

function drawTitle(g) {
  backdrop(g);
  const [ox, oy] = anchor("wolf_origin");
  drawHabitEyes(g, 8, ox, oy);
  g.drawImage(getSprite("wolf_body"), ox, oy + 6);
  g.drawImage(getSprite("wolf_eyes_" + eyeState("base", 90, 260)), ox, oy + 6);
  text(g, "THE WOLF", 90, 140, "light_0", { align: "center", scale: 2, shadow: "night_1" });
  text(g, "THAT REMEMBERS", 90, 156, "wolf_eye_0", { align: "center", scale: 2, shadow: "night_1" });
  paragraph(g, "Red walks the long path to Grandmother's cottage. Greymaw watches. Greymaw learns.", 14, 182, 152, "light_1", { maxLines: 4 });
  button(g, "BEGIN", 40, 226, 100, 22, () => { S.ui.pick = null; PT.back = "class"; S.screen = (PT.on && PT.choice === null) ? "consent" : "class"; }, { ap: 3, id: "begin", edge: "wolf_eye_0", hi: "red_1" });
  titleExtras(g);
  text(g, "V0.2", 90, 308, "wolf_0", { align: "center" });
}

function drawClass(g) {
  rect(g, 0, 0, W, H, "night_0");
  text(g, "WHO RAISED RED?", 90, 6, "wolf_eye_0", { align: "center" });
  text(g, "CHOOSE HER UPBRINGING", 90, 14, "light_1", { align: "center" });
  line(g, 10, 22, 170, 22, "wolf_0");
  const ids = Object.keys(S.classes);
  ids.forEach((id, i) => {
    const c = S.classes[id], y = 28 + i * 86, sel = S.ui.pick === id;
    rect(g, 6, y, 168, 80, "night_1"); frame(g, 6, y, 168, 80, sel ? "wolf_eye_1" : "wolf_0");
    if (sel) frame(g, 7, y + 1, 166, 78, "wolf_eye_1");
    g.drawImage(getSprite("red_" + id), 12, y + 6);
    text(g, c.name, 50, y + 8, "wolf_eye_1");
    paragraph(g, c.title, 50, y + 16, 120, "light_1", { maxLines: 2 });
    text(g, `HP ${c.hp}`, 50, y + 30, "red_2");
    paragraph(g, c.passive, 12, y + 44, 156, "light_0", { maxLines: 5 });
    hit(6, y, 168, 80, () => { S.ui.pick = id; }, { ap: 1, kind: "class", id });
  });
  button(g, S.ui.pick ? "SET OUT" : "CHOOSE ONE", 20, 292, 140, 20, () => S.ui.pick && S.start(S.ui.pick), { disabled: !S.ui.pick, ap: 3, id: "setout", edge: "wolf_eye_0" });
}

function drawEnd(g) {
  const sm = S.end;
  rect(g, 0, 0, W, H, "night_0");
  if (sm.won) {
    icon(g, "bg_forest", 0, 0); dither(g, 0, 0, W, 128, "night_0", 0);
    text(g, "VICTORY", 90, 12, "heal", { align: "center", scale: 2, outline: "night_0" });
    g.drawImage(getSprite("red_" + sm.class), 74, 86);
  } else {
    const [ox, oy] = anchor("wolf_origin");
    drawHabitEyes(g, sm.eyes, ox, 18);
    g.drawImage(getSprite("wolf_body"), ox, 18 - 6);
    g.drawImage(getSprite("wolf_jaws"), ox, 12);
    g.drawImage(getSprite("wolf_eyes_open"), ox, 12);
    text(g, "DEFEAT", 90, 112, "damage", { align: "center", scale: 2, outline: "night_0" });
  }
  scrollArea(g, 130, 286, (gg, y0) => {
    let y = y0;
    const para = (s, c, x = 8) => { y += 6 * paragraph(gg, s, x, y, 164, c) + 3; };
    para(sm.won ? "You reach Grandmother's cottage. The Wolf forgets you... for now." : "The Wolf remembers you.", sm.won ? "heal" : "damage");
    para(`ROUNDS CLEARED: ${sm.rounds_cleared}/${S.content.rounds}`, "wolf_eye_1");
    if (!sm.won && sm.fights && sm.fights.length) para(`YOU FELL AT ${pathName(sm.fights[sm.fights.length - 1].round).toUpperCase()}.`, "light_1");
    para(`EYES IN THE DARK: ${sm.eyes}`, "wolf_eye_0");
    if (sm.intel_lines && sm.intel_lines.length) para(`HABITS THE WOLF LEARNED: ${sm.intel_lines.length}`, "light_1");
    const kair = sm.fights.reduce((a, f) => [a[0] + f.kairos_attempts, a[1] + f.kairos_hits], [0, 0]);
    para(`THE POUNCE: ${kair[1]} HITS OF ${kair[0]} TRIES`, "pounce");
    para("YOUR BASKET: " + sm.final_deck.map((id) => { const up = id.endsWith("+"); const b = up ? id.slice(0, -1) : id; return (S.content.cards[b] ? S.content.cards[b].name : b) + (up ? "+" : ""); }).join(", "), "light_0");
    if (sm.relics.length) para("KEEPSAKES: " + sm.relics.map((r) => (S.content.relics[r] ? S.content.relics[r].name : r)).join(", "), "wolf_eye_0");
    return y - y0;
  });
  button(g, "WALK THE PATH AGAIN", 20, 294, 140, 20, () => { S.end = null; S.screen = "class"; S.ui.pick = null; }, { ap: 3, id: "again", edge: "wolf_eye_0" });
}

function drawSettings(g) {
  dither(g, 0, 0, W, H, "night_0", 0);
  dither(g, 0, 0, W, H, "night_0", 1);
  rect(g, 10, 60, 160, 190, "night_1"); frame(g, 10, 60, 160, 190, "wolf_eye_0");
  text(g, "PAUSED", 90, 68, "wolf_eye_0", { align: "center", scale: 2 });
  const tog = (label, on, y, fn) => button(g, `${label}: ${on ? "ON" : "OFF"}`, 20, y, 140, 18, fn, { ap: 0, id: label, bg: on ? "forest_1" : "night_0", edge: on ? "heal" : "wolf_1", hi: on ? "forest_2" : "night_1" });
  tog("REDUCED MOTION", S.settings.reduced, 92, () => { S.settings.reduced = !S.settings.reduced; S.saveSettings(); });
  tog("ONE-TAP PLAY", S.settings.quick, 114, () => { S.settings.quick = !S.settings.quick; S.saveSettings(); });
  paragraph(g, "One-tap play: tapping a card plays it at once. Off: tap once to read, tap again to play.", 20, 136, 140, "light_1", { maxLines: 4 });
  button(g, "RESUME", 20, 168, 140, 20, () => { S.settingsOpen = false; }, { ap: 2, id: "resume", edge: "wolf_eye_0" });
  button(g, S.ui.confirmRestart ? "TAP AGAIN TO RESTART" : "RESTART RUN", 20, 196, 140, 20, () => {
    if (S.ui.confirmRestart) { S.settingsOpen = false; S.restart(); } else S.ui.confirmRestart = true;
  }, { ap: 0, id: "restart", bg: "night_0", edge: "damage", hi: "red_0" });
  text(g, "THE WOLF THAT REMEMBERS", 90, 230, "wolf_1", { align: "center" });
}

// ---------------------------------------------------------------------------
export function drawScreen(g) {
  S.scrollable = false;
  let name = S.screen;
  if (S.screen === "run") {
    if (S.inter.length) {
      name = S.inter[0].type;
      if (name === "study") drawStudy(g, S.inter[0]); else drawIntel(g, S.inter[0]);
    } else {
      const ph = S.view.state.phase;
      name = ph;
      ({ fight: drawFight, path: drawPath, draft: drawDraft, forge: drawForge, relic: drawRelic, clearing: drawClearing }[ph] || (() => {}))(g);
    }
    if (name !== "study" && name !== "intel") gear(g);
  } else if (S.screen === "loading") drawLoading(g);
  else if (S.screen === "title") { drawTitle(g); gear(g); }
  else if (S.screen === "class") { drawClass(g); gear(g); }
  else if (S.screen === "consent") drawConsent(g);
  else if (S.screen === "survey") drawSurvey(g);
  else if (S.screen === "delete") drawDelete(g);
  else if (S.screen === "end") { drawEnd(g); name = S.end.won ? "victory" : "defeat"; }
  S.seen.add(name);
  if (S.settingsOpen) { S.hits = []; drawSettings(g); S.seen.add("settings"); }
}
