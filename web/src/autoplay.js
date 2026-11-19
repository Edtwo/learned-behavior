// autoplay.js: ?autoplay=1 drives the game through the SAME tap targets a finger would use (S.hits), so it proves
// every screen is reachable by tapping. Sets window.AUTOPLAY_DONE = {won, rounds_cleared, errors, ...} when finished.
//   ?autoplay=1&runs=3&seed=100&class=bastion&until=all
import { S } from "./ui.js";
import { PT, exportObject } from "./playtest.js";

const REQUIRED = ["title", "class", "fight", "study", "intel", "path", "draft", "forge", "relic", "victory", "defeat", "settings"];

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function initAutoplay(params) {
  const seed = parseInt(params.get("seed") || "100", 10);
  S.autoplay = {
    rng: mulberry32(seed), baseSeed: seed, runs: parseInt(params.get("runs") || "3", 10),
    maxRuns: parseInt(params.get("maxruns") || "12", 10), until: params.get("until") === "all",
    cls: params.get("class"), results: [], wait: 0, steps: 0, tour: 0, finished: false,
    maxSteps: parseInt(params.get("maxsteps") || "20000", 10),
    seedFor: (n) => seed + n,
  };
}

const byId = (id) => S.hits.find((h) => h.meta.id === id);
const byKind = (kind) => S.hits.filter((h) => h.meta.kind === kind);
const pick = (arr) => arr[Math.floor(S.autoplay.rng() * arr.length)];
const tap = (h, wait = 1) => { if (h) { S.autoplay.wait = wait; h.fn(); return true; } return false; };

function finish() {
  const ap = S.autoplay;
  ap.finished = true;
  if (PT.on && PT.choice === "joined") window.PLAYTEST_EXPORT = JSON.parse(JSON.stringify(exportObject()));
  const last = ap.results[ap.results.length - 1] || {};
  window.AUTOPLAY_DONE = {
    won: !!last.won, rounds_cleared: last.rounds_cleared || 0, errors: S.errors.length, error_list: S.errors.slice(0, 5),
    runs: ap.results, screens_seen: [...S.seen].sort(), missing: REQUIRED.filter((s) => !S.seen.has(s)), steps: ap.steps,
  };
}

export function autoStep() {
  const ap = S.autoplay;
  if (!ap || ap.finished || ap.paused) return;     // ap.paused: set from the console to inspect a screen
  if (ap.wait > 0) { ap.wait--; return; }
  if (++ap.steps > ap.maxSteps) { finish(); return; }
  if (S.screen === "loading") return;

  if (S.settingsOpen) {            // a tour of the pause menu: toggle reduced motion on and off, then resume
    if (ap.tour === 1) { tap(byId("REDUCED MOTION")); ap.tour = 2; return; }
    if (ap.tour === 2) { tap(byId("REDUCED MOTION")); ap.tour = 3; return; }
    tap(byId("resume"), 2); ap.tour = 4; return;
  }
  if (S.screen === "consent") { tap(byId("join"), 3); return; }          // ?playtest=1: autoplay joins
  if (S.screen === "survey") { tap(pick(S.hits.filter((h) => h.meta.id && String(h.meta.id).startsWith("ans"))), 2); return; }   // random valid answers
  if (S.screen === "title") { tap(byId("begin"), 3); return; }
  if (S.screen === "howto") { tap(byId("howto_ok"), 3); return; }
  if (S.screen === "comic") { tap(byId("comic_go") || byId("comic_next"), 2); return; }
  if (S.screen === "class") {
    if (!S.ui.pick) {
      const ids = byKind("class");
      const want = ap.cls ? ids.find((h) => h.meta.id === ap.cls) : ids[S.runCount % ids.length];
      tap(want || pick(ids)); return;
    }
    tap(byId("setout"), 3); return;
  }
  if (S.screen === "end") {
    const s = S.end;
    if (!ap.results.length || ap.results[ap.results.length - 1].run !== S.runCount) {
      ap.results.push({ run: S.runCount, class: s.class, won: s.won, rounds_cleared: s.rounds_cleared, eyes: s.eyes });
    }
    const allSeen = REQUIRED.every((r) => S.seen.has(r));
    if (ap.results.length >= ap.maxRuns || (ap.results.length >= ap.runs && (!ap.until || allSeen))) { finish(); return; }
    tap(byId("again"), 10); return;
  }
  if (S.screen !== "run") return;

  if (S.inter.length) { S.inter[0].type === "study" ? tap(byId("study"), 15) : tap(byId("continue"), 10); return; }
  const ph = S.view.state.phase;
  if (ph === "fight") {
    if (ap.tour === 0 && S.view.state.fight.turn >= 2) { ap.tour = 1; tap(byId("gear")); return; }
    const cards = byKind("card");
    if (S.ui.sel !== null) {
      const c = cards.find((h) => h.meta.slot === S.ui.sel);
      if (c && c.meta.playable) { tap(c, 3); return; }
    }
    const rems = byKind("remedy").filter((h) => h.meta.ap > 0);           // A-042: now and then, use a remedy
    if (rems.length && S.autoplay.rng() < 0.15) { const h = pick(rems); tap(h, 1); tap(h, 1); return; }
    const playable = cards.filter((h) => h.meta.playable).sort((a, b) => b.meta.ap - a.meta.ap);
    if (playable.length) { tap(playable[0], 2); return; }
    tap(byId("end"), 12); return;
  }
  if (ph === "path") {
    const hpr = S.view.state.hp / S.view.state.max_hp;
    const opts = ["path_draft", "path_forge", "path_sanctum", "path_clearing", "path_hunt", "path_keepsake", "path_fight", "path_wolf",
      "path_elite", "path_treasure", "path_campfire", "path_peddler", "path_mystery"].map(byId).filter(Boolean);   // act mode (A-019, A-027, A-031) adds the last five
    const san = byId("path_sanctum") || byId("path_campfire");
    if (hpr < 0.5 && san) { tap(san, 4); return; }
    const rest = (h) => h.meta.id === "path_sanctum" || h.meta.id === "path_campfire";
    tap(pick(opts.filter((h) => !rest(h)).length ? opts.filter((h) => !rest(h)) : opts), 4); return;
  }
  if (ph === "campfire") {
    const hpr = S.view.state.hp / S.view.state.max_hp;
    tap((hpr < 0.6 && byId("rest")) || byId("forge") || byId("rest"), 4); return;
  }
  if (ph === "draft") {
    if (S.ui.pick === null) { tap(pick(byKind("offer")), 2); return; }
    const take = byId("take");
    if (take) { tap(take, 4); return; }
    const deck = byKind("deck");
    if (deck.length) { tap(pick(deck), 2); return; }
    tap(byId("skip"), 4); return;
  }
  if (ph === "forge") {
    if (S.ui.pick === null) { tap(pick(byKind("deck")), 2); return; }
    tap(byId("forge_it"), 4); return;
  }
  if (ph === "relic" || ph === "blessing") {
    if (S.ui.pick === null) { tap(pick(byKind("offer")), 2); return; }
    tap(byId("take"), 4); return;
  }
  if (ph === "peddler") {           // the Peddler (A-027): look at one affordable item and buy it, else leave
    if (S.ui.replace === "remove") { const d = byKind("deck"); tap(d.length ? pick(d) : byId("back"), 4); return; }
    if (S.ui.pick === null) {
      const affordable = byKind("offer").filter((h) => h.meta.ap > 0);
      if (affordable.length && S.autoplay.rng() < 0.6) { tap(pick(affordable), 2); return; }
      if (byId("remove") && S.autoplay.rng() < 0.3) { tap(byId("remove"), 2); return; }
      tap(byId("leave"), 4); return;
    }
    tap(byId("buy") || byId("leave"), 4); return;
  }
  if (ph === "mystery") {           // a ? event (A-031): a random open choice, or a random card when asked for one
    if (S.view.state.mystery.card_op) { tap(pick(byKind("deck")), 3); return; }
    tap(pick(S.hits.filter((h) => String(h.meta.id || "").startsWith("choice_"))), 4); return;
  }
  if (ph === "clearing") { tap(S.hits.find((h) => h.meta.ap > 0), 4); return; }
}
