// POST /api/submit  (a Vercel serverless function, Node, no dependencies)
//
// Receives ONE finished run from a player who tapped "Join the experiment", as an export with exactly one run:
//   {format: "wolf-playtest-1", player_id, consent: true, created: "YYYY-MM-DD", runs: [run]}
// and appends it to an Upstash Redis store (free tier; connect it in Vercel > Storage, which sets the env vars):
//   RPUSH pt:<player_id> <the export as JSON>      SADD pt:players <player_id>
// Only light checks happen here; analysis/fetch_playtests.py re-checks EVERYTHING with analysis/schema.py
// before anything reaches data/human/. Nothing here can identify a player: there is no name, no IP stored.
const MAX_BYTES = 900000;
const EXPORT_KEYS = ["format", "player_id", "consent", "created", "runs"];
const RUN_KEYS = new Set(["version", "class", "seed", "tier", "condition", "npcs", "over", "summary", "turn_log",
  "path_log", "fight_log", "npc_log", "survey", "started"]);
const ID = /^[a-z0-9]{8,32}$/;
const DATE = /^\d{4}-\d{2}-\d{2}$/;

function problem(d) {
  if (!d || typeof d !== "object" || Array.isArray(d)) return "not a JSON object";
  for (const k of Object.keys(d)) if (!EXPORT_KEYS.includes(k)) return "unexpected key " + k;
  if (d.format !== "wolf-playtest-1") return "bad format";
  if (d.consent !== true) return "no consent";
  if (!ID.test(String(d.player_id))) return "bad player_id";
  if (!DATE.test(String(d.created))) return "bad created";
  if (!Array.isArray(d.runs) || d.runs.length !== 1) return "send exactly one run";
  const r = d.runs[0];
  if (!r || typeof r !== "object") return "bad run";
  for (const k of Object.keys(r)) if (!RUN_KEYS.has(k)) return "unexpected run key " + k;
  if (!["adaptive", "frozen"].includes(r.condition)) return "bad condition";
  if (!Array.isArray(r.turn_log) || !Array.isArray(r.fight_log)) return "missing logs";
  return null;
}

async function redis(commands) {
  const url = process.env.KV_REST_API_URL || process.env.UPSTASH_REDIS_REST_URL;
  const token = process.env.KV_REST_API_TOKEN || process.env.UPSTASH_REDIS_REST_TOKEN;
  if (!url || !token) throw Object.assign(new Error("storage not connected"), { status: 503 });
  const r = await fetch(url.replace(/\/$/, "") + "/pipeline", {
    method: "POST",
    headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" },
    body: JSON.stringify(commands),
  });
  if (!r.ok) throw Object.assign(new Error("storage error " + r.status), { status: 502 });
  return r.json();
}

module.exports = async (req, res) => {
  if (req.method !== "POST") return res.status(405).json({ ok: false, error: "POST only" });
  try {
    let d = req.body;
    if (typeof d === "string") d = JSON.parse(d);
    const raw = JSON.stringify(d);
    if (raw.length > MAX_BYTES) return res.status(413).json({ ok: false, error: "too large" });
    const err = problem(d);
    if (err) return res.status(400).json({ ok: false, error: err });
    await redis([["RPUSH", "pt:" + d.player_id, raw], ["SADD", "pt:players", d.player_id]]);
    return res.status(200).json({ ok: true });
  } catch (e) {
    return res.status(e.status || 400).json({ ok: false, error: e.message || "bad request" });
  }
};
module.exports.problem = problem;
