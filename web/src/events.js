// events.js: turns engine events (from the Python view) into log text and visual feedback.
// This is display only: no rule is computed here. Wording mirrors sim/play_cli.py render_event.
import { S, float, logLine, burst, wobble, fast, calm } from "./ui.js";
import { audio } from "./audio.js";
import { anchor } from "./sprites.js";

const sn = (k) => (S.content.status_names[k] || k);
const cardName = (id) => (S.content.cards[id] ? S.content.cards[id].name : id);

export function wolfCenter() { const o = anchor("wolf_origin"); return [o[0] + 48, o[1] + 52]; }
export function redCenter() { const o = anchor("red_origin"); return [o[0] + 16, o[1] + 10]; }

// Who we are fighting: the Wolf, or (in a Hunt) one of the rivals.
const rivalNow = () => S.view && S.view.state && S.view.state.enemy === "rival" && S.view.state.rival;
// Tracked from the event stream (events arrive in order; a rival's last blows come in the same batch as the next
// view, after state.enemy has already switched back): rival_intro sets it, rival_result clears it.
let foeName = null;
const Foe = () => foeName || (rivalNow() ? rivalNow().name : "The Wolf");
const foe = () => foeName || (rivalNow() ? rivalNow().name : "the Wolf");

export function eventText(e) {
  const t = e.type;
  switch (t) {
    case "play": return `You play ${e.card}.`;
    case "damage": {
      const b = e.blocked ? ` (${e.blocked} blocked)` : "";
      return e.target === "mnemos" ? `${Foe()} takes ${e.hp_lost} damage${b}.` : `You take ${e.hp_lost} damage${b}.`;
    }
    case "mnemos_acts": return `${Foe()} uses ${e.intent}.`;
    case "kairos":
      if (e.hit) return `The Pounce: ${e.counter}. Predicted! It knew you would ${e.actual}.`;
      return `The Pounce misses${e.auto_miss ? " (" + (S.content.relics.glass_of_lethe?.name || "keepsake") + ")" : ""}. It expected you to ${e.prediction}, you chose ${e.actual}. The Wolf is Startled!`;
    case "phase_change": return `The jaws open. "...all the better to eat you with."`;
    case "prepared": return (e.habits || []).map((h) => `The Wolf remembers: "${h}"`).join("\n");
    case "enrage": return `The Wolf is starving: ${sn("might")} ${e.might}.`;
    case "venom": return `${sn("venom")}: ${e.who === "player" ? "you lose" : foe() + " loses"} ${e.amount} HP.`;
    case "thorns": return `${cardName("thornwall")} strikes back for ${e.hp_lost}.`;
    case "heal": return `You heal ${e.amount}.`;
    case "status": return `${e.target === "mnemos" ? Foe() + " gains" : "You suffer"} ${sn(e.status)} ${e.amount}.`;
    case "reveal": return `${cardName("feint")}: the Wolf expects you to ${e.prediction}.`;
    case "help": return `${e.name}: ${e.line}`;
    case "forget": return `The Wolf loses your scent: it forgets your last ${e.turns} turns.`;
    case "kairos_reset": return "The Wolf can't find your scent: no Pounce for a while.";
    case "fight_over":
      if (foeName || rivalNow()) return null;        // the rival_result event tells this one
      return { win: "The Wolf limps back into the trees... for now.", loss: "The Wolf remembers you.",
               timeout: "The fight drags on forever. (Turn limit reached: counts as a loss.)" }[e.result];
    case "rival_intro": foeName = e.name; return `${e.display} steps out of the trees. ${e.taunt}`;   // taunts: true facts (Ledger)
    case "rival_result": foeName = null; return e.text;
    case "rest": return e.healed ? `You catch your breath and recover ${e.healed} HP.` : null;
    case "sanctum": return `You rest in the Sanctum and heal ${e.healed}.`;
    case "forge": return `Forged: ${e.card}.`;
    case "draft": return e.skipped ? "You skip the draft (+5 max HP, bigger draft next time)." : `Drafted ${cardName(e.picked)}.`;
    case "relic": {
      if (e.picked === undefined && e.relic) return `${e.relic}: ${e.block} Block.`;
      const nm = e.picked && S.content.relics[e.picked] ? S.content.relics[e.picked].name : null;
      return `Keepsake: ${nm || "skipped"}.${e.healed ? ` You rest and heal ${e.healed}.` : ""}`;
    }
    case "block": return null;
    case "visit": return `You spend the evening with ${e.name}. ${(e.lines || []).join(" ")}`;
    default: return null;
  }
}

// Run fn a little later (so a whole turn of events plays out in order instead of all at once).
const later = (d, fn) => { if (d <= 0) fn(); else S.queue.push({ at: S.time + d, fn }); };
const anim = (who, type, d) => later(d, () => { S.anim[who] = { type, t0: S.time }; });

export function handleEvents(events) {
  const [wx, wy] = wolfCenter(), [rx, ry] = redCenter();
  S.notes = [];
  let intelItem = null;
  let study = null;
  let d = 0;                                   // seconds from now at which the current event is shown
  const step = (n) => { if (!fast() && !calm()) d += n; };
  for (const e of events) {
    const txt = eventText(e);
    const inFight = ["play", "damage", "mnemos_acts", "kairos", "phase_change", "prepared", "enrage", "venom", "thorns",
                     "heal", "status", "reveal", "help", "forget", "kairos_reset"].includes(e.type);
    if (txt && (inFight || ["sanctum", "forge", "draft", "relic", "visit"].includes(e.type))) { const dd = d; later(dd, () => logLine(txt)); }
    switch (e.type) {
      case "mnemos_acts": step(0.3); if (e.cat === "attack" || /claw|maul|frenzy|swipe|bite|gnaw/i.test(e.intent || "")) anim("wolf", "lunge", d); step(0.16); break;
      case "damage":
        if (e.target === "mnemos") {
          if (e.hp_lost) { float(wx, wy - 4, "-" + e.hp_lost, "damage", 40, d); anim("wolf", "hurt", d); burst(wx, wy, "wolf_2", 7, d); }
          else if (e.blocked) float(wx, wy - 4, "blocked", "block", 40, d);
          if (e.hp_lost) later(d, () => { S.flash.wolf = 4; });
          audio.sfx(e.hp_lost >= 15 ? "bighit" : e.hp_lost ? "hit" : "block", d);
          if (e.hp_lost >= 15) later(d, () => wobble(1));
        } else {
          if (e.hp_lost) { float(rx + 4, ry - 6, "-" + e.hp_lost, "damage", 40, d); later(d, () => { S.flash.red = 4; }); anim("red", "hit", d); burst(rx, ry + 4, "red_2", 6, d); }
          if (e.blocked) float(rx + 16, ry + 8, "-" + e.blocked, "block", 40, d);
          audio.sfx(e.hp_lost >= 10 ? "bighit" : e.hp_lost ? "hurt" : "block", d);
          if (e.hp_lost >= 10) later(d, () => wobble(1));
          if (!e.hp_lost && e.blocked) anim("red", "block", d);
        }
        step(0.14);
        break;
      case "play": break;                                           // the card flies from the hand (screens.js)
      case "heal": float(rx + 4, ry - 6, "+" + e.amount, "heal", 40, d); anim("red", "heal", d); burst(rx, ry + 6, "heal", 8, d, 0.6); audio.sfx("heal", d); break;
      case "block": float(rx + 4, ry - 6, "+" + e.amount, "block", 40, d); anim("red", "block", d); audio.sfx("block", d); break;
      case "venom":
        if (e.who === "player") { float(rx + 4, ry - 6, "-" + e.amount, "poison", 40, d); later(d, () => { S.flash.red = 4; }); anim("red", "hit", d); }
        else { float(wx, wy - 4, "-" + e.amount, "poison", 40, d); burst(wx, wy, "poison", 6, d, 0.6); }
        audio.sfx("poison", d); step(0.12);
        break;
      case "thorns": float(wx, wy - 4, "-" + e.hp_lost, "damage", 40, d); audio.sfx("hit", d); break;
      case "status": {
        const lbl = `+${e.amount} ${sn(e.status)}`;
        if (e.target === "mnemos") float(wx, wy + 12, lbl, "wolf_eye_0", 44, d + 0.08); else float(rx + 14, ry + 12, lbl, "wolf_eye_0", 44, d + 0.08);
        audio.sfx("status", d);
        break;
      }
      case "kairos":
        if (e.hit) { later(d, () => { S.stamp = { t0: S.time, text: "PREDICTED", color: "wolf_eye_0", ttl: 2.3, hit: true }; wobble(1.4); }); anim("wolf", "lunge", d); audio.sfx("pounce_hit", d); audio.sfx("predicted", d + 0.12); }
        else { later(d, () => { S.stamp = { t0: S.time, text: "Startled!", color: "pounce", ttl: 1.8, hit: false }; }); anim("wolf", "stagger", d); audio.sfx("pounce_miss", d); burst(wx, wy - 10, "pounce", 10, d); }
        step(0.3);
        break;
      case "phase_change":
        later(d, () => { S.banner = { t0: S.time, text: "The Jaws Open", sub: "\u201c\u2026all the better to eat you with.\u201d", ttl: 3 }; wobble(1.2); });
        audio.sfx("jaws", d);
        break;
      case "enrage": float(wx, wy + 12, "starving", "damage", 44, d); break;
      case "fight_over": if (txt) S.notes.push(txt); break;
      case "rest": if (txt) S.notes.push(txt); break;
      case "study": study = e; break;
      case "intel":
        if (study) S.inter.push({ type: "study", turns: study.turns_studied || 0, t0: null });
        intelItem = { type: "intel", e, prepared: [], t0: null };
        S.inter.push(intelItem);
        break;
      case "prepared": if (intelItem) intelItem.prepared.push(...(e.habits || [])); break;
      default: break;
    }
  }
  if (study && !intelItem) S.inter.push({ type: "study", turns: study.turns_studied || 0, t0: null });
}
