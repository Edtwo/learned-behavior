// trail.js: the forest map between fights. A tall paper forest that scrolls upward toward the Wolf; every stop is
// a node on a stitched trail and Red walks to the one you choose.
//
// The map is drawn from a small graph: { nodes, edges, here }. Today the engine offers one row of stops between two
// Wolf fights, so graphOf() builds the graph from that. When the engine sends a real branching map (state.map, see
// prompts/opus_roguelike_map.md) graphOf() returns it as it is and nothing else here needs to change.
import {
  cached, blit, paper, felt, stitch, knot, cross, hatch, glow, fabric, vignette, text, paragraph, trace,
  rr, ell, smooth, zig, mix, rgba, rng, clamp01, easeOut, easeInOut, backOut, onRescale,
} from "./craft.js";
import { drawSprite, hasSprite, silhouette } from "./sprites.js";
import { S, W, H, hit, button, panel, bar, icon, isPressed, calm, fast } from "./ui.js";
import { eyePair } from "./art/patterns/wolf.js";
import { thicket } from "./art/patterns/garden.js";
import { audio } from "./audio.js";
import { drawPixelRed } from "./pixelred.js";
import { pixelMapReady, drawMapTile, drawMapIcon, hasMapIcon, drawMapPine, drawMapCottage } from "./pixelmap.js";
import { pixelBox, drawPixelText } from "./pixelui.js";

const ROW = 75;                 // world units between two rows of the map
const HERE_Y = 236;             // where the node Red stands on sits on the screen
const TILE = 150;               // the forest floor is cached in tiles this tall
const X0 = 34, X1 = 146;        // nodes stay between these, the big trees stand outside them

const STOPS = {
  draft: ["path_draft", "Draft", "Add a new card to your basket."],
  forge: ["path_forge", "Forge", "Upgrade one of your cards."],
  sanctum: ["path_sanctum", "Sanctum", "Rest by the candle and heal."],
  clearing: ["path_clearing_lantern", "A Clearing", "Spend the evening with a friend."],
  hunt: ["path_hunt", "The Hunt", "A rival hunter. Win: a Draft."],
  keepsake: ["path_keepsake", "Keepsake", "Something left for you on the path."],
  relic: ["path_keepsake", "Keepsake", "Something left for you on the path."],
  fight: ["intent_attack", "A Fight", "Something smaller than the Wolf."],
  // Act mode (A-019). Placeholder icons reuse existing sprites until the art pass draws their own (AUTONOMOUS_PROGRESS.md).
  elite: ["path_elite", "Elite", "A fearsome beast. Win: a card and a keepsake."],
  treasure: ["path_treasure", "A Chest", "A keepsake waits here."],
  campfire: ["path_campfire", "Campfire", "Rest (heal 30%) or forge a card."],
  peddler: ["path_peddler", "The Peddler", "Spend thread: cards, keepsakes, or remove a card."],   // A-027
  mystery: ["path_mystery", "A Mystery", "Something strange waits here. Usually a meeting; sometimes a beast, a chest or the Peddler."],   // A-031
  wolf: ["path_wolf", "The Wolf", "The Wolf stalks you here. You may walk around it. Win: a card and a keepsake."],
};
const ORDER = ["draft", "forge", "sanctum", "clearing", "hunt"];

// ---------------------------------------------------------------------------------------------------------------
// The graph
// ---------------------------------------------------------------------------------------------------------------
const wolfX = (r, n) => (r <= 0 || r >= n ? 90 : 90 + 26 * Math.sin(r * 2.1 + 0.5));
function rowXs(m, row) {
  if (m === 1) return [90 + 20 * Math.sin(row * 1.7)];
  const span = Math.min(X1 - X0, (m - 1) * 34), out = [];
  for (let k = 0; k < m; k++) out.push(90 - span / 2 + (span * k) / (m - 1));
  return out;
}

function graphOf(st, findAct) {
  if (st.map && st.map.nodes) return fromEngine(st.map, findAct);
  const n = st.rounds || S.content.rounds || 8, R = st.round, log = S.trailLog || {};
  const nodes = [], edges = [], id = (r) => "w" + r;
  nodes.push({ id: id(0), row: 0, x: 90, kind: "start", state: R === 0 ? "here" : "done" });
  for (let r = 1; r <= n; r++) nodes.push({ id: id(r), row: 2 * r, x: wolfX(r, n), kind: "wolf", round: r, state: r < R ? "done" : r === R ? "here" : r === R + 1 ? "next" : "future" });
  edges.push([id(0), id(1), R >= 1 ? "walked" : "faint"]);
  for (let r = 1; r < n; r++) {
    const row = 2 * r + 1;
    if (r < R) {                                        // a stretch already walked: the one stop she chose
      const k = log[r];
      if (k && STOPS[k]) {
        nodes.push({ id: "s" + r, row, x: 90 + 30 * Math.sin(r * 4.3 + 1), kind: k, state: "done" });
        edges.push([id(r), "s" + r, "walked"], ["s" + r, id(r + 1), "walked"]);
      } else edges.push([id(r), id(r + 1), "walked"]);
    } else if (r === R) {                               // the choice in front of her
      const keys = ORDER.filter((k) => k === "forge" || findAct((q) => q.type === "path" && q.choice === k));
      const xs = rowXs(keys.length, row);
      keys.forEach((k, i) => {
        const act = findAct((q) => q.type === "path" && q.choice === k);
        nodes.push({ id: "c" + k, row, x: xs[i], dy: keys.length > 2 ? (i % 2 ? -8 : 6) : 0, kind: k, state: act ? "open" : "locked", act, order: i });
        edges.push([id(r), "c" + k, act ? "open" : "faint"], ["c" + k, id(r + 1), "faint"]);
      });
    } else edges.push([id(r), id(r + 1), "faint"]);     // not known yet
  }
  return { nodes, edges, here: id(R), rows: 2 * n, rounds: n };
}
// A real map from the engine: nodes {id,row,col,cols,kind,round,state}, edges [[from,to]], here, legal {type:"map",node}.
function fromEngine(m, findAct) {
  const per = {};
  for (const q of m.nodes) (per[q.row] = per[q.row] || []).push(q);
  const nodes = [];
  for (const row of Object.keys(per)) {
    const list = per[row].sort((a, b) => (a.col || 0) - (b.col || 0)), xs = rowXs(list.length, +row);
    list.forEach((q, i) => {
      const act = findAct((a) => a.type === "map" && a.node === q.id);
      nodes.push({ ...q, x: xs[i], dy: list.length > 2 ? (i % 2 ? -7 : 5) : 0, act, order: i, state: q.id === m.here ? "here" : act ? "open" : q.state || "future" });
    });
  }
  const st = Object.fromEntries(nodes.map((q) => [q.id, q.state]));
  const edges = m.edges.map(([a, b]) => [a, b, st[a] === "done" && (st[b] === "done" || st[b] === "here") ? "walked" : st[a] === "here" && st[b] === "open" ? "open" : "faint"]);
  return { nodes, edges, here: m.here, rows: Math.max(...nodes.map((q) => q.row)), rounds: m.rounds || 8 };
}

// ---------------------------------------------------------------------------------------------------------------
// The forest floor (cached tiles) and the trees
// ---------------------------------------------------------------------------------------------------------------
const floorCol = (d) => mix(mix("forest_0", "night_0", 0.72), "night_0", 0.5 * clamp01(d));      // near black: the garden is the color
const leafCol = (d, v) => mix(v ? "forest_2" : "forest_1", "night_1", 0.12 + 0.6 * clamp01(d));

function pine(g, x, y, h, c, seed) {
  const r = rng(seed);
  paper(g, [[x - h * 0.05, y], [x - h * 0.04, y - h * 0.3], [x + h * 0.04, y - h * 0.3], [x + h * 0.05, y]], mix("folk_3", "night_0", 0.45), { lift: 0.4, blur: 1, jitter: 0.06, tone: 0.2 });
  for (let i = 2; i >= 0; i--) {
    const top = y - h + i * h * 0.22, hw = h * (0.17 + i * 0.085) * (0.9 + r() * 0.2), bot = top + h * 0.4;
    paper(g, [[x + (r() - 0.5) * 1.2, top], [x + hw, bot], [x + hw * 0.3, bot - 1.2], [x - hw * 0.3, bot - 1.2], [x - hw, bot]], mix(c, "night_0", i * 0.07), { lift: 0.7, blur: 1.6, tone: 0.16, jitter: 0.16, seed: seed + i });
  }
  hatch(g, [[x - h * 0.1, y - h * 0.45, x - h * 0.02, y - h * 0.5], [x + h * 0.04, y - h * 0.24, x + h * 0.13, y - h * 0.29]], mix(c, "light_1", 0.25), 0.36);
}
function leafy(g, x, y, h, c, seed) {
  const r = rng(seed);
  paper(g, [[x - h * 0.06, y], [x - h * 0.04, y - h * 0.5], [x + h * 0.04, y - h * 0.5], [x + h * 0.07, y]], mix("folk_3", "night_0", 0.35), { lift: 0.4, blur: 1, jitter: 0.08, tone: 0.2 });
  for (let i = 0; i < 3; i++) felt(g, ell(x + (i - 1) * h * 0.2, y - h * (0.62 + (i === 1 ? 0.16 : 0) + r() * 0.05), h * 0.26, h * 0.22), mix(c, "night_0", i === 1 ? 0 : 0.1), { lift: 0.7, blur: 1.6, tone: 0.14, seed: seed + i });
  const k = []; for (let i = 0; i < 5; i++) k.push([x + (r() - 0.5) * h * 0.6, y - h * (0.55 + r() * 0.3)]);
  for (const [kx, ky] of k) knot(g, kx, ky, 0.5, mix(c, "light_1", 0.3));
}
function dead(g, x, y, h, c) {
  paper(g, [[x - h * 0.06, y], [x - h * 0.03, y - h * 0.7], [x - h * 0.2, y - h * 0.95], [x - h * 0.16, y - h * 0.98], [x, y - h * 0.78], [x + h * 0.03, y - h], [x + h * 0.07, y - h], [x + h * 0.05, y - h * 0.66], [x + h * 0.24, y - h * 0.84], [x + h * 0.26, y - h * 0.8], [x + h * 0.06, y - h * 0.52], [x + h * 0.07, y]], c, { lift: 0.6, blur: 1.4, tone: 0.2, jitter: 0.1 });
}
function tree(g, x, y, h, d, seed) {
  const r = rng(seed)();
  if (d > 0.62 && r < 0.3) dead(g, x, y, h, mix("wolf_0", "night_0", 0.35));
  else if (d < 0.4 && r < 0.45) leafy(g, x, y, h * 0.8, leafCol(d, r < 0.2), seed);
  else pine(g, x, y, h, leafCol(d, r > 0.7), seed);
}

// one tile of forest floor: world y from -(i+1)*TILE (its top) to -i*TILE. total = height of the whole map.
function tile(i, total) {
  return cached(`trail|tile|${i}|${total}`, W, TILE, 16, (g) => {
    const r = rng(900 + i * 17), d0 = (i * TILE) / total, d1 = ((i + 1) * TILE) / total;
    fabric(g, 0, 0, W, TILE, floorCol(d0), "felt");
    // the garden: thick with roses toward the edges, a scatter of leaves in the open middle
    thicket(g, -8, -4, W + 16, TILE + 8, { seed: 400 + i, keep: (x) => Math.max(0.13, 1 - Math.min(x, W - x) / 34), leaves: 2.6, roses: 0.36, extras: 0.16, canes: 6, kinds: d0 > 0.6 ? ["blood", "dusk", "white", "blood", "dusk"] : d0 > 0.3 ? ["red", "white", "dusk", "blood", "pink"] : undefined });
    // small things on the ground: tufts, stones, mushrooms, ferns
    const tuft = [];
    for (let k = 0; k < 70; k++) { const x = r() * W, y = r() * TILE; tuft.push([x, y, x + (r() - 0.5) * 1.6, y - 1.6 - r() * 2]); }
    hatch(g, tuft, mix("forest_2", "night_0", 0.2 + d0 * 0.5), 0.36);
    for (let k = 0; k < 7; k++) {
      const x = 8 + r() * 164, y = 8 + r() * (TILE - 16), kind = r();
      if (kind < 0.35) paper(g, ell(x, y, 2 + r() * 2, 1.4 + r()), mix("wolf_1", "night_0", 0.3 + d0 * 0.3), { lift: 0.4, blur: 0.8, tone: 0.25, jitter: 0.2 });
      else if (kind < 0.6) { hatch(g, [[x, y, x, y - 2.2]], "folk_0", 0.5); paper(g, [[x - 1.7, y - 2], [x, y - 3.8], [x + 1.7, y - 2]], d0 > 0.5 ? "light_1" : "folk_1", { lift: 0.3, blur: 0.6, jitter: 0.08 }); }
      else if (kind < 0.85) for (let f = -2; f <= 2; f++) hatch(g, [[x, y, x + f * 1.5, y - 3.4 + Math.abs(f) * 0.7]], leafCol(d0, true), 0.5);
      else if (d0 < 0.45) { knot(g, x, y, 0.7, "light_0"); knot(g, x + 2.4, y + 1, 0.6, "light_1"); }
      else paper(g, rr(x - 2, y - 1.4, 4.4, 2.6, 1), mix("folk_3", "night_0", 0.4), { lift: 0.4, blur: 0.8, jitter: 0.1, tone: 0.2 });
    }
    for (let k = 0; k < 9; k++) {                       // low bushes in the open middle
      const x = 26 + r() * 128, y = 6 + r() * (TILE - 12), w = 4 + r() * 4;
      felt(g, smooth([[x - w, y], [x - w * 0.5, y - w * 0.8], [x + w * 0.2, y - w], [x + w, y - w * 0.3], [x + w * 0.8, y + 0.6]]), leafCol(d0 + 0.1, k % 2), { lift: 0.5, blur: 1.2, tone: 0.16 });
      if (d0 < 0.6 && k % 3 === 0) for (let b = 0; b < 3; b++) knot(g, x - w * 0.5 + b * w * 0.5, y - w * 0.4 - (b % 2), 0.45, "red_0");
    }
    // the standing forest: thick at the edges, the middle stays open for the trail
    const trees = [];
    for (let k = 0; k < 26; k++) {
      const side = r() < 0.5, deep = r();
      const x = side ? -6 + deep * deep * 34 : W + 6 - deep * deep * 34, y = r() * TILE;
      trees.push([x, y, 15 + r() * 13, 950 + i * 31 + k]);
    }
    trees.sort((a, b) => a[1] - b[1]);
    for (const [x, y, h, seed] of trees) tree(g, x, y, h, d0 + (1 - y / TILE) * (d1 - d0), seed);
  });
}
// a pine that sways (drawn live from a cached cut-out); tone 0..3 = how deep in the forest
function swayPine(tone, v) {
  return cached(`trail|sway|${tone}|${v}`, 22, 34, 6, (g) => pine(g, 11, 34, 30 + v * 2, leafCol(tone / 3, v === 1), 40 + tone * 7 + v));
}
const cottage = (lit) => cached("trail|cottage|" + lit, 34, 28, 6, (g) => {
  paper(g, [[5, 28], [5, 13], [29, 13], [29, 28]], "folk_3", { lift: 0.8, blur: 1.6, tone: 0.2 });
  paper(g, [[1, 14.4], [17, 2], [33, 14.4]], "night_0", { lift: 0.6, blur: 1.4 });
  stitch(g, [[2.6, 14], [17, 3.4], [31.4, 14]], { color: "wolf_1", closed: false, len: 1.3, gap: 1, width: 0.36 });
  paper(g, rr(22, 3, 3.4, 8, 0.4), "night_0", { lift: 0.3, blur: 0.8 });
  const c = lit ? "wolf_eye_0" : "light_0";
  glow(g, 11.5, 20, 8, c, lit ? 0.55 : 0.3); paper(g, rr(8.6, 17, 6, 6.4, 0.8), c, { shadow: false, jitter: 0.06 });
  hatch(g, [[11.6, 17, 11.6, 23.4], [8.6, 20.2, 14.6, 20.2]], "folk_3", 0.45);
  paper(g, rr(19, 18, 6, 10, 0.8), "night_1", { shadow: false, jitter: 0.06 }); knot(g, 23.4, 23.4, 0.45, "folk_1");
});

let wolfShadow = {};
onRescale(() => { wolfShadow = {}; });
function wolfSil(stage) {
  if (!wolfShadow[stage]) {
    const ids = ["wolf_body_" + stage, "wolf_head_" + stage];
    wolfShadow[stage] = silhouette(ids.every(hasSprite) ? ids : ["wolf_body", "wolf_head"], mix("night_0", "night_1", 0.12), 0.75);
  }
  return wolfShadow[stage];
}

// ---------------------------------------------------------------------------------------------------------------
// Drawing
// ---------------------------------------------------------------------------------------------------------------
function along(pts, t) {            // a point a fraction t of the way along a list of points
  let total = 0; const len = [];
  for (let i = 1; i < pts.length; i++) { const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); len.push(l); total += l; }
  let want = clamp01(t) * total;
  for (let i = 0; i < len.length; i++) { if (want <= len[i] || i === len.length - 1) { const f = len[i] ? want / len[i] : 0; return [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f]; } want -= len[i]; }
  return pts[pts.length - 1];
}
function curve(a, b, seed) {
  const r = rng(seed), mx = (a.x + b.x) / 2, my = (a.sy + b.sy) / 2, bend = (r() - 0.5) * 16;
  return smooth([[a.x, a.sy], [mx + bend, my + (r() - 0.5) * 6], [b.x, b.sy]], false, 10);
}
function redToken(g, cls, x, y, hop = 0, flip = false) {
  const id = hasSprite("red_" + cls) ? "red_" + cls : "red_bastion", s = 0.56;
  g.save(); g.globalAlpha *= 0.4; g.fillStyle = "#000"; g.beginPath(); g.ellipse(x, y + 0.6, 5.4 - hop * 0.2, 1.7, 0, 0, 6.3); g.fill(); g.restore();
  g.save(); g.translate(x, y - hop); if (flip) g.scale(-1, 1); g.rotate(hop ? Math.sin(S.time * 17) * 0.08 : 0);
  if (!drawPixelRed(g, cls, hop ? "idle2" : "idle1", -16 * s, -31 * s, s)) drawSprite(g, id, -16 * s, -31 * s, { s });
  g.restore();
}
function nodeDisc(g, x, y, r, c, edge) {
  if (pixelMapReady()) { pixelBox(g, x - r, y - r, r * 2, r * 2, c, mix(c, "light_1", 0.25), mix(c, "night_0", 0.5), edge); return; }
  blit(g, cached(`trail|disc|${r}|${c}|${edge}`, r * 2, r * 2, 4, (q) => felt(q, ell(r, r, r, r), c, { lift: 0.9, blur: 1.8, tone: 0.1, stitch: edge, inset: 1.2, st: { len: 1.2, gap: 1, width: 0.36 } })), x - r, y - r);
}
function signpost(g, str, x, y, dim) {
  const tw = Math.max(16, str.length * 2.9 + 6);
  if (pixelMapReady()) {                                // a pixel label under the stop
    pixelBox(g, x - tw / 2, y, tw, 9, dim ? mix("folk_2", "night_0", 0.4) : "folk_0", dim ? null : "light_0", dim ? null : "folk_1");
    text(g, str, x, y + 0.6, dim ? "night_0" : "folk_3", { align: "center", size: 5.6, maxW: tw - 5 });
    return;
  }
  blit(g, cached(`trail|sign|${str}|${dim ? 1 : 0}`, tw, 9, 3, (q) => {
    paper(q, [[0, 0.6], [tw - 2.6, 0], [tw, 4.2], [tw - 2.4, 8.2], [0.4, 7.8]], dim ? mix("folk_2", "night_0", 0.4) : "folk_0", { lift: 0.5, blur: 1, tone: 0.14, jitter: 0.1 });
    text(q, str, (tw - 2) / 2, 0.4, dim ? "night_0" : "folk_3", { align: "center", size: 5.6, maxW: tw - 5 });
  }), x - tw / 2, y);
}

export function drawTrail(g, st, deps) {
  const { findAct, ambient, wolfStage, pathName } = deps;
  const G = graphOf(st, findAct), still = calm() || fast(), t = S.time;
  const by = Object.fromEntries(G.nodes.map((q) => [q.id, q]));
  const here = by[G.here] || G.nodes[0];
  const total = (G.rows + 2) * ROW, depth = (wy) => clamp01(-wy / total);

  // entering the screen: the page scrolls up from where she came, the routes are sewn in, the stops pop up
  const key = st.round + "|" + G.here;
  if (!S.trail || S.trail.key !== key) S.trail = { key, t0: t, sel: null, walk: null };
  const T = S.trail, age = still ? 99 : t - T.t0;
  const pan = (1 - easeInOut(age / 1.25)) * ROW * 1.5;
  // look ahead (act mode shows the whole act, like Slay the Spire): drag down / scroll up to see the rows toward the
  // Wolf. S.ui.scroll counts DOWN from maxLook as the player drags down, so look = maxLook - scroll (0 = at Red).
  const topRow = Math.max(...G.nodes.map((q) => q.row));
  const maxLook = Math.max(0, (topRow - here.row) * ROW - (HERE_Y - 80));
  if (T.lookKey !== key) { T.lookKey = key; S.ui.scroll = maxLook; }
  S.scrollable = maxLook > 0; S.ui.maxScroll = maxLook;
  const look = maxLook - Math.max(0, Math.min(maxLook, S.ui.scroll));
  const cam = -here.row * ROW - HERE_Y + pan - look;
  for (const q of G.nodes) { q.wy = -q.row * ROW + (q.dy || 0); q.sy = q.wy - cam; }
  const sew = clamp01((age - 0.75) / 0.8);

  // 1. the forest floor, far tiles first so near trees overlap far ground
  const i0 = Math.floor(-(cam + H + 20) / TILE), i1 = Math.floor(-(cam - 20) / TILE);
  const px = pixelMapReady();
  for (let i = i1; i >= i0; i--) {
    if (px) drawMapTile(g, Math.floor(clamp01((i * TILE) / total) * 4), 0, Math.round(-(i + 1) * TILE - cam));
    else blit(g, tile(i, total), 0, -(i + 1) * TILE - cam);
  }

  // 2. the trails
  const lines = G.edges.map(([a, b, kind], i) => ({ a: by[a], b: by[b], kind, pts: by[a] && by[b] ? curve(by[a], by[b], 77 + i * 13 + by[a].row * 5) : null })).filter((e) => e.pts && Math.max(e.a.sy, e.b.sy) > -30 && Math.min(e.a.sy, e.b.sy) < H + 30);
  for (const e of lines) e.sel = T.sel && (e.b.id === T.sel || e.a.id === T.sel);
  g.save(); g.lineCap = "round"; g.lineJoin = "round";
  for (const e of (px ? [] : lines)) {
    if (e.kind === "faint" && !e.sel && e.a.state !== "future" && e.b.state === "next" && !still && sew < 1) continue;
    g.globalAlpha = e.kind === "faint" ? 0.22 : 0.5;
    g.strokeStyle = rgba(mix("folk_3", "night_0", 0.3), 1); g.lineWidth = e.kind === "walked" ? 4.2 : 3.4;
    if (e.kind === "open" && sew < 1) continue;
    trace(g, e.pts, false); g.stroke();
  }
  g.restore();
  for (const e of lines) {
    const walked = e.kind === "walked", open = e.kind === "open";
    const color = walked ? "red_1" : e.sel ? "wolf_eye_1" : open ? "folk_1" : mix("folk_2", "night_0", 0.45);
    if (px) {                                           // a dotted pixel trail: 2 x 2 steps every 4 units
      if (e.kind === "faint" && !e.sel) g.globalAlpha = 0.45;
      const len = e.pts.reduce((s, p, k) => (k ? s + Math.hypot(p[0] - e.pts[k - 1][0], p[1] - e.pts[k - 1][1]) : 0), 0);
      const n = Math.max(2, Math.floor(len / 4)), upto = open ? Math.floor(n * sew) : n;
      for (let k = 0; k <= upto; k++) {
        const [x, y] = along(e.pts, k / n);
        g.fillStyle = rgba("night_0", 0.8); g.fillRect(Math.round(x) - 1, Math.round(y), 3, 2);
        g.fillStyle = rgba(color, 1); g.fillRect(Math.round(x) - 1, Math.round(y) - 1, walked || e.sel ? 3 : 2, 2);
      }
      g.globalAlpha = 1;
      continue;
    }
    stitch(g, e.pts, { color, closed: false, len: walked ? 2.4 : 2, gap: walked ? 1.2 : 1.6, width: walked || e.sel ? 0.62 : 0.46, progress: open ? sew : 1, flat: !walked && !open && !e.sel });
  }

  // 3. eyes in the dark: the deeper she is and the more the Wolf has learned, the more of them
  const eyes = Math.min(9, (S.eyesShown || 0) + Math.floor(st.round / 2)), re = rng(500 + st.round);
  for (let i = 0; i < eyes; i++) {
    const left = re() < 0.5, ex = left ? 6 + re() * 22 : 152 + re() * 22, ey = 40 + re() * 150 + pan * 0.9, ph = re() * 9;
    const cyc = (t * 0.23 + ph) % 3, open = still ? 1 : cyc < 0.1 ? 0.1 : cyc > 2.2 ? clamp01((3 - cyc) * 3) * clamp01((cyc - 2.2) * 6) : 1;
    eyePair(g, ex, ey, open, 1, 0.75);
  }

  // 4. nodes, far to near
  const nodes = G.nodes.filter((q) => q.sy > -70 && q.sy < H + 40).sort((a, b) => a.sy - b.sy);
  const walking = T.walk;
  for (const q of nodes) {
    const x = q.x, y = q.sy;
    if (q.kind === "start") { if (px) drawMapCottage(g, Math.round(x - 17), Math.round(y - 22)); else blit(g, cottage(false), x - 17, y - 22); continue; }
    if (q.kind === "wolf") { drawWolfNode(g, q, x, y, G, st, wolfStage, still, t); continue; }
    const [ic, name] = STOPS[q.kind] || STOPS.fight, open = q.state === "open", sel = T.sel === q.id;
    const pop = q.state === "done" || still ? 1 : backOut((age - 1.2 - (q.order || 0) * 0.09) / 0.32);
    if (pop <= 0) continue;
    const bob = still || !open ? 0 : Math.sin(t * 2 + (q.order || 0) * 1.3) * 0.9, r = sel ? 12 : 10.5;
    if (!walking && q.state !== "done") {
      const hh = hit(x - 15, y - 15, 30, 34, () => tapNode(q), { ap: !q.act ? 0 : q.kind === "sanctum" ? 1.2 : 1, id: q.act ? "path_" + q.kind : "path_" + q.kind + "_off", sfx: "click" });
      q.press = isPressed(hh) ? 0.8 : 0;
    }
    g.save();
    g.translate(x, y + bob + (q.press || 0)); g.scale(pop, pop);
    if (q.state === "done") g.globalAlpha *= 0.85; else if (!open) g.globalAlpha *= 0.5; else if (T.sel && !sel) g.globalAlpha *= 0.72;
    if (open && !still) glow(g, 0, 0, r + 6 + Math.sin(t * 3 + (q.order || 0)) * 1.4, sel ? "wolf_eye_1" : "light_1", sel ? 0.42 : 0.16);
    nodeDisc(g, 0, 0, r, q.state === "done" ? mix("forest_0", "night_0", 0.4) : "night_0", sel ? "wolf_eye_1" : q.state === "done" ? "red_1" : "folk_2");
    if (!(px && hasMapIcon(q.kind) && drawMapIcon(g, q.kind, -8, -8))) icon(g, ic, -8, -8);
    if (q.state === "done") cross(g, 7.4, -7, 2, "red_1");
    if (sel && px) {                                    // pixel corner brackets that pulse in and out
      const o = Math.round(r + 2 + (still ? 0 : Math.round((Math.sin(t * 5) + 1))));
      g.fillStyle = rgba("wolf_eye_1", 1);
      for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { g.fillRect(sx * o - (sx > 0 ? 3 : 0), sy * o - (sy > 0 ? 1 : 0), 4, 1); g.fillRect(sx * o - (sx > 0 ? 1 : 0), sy * o - (sy > 0 ? 3 : 0), 1, 4); }
    } else if (sel && !still) stitch(g, ell(0, 0, r + 2.6, r + 2.6, t * 0.6), { color: "wolf_eye_1", len: 1.6, gap: 1.8, width: 0.5 });
    if (q.state !== "done") signpost(g, name, 0, r + 1.6, !open);
    g.restore();
  }

  // 5. Red: waiting at her node, or walking the trail she chose
  if (walking) {
    const p = clamp01((t - walking.t0) / walking.dur), [x, y] = along(walking.pts, easeInOut(p));
    redToken(g, st.class, x, y - 2, Math.abs(Math.sin(p * Math.PI * walking.steps)) * 3.2, walking.pts[walking.pts.length - 1][0] < walking.pts[0][0]);
    if (p >= 1) { const a = walking.act; T.walk = null; T.sel = null; S.act(a); }
  } else {
    const arrive = still ? 1 : easeOut(age / 1.1), sx = here.x, sy = here.sy - 2 + (1 - arrive) * 16;
    redToken(g, st.class, sx + (here.kind === "wolf" ? 13 : 0), sy + (here.kind === "wolf" ? 5 : 3), still ? 0 : arrive < 1 ? Math.abs(Math.sin(age * 9)) * 2.4 : Math.max(0, Math.sin(t * 2.4)) * 0.7);
  }

  // 6. the near forest: swaying pines at the sides, drifting things, the dark closing in
  const rs = rng(71 + here.row), tone = Math.min(3, Math.floor(depth(here.wy) * 4));
  const front = [];
  for (let i = 0; i < 10; i++) { const left = i % 2 === 0; front.push([left ? -4 + rs() * 16 : 168 + rs() * 16, 40 + rs() * 250, rs() < 0.5 ? 0 : 1, rs() * 6, 0.9 + rs() * 0.5]); }
  front.sort((a, b) => a[1] - b[1]);
  for (const [x, y, v, ph, sc] of front) {
    const yy = y + pan * 1.5;
    if (yy < -10 || yy > H + 40) continue;
    g.save(); g.translate(x, yy); g.rotate(still ? 0 : 0.03 * Math.sin(t * 0.9 + ph) + 0.012 * Math.sin(t * 2.3 + ph)); g.scale(sc, sc);
    if (px) drawMapPine(g, tone, v, -11, -34); else blit(g, swayPine(tone, v), -11, -34);
    g.restore();
  }
  if (ambient) ambient(g, Math.min(4, tone + 1), 30, 210);
  if (!still) {                                         // a crow crosses now and then
    const c = (t + 3) % 13;
    if (c < 3.2) { const bx = -12 + c * 64, byy = 52 + Math.sin(c * 2.2) * 9, f = Math.sin(t * 15) * 1.6; hatch(g, [[bx - 3, byy - f, bx, byy], [bx, byy, bx + 3, byy - f]], "night_0", 0.8); }
  }
  vignette(g, 0, 0, W, H, 0.5 + depth(here.wy) * 0.3);
  const top = g.createLinearGradient(0, 0, 0, 44);
  top.addColorStop(0, rgba("night_0", 0.92)); top.addColorStop(0.55, rgba("night_0", 0.6)); top.addColorStop(1, rgba("night_0", 0));
  g.fillStyle = top; g.fillRect(0, 0, W, 44);
  if (px) drawPixelText(g, "The Path", 90, 3, 13, { top: "wolf_eye_1", bottom: "wolf_eye_0", outline: "night_0", shadow: "red_0" });
  else text(g, "The Path", 90, 4, "wolf_eye_0", { align: "center", font: "title", size: 11.5, maxW: 150, shadow: true });
  const head = st.act ? `${st.act_name}  ·  act ${st.act} of ${st.acts}` : `after ${pathName(st.round)}  ·  next: ${pathName(st.round + 1)}`;
  // the night (A-032): a text label until the darkening sky; beasts and elites grow stronger as it deepens
  if (st.night) text(g, `${st.night.name}  ·  night ${st.night.value}` + (st.night.next_at !== null ? ` / ${st.night.next_at}` : ""), 90, 25.4, st.night.stage >= 2 ? "wolf_eye_0" : "light_1", { align: "center", size: 5.6, maxW: 150 });
  text(g, head, 90, 17.6, "light_1", { align: "center", size: 6.2, maxW: 150 });
  if (maxLook > 0 && look < 4 && !walking) text(g, "drag down to look ahead toward the Wolf", 90, 33, "wolf_2", { align: "center", size: 5.2, maxW: 160 });

  drawPanel(g, st, by, walking);
}

function drawWolfNode(g, q, x, y, G, st, wolfStage, still, t) {
  const last = q.round === G.rounds;
  if (q.state === "done" || q.state === "here") {          // beaten: he has slunk off, only the mark is left
    nodeDisc(g, x, y, 8, mix("forest_0", "night_0", 0.45), "red_1");
    cross(g, x, y, 3.4, "red_1");
    return;
  }
  const next = q.state === "next", stage = wolfStage(q.round, G.rounds), sc = (next ? 0.5 : 0.36) * [0.84, 0.86, 0.96, 1.06][stage];
  g.save(); if (!next) g.globalAlpha *= 0.6;
  if (last) blit(g, cottage(true), x - 17, y - 34);
  else {
    // he waits among the trees: a shape darker than the dark, two eyes
    const w = 96 * sc, breathe = still ? 1 : 1 + 0.02 * Math.sin(t * 1.6);
    g.save(); g.translate(x, y - 2); g.scale(1, breathe);
    blit(g, wolfSil(stage), -w / 2, -w * 0.94, { w, h: w });
    g.restore();
    const blink = still ? 1 : ((t * 0.31 + q.round) % 1) < 0.035 ? 0.1 : 1, ey = y - 2 - (96 - 43.6) * sc * 0.98;
    for (const dx of [-10, 10]) { glow(g, x + dx * sc, ey, 5.5 * sc * 2, "wolf_eye_0", 0.5 * blink); if (blink > 0.5) g.fillStyle = rgba("wolf_eye_1", 1), g.beginPath(), g.ellipse(x + dx * sc, ey, 3.2 * sc, 1.7 * sc, dx < 0 ? 0.25 : -0.25, 0, 6.3), g.fill(); }
    for (const [dx, v] of [[-w * 0.42, 0], [w * 0.4, 1], [-w * 0.2, 1]]) blit(g, swayPine(Math.min(3, stage), v), x + dx - 9, y - 24, { w: 18, h: 28 });
  }
  if (q.act && !S.trail.walk) hit(x - 16, y - 30, 32, 44, () => tapNode(q), { ap: 1, id: "path_wolf", sfx: "click" });      // a real map: the Wolf is a node you walk to
  if (next && !still) glow(g, x, y + 3, 13 + Math.sin(t * 3) * 1.6, "wolf_eye_0", 0.3);
  nodeDisc(g, x, y + 3, 7, "night_0", next ? "wolf_eye_0" : "wolf_0");
  drawSprite(g, "icon_eye", x - 5, y - 2, { s: 1.25 });
  g.restore();
}

function tapNode(q) {
  const T = S.trail;
  if (!q.act) { T.sel = T.sel === q.id ? null : q.id; return; }
  if (fast()) { T.sel = null; S.act(q.act); return; }
  if (T.sel === q.id) go(q); else { T.sel = q.id; T.selT = S.time; }
}
function go(q) {
  const T = S.trail, hereY = HERE_Y;
  if (calm()) { T.sel = null; S.act(q.act); return; }
  const pts = smooth([[q.fromX ?? 90, hereY], [(q.fromX ?? 90) * 0.5 + q.x * 0.5, (hereY + q.sy) / 2 + 3], [q.x, q.sy]], false, 10);
  T.walk = { act: q.act, t0: S.time, dur: 0.95, steps: 5, pts };
  for (let i = 0; i < 5; i++) audio.sfx("step", 0.08 + i * 0.18);
}

function drawPanel(g, st, by, walking) {
  const T = S.trail, q = T.sel ? by[T.sel] : null, y0 = 256;
  panel(g, 6, y0, 168, 60);
  bar(g, 30, y0 + 4, 120, 9.4, st.hp, st.max_hp, st.hp / st.max_hp < 0.3 ? "damage" : "red_1", `Red  ${st.hp} / ${st.max_hp}`);
  if (q) {
    q.fromX = (by[Object.keys(by).find((k) => by[k].state === "here")] || { x: 90 }).x;
    let [ic, name, desc] = STOPS[q.kind] || STOPS.fight;
    if (q.kind === "hunt" && st.hunt) desc = `${st.hunt.display}${st.hunt.new ? "" : ` (met ${st.hunt.encounters}×)`}. Win: a Draft.`;
    if (q.kind === "wolf" && q.boss) [name, desc] = ["The Wolf", `The end of ${st.act_name || "the act"}. Beat it to go on: a rare card and a boss keepsake.`];
    if (!q.act) desc = q.kind === "forge" ? "Everything is already sharpened." : "You cannot reach this from here.";
    icon(g, ic, 11, y0 + 18);
    text(g, name, 30, y0 + 16, q.act ? "wolf_eye_1" : "wolf_2", { size: 8 });
    paragraph(g, desc, 30, y0 + 26, 86, "light_0", { maxLines: 3, size: 6, lineHeight: 6.6 });
    if (q.act) button(g, "Go", 122, y0 + 22, 46, 18, () => go(q), { ap: 3, id: "go", edge: "wolf_eye_0", sfx: "page", disabled: !!walking });
    text(g, "tap another stop to compare", 90, y0 + 48.6, "wolf_2", { align: "center", size: 5.4 });
  } else {
    text(g, walking ? "..." : "Choose one stop before the Wolf finds you again", 90, y0 + 16, "light_0", { align: "center", size: 6.2, maxW: 158 });
    let y = y0 + 25;
    if (S.notes[0]) { paragraph(g, S.notes[0], 12, y, 156, "light_1", { maxLines: 1, size: 5.8, lineHeight: 6.4 }); y += 7; }
    paragraph(g, `Your basket (${st.deck.length}): ` + st.deck.map((c) => c.name).join(", "), 12, y, 156, "light_0", { maxLines: st.relics.length ? 2 : 3, size: 5.6, lineHeight: 6.1 });
    // stacking keepsakes (A-022): one name per keepsake with its count (art: icons with a number badge)
    const keeps = st.keepsakes || st.relics.map((r) => ({ id: r, name: S.content.relics[r] ? S.content.relics[r].name : r, count: 1 }));
    if (keeps.length) text(g, "Keepsakes: " + keeps.map((k) => k.name + (k.count > 1 ? ` ×${k.count}` : "")).join(", "), 12, y0 + 50, "wolf_eye_0", { size: 5.6, maxW: 156 });
  }
}
