// playtest.js: the optional playtest layer (consent, anonymous id, end-of-run survey, save/delete my data).
// OFF unless config.js says so or the URL has ?playtest=1. When off, nothing here runs and nothing is stored.
//
// Privacy rules: no names, emails, ages or free text are ever asked. The only identifier is a random 12-character
// id made in this browser. Data stays on this device (localStorage, in try/catch) until the player taps SAVE.
// The export has EXACTLY the shape analysis/schema.py accepts:
//   {format: "wolf-playtest-1", player_id, consent: true, created: "YYYY-MM-DD", runs: [...]}
import { PLAYTEST_ENABLED } from "./config.js";
import { rect, text, paragraph, line } from "./gfx.js";
import { S, W, H, button } from "./ui.js";
import { CONSENT_PLACEHOLDER, CONSENT_TITLE, CONSENT_PARAGRAPHS } from "./consent.js";

const KEY = "wolf_playtest";
export const PT = { on: false, choice: null, id: null, created: null, runs: [], survey: null, cur: null, back: "class", q: 0 };

export function initPlaytest(params) {
  PT.on = PLAYTEST_ENABLED || params.get("playtest") === "1";
  if (!PT.on) return;
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) || "null");
    if (saved && saved.choice === "joined" && saved.id) Object.assign(PT, { choice: "joined", id: saved.id, created: saved.created, runs: saved.runs || [] });
    else if (saved && saved.choice === "declined") PT.choice = "declined";
  } catch (e) { /* storage blocked: the choice is kept for this visit only */ }
}
export const joined = () => PT.on && PT.choice === "joined";

function persist() {
  try {
    if (PT.choice === null) localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, JSON.stringify(PT.choice === "joined"
      ? { choice: "joined", id: PT.id, created: PT.created, runs: PT.runs } : { choice: "declined" }));
  } catch (e) { /* ignore */ }
}

function makeId() {      // 12 random lowercase letters/digits, unbiased (bytes >= 252 are thrown away)
  const chars = "abcdefghijklmnopqrstuvwxyz0123456789";
  let id = "";
  while (id.length < 12) {
    const b = new Uint8Array(16);
    crypto.getRandomValues(b);
    for (const v of b) if (v < 252 && id.length < 12) id += chars[v % 36];
  }
  return id;
}

export function join() {
  PT.choice = "joined";
  if (!PT.id) { PT.id = makeId(); PT.created = new Date().toISOString().slice(0, 10); }
  persist();
}
export function decline() { PT.choice = "declined"; persist(); }
export function deleteAll() { PT.choice = null; PT.id = null; PT.created = null; PT.runs = []; PT.cur = null; persist(); }

// What "Save my data" writes: exactly the schema, nothing else.
export function exportObject() {
  return { format: "wolf-playtest-1", player_id: PT.id, consent: true, created: PT.created, runs: PT.runs };
}
export function saveFile() {
  const blob = new Blob([JSON.stringify(exportObject())], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `wolf-playtest-${PT.id}.json`;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// A run just ended (called from main.js): remember its log and open the survey.
export function runEnded(log) {
  if (!joined()) return false;
  PT.cur = { ...log, survey: {}, started: "r" + S.runCount };
  PT.runs.push(PT.cur);
  persist();
  PT.q = 0;
  if (!PT.survey) PT.survey = S.game.survey();
  S.screen = "survey";
  return true;
}
function answer(id, a) {
  PT.cur.survey[id] = a;
  persist();
  if (++PT.q >= PT.survey.length) S.screen = "end";
}

// ---------------------------------------------------------------------------
// screens
// ---------------------------------------------------------------------------
export function drawConsent(g) {
  rect(g, 0, 0, W, H, "night_0");
  text(g, CONSENT_TITLE, 90, 6, "wolf_eye_0", { align: "center" });
  line(g, 10, 16, 170, 16, "wolf_0");
  let y = 22;
  for (const p of CONSENT_PARAGRAPHS) y += 6 * paragraph(g, p, 10, y, 160, "light_0") + 4;
  paragraph(g, CONSENT_PLACEHOLDER, 10, y + 2, 160, "damage");
  button(g, "JOIN THE EXPERIMENT", 15, 252, 150, 20, () => { join(); S.screen = PT.back; }, { ap: 3, id: "join", edge: "wolf_eye_0" });
  button(g, "JUST PLAY", 15, 280, 150, 20, () => { decline(); S.screen = PT.back; }, { ap: 1, id: "justplay", bg: "night_1", edge: "wolf_1", hi: "night_1" });
}

export function drawSurvey(g) {
  const q = PT.survey[PT.q];
  rect(g, 0, 0, W, H, "night_0");
  text(g, "HOW WAS THE PATH?", 90, 6, "wolf_eye_0", { align: "center" });
  text(g, `QUESTION ${PT.q + 1} OF ${PT.survey.length}`, 90, 15, "light_1", { align: "center" });
  line(g, 10, 22, 170, 22, "wolf_0");
  paragraph(g, q.text, 10, 36, 160, "light_0", { maxLines: 4 });
  if (q.type === "scale") {
    for (let i = 1; i <= 5; i++) button(g, String(i), 12 + (i - 1) * 31, 100, 28, 24, () => answer(q.id, i), { ap: 1, id: "ans" + i });
    text(g, q.low, 12, 130, "light_1");
    text(g, q.high, 168, 130, "light_1", { align: "right" });
  } else {
    q.options.forEach((o, i) => button(g, o, 20, 100 + i * 28, 140, 22, () => answer(q.id, o), { ap: 1, id: "ans_" + o }));
  }
  button(g, "SKIP SURVEY", 40, 292, 100, 16, () => { S.screen = "end"; }, { ap: 0, id: "skipsurvey", bg: "night_1", edge: "wolf_1", hi: "night_1" });
}

export function drawDelete(g) {
  rect(g, 0, 0, W, H, "night_0");
  text(g, "DELETE MY DATA?", 90, 40, "damage", { align: "center", scale: 2 });
  paragraph(g, "This erases your anonymous id and every run saved on this device. It cannot be undone.", 14, 90, 152, "light_0");
  button(g, "YES, DELETE IT", 20, 160, 140, 22, () => { deleteAll(); S.screen = "title"; }, { ap: 0, id: "confirm_delete", bg: "night_1", edge: "damage", hi: "red_0" });
  button(g, "NO, KEEP IT", 20, 190, 140, 22, () => { S.screen = "title"; }, { ap: 1, id: "keep", edge: "wolf_eye_0" });
}

// extra buttons on the title screen
export function titleExtras(g) {
  if (!PT.on) return;
  if (joined()) {
    text(g, `RUNS SAVED: ${PT.runs.length}`, 90, 254, "light_1", { align: "center" });
    button(g, "SAVE MY DATA", 30, 264, 120, 16, () => saveFile(), { ap: 0, id: "save_data", bg: "night_1", edge: "wolf_eye_0", hi: "night_1" });
    button(g, "DELETE MY DATA", 30, 284, 120, 16, () => { S.screen = "delete"; }, { ap: 0, id: "delete_data", bg: "night_1", edge: "damage", hi: "night_1" });
  } else {
    button(g, "JOIN THE EXPERIMENT", 20, 264, 140, 16, () => { PT.back = "title"; S.screen = "consent"; }, { ap: 0, id: "join_later", bg: "night_1", edge: "wolf_1", hi: "night_1" });
  }
}
