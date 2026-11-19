// events.js: turns engine events (from the Python view) into log text and visual feedback.
// This is display only: no rule is computed here. Wording mirrors sim/play_cli.py render_event.
import { S, float, logLine, burst, wobble, fast, calm } from "./ui.js";
import { audio } from "./audio.js";
import { anchor } from "./sprites.js";
import { bark, say } from "./bubbles.js";

const sn = (k) => (S.content.status_names[k] || k);
const cardName = (id) => (S.content.cards[id] ? S.content.cards[id].name : id);

export function wolfCenter() { const o = anchor("wolf_origin"); return [o[0] + 48, o[1] + 52]; }
export function redCenter() { const o = anchor("red_origin"); return [o[0] + 16, o[1] + 10]; }

// Who we are fighting: the Wolf, or (in a Hunt) one of the rivals.
const rivalNow = () => S.view && S.view.state && S.view.state.enemy === "rival" && S.view.state.rival;
// Tracked from the event stream (events arrive in order; a rival's last blows come in the same batch as the next
// view, after state.enemy has already switched back): rival_intro sets it, rival_result clears it.
let foeName = null;
const beastNow = () => S.view && S.view.state && S.view.state.beast && S.view.state.beast.name;
const theBeast = (cap) => { const n = beastNow(); return /^the /i.test(n) ? (cap ? n : "t" + n.slice(1)) : (cap ? "The " : "the ") + n; };
const Foe = () => foeName || (rivalNow() ? rivalNow().name : beastNow() ? theBeast(true) : "The Wolf");
const foe = () => foeName || (rivalNow() ? rivalNow().name : beastNow() ? theBeast(false) : "the Wolf");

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
      if (e.forced && !e.hit) return `The Pounce: a plain bite. It guessed right, but your hand left you no other choice.`;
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
    case "reshuffle": return "You gather the used cards back into your basket.";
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
    case "thread": return `${e.gained >= 0 ? "+" : ""}${e.gained} thread (you have ${e.thread}).`;               // A-026
    case "buy": return `You buy ${e.item === "card" ? cardName(e.id) : (S.content.relics[e.id] || {}).name || e.id} for ${e.price} thread.`;
    case "remove": return `The Peddler takes ${e.name} off your hands (${e.price} thread).`;
    case "mystery_result": return e.text;
    case "remedy": return `You drink the ${e.name}.`;                                        // A-042
    case "remedy_found": return `You find a remedy: ${e.name}.`;
    case "remedy_full": return `You find ${e.name}, but your pockets are full.`;
    case "blessing": return `Mother's gift: ${e.name}.`;                                     // A-041                                                 // A-031
    case "mystery_card": return `${e.name} goes into your basket.`;
    case "transform": return `${e.old} becomes ${e.new}.`;
    case "night": return `${e.name}. ${e.text}`;                                          // A-032
    case "dawn": return "Dawn. The night lifts, and the beasts slink back to their dens.";
    case "block": return null;
    case "visit": return `You spend the evening with ${e.name}. ${(e.lines || []).join(" ")}`;
    default: return null;
  }
}

// Run fn a little later (so a whole turn of events plays out in order instead of all at once).
const later = (d, fn) => { if (d <= 0) fn(); else S.queue.push({ at: S.time + d, fn }); };
const anim = (who, type, d) => later(d, () => { S.anim[who] = { type, t0: S.time }; });
const slash = (who, d) => later(d, () => { S.slashes.push({ who, t0: S.time, seed: S.slashes.length % 3 }); });

export function handleEvents(events) {
  const [wx, wy] = wolfCenter(), [rx, ry] = redCenter();
  S.notes = [];
  let intelItem = null;
  let study = null;
  // seconds from now at which the current event is shown (a played card first has to fly to its target)
  let d = S.cardFx.length && S.time - S.cardFx[S.cardFx.length - 1].t0 < 0.05 ? 0.24 : 0;
  const step = (n) => { if (!fast() && !calm()) d += n; };
  for (const e of events) {
    const txt = eventText(e);
    const inFight = ["play", "damage", "mnemos_acts", "kairos", "phase_change", "prepared", "enrage", "venom", "thorns",
                     "heal", "status", "reveal", "help", "forget", "kairos_reset", "reshuffle"].includes(e.type);
    if (txt && (inFight || ["sanctum", "forge", "draft", "relic", "visit"].includes(e.type))) { const dd = d; later(dd, () => logLine(txt)); }
    switch (e.type) {
      case "mnemos_acts": {                                         // the Wolf's move pops up as a card of its own
        step(0.25);
        const it = S.lastIntent, name = e.intent;
        if (!fast()) later(d, () => { S.wolfCard = { t0: S.time, it, name }; });
        audio.sfx("card", d); step(0.95);
        if (/claw|maul|frenzy|swipe|bite|gnaw/i.test(name || "") || (it && it.cat === "attack")) { anim("wolf", "lunge", d); audio.sfx("jaws", d); }
        if (it && it.kind !== "kairos") bark(it.cat || "attack", { chance: 0.45, d: d - 0.6 });          // A-039: it talks as it moves
        step(0.14);
        break;
      }
      case "damage":
        if (e.target === "mnemos") {
          if (e.hp_lost) { float(wx, wy - 4, "-" + e.hp_lost, "damage", 40, d); anim("wolf", "hurt", d); burst(wx, wy, "wolf_2", 6 + Math.min(14, e.hp_lost), d, 1.2); slash("wolf", d); later(d, () => wobble(e.hp_lost >= 15 ? 1.2 : 0.45)); }
          else if (e.blocked) float(wx, wy - 4, "blocked", "block", 40, d);
          if (e.hp_lost) later(d, () => { S.flash.wolf = 4; });
          if (e.hp_lost >= 9) bark("hurt", { chance: 0.55, d: d + 0.2 });
          audio.sfx(e.hp_lost >= 15 ? "bighit" : e.hp_lost ? "hit" : "block", d);
        } else {
          if (e.hp_lost) { float(rx + 4, ry - 6, "-" + e.hp_lost, "damage", 40, d); later(d, () => { S.flash.red = 4; wobble(e.hp_lost >= 10 ? 1.3 : 0.6); }); anim("red", "hit", d); burst(rx, ry + 4, "red_2", 6 + Math.min(12, e.hp_lost), d, 1.1); }
          if (e.hp_lost || e.blocked) slash("red", d);
          if (e.blocked) float(rx + 16, ry + 8, "-" + e.blocked, "block", 40, d);
          audio.sfx(e.hp_lost >= 10 ? "bighit" : e.hp_lost ? "hurt" : "block", d);
          if (!e.hp_lost && e.blocked) { anim("red", "block", d); burst(rx + 6, ry + 4, "block", 6, d, 0.8); }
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
      case "reshuffle": float(rx + 14, ry + 12, "basket refilled", "light_1", 44, d); audio.sfx("card", d); audio.sfx("card", d + 0.08); break;
      case "kairos":
        if (e.forced && !e.hit) { later(d, () => { S.stamp = { t0: S.time, text: "No choice", color: "wolf_2", ttl: 2.2, hit: false, sub: "It guessed right, but your hand allowed nothing else: a plain bite." }; }); anim("wolf", "lunge", d); audio.sfx("hit", d); }
        if (!e.forced) bark(e.hit ? "pounce_hit" : "pounce_miss", { force: true, d: d + 0.4 });
        if (e.forced && !e.hit) { /* a plain bite: nothing to gloat about */ }
        else if (e.hit) { later(d, () => { S.stamp = { t0: S.time, text: "PREDICTED", color: "wolf_eye_0", ttl: 2.6, hit: true, sub: `It knew you would ${e.actual}.` }; wobble(1.4); }); anim("wolf", "lunge", d); audio.sfx("pounce_hit", d); audio.sfx("predicted", d + 0.12); }
        else { later(d, () => { S.stamp = { t0: S.time, text: "Startled!", color: "pounce", ttl: 2.2, hit: false, sub: `It expected you to ${e.prediction}. You chose to ${e.actual}.` }; }); anim("wolf", "stagger", d); audio.sfx("pounce_miss", d); burst(wx, wy - 10, "pounce", 10, d); }
        step(0.3);
        break;
      case "phase_change":
        later(d, () => { S.banner = { t0: S.time, text: "The Jaws Open", sub: "\u201c\u2026all the better to eat you with.\u201d", ttl: 3 }; wobble(1.2); });
        audio.sfx("jaws", d);
        break;
      case "enrage": float(wx, wy + 12, "starving", "damage", 44, d); break;
      case "fight_over": if (txt) S.notes.push(txt); break;
      case "rest": if (txt) S.notes.push(txt); break;
      case "mystery_result": case "mystery_card": case "transform": case "dawn": case "blessing": case "remedy_found": case "remedy_full": if (txt) S.notes.push(txt); break;
      case "remedy": later(d, () => logLine(txt)); audio.sfx("heal", d); break;
      case "night": later(d, () => { S.banner = { t0: S.time, text: e.name, sub: e.text, ttl: 2.6 }; }); break;   // A-032
      case "help": say("folk", e.line, e.name, d); break;                                       // a friend calls out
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
  // A-039: once a fight, the foe remarks when it is nearly beaten, and when Red is
  const f = S.view && S.view.state && S.view.state.fight;
  if (f && !f.over && f.mnemos && f.player) {
    S.barked = S.barked || {};
    if (!S.barked.low && f.mnemos.hp > 0 && f.mnemos.hp < f.mnemos.max_hp * 0.3) { S.barked.low = true; bark("low", { force: true, d: d + 0.3 }); }
    else if (!S.barked.red_low && f.player.hp > 0 && f.player.hp < f.player.max_hp * 0.3) { S.barked.red_low = true; bark("red_low", { force: true, d: d + 0.3 }); }
  }
  if (study && !intelItem) S.inter.push({ type: "study", turns: study.turns_studied || 0, t0: null });
}
