// playtest.js: the optional playtest layer (consent, anonymous id, end-of-run survey, save/delete my data).
// OFF unless config.js says so or the URL has ?playtest=1. When off, nothing here runs and nothing is stored.
//
// Privacy rules: no names, emails, ages or free text are ever asked. The only identifier is a random 12-character
// id made in this browser. When joined, each finished run is SENT (api/submit.js) once its survey is answered or
// skipped; unsent runs are retried on the next visit. A copy stays on this device (localStorage, in try/catch).
// The export has EXACTLY the shape analysis/schema.py accepts:
//   {format: "wolf-playtest-1", player_id, consent: true, created: "YYYY-MM-DD", runs: [...]}
import { PLAYTEST_ENABLED, SUBMIT_URL, DELETE_URL } from "./config.js";
import { text, paragraph, seam, blit, LH } from "./craft.js";
import { getSprite } from "./sprites.js";
import { S, button, PANEL } from "./ui.js";
import { CONSENT_PLACEHOLDER, CONSENT_TITLE, CONSENT_PARAGRAPHS } from "./consent.js";

const KEY = "wolf_playtest";
export const PT = { on: false, choice: null, id: null, created: null, runs: [], sent: [], survey: null, cur: null, back: "class", q: 0 };
const KEEP_LOCAL = 25;          // newest runs kept on the device (localStorage is small); everything sent stays sent

export function initPlaytest(params) {
  PT.on = params.get("playtest") === "1" || (PLAYTEST_ENABLED && params.get("playtest") !== "0");
  if (!PT.on) return;
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) || "null");
    if (saved && saved.choice === "joined" && saved.id) Object.assign(PT, { choice: "joined", id: saved.id, created: saved.created, runs: saved.runs || [], sent: saved.sent || [] });
    else if (saved && saved.choice === "declined") PT.choice = "declined";
  } catch (e) { /* storage blocked: the choice is kept for this visit only */ }
  if (joined()) flushUnsent();
}
export const joined = () => PT.on && PT.choice === "joined";

function persist() {
  try {
    if (PT.choice === null) localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, JSON.stringify(PT.choice === "joined"
      ? { choice: "joined", id: PT.id, created: PT.created, runs: PT.runs.slice(-KEEP_LOCAL), sent: PT.sent }
      : { choice: "declined" }));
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
export function deleteAll() {
  if (PT.id) post(DELETE_URL, { player_id: PT.id });          // also remove what was already sent
  PT.choice = null; PT.id = null; PT.created = null; PT.runs = []; PT.sent = []; PT.cur = null; persist();
}

// ---- sending ----
async function post(url, body) {
  try {
    const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    return r.ok;
  } catch (e) { return false; }      // offline / not hosted: try again next visit
}
export async function submitRun(run) {
  if (!joined() || !run || PT.sent.includes(run.started)) return;
  const ok = await post(SUBMIT_URL, { format: "wolf-playtest-1", player_id: PT.id, consent: true, created: PT.created, runs: [run] });
  if (ok && !PT.sent.includes(run.started)) { PT.sent.push(run.started); persist(); }
}
function flushUnsent() { for (const r of PT.runs) if (!PT.sent.includes(r.started)) submitRun(r); }
export const sentCount = () => PT.sent.length;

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
  PT.cur = { ...log, survey: {}, started: "r" + (PT.sent.length + PT.runs.filter((r) => !PT.sent.includes(r.started)).length + 1) };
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
  if (++PT.q >= PT.survey.length) { S.screen = "end"; submitRun(PT.cur); }
}

// ---------------------------------------------------------------------------
// screens
// ---------------------------------------------------------------------------
function head(g, title, sub) {
  blit(g, getSprite("scene_page"), 0, 0);
  text(g, title, 90, 5, "wolf_eye_0", { align: "center", font: "title", size: 11.5, maxW: 160 });
  if (sub) text(g, sub, 90, 18.4, "light_1", { align: "center", size: 6.2 });
  seam(g, 14, 27.4, 166, 27.4, "wolf_1", { len: 2.2, gap: 1.5, width: 0.42 });
}
const QUIET = () => ({ bg: PANEL(), edge: "wolf_1" });

export function drawConsent(g) {
  head(g, CONSENT_TITLE.charAt(0) + CONSENT_TITLE.slice(1).toLowerCase());
  let y = 33;
  const o = { size: 6.4, lineHeight: 7.1 };
  for (const p of CONSENT_PARAGRAPHS) y += 7.1 * paragraph(g, p, 11, y, 158, "light_0", o) + 4;
  if (CONSENT_PLACEHOLDER) paragraph(g, CONSENT_PLACEHOLDER, 11, y + 2, 158, "damage", o);
  button(g, "Join the experiment", 15, 252, 150, 20, () => { join(); S.screen = PT.back; }, { ap: 3, id: "join", edge: "wolf_eye_0" });
  button(g, "Just play", 15, 280, 150, 20, () => { decline(); S.screen = PT.back; }, { ap: 1, id: "justplay", ...QUIET() });
}

export function drawSurvey(g) {
  const q = PT.survey[PT.q];
  head(g, "How Was the Path?", `question ${PT.q + 1} of ${PT.survey.length}`);
  paragraph(g, q.text, 11, 40, 158, "light_0", { maxLines: 6 });
  if (q.type === "scale") {
    for (let i = 1; i <= 5; i++) button(g, String(i), 12 + (i - 1) * 31, 104, 28, 24, () => answer(q.id, i), { ap: 1, id: "ans" + i, size: 9 });
    text(g, q.low, 12, 132, "light_1", { size: 6.2 });
    text(g, q.high, 168, 132, "light_1", { align: "right", size: 6.2 });
  } else {
    q.options.forEach((o, i) => button(g, o, 20, 104 + i * 27, 140, 22, () => answer(q.id, o), { ap: 1, id: "ans_" + o }));
  }
  button(g, "Skip survey", 40, 292, 100, 16, () => { S.screen = "end"; submitRun(PT.cur); }, { ap: 0, id: "skipsurvey", ...QUIET() });
}

export function drawDelete(g) {
  head(g, "Delete My Data?");
  paragraph(g, "This erases your anonymous code, every run on this device, and every run already sent. It cannot be undone.", 14, 60, 152, "light_0");
  button(g, "Yes, delete it", 20, 160, 140, 22, () => { deleteAll(); S.screen = "title"; }, { ap: 0, id: "confirm_delete", bg: PANEL(), edge: "damage" });
  button(g, "No, keep it", 20, 190, 140, 22, () => { S.screen = "title"; }, { ap: 1, id: "keep", edge: "wolf_eye_0" });
}

// extra buttons on the title screen
export function titleExtras(g) {
  if (!PT.on) return;
  if (joined()) {
    text(g, `runs sent: ${sentCount()}`, 90, 264, "light_1", { align: "center", size: 6, outline: true });
    button(g, "Save my data", 30, 273, 120, 15, () => saveFile(), { ap: 0, id: "save_data", bg: PANEL(), edge: "wolf_eye_0" });
    button(g, "Delete my data", 30, 291, 120, 15, () => { S.screen = "delete"; }, { ap: 0, id: "delete_data", bg: PANEL(), edge: "damage" });
  } else {
    button(g, "Join the experiment", 20, 270, 140, 16, () => { PT.back = "title"; S.screen = "consent"; }, { ap: 0, id: "join_later", ...QUIET() });
  }
}
void LH;
