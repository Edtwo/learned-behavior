// sprites.js: every sprite the game draws, as a programmatic placeholder built from the palette.
//
// Each sprite has an id. art/manifest.json lists every id with its size, anchors and (future) image path.
// getSprite(id) returns the hand-drawn image if the manifest says one is available ("available" list) and it
// loaded, otherwise the placeholder drawn here. So new art drops in with no code change (art/HOW_TO_REPLACE_ART.md).
import { mk, rect, px, frame, ellipse, tri, line, ascii, text, dither } from "./gfx.js";

export const manifest = { sprites: {}, anchors: {}, available: [] };
const images = new Map();       // id -> HTMLImageElement (hand-drawn art that loaded)
const cache = new Map();        // id|variant -> canvas

// Built-in defaults, used when art/manifest.json can't be fetched. The manifest overrides them.
const DEFAULT_ANCHORS = {
  wolf_origin: [42, 8],                         // top-left of the 96x96 wolf on the 180x320 canvas
  wolf_base_eyes: [[38, 42], [58, 42]],           // centres of the base eye pair inside the 96x96 sprite
  wolf_habit_eyes: [[10, 12], [86, 10], [6, 38], [90, 36], [12, 62], [84, 60], [20, 26], [76, 26]],   // pair centres
  red_origin: [2, 128],
  intent_icon: [4, 16], gaze_icon: [160, 16],
};

export async function loadManifest(url = "art/manifest.json") {
  try {
    const r = await fetch(url);
    if (r.ok) {
      const m = await r.json();
      manifest.sprites = m.sprites || {};
      manifest.anchors = { ...DEFAULT_ANCHORS, ...(m.anchors || {}) };
      manifest.available = m.available || [];
    }
  } catch (e) { /* no manifest: placeholders only */ }
  if (!Object.keys(manifest.anchors).length) manifest.anchors = { ...DEFAULT_ANCHORS };
  // Only ids listed in "available" are fetched, so a missing file never causes a 404. (?probe=1 tries them all.)
  const probe = new URLSearchParams(location.search).has("probe");
  const ids = probe ? Object.keys(manifest.sprites) : manifest.available;
  await Promise.all(ids.map((id) => new Promise((res) => {
    const def = manifest.sprites[id];
    if (!def || !def.path) return res();
    const im = new Image();
    im.onload = () => { images.set(id, im); res(); };
    im.onerror = () => res();
    im.src = def.path;
  })));
}
export const anchor = (name) => manifest.anchors[name] || DEFAULT_ANCHORS[name];

// ---------------------------------------------------------------------------
// Placeholder painters. Each takes a fresh canvas context sized to the sprite.
// ---------------------------------------------------------------------------
const L = {   // legend letters for ASCII bitmaps -> palette names
  r: "red_1", R: "red_0", p: "red_2", D: "damage", P: "poison", y: "wolf_eye_0", Y: "wolf_eye_1", b: "block",
  h: "heal", v: "pounce", w: "light_0", m: "light_1", g: "wolf_2", G: "wolf_1", d: "wolf_0", k: "night_0",
  n: "night_1", f: "forest_2", F: "forest_1", o: "folk_1", W: "folk_2", B: "folk_3", c: "folk_0",
};
const P = {};   // id -> {w, h, draw(g)}
const def = (id, w, h, draw) => { P[id] = { w, h, draw }; };

// --- wolf (96x96, layered) -------------------------------------------------
def("wolf_body", 96, 96, (g) => {
  ellipse(g, 48, 88, 42, 22, "wolf_0");
  ellipse(g, 48, 85, 38, 19, "wolf_1");
  for (let i = 0; i < 7; i++) tri(g, [10 + i * 12, 92], [16 + i * 12, 74], [22 + i * 12, 92], i % 2 ? "wolf_1" : "wolf_2");
  ellipse(g, 48, 66, 25, 16, "wolf_1");
  ellipse(g, 48, 74, 14, 12, "wolf_2");                       // chest tuft
  // ears
  tri(g, [24, 38], [17, 6], [41, 26], "wolf_0"); tri(g, [72, 38], [79, 6], [55, 26], "wolf_0");
  tri(g, [27, 33], [22, 14], [37, 26], "red_0"); tri(g, [69, 33], [74, 14], [59, 26], "red_0");
  // head
  tri(g, [24, 50], [12, 56], [26, 62], "wolf_1"); tri(g, [72, 50], [84, 56], [70, 62], "wolf_1");
  tri(g, [26, 44], [14, 44], [26, 54], "wolf_2"); tri(g, [70, 44], [82, 44], [70, 54], "wolf_2");
  ellipse(g, 48, 46, 25, 22, "wolf_1");
  ellipse(g, 30, 56, 9, 8, "wolf_2"); ellipse(g, 66, 56, 9, 8, "wolf_2");
  tri(g, [48, 24], [43, 38], [53, 38], "wolf_0");              // forehead stripe
  // brow ridge
  line(g, 28, 37, 43, 42, "wolf_0", 2); line(g, 68, 37, 53, 42, "wolf_0", 2);
  // muzzle
  ellipse(g, 48, 60, 12, 10, "wolf_2");
  rect(g, 43, 51, 10, 6, "night_0"); rect(g, 45, 52, 3, 1, "wolf_1");
  line(g, 48, 57, 48, 64, "night_0");
  line(g, 48, 64, 37, 67, "night_0"); line(g, 48, 64, 59, 67, "night_0");
  tri(g, [37, 67], [41, 67], [39, 72], "light_0"); tri(g, [55, 67], [59, 67], [57, 72], "light_0");
});
def("wolf_jaws", 96, 96, (g) => {          // phase 2, "the jaws open": drawn over the closed mouth
  ellipse(g, 48, 70, 14, 9, "night_0"); ellipse(g, 48, 73, 10, 5, "red_0");
  for (let x = 37; x <= 56; x += 5) tri(g, [x, 63], [x + 4, 63], [x + 2, 69], "light_0");
  for (let x = 40; x <= 54; x += 5) tri(g, [x, 79], [x + 4, 79], [x + 2, 74], "light_0");
  rect(g, 44, 70, 8, 3, "red_1");
});
def("wolf_gown", 96, 96, (g) => {          // round 8: Greymaw wears Grandmother's nightgown and cap
  ellipse(g, 48, 90, 38, 12, "folk_0");
  for (let x = 12; x < 86; x += 6) tri(g, [x, 96], [x + 6, 96], [x + 3, 86], "folk_0");
  rect(g, 36, 76, 24, 3, "red_1");
  ellipse(g, 48, 17, 22, 8, "folk_0"); ellipse(g, 48, 12, 14, 7, "folk_0");
  line(g, 28, 20, 68, 20, "folk_1");
  tri(g, [24, 38], [18, 20], [30, 30], "folk_0"); tri(g, [72, 38], [78, 20], [66, 30], "folk_0");
});
const eyePair = (g, x, y, hw, openH, c1, c2) => {
  for (const sx of [-1, 1]) {
    const ex = x + sx * hw;
    if (openH === 0) { rect(g, ex - 4, y, 8, 1, "wolf_0"); continue; }
    rect(g, ex - 4, y - 1, 8, openH + 1, c1);
    rect(g, ex - 1, y - 1, 3, openH + 1, c2);
    rect(g, ex, y - 1, 1, openH + 1, "night_0");
  }
};
def("wolf_eyes_open", 96, 96, (g) => eyePair(g, 48, 43, 10, 3, "wolf_eye_0", "wolf_eye_1"));
def("wolf_eyes_half", 96, 96, (g) => eyePair(g, 48, 43, 10, 1, "wolf_eye_0", "wolf_eye_1"));
def("wolf_eyes_closed", 96, 96, (g) => eyePair(g, 48, 43, 10, 0, "wolf_eye_0", "wolf_eye_1"));
// a pair of eyes in the dark (habit eyes), 9x4
const habit = (open) => (g) => {
  if (open === 0) { px(g, 1, 2, "wolf_0"); px(g, 2, 2, "wolf_0"); px(g, 6, 2, "wolf_0"); px(g, 7, 2, "wolf_0"); return; }
  const h = open === 1 ? 1 : 2;
  rect(g, 0, 1, 3, h, "wolf_eye_0"); rect(g, 6, 1, 3, h, "wolf_eye_0");
  if (open === 2) { px(g, 1, 1, "wolf_eye_1"); px(g, 7, 1, "wolf_eye_1"); }
};
def("eyes_dark_closed", 9, 4, habit(0)); def("eyes_dark_half", 9, 4, habit(1)); def("eyes_dark_open", 9, 4, habit(2));

// --- background scene 180x128 ---------------------------------------------------
def("bg_forest", 180, 128, (g) => {
  rect(g, 0, 0, 180, 128, "night_0");
  rect(g, 0, 40, 180, 90, "night_1");
  dither(g, 0, 30, 180, 12, "night_1", 0);
  let s = 7; const rnd = () => (s = (s * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
  for (let i = 0; i < 26; i++) px(g, Math.floor(rnd() * 180), Math.floor(rnd() * 40), i % 4 ? "wolf_1" : "light_1");
  ellipse(g, 150, 20, 9, 9, "light_0"); ellipse(g, 154, 18, 8, 8, "night_0"); ellipse(g, 146, 24, 3, 3, "light_0");
  const trunks = [[6, 9], [30, 6], [128, 8], [158, 10], [170, 6], [104, 5]];
  for (const [x, w] of trunks) {
    rect(g, x, 0, w, 128, "forest_0");
    rect(g, x + w - 2, 0, 2, 128, "night_0");
    line(g, x, 40, x - 9, 28, "forest_0", 2); line(g, x + w, 56, x + w + 9, 44, "forest_0", 2);
  }
  for (let x = -6; x < 190; x += 24) { ellipse(g, x, 6, 20, 12, "forest_0"); ellipse(g, x + 8, 2, 14, 9, "forest_1"); }
  dither(g, 0, 70, 180, 24, "forest_0", 1);
  ellipse(g, 90, 134, 120, 34, "forest_0");
  ellipse(g, 90, 140, 100, 28, "forest_1");
  for (let x = 4; x < 180; x += 11) tri(g, [x, 128], [x + 3, 112 + (x % 5)], [x + 6, 128], "forest_2");
  tri(g, [78, 128], [88, 106], [102, 106], "folk_3"); tri(g, [78, 128], [102, 106], [118, 128], "folk_3");   // the path
});

// --- Red (32x32), one per upbringing -------------------------------------------
const redBase = (g) => {
  rect(g, 12, 26, 3, 5, "folk_3"); rect(g, 17, 26, 3, 5, "folk_3");
  rect(g, 11, 30, 4, 2, "night_0"); rect(g, 17, 30, 4, 2, "night_0");
  tri(g, [16, 5], [4, 27], [28, 27], "red_1");
  tri(g, [16, 5], [28, 27], [17, 27], "red_0");
  rect(g, 5, 25, 22, 2, "red_0");
  ellipse(g, 16, 9, 7, 7, "red_1"); ellipse(g, 17, 10, 6, 6, "red_0");
  ellipse(g, 15, 10, 5, 5, "red_1");
  ellipse(g, 16, 11, 4, 4, "folk_1");
  px(g, 14, 11, "night_0"); px(g, 18, 11, "night_0"); px(g, 16, 14, "red_2");
  line(g, 10, 7, 13, 4, "red_2");
};
def("red_bastion", 32, 32, (g) => {
  redBase(g);
  line(g, 25, 4, 28, 24, "folk_2", 2); rect(g, 21, 3, 7, 5, "wolf_2"); rect(g, 21, 3, 7, 1, "light_0"); rect(g, 21, 7, 7, 1, "wolf_0");
});
def("red_hexweaver", 32, 32, (g) => {
  redBase(g);
  ellipse(g, 7, 22, 5, 4, "folk_2"); rect(g, 2, 19, 11, 2, "folk_0"); line(g, 3, 19, 7, 14, "folk_3"); line(g, 12, 19, 7, 14, "folk_3");
  px(g, 5, 18, "poison"); px(g, 9, 18, "heal");
});
def("red_trickster", 32, 32, (g) => {
  redBase(g);
  rect(g, 9, 17, 5, 5, "folk_1"); rect(g, 19, 20, 5, 4, "forest_2"); rect(g, 20, 14, 4, 4, "folk_0");
  frame(g, 9, 17, 5, 5, "folk_3"); frame(g, 19, 20, 5, 4, "folk_3");
  rect(g, 13, 10, 7, 2, "night_0"); px(g, 14, 10, "wolf_eye_0"); px(g, 18, 10, "wolf_eye_0");   // a half mask
});

// --- icons ------------------------------------------------------------------
const A8 = {
  status_torn: ["........", ".p....p.", ".pp..pp.", "..pppp..", "...pp...", "..pppp..", ".pp..pp.", ".p....p."],
  status_weary: [".wwwww..", "....w...", "...w....", "..wwwww.", "........", "....ww..", ".....w..", "....ww.."],
  status_fury: ["...D....", "..DD....", "..DDD...", ".DDDD...", ".DDDDD..", ".DDYDD..", "..DYD...", "...D...."],
  status_poison: ["...P....", "...P....", "..PPP...", ".PPPPP..", ".PPwPP..", ".PPPPP..", "..PPP...", "........"],
  status_startled: ["...Y....", "...Y....", "...Y....", "...Y....", "...Y....", "........", "...Y....", "...Y...."],
  icon_block: ["..bbbb..", ".bwbbbb.", ".bwbbbb.", ".bbbbbb.", ".bbbbbb.", "..bbbb..", "...bb...", "........"],
  icon_energy: ["...yy...", "..yYYy..", ".yYYYYy.", ".yYYYYy.", ".yYYYyy.", "..yyyy..", "...yy...", "........"],
  icon_heart: ["........", ".rr..rr.", "rppr.rrr", "rpprrrrr", ".rrrrrr.", "..rrrr..", "...rr...", "........"],
  icon_gear: ["...ww...", ".w.ww.w.", "..wwww..", "ww.mm.ww", "ww.mm.ww", "..wwww..", ".w.ww.w.", "...ww..."],
  icon_eye: ["........", "..yyyy..", ".yYkkYy.", "yYYkkYYy", ".yYkkYy.", "..yyyy..", "........", "........"],
};
for (const [id, rows] of Object.entries(A8)) def(id, 8, 8, (g) => ascii(g, rows, L));

def("intent_attack", 16, 16, (g) => {
  line(g, 5, 10, 13, 2, "light_0", 2); line(g, 6, 11, 14, 3, "wolf_2", 1);
  line(g, 3, 8, 8, 13, "wolf_eye_0", 2); line(g, 4, 12, 2, 14, "folk_2", 2); px(g, 1, 15, "wolf_eye_0");
});
def("intent_defend", 16, 16, (g) => {
  rect(g, 3, 2, 10, 7, "block"); tri(g, [3, 9], [13, 9], [8, 14], "block"); rect(g, 5, 3, 2, 8, "light_0");
  frame(g, 3, 2, 10, 7, "light_0");
});
def("intent_buff", 16, 16, (g) => {
  tri(g, [8, 1], [1, 9], [15, 9], "wolf_eye_0"); rect(g, 5, 9, 6, 6, "wolf_eye_0"); rect(g, 7, 3, 2, 10, "wolf_eye_1");
});
def("intent_debuff", 16, 16, (g) => {
  ellipse(g, 8, 6, 6, 5, "light_0"); rect(g, 4, 9, 8, 5, "light_0");
  rect(g, 4, 5, 3, 3, "night_0"); rect(g, 9, 5, 3, 3, "night_0"); px(g, 8, 9, "night_0");
  for (const x of [6, 8, 10]) rect(g, x, 12, 1, 3, "night_0");
});
def("intent_heal", 16, 16, (g) => {
  ellipse(g, 5, 6, 4, 4, "heal"); ellipse(g, 11, 6, 4, 4, "heal"); tri(g, [1, 8], [15, 8], [8, 15], "heal"); px(g, 4, 4, "light_0");
});
const pounceEye = (pulse) => (g) => {
  if (pulse) { ellipse(g, 8, 8, 7, 5, "wolf_0"); }
  ellipse(g, 8, 8, 7, 4, "pounce"); ellipse(g, 8, 8, 4, 3, "night_0");
  text(g, "?", 7, 6, "light_0");
  if (pulse) { px(g, 0, 8, "pounce"); px(g, 15, 8, "pounce"); px(g, 8, 2, "pounce"); px(g, 8, 14, "pounce"); }
};
def("intent_pounce", 16, 16, pounceEye(false)); def("intent_pounce_2", 16, 16, pounceEye(true));
for (let lvl = 0; lvl < 4; lvl++) {
  def(`gaze_${lvl}`, 16, 16, (g) => {
    const rim = ["wolf_0", "wolf_1", "wolf_eye_0", "wolf_eye_0"][lvl];
    ellipse(g, 8, 8, 7, 4, rim); ellipse(g, 8, 8, 6, 3, lvl === 0 ? "night_0" : "wolf_0");
    if (lvl >= 1) ellipse(g, 8, 8, 3, 2, lvl >= 2 ? "wolf_eye_0" : "wolf_1");
    if (lvl >= 3) { ellipse(g, 8, 8, 2, 1, "wolf_eye_1"); for (const [x, y] of [[0, 8], [15, 8], [4, 2], [12, 2], [4, 14], [12, 14]]) px(g, x, y, "wolf_eye_1"); }
    if (lvl >= 1) rect(g, 8, 6, 1, 5, "night_0");
  });
}
// keepsakes
def("relic_cracked_hourglass", 16, 16, (g) => {          // Grandmother's Pocket Watch
  ellipse(g, 8, 9, 6, 6, "folk_1"); ellipse(g, 8, 9, 5, 5, "folk_0"); rect(g, 7, 1, 2, 3, "folk_1");
  line(g, 8, 9, 8, 5, "night_0"); line(g, 8, 9, 11, 10, "night_0");
});
def("relic_mourning_veil", 16, 16, (g) => {              // Mother's Shawl
  tri(g, [1, 3], [15, 3], [8, 15], "red_0"); tri(g, [3, 3], [13, 3], [8, 11], "red_1"); line(g, 3, 5, 13, 5, "red_2");
});
def("relic_glass_of_lethe", 16, 16, (g) => {             // Lavender Sachet
  ellipse(g, 8, 10, 5, 5, "pounce"); rect(g, 6, 3, 4, 3, "pounce"); line(g, 4, 3, 12, 3, "folk_0"); px(g, 6, 9, "light_0");
});
def("relic_ink_of_ruin", 16, 16, (g) => {                // Mortar and Pestle
  ellipse(g, 8, 11, 6, 4, "wolf_1"); rect(g, 2, 7, 12, 4, "wolf_1"); rect(g, 2, 7, 12, 1, "wolf_2");
  line(g, 9, 7, 13, 1, "folk_2", 2);
});
def("relic_seventh_slot", 16, 16, (g) => {               // A Bigger Basket
  ellipse(g, 8, 11, 6, 4, "folk_2"); rect(g, 2, 8, 12, 3, "folk_2"); rect(g, 2, 8, 12, 1, "folk_1");
  line(g, 3, 8, 8, 2, "folk_3"); line(g, 13, 8, 8, 2, "folk_3"); px(g, 8, 8, "folk_0");
});
def("relic_unknown", 16, 16, (g) => { ellipse(g, 8, 8, 5, 5, "wolf_eye_0"); ellipse(g, 7, 7, 2, 2, "wolf_eye_1"); });
// path-choice icons
def("path_draft", 16, 16, (g) => { rect(g, 4, 1, 9, 13, "folk_0"); frame(g, 4, 1, 9, 13, "folk_2"); rect(g, 6, 4, 5, 4, "red_1"); rect(g, 6, 10, 5, 1, "wolf_1"); px(g, 12, 13, "red_1"); });
def("path_forge", 16, 16, (g) => { rect(g, 2, 5, 12, 3, "wolf_2"); tri(g, [2, 5], [2, 8], [0, 6], "wolf_2"); rect(g, 5, 8, 6, 3, "wolf_1"); rect(g, 4, 11, 8, 3, "wolf_0"); px(g, 12, 2, "wolf_eye_0"); px(g, 14, 3, "damage"); px(g, 10, 1, "wolf_eye_1"); });
def("path_sanctum", 16, 16, (g) => { rect(g, 6, 7, 4, 7, "folk_0"); rect(g, 6, 7, 1, 7, "folk_1"); ellipse(g, 8, 4, 2, 3, "wolf_eye_0"); px(g, 8, 4, "wolf_eye_1"); rect(g, 4, 14, 8, 1, "folk_2"); });
def("path_clearing", 16, 16, (g) => { line(g, 3, 14, 13, 9, "folk_2", 2); line(g, 13, 14, 3, 9, "folk_2", 2); tri(g, [8, 2], [4, 10], [12, 10], "damage"); tri(g, [8, 5], [6, 10], [10, 10], "wolf_eye_0"); });
def("path_hunt", 16, 16, (g) => { line(g, 2, 14, 13, 3, "folk_1", 2); tri(g, [13, 1], [15, 5], [10, 3], "light_0"); line(g, 3, 9, 6, 14, "folk_2", 1); px(g, 4, 3, "damage"); px(g, 6, 2, "damage"); });

// --- rivals (96x96, one per archetype; placeholders: a hooded hunter + one telling prop) ----------------------
function hunter(g, cloak, trim) {
  ellipse(g, 48, 90, 30, 10, "night_0");
  tri(g, [48, 28], [20, 92], [76, 92], cloak);
  tri(g, [48, 34], [30, 92], [66, 92], trim);
  ellipse(g, 48, 34, 13, 14, cloak);
  ellipse(g, 48, 37, 8, 9, "night_0");
  px(g, 45, 37, "light_0"); px(g, 51, 37, "light_0");
}
def("rival_gamekeeper", 96, 96, (g) => {
  hunter(g, "forest_1", "forest_0");
  for (let i = 0; i < 4; i++) rect(g, 34 + i * 7, 52 + (i % 2) * 3, 6, 8, "wolf_2");    // iron plates
  line(g, 74, 30, 74, 92, "folk_2", 2); tri(g, [74, 22], [70, 32], [78, 32], "wolf_2");    // spear
});
def("rival_hedge_witch", 96, 96, (g) => {
  hunter(g, "folk_3", "forest_0");
  ellipse(g, 72, 66, 7, 8, "poison"); ellipse(g, 72, 66, 4, 5, "forest_2"); rect(g, 71, 56, 3, 3, "folk_1");  // vial
  for (let i = 0; i < 5; i++) px(g, 30 + i * 9, 60 + (i % 2) * 4, "poison");
});
def("rival_toll_keeper", 96, 96, (g) => {
  hunter(g, "wolf_0", "night_1");
  line(g, 20, 40, 20, 92, "folk_2", 2); ellipse(g, 20, 40, 5, 6, "wolf_eye_0"); ellipse(g, 20, 40, 2, 3, "wolf_eye_1");  // lantern
  for (let i = 0; i < 3; i++) ellipse(g, 60 + i * 5, 74, 2, 2, "wolf_eye_0");        // coins
});
def("path_keepsake", 16, 16, (g) => { ellipse(g, 8, 8, 6, 6, "wolf_eye_0"); ellipse(g, 8, 8, 4, 4, "night_1"); ellipse(g, 8, 8, 2, 2, "wolf_eye_1"); });
// card art 32x24, by tag (and "ritual" for ritual cards)
const cardArt = (icon, bg) => (g) => {
  rect(g, 0, 0, 32, 24, bg);
  dither(g, 0, 14, 32, 10, "night_1", 0);
  ellipse(g, 16, 12, 12, 9, "night_1");
  const t = mk(16, 16); P[icon].draw(t.g); g.drawImage(t.c, 8, 4);
};
def("card_art_attack", 32, 24, cardArt("intent_attack", "forest_0"));
def("card_art_defend", 32, 24, cardArt("intent_defend", "night_1"));
def("card_art_heal", 32, 24, cardArt("intent_heal", "forest_0"));
def("card_art_setup", 32, 24, cardArt("status_poison_big", "forest_0"));
def("card_art_ritual", 32, 24, cardArt("gaze_3", "night_0"));
def("status_poison_big", 16, 16, (g) => { const t = mk(8, 8); P.status_poison.draw(t.g); g.drawImage(t.c, 0, 0, 8, 8, 0, 0, 16, 16); });

// ---------------------------------------------------------------------------
// Lookup
// ---------------------------------------------------------------------------
export function spriteSize(id) {
  const m = manifest.sprites[id];
  if (m && m.size) return m.size;
  const p = P[id];
  return p ? [p.w, p.h] : [0, 0];
}
export function hasSprite(id) { return images.has(id) || !!P[id]; }
export function getSprite(id) {
  if (images.has(id)) return images.get(id);
  let c = cache.get(id);
  if (c) return c;
  const p = P[id];
  if (!p) return null;
  const cv = mk(p.w, p.h);
  p.draw(cv.g);
  cache.set(id, cv.c);
  return cv.c;
}
export function ids() { return Object.keys(P); }
export function placeholderSize(id) { return P[id] ? [P[id].w, P[id].h] : null; }

const flashCache = new Map();
// A white silhouette of a sprite (hit flash).
export function getFlash(id) {
  let c = flashCache.get(id);
  if (c) return c;
  const s = getSprite(id);
  if (!s) return null;
  const w = s.width, h = s.height;
  const cv = mk(w, h);
  cv.g.drawImage(s, 0, 0);
  cv.g.globalCompositeOperation = "source-in";
  rect(cv.g, 0, 0, w, h, "light_0");
  flashCache.set(id, cv.c);
  return cv.c;
}
