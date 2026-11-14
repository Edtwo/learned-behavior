// POST /api/delete  {player_id}: removes everything this anonymous player sent ("Delete my data").
// The id is a random 12-character code only that player's browser knows, so nobody else can guess it.
const ID = /^[a-z0-9]{8,32}$/;

module.exports = async (req, res) => {
  if (req.method !== "POST") return res.status(405).json({ ok: false, error: "POST only" });
  try {
    let d = req.body;
    if (typeof d === "string") d = JSON.parse(d);
    const id = d && d.player_id;
    if (!ID.test(String(id))) return res.status(400).json({ ok: false, error: "bad player_id" });
    const url = process.env.KV_REST_API_URL || process.env.UPSTASH_REDIS_REST_URL;
    const token = process.env.KV_REST_API_TOKEN || process.env.UPSTASH_REDIS_REST_TOKEN;
    if (!url || !token) return res.status(503).json({ ok: false, error: "storage not connected" });
    const r = await fetch(url.replace(/\/$/, "") + "/pipeline", {
      method: "POST",
      headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" },
      body: JSON.stringify([["DEL", "pt:" + id], ["SREM", "pt:players", id]]),
    });
    return res.status(r.ok ? 200 : 502).json({ ok: r.ok });
  } catch (e) {
    return res.status(400).json({ ok: false, error: "bad request" });
  }
};
