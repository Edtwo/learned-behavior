// events.js: turns engine events (from the Python view) into log text and visual feedback.
// This is display only: no rule is computed here. Wording mirrors sim/play_cli.py render_event.
import { S, float, logLine } from "./ui.js";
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
      if (e.hit) return `THE POUNCE: ${String(e.counter).toUpperCase()}. PREDICTED! It knew you would ${e.actual}.`;
      return `The Pounce misses${e.auto_miss ? " (" + (S.content.relics.glass_of_lethe?.name || "keepsake") + ")" : ""}. It expected you to ${e.prediction}, you chose ${e.actual}. The Wolf is Startled!`;
    case "phase_change": return `THE JAWS OPEN. "...all the better to eat you with."`;
    case "prepared": return (e.habits || []).map((h) => `The Wolf remembers: "${h}"`).join("\n");
    case "enrage": return `The Wolf is starving: ${sn("might")} ${e.might}.`;
    case "venom": return `${sn("venom")}: ${e.who === "player" ? "you lose" : foe() + " loses"} ${e.amount} HP.`;
    case "thorns": return `${cardName("thornwall")} strikes back for ${e.hp_lost}.`;
    case "heal": return `You heal ${e.amount}.`;
    case "status": return `${e.target === "mnemos" ? Foe() + " gains" : "You suffer"} ${sn(e.status)} ${e.amount}.`;
    case "reveal": return `${cardName("feint")}: the Wolf expects you to ${String(e.prediction).toUpperCase()}.`;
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

const reduced = () => S.settings.reduced;
const shake = (n) => { if (!reduced()) S.shake = Math.max(S.shake, n); };

export function handleEvents(events) {
  const [wx, wy] = wolfCenter(), [rx, ry] = redCenter();
  S.notes = [];
  let intelItem = null;
  let study = null;
  for (const e of events) {
    const txt = eventText(e);
    const inFight = ["play", "damage", "mnemos_acts", "kairos", "phase_change", "prepared", "enrage", "venom", "thorns",
                     "heal", "status", "reveal", "help", "forget", "kairos_reset"].includes(e.type);
    if (txt && (inFight || ["sanctum", "forge", "draft", "relic", "visit"].includes(e.type))) logLine(txt);
    switch (e.type) {
      case "damage":
        if (e.target === "mnemos") {
          if (e.hp_lost) float(wx, wy - 4, "-" + e.hp_lost, "damage");
          else if (e.blocked) float(wx, wy - 4, "BLOCKED", "block");
          if (e.hp_lost) S.flash.wolf = 3;
          if (e.hp_lost >= 15) shake(7);
        } else {
          if (e.hp_lost) { float(rx, ry - 6, "-" + e.hp_lost, "damage"); S.flash.red = 3; }
          if (e.blocked) float(rx + 10, ry + 6, "-" + e.blocked, "block");
          if (e.hp_lost >= 10) shake(7);
        }
        break;
      case "heal": float(rx, ry - 6, "+" + e.amount, "heal"); break;
      case "block": float(rx, ry - 6, "+" + e.amount, "block"); break;
      case "venom":
        if (e.who === "player") { float(rx, ry - 6, "-" + e.amount, "poison"); S.flash.red = 3; }
        else float(wx, wy - 4, "-" + e.amount, "poison");
        break;
      case "thorns": float(wx, wy - 4, "-" + e.hp_lost, "damage"); break;
      case "status": {
        const lbl = `+${e.amount} ${sn(e.status)}`.toUpperCase();
        if (e.target === "mnemos") float(wx, wy + 8, lbl, "wolf_eye_1"); else float(rx, ry + 8, lbl, "wolf_eye_1");
        break;
      }
      case "kairos":
        if (e.hit) { S.stamp = { t0: S.t, text: "PREDICTED", color: "wolf_eye_0", ttl: 70 }; shake(9); }
        else S.stamp = { t0: S.t, text: "STARTLED!", color: "pounce", ttl: 55 };
        break;
      case "phase_change":
        S.banner = { t0: S.t, text: "THE JAWS OPEN.", sub: "...all the better to eat you with.", ttl: 90 };
        shake(8);
        break;
      case "enrage": float(wx, wy + 8, "STARVING", "damage"); break;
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
