// comic.js: the opening comic (A-045). Three panels on one page, in the style of a superhero comic: thick ink
// borders on slanted gutters, halftone dots, yellow caption boxes, speech bubbles and big sound-effect lettering.
// It plays by itself after every Begin: a panel slams in every PANEL_GAP seconds, the last one holds for END_HOLD,
// then the game goes on. Skip is always there, and a tap jumps to the next panel. The story: Grandmother is ill, Mother sends Red through the forest with a basket, and Greymaw,
// remembers the hood: long ago a girl wearing it (Grandmother, young) tricked him, the only one who ever did. He has
// studied every traveler since so it can never happen again, and now the hood is walking his road (A-048).
import { S, W, H, hit, button, calm, fast } from "./ui.js";
import { text, wrap, rgba, cached, blit, glow } from "./craft.js";
import { getSprite } from "./sprites.js";
import { drawPixelRed } from "./pixelred.js";
import { drawPixelWolf, drawPixelCreature } from "./pixelwolf.js";
import { speech } from "./bubbles.js";
import { audio } from "./audio.js";
import { PIXEL_UI, pixelBox, drawPixelText } from "./pixelui.js";
import { drawPixelForest } from "./pixelworld.js";

const PANELS = [
  [[6, 8], [174, 8], [174, 102], [6, 94]],
  [[6, 100], [174, 108], [174, 196], [6, 204]],
  [[6, 210], [174, 202], [174, 290], [6, 290]],
];

function poly(g, pts) { g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); }

// halftone: a grid of dots that grow toward one corner, the printed-comic shading
function halftone(w, h, color, alpha) {
  return cached(`comic|ht|${w}|${h}|${color}|${alpha}|${PIXEL_UI}`, w, h, 0, (q) => {
    q.fillStyle = rgba(color, alpha);
    if (PIXEL_UI) {                                   // pixel shading: 1-px dots on a 3-px grid, denser toward a corner
      for (let y = 0; y < h; y += 3) for (let x = (y / 3) % 2 ? 1 : 0; x < w; x += 3) {
        const k = (x / w + y / h) / 2;
        if (k > 0.25) q.fillRect(x, y, 1, 1);
        if (k > 0.55) q.fillRect(x + 1, y, 1, 1);
        if (k > 0.8) q.fillRect(x, y + 1, 1, 1);
      }
      return;
    }
    for (let y = 0; y < h; y += 3) for (let x = (y / 3) % 2 ? 1.5 : 0; x < w; x += 3) {
      const r = 0.15 + 1.05 * Math.min(1, (x / w + y / h) / 2);
      q.beginPath(); q.arc(x, y, r, 0, 6.29); q.fill();
    }
  });
}

// a yellow caption box with ink edge and capital lettering
function caption(g, str, x, y, w) {
  const o = { size: 5.4 }, ls = wrap(str.toUpperCase(), w - 6, o), h = ls.length * 6.2 + 4;
  if (PIXEL_UI) {                                     // a pixel caption box: hard outline, a light top row
    pixelBox(g, x, y, w, h + 1, "wolf_eye_1", "light_0", "wolf_eye_0");
    ls.forEach((ln, i) => text(g, ln, x + 3, y + 2.4 + i * 6.2, "night_0", o));
    return;
  }
  g.fillStyle = rgba("night_0", 1); g.fillRect(x + 1.2, y + 1.2, w, h);                   // drop shadow
  g.fillStyle = rgba("wolf_eye_1", 1); g.fillRect(x, y, w, h);
  g.strokeStyle = rgba("night_0", 1); g.lineWidth = 0.9; g.strokeRect(x, y, w, h);
  ls.forEach((ln, i) => text(g, ln, x + 3, y + 2.2 + i * 6.2, "night_0", o));
}

// big sound-effect lettering, tilted, with a thick ink outline
function sfx(g, str, x, y, size, rot, color, pop) {
  if (PIXEL_UI) {                                     // pixel lettering, kept straight so the pixels stay crisp
    g.save(); g.translate(x, y); g.scale(pop, pop);
    drawPixelText(g, str, 0, -size * 0.5, Math.round(size * 1.2), { top: color, bottom: color, outline: "night_0", shadow: "night_0" });
    g.restore();
    return;
  }
  g.save(); g.translate(x, y); g.rotate(rot); g.scale(pop, pop);
  text(g, str, 1.4, 1.4, "night_0", { font: "title", size, align: "center" });
  text(g, str, 0, 0, color, { font: "title", size, align: "center", outline: "night_0" });
  g.restore();
}

// --- the three panels ------------------------------------------------------------------------------------------
function panelHome(g, t0) {
  g.fillStyle = rgba("folk_3", 1); g.fillRect(0, 0, W, 110);
  g.fillStyle = rgba("folk_2", 0.5); for (let y = 12; y < 104; y += 7) g.fillRect(0, y, W, 0.8);
  g.fillStyle = rgba("night_1", 1); g.fillRect(16, 20, 32, 28);                           // the window: night outside
  g.fillStyle = rgba("wolf_eye_1", 0.9); g.beginPath(); g.arc(38, 28, 4, 0, 6.29); g.fill();
  g.fillStyle = rgba("folk_3", 1); g.fillRect(31, 20, 2, 28); g.fillRect(16, 33, 32, 2);
  glow(g, 92, 66, 46, "wolf_eye_0", 0.32);                                                // candlelight
  g.fillStyle = rgba("folk_2", 1); g.fillRect(58, 80, 66, 6);
  g.fillStyle = rgba("light_0", 1); g.fillRect(90, 70, 3, 10);
  g.fillStyle = rgba("wolf_eye_1", 1); g.fillRect(90.5, 66.5, 2, 3.5);
  blit(g, halftone(80, 60, "night_0", 0.28), 96, 44);
  drawPixelCreature(g, "npc_mother", !calm() && Math.sin(S.time * 1.6) > 0.3, 110, 30, 1.05);
  drawPixelRed(g, "hexweaver", "idle1", 60, 52, 1.4);
  speech(g, "Take her this basket, and wear her old red hood. Stay on the path!", 54, 12, 104, [134, 46], t0 + 0.35, "Mother");
  caption(g, "Far across the wood, Grandmother lay sick.", 9, 60, 46);
}

function panelRoad(g, t0) {
  if (!drawPixelForest(g, 2, 0, 94, 1.5)) blit(g, getSprite("bg_forest_2"), 0, 94, { w: 180, h: 128 });
  g.fillStyle = rgba("night_0", 0.35); g.fillRect(0, 96, W, 110);
  blit(g, halftone(180, 50, "night_0", 0.35), 0, 156);
  for (const [ex, ey] of [[30, 150], [150, 140]]) {                                          // something watches
    g.fillStyle = rgba("wolf_eye_0", 0.9); g.fillRect(ex, ey, 2, 1); g.fillRect(ex + 4, ey, 2, 1);
  }
  const walk = !calm() && Math.floor(S.time * 3) % 2;
  drawPixelRed(g, "hexweaver", walk ? "idle2" : "idle1", 82, 160, 0.9);
  const age = S.time - t0, pop = calm() ? 1 : Math.min(1, 0.4 + age * 3);
  sfx(g, "CREAK...", 132, 166, 10, -0.18, "light_0", pop);
  caption(g, "The only road to her cottage ran through the Wolf's forest.", 10, 110, 96);
}

function panelWolf(g, t0) {
  const cx = 90, cy = 250, age = S.time - t0;
  for (let i = 0; i < 24; i++) {                                                          // the burst behind him
    const a0 = (i / 24) * 6.283 + (calm() ? 0 : S.time * 0.05), a1 = a0 + 6.283 / 48;
    g.fillStyle = rgba(i % 2 ? "red_0" : "night_0", 1);
    g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(a0) * 220, cy + Math.sin(a0) * 220); g.lineTo(cx + Math.cos(a1) * 220, cy + Math.sin(a1) * 220); g.closePath(); g.fill();
  }
  g.strokeStyle = rgba("light_0", 0.25); g.lineWidth = 0.5;                                // speed lines
  for (let i = 0; i < 30; i++) { const a = i * 0.79; g.beginPath(); g.moveTo(cx + Math.cos(a) * 60, cy + Math.sin(a) * 60); g.lineTo(cx + Math.cos(a) * 120, cy + Math.sin(a) * 120); g.stroke(); }
  const zoom = calm() ? 2.3 : 2.3 + Math.max(0, 0.25 - age * 0.6);                      // he lunges at the reader
  drawPixelWolf(g, ["idle1", "eyes_open"], cx - 32 * zoom, cy - 30 * zoom, zoom);
  glow(g, cx - 14, cy - 2, 18, "wolf_eye_0", 0.25); glow(g, cx + 14, cy - 2, 18, "wolf_eye_0", 0.25);
  [[18, 222], [158, 226], [28, 280], [150, 274]].forEach(([ex, ey], i) => {             // and more eyes, one by one
    if (calm() || age > 0.3 + i * 0.25) { g.fillStyle = rgba("wolf_eye_0", 1); g.fillRect(ex, ey, 2.5, 1.2); g.fillRect(ex + 5, ey, 2.5, 1.2); }
  });
  blit(g, halftone(70, 40, "night_0", 0.35), 104, 250);
  sfx(g, "GRRRR!", 138, 236, 13, 0.14, "damage", calm() ? 1 : Math.min(1, 0.3 + age * 4));
  caption(g, "Long ago, a girl in that same red hood tricked Greymaw. No one else ever has.", 10, 214, 84);
  caption(g, "He has studied every traveler since. He will not be fooled twice.", 92, 268, 78);
}

const DRAW = [panelHome, panelRoad, panelWolf];
const PANEL_GAP = 3.0, END_HOLD = 3.6;          // seconds: time to read each panel, and to take in the last one

export function drawComic(g, onDone) {
  const C = (S.comic = S.comic || { step: 0, shown: [] });
  if (C.step === 0 && !C.shown.length) { C.step = 1; C.shown[0] = S.time; audio.sfx("page"); }
  // the page: cream paper with a faint halftone wash
  g.fillStyle = rgba("folk_0", 1); g.fillRect(0, 0, W, H);
  blit(g, halftone(180, 320, "folk_1", 0.35), 0, 0);
  PANELS.forEach((pts, i) => {
    if (i >= C.step) return;
    const age = S.time - C.shown[i], k = calm() || fast() ? 1 : Math.min(1, age / 0.18);
    const shake = calm() || age > 0.25 ? 0 : (1 - age / 0.25) * (i === 2 ? 2.2 : 1) * Math.sin(age * 90);
    g.save();
    const [x0, y0] = pts[0], cxp = (x0 + pts[2][0]) / 2, cyp = (y0 + pts[2][1]) / 2, sc = 1 + (1 - k) * 0.08;
    g.translate(cxp + shake, cyp); g.scale(sc, sc); g.translate(-cxp, -cyp);
    g.save(); poly(g, pts); g.clip();
    DRAW[i](g, C.shown[i]);
    if (age < 0.22 && !calm()) { g.fillStyle = `rgba(255,255,255,${0.85 * (1 - age / 0.22)})`; g.fillRect(0, 0, W, H); }   // the slam
    g.restore();
    poly(g, pts); g.strokeStyle = rgba("night_0", 1); g.lineWidth = 2.4; g.lineJoin = "miter"; g.stroke();
    g.restore();
  });
  const finish = () => { S.comic = null; onDone(); };
  const next = () => {
    if (C.step < PANELS.length) { C.shown[C.step] = S.time; C.step++; audio.sfx(C.step === 3 ? "jaws" : "page"); }
    else finish();
  };
  // it plays by itself: the next panel after PANEL_GAP, then the game after END_HOLD
  const since = S.time - C.shown[C.step - 1];
  if (C.step < PANELS.length ? since >= PANEL_GAP : since >= END_HOLD) { next(); if (!S.comic) return; }
  hit(0, 0, W, H, next, { ap: 1, id: "comic_next" });                                    // a tap jumps ahead
  // how far along the page is: a thin ink line filling up along the bottom
  const total = PANEL_GAP * (PANELS.length - 1) + END_HOLD, done = Math.min(1, ((C.step - 1) * PANEL_GAP + Math.min(since, C.step < PANELS.length ? PANEL_GAP : END_HOLD)) / total);
  g.fillStyle = rgba("folk_1", 1); g.fillRect(8, 314, 164, 2);
  g.fillStyle = rgba("night_0", 1); g.fillRect(8, 314, 164 * done, 2);
  text(g, C.step < PANELS.length ? "Tap to go faster" : "Into the woods...", 8, 298, "folk_2", { size: 6 });
  button(g, "Skip", 132, 294, 42, 16, finish, { ap: 0, id: "comic_skip", bg: "folk_1", edge: "night_0", size: 6.4 });
}
