// bubbles.js: speech bubbles in fights (A-039). The Wolf, the beasts and the rivals talk as they fight, and the
// friendly folk call out when they help. The lines live in engine/data/barks.json (flavour only: nothing a bubble
// says claims something the Wolf measured; the intel lines are the only place for that).
//
//   bark("attack", {chance, d})   the current foe may say a line of that kind (d = seconds from now)
//   say("folk", text, name, d)    a friend's line, above Red
//   drawBubbles(g)                called by the fight screen every frame
import { S, calm, fast } from "./ui.js";
import { text, textW, wrap, rgba, rr } from "./craft.js";

const SIZE = 6.3, LH = 7.2;
const COOLDOWN = 2.6;          // seconds a speaker stays quiet after a line (so bubbles never pile up)

// who the Red is fighting: "wolf", a beast id, or "rival_<archetype>"
export function foeKey() {
  const st = S.view && S.view.state;
  if (!st) return "wolf";
  if (st.enemy === "rival" && st.rival) return "rival_" + st.rival.archetype;
  if (st.beast) return st.beast.id;
  return "wolf";
}

function lines(kind) {
  const b = (S.content && S.content.barks) || {};
  const key = foeKey(), own = b[key] || {};
  const isWolf = key === "wolf";
  return own[kind] || (isWolf ? null : (b._beast || {})[kind]) || null;
}

const later = (d, fn) => { if (d <= 0) fn(); else S.queue.push({ at: S.time + d, fn }); };

export function say(who, str, name = null, d = 0) {
  if (!str || fast()) return;
  later(d, () => {
    S.bubbles = S.bubbles || {};
    const ttl = 1.5 + Math.min(3, str.length * 0.045);
    S.bubbles[who] = { text: str, name, t0: S.time, ttl };
  });
}

export function bark(kind, o = {}) {
  const pool = lines(kind);
  if (!pool || !pool.length) return;
  S.barkCd = S.barkCd || {};
  const now = S.time + (o.d || 0);
  if (!o.force && S.barkCd.foe && now < S.barkCd.foe) return;
  if (o.chance !== undefined && Math.random() > o.chance) return;       // display only: not game randomness
  S.barkCd.foe = now + COOLDOWN;
  S.lastBark = S.lastBark || {};
  let i = Math.floor(Math.random() * pool.length);
  if (pool.length > 1 && pool[i] === S.lastBark[kind]) i = (i + 1) % pool.length;      // never the same line twice running
  S.lastBark[kind] = pool[i];
  say("foe", pool[i], null, o.d || 0);
}

// A paper bubble with a tail pointing at the speaker. box: x, y, w; tail: [tx, ty] the point it aims at.
function bubble(g, b, x, y, w, tail) {
  const age = S.time - b.t0;
  if (age < 0) return;
  if (age > b.ttl) return true;                                         // done
  const o = { size: SIZE };
  const ls = wrap(b.text, w - 8, o).slice(0, 3);
  const h = ls.length * LH + 6 + (b.name ? 6 : 0);
  const pop = calm() ? 1 : Math.min(1, 0.6 + age / 0.12 * 0.4);
  const fade = Math.min(1, (b.ttl - age) / 0.3);
  const shown = calm() ? 1e9 : Math.floor(age * 55);                    // the words type out
  g.save();
  g.globalAlpha *= fade;
  const cx = x + w / 2, cy = y + h / 2;
  g.translate(cx, cy); g.scale(pop, pop); g.translate(-cx, -cy);
  // the tail, then the body (cream paper, ink edge)
  const bx = Math.max(x + 6, Math.min(x + w - 6, tail[0])), by = tail[1] < y ? y : y + h;
  g.fillStyle = rgba("folk_0", 0.96); g.strokeStyle = rgba("night_0", 0.95); g.lineWidth = 0.7;
  g.beginPath(); g.moveTo(bx - 4, by); g.lineTo(tail[0], tail[1]); g.lineTo(bx + 4, by); g.closePath(); g.fill(); g.stroke();
  const pts = rr(x, y, w, h, 4);
  g.beginPath(); pts.forEach(([px, py], k) => (k ? g.lineTo(px, py) : g.moveTo(px, py))); g.closePath(); g.fill(); g.stroke();
  g.beginPath(); g.moveTo(bx - 3.4, by); g.lineTo(bx + 3.4, by); g.strokeStyle = rgba("folk_0", 1); g.lineWidth = 1.2; g.stroke();   // join tail to body
  let yy = y + 3;
  if (b.name) { text(g, b.name, x + 4, yy - 0.5, "folk_2", { size: 5 }); yy += 6; }
  let left = shown;
  for (const ln of ls) {
    const part = ln.slice(0, Math.max(0, left));
    left -= ln.length + 1;
    if (part) text(g, part, x + 4, yy, "night_0", o);
    yy += LH;
  }
  g.restore();
  return false;
}

// A bubble that stays up (scenes outside fights, like Mother at the door). t0: when it appeared (it pops and types).
export function speech(g, str, x, y, w, tail, t0, name = null) {
  bubble(g, { text: str, name, t0, ttl: 1e9 }, x, y, w, tail);
}

export function drawBubbles(g, foeAt, redAt) {
  if (!S.bubbles) return;
  for (const who of Object.keys(S.bubbles)) {
    const b = S.bubbles[who];
    const w = Math.min(86, Math.max(40, textW(b.text, { size: SIZE }) + 10));
    const done = who === "foe"
      ? bubble(g, b, 4, 50, w, foeAt)                                    // beside the foe's head, under the intent tag
      : bubble(g, b, 6, 124, Math.max(w, b.name ? textW(b.name, { size: 5 }) + 10 : 0), redAt);   // above Red
    if (done) delete S.bubbles[who];
  }
}
