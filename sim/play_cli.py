"""Play Learned Behavior in the terminal.

Human mode (default):   python -m sim.play_cli --class bastion --tier 0 --seed 1
Agent mode (JSON):      python -m sim.play_cli --json --class hexweaver --seed 3

In human mode you type a number to play that card slot, 'e' to end your turn, and a number to
pick an option between fights. In JSON mode each prompt is ONE line of JSON:
    {"state": {...}, "legal_actions": [...], "events": [...]}
and you answer with either a JSON action (e.g. {"type": "play", "slot": 0}) or an index into
legal_actions. When the run ends a final {"done": true, "summary": {...}} line is printed.

The finished run is saved to data/synthetic/ (terminal play is never experiment data).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from engine.content import cards, classes, mnemos_cfg, relics
from engine.npcs import npc_defs
from engine.rivals import new_profile
from engine.statuses import STATUS_NAMES
from engine.run import Run

# Player-facing status names come from the engine (design/RETHEME.md); Startled is shouted because it matters.
STATUS_ICONS = {**STATUS_NAMES, "staggered": STATUS_NAMES["staggered"].upper()}
WOLF = "Greymaw"
# Who the current fight is against, for the event text: the Wolf, or a rival's name (set by rival_intro events).
ENEMY = {"name": "The Wolf", "rival": False}


# ---------------------------------------------------------------------------
# Human-readable rendering
# ---------------------------------------------------------------------------
def fmt_statuses(d: dict) -> str:
    return " ".join(f"[{STATUS_ICONS.get(k, k)} {v}]" for k, v in sorted(d.items())) or ""


def render_event(e: dict) -> str | None:
    t = e["type"]
    who_e = ENEMY["name"]
    if t == "rival_intro":
        ENEMY.update(name=e["display"], rival=True)
        rows = [f"\n  !!! A HUNTER BARS THE PATH: {e['display']} !!!",
                f"    {e['title'].capitalize()}. {e['blurb']}  [{e['gimmick']}]"]
        if e["traits"]:
            rows.append("    Marks: " + ", ".join(e["traits"]))
        if not e["new"]:
            rows.append(f"    You have met {e['encounters']} time(s): you won {e['player_wins']}, they won {e['rival_wins']}.")
        rows.append(f"    {e['taunt']}")
        return "\n".join(rows)
    if t == "rival_result":
        ENEMY.update(name="The Wolf", rival=False)
        extra = "  They have grown stronger (Ascendant)." if e.get("ascendant") else ""
        return f"\n  {e['text']}{extra}"
    if t == "thread":                     # thread, the run's money (A-026)
        return f"    {e['gained']:+d} thread (you have {e['thread']})."
    if t == "mystery_result":             # a ? event is over (A-031)
        return f"    {e['text']}"
    if t == "mystery_card":
        return f"    {e['name']} goes into your basket."
    if t == "transform":
        return f"    {e['old']} becomes {e['new']}."
    if t == "night":                      # the night deepens (A-032)
        return f"\n  ** {e['name'].upper()} ** {e['text']}"
    if t == "dawn":
        return "\n  Dawn. The night lifts, and the beasts slink back to their dens."
    if t == "buy":
        return f"    You buy it for {e['price']} thread ({e['thread']} left)."
    if t == "remove":
        return f"    The Peddler takes {e['name']} off your hands for {e['price']} thread ({e['thread']} left)."
    if t == "toll":
        return f"    The toll: {e['amount']} of your Block is taken."
    if t == "rival_fury":
        return f"    {who_e} is furious: {STATUS_NAMES['might']} {e['might']}."
    if t == "cleanse":
        return f"    {who_e} drinks the Antidote and shakes off " + (" and ".join(
            STATUS_NAMES[n] for n in e["removed"]) or "nothing") + "."
    if t == "play":
        return f"  > You play {e['card']}."
    if t == "damage":
        blocked = f" ({e['blocked']} blocked)" if e["blocked"] else ""
        if e["target"] == "mnemos":
            return f"    {who_e} takes {e['hp_lost']} damage{blocked}."
        return f"    You take {e['hp_lost']} damage{blocked}."
    if t == "mnemos_acts":
        return f"  < {who_e} uses {e['intent']}."
    if t == "kairos":
        if e["hit"]:
            return (f"  <<< THE POUNCE: {e['counter'].upper()} >>>  *** PREDICTED ***  "
                    f"(it knew you would {e['actual']})")
        why = f" ({relics()['glass_of_lethe'].name})" if e.get("auto_miss") else ""
        return (f"  <<< THE POUNCE MISSES{why} >>> It expected you to {e['prediction']}, you chose {e['actual']}. "
                "The Wolf is STARTLED!")
    if t == "phase_change":
        return "\n  !!! THE JAWS OPEN. \"...all the better to eat you with.\" !!!\n"
    if t == "prepared":
        return "\n".join(f"  ~ The Wolf remembers: \"{h}\"" for h in e["habits"])
    if t == "study":
        if not e.get("turns_studied"):
            return None
        return (f"\n  ~ The Wolf circles. It is learning your scent... ({e['turns_studied']} of your turns, "
                f"{e.get('seconds', 0):.2f}s)")
    if t == "enrage":
        return f"    The Wolf is starving: {STATUS_NAMES['might']} {e['might']}."
    if t == "venom":
        return f"    {STATUS_NAMES['venom']}: {'you lose' if e['who'] == 'player' else who_e + ' loses'} {e['amount']} HP."
    if t == "thorns":
        return f"    {cards()['thornwall'].name} strikes back for {e['hp_lost']}."
    if t == "heal":
        return f"    You heal {e['amount']}."
    if t == "status":
        who = f"{who_e} gains" if e["target"] == "mnemos" else "You suffer"
        return f"    {who} {STATUS_ICONS.get(e['status'], e['status'])} {e['amount']}."
    if t == "reveal":
        return f"    {cards()['feint'].name}: the Wolf expects you to **{e['prediction'].upper()}**."
    if t == "help":
        return f"  + {e['name']}: {e['line']}"
    if t == "visit":
        rows = [f"  You spend the evening with {e['name']}."] + [f"    {line}" for line in e["lines"]]
        if e.get("healed"):
            rows.append(f"    You heal {e['healed']}.")
        if e.get("sharpened"):
            rows.append(f"    Sharpened: {cards()[e['sharpened']].name}+.")
        rows.append(f"    Rapport with {e['name']}: {e['rapport']}/3.")
        return "\n".join(rows)
    if t == "forget":
        return f"    The Wolf loses your scent: it forgets your last {e['turns']} turns."
    if t == "relic":
        healed = f" You rest and heal {e['healed']}." if e.get("healed") else ""
        name = e.get("relic") or (relics()[e["picked"]].name if e.get("picked") in relics() else e.get("picked"))
        return f"    Keepsake: {name or 'skipped'}.{healed}"
    if t == "kairos_reset":
        return "    The Wolf can't find your scent: no Pounce for a while."
    if t == "fight_over":
        if ENEMY["rival"]:
            return None                      # the rival_result event tells this story
        return {"win": "\n  The Wolf limps back into the trees... for now.", "loss": "\n  The Wolf remembers you.",
                "timeout": "\n  The fight drags on forever. (Turn limit reached: counts as a loss.)"}[e["result"]]
    if t == "intel":
        lines = ["", "  ~ WHAT THE WOLF KNOWS ~"]
        for line in e["lines"]:
            new = "  (new eyes open in the dark)" if line["id"] in e["new"] else ""
            lines.append(f"    \"{line['text']}\"  [{line['rate']:.0%} of {line['n']}]{new}")
        for r in e["relearn"]:
            lines.append(f"    \"{r}\"")
        if not e["lines"] and not e["relearn"]:
            lines.append("    It has not caught your scent. Yet.")
        if e.get("recent_turns"):
            lines.append(f"    Your last turns, as the Wolf remembers them: {', '.join(e['recent_turns'])}")
        lines.append(f"    Eyes in the dark (habits learned): {e['eyes']}")
        for n in e.get("notices", []):
            lines.append(f"    \"{n['text']}\"  [in {n['n']} fights]")
        for tell in e.get("tells", []):
            lines.append(f"    {npc_defs()[tell['npc']]['name'].capitalize()}: {tell['text']}")
        return "\n".join(lines)
    if t == "rest":
        return f"  You catch your breath and recover {e['healed']} HP." if e["healed"] else None
    if t == "sanctum":
        return f"  You rest in the Sanctum and heal {e['healed']}."
    if t == "forge":
        return f"  Forged: {e['card']}."
    if t == "draft":
        return "  You skip the draft (+5 max HP, bigger draft next time)." if e.get("skipped") else f"  Drafted {e['picked']}."
    return None


def path_name(round_no: int) -> str:
    """The stretch of the path to Grandmother's cottage for this round (design/RETHEME.md section 3)."""
    names = mnemos_cfg().get("path_names", [])
    return names[round_no - 1] if 0 < round_no <= len(names) else f"Round {round_no}"


def render_fight(state: dict) -> str:
    f = state["fight"]
    p, m = f["player"], f["mnemos"]
    it = m["intent"]
    if state.get("enemy") == "rival":
        return _render_rival_fight(state, f, p, m, it)
    if it.get("kind") == "kairos":
        intent = "( ? )  THE POUNCE - it has guessed your move and is ready to lunge"
        if "prediction" in it:
            intent += f"  [{cards()['feint'].name}: it expects you to {it['prediction'].upper()} -> {it['counter']}]"
    else:
        intent = f"{it['name']}: {it.get('text', '?')}" if it.get("name") else it.get("text", "?")
    rows = [
        "",
        f"=== {path_name(state['round'])} (round {state['round']}/{state['rounds']}) | Tier {state['tier']} | Turn {f['turn']} ===",
        f"{WOLF.upper()}  {m['hp']}/{m['max_hp']} HP  Block {m['block']}  {fmt_statuses(m['statuses'])}"
        + ("  (jaws open)" if m["phase"] == 2 else ""),
        f"  Intent: {intent}",
        f"  The Gaze: [{'#' * m['certainty']}{'.' * (3 - m['certainty'])}]  "
        + ("it cannot read you", "it has a guess", "it thinks it knows you", "it is SURE what you'll do")[m["certainty"]]
        + "   |  Pounce: " + ("allowed from next turn" if m["kairos_ready_in"] == 0
                             else f"not allowed for {m['kairos_ready_in']} more turn(s)"),
        f"RED ({classes()[p['class']].name})  {p['hp']}/{p['max_hp']} HP  Block {p['block']}  "
        f"Energy {p['energy']}  {fmt_statuses(p['statuses'])}",
    ]
    if p["rituals"]:
        rows.append("  Rituals: " + ", ".join(f"{k} {v}" for k, v in p["rituals"].items()))
    if p["relics"]:
        rows.append("  Keepsakes: " + ", ".join(relics()[r].name if r in relics() else r for r in p["relics"]))
    pl = p.get("piles", {})
    rows.append(f"Hand (draw pile {pl.get('draw', 0)}, discard {pl.get('discard', 0)}, spent {pl.get('spent', 0)}):")
    for c in p["cards"]:
        if c["used_up"]:
            status = "used"
        elif c["cooldown_left"]:
            status = f"cooldown {c['cooldown_left']}"
        elif not c["playable"]:
            status = "no energy"
        else:
            status = "READY"
        rows.append(f"  [{c['slot']}] {c['name']:<20s} ({c['cost']}) {c['tag']:<7s} {status:<11s} {c['text']}")
    for i, h in enumerate(f.get("helps", [])):
        status = "READY" if h["usable"] else ("used" if h["uses_left"] == 0 else "not now")
        rows.append(f"  [h{i}] {h['name']:<19s} (free) {h['from']:<7s} {status:<11s} {h['text']}")
    if f.get("turn_counts_as"):
        if f.get("cards_played_this_turn", 0) == 0:
            rows.append("This turn counts as: nothing played yet (an empty turn counts as DEFEND)")
        else:
            rows.append(f"This turn counts as: {f['turn_counts_as'].upper()}  (the type you spent the most energy on)")
    hint = ", 'h0' for a friend's help" if f.get("helps") else ""
    rows.append(f"Type a slot number to play{hint}, 'e' to end turn, 'q' to quit.")
    return "\n".join(rows)


def _render_rival_fight(state, f, p, m, it) -> str:
    """A rival fight: no Gaze, no Pounce (rivals never read you)."""
    r = state["rival"]
    rows = [
        "",
        f"=== HUNT: {r['display']} (round {state['round']}/{state['rounds']}) | Tier {state['tier']} | Turn {f['turn']} ===",
        f"{r['name'].upper()}  {m['hp']}/{m['max_hp']} HP  Block {m['block']}  {fmt_statuses(m['statuses'])}",
        f"  Intent: {it.get('name', '?')}: {it.get('text', '?')}   [{r['gimmick']}]",
        f"RED ({classes()[p['class']].name})  {p['hp']}/{p['max_hp']} HP  Block {p['block']}  "
        f"Energy {p['energy']}  {fmt_statuses(p['statuses'])}",
        "Cards:",
    ]
    for c in p["cards"]:
        status = ("used" if c["used_up"] else f"cooldown {c['cooldown_left']}" if c["cooldown_left"]
                  else "READY" if c["playable"] else "no energy")
        rows.append(f"  [{c['slot']}] {c['name']:<20s} ({c['cost']}) {c['tag']:<7s} {status:<11s} {c['text']}")
    rows.append("Type a slot number to play, 'e' to end turn, 'q' to quit.")
    return "\n".join(rows)


def render_choice(state: dict, legal: list[dict]) -> str:
    ph = state["phase"]
    where = (f"Act {state['act']}/{state['acts']}: {state['act_name']}" if state.get("act")
             else f"after round {state['round']}")
    rows = ["", f"--- Between fights ({where}) | HP {state['hp']}/{state['max_hp']} ---",
            "Deck: " + ", ".join(c["name"] for c in state["deck"])]
    if "thread" in state:
        rows.append(f"Thread: {state['thread']}")
    if state.get("night"):                # the night timer (A-032)
        n = state["night"]
        nxt = f", next stage at {n['next_at']}" if n["next_at"] is not None else ""
        rows.append(f"Night: {n['name']} ({n['value']}{nxt}). {n['text']}")
    for d in state.get("next_fight_debuffs", []):
        rows.append(f"Next fight you start {STATUS_NAMES.get(d['status'], d['status'])} {d['amount']}.")
    if state.get("keepsakes"):
        rows.append("Keepsakes: " + ", ".join(k["name"] + (f" x{k['count']}" if k["count"] > 1 else "")
                                              for k in state["keepsakes"]))
    if ph == "path" and state.get("map"):
        rows.append("Choose where to walk next (the map):")
    elif ph == "peddler":
        p = state["peddler"]
        rows.append(f"The Peddler spreads out a blanket of wares. You have {p['thread']} thread.")
        for o in p["cards"]:
            tag = "SOLD" if o["sold"] else f"{o['price']} thread" + (" (on sale!)" if o["sale"] else "")
            rows.append(f"    card  {o['name']} ({o['rarity']}, cost {o['cost']}) - {tag}: {o['text']}")
        for o in p["keepsakes"]:
            tag = "SOLD" if o["sold"] else f"{o['price']} thread"
            own = f" (you have {o['owned']})" if o.get("owned") else ""
            rows.append(f"    keepsake  {o['name']} [{o['tier']}]{own} - {tag}: {o['text']}")
        r = p["remove"]
        rows.append("    Remove a card: " + ("done this visit" if r["used"] else f"{r['price']} thread"
                                             + ("" if r["can_remove"] else " (not now)")))
    elif ph == "mystery":                 # a ? event (A-031)
        m = state["mystery"]
        rows.append(f"? {m['title']}")
        rows.append(f"    {m['text']}")
        if m["card_op"]:
            rows.append(f"    {m.get('so_far', '')}")
            rows.append({"remove": "Choose a card to REMOVE:", "upgrade": "Choose a card to UPGRADE:",
                         "transform": "Choose a card to TRANSFORM (it becomes a random other card):"}[m["card_op"]])
        else:
            for c in m["choices"]:
                if not c["available"]:
                    rows.append(f"    (locked) {c['label']} - {c['hint']}")
    elif ph == "campfire":
        c = state["campfire"]
        rows.append(f"A campfire. Rest (heal {c['rest_heal']} HP) or forge (upgrade a card).")
    elif ph == "path":
        rows.append("Choose your path:")
        if state.get("hunt"):
            h = state["hunt"]
            met = "a stranger" if h["new"] else f"met {h['encounters']} time(s), grudge {h['grudge']}"
            rows.append(f"    Someone waits by the path: {h['display']} ({met}). {h['gimmick']}")
    elif ph == "clearing":
        c = state["clearing"]
        rows.append(f"{c['name']}. {c['text']}")
        for n in c["folk"]:
            rows.append(f"    {n['name'].capitalize()}, {n['title']}  (rapport {n['rapport']}/{n['max_rapport']})")
            rows.append(f"      {n['greeting']}")
            rows.append(f"      Rapport 1: {n['perk']['name']} - {n['perk']['text']}")
            rows.append(f"      Rapport 2: {n['help']['name']} once per run, rapport 3: once per fight - {n['help']['text']}")
    elif ph == "draft":
        rows.append("Draft a card:")
        for o in state["offers"]:
            rows.append(f"    {o['name']} ({o['rarity']}, cost {o['cost']}): {o['text']}")
    elif ph == "forge":
        rows.append("Forge (upgrade) a card:")
    elif ph == "relic":
        src = state.get("relic_source")
        rows.append({"boss": "The Wolf is beaten for this act. Choose one boss keepsake:",
                     "elite": "A keepsake for the hard fight:", "wolf": "A keepsake for driving off the Wolf:",
                     "treasure": "A chest by the path:"}.get(src, "A kindness on the path: a keepsake is offered (then you rest):"))
        for o in state["offers"]:
            own = f" (you have {o['owned']})" if o.get("owned") else ""
            rows.append(f"    {o['name']} [{o.get('tier', '?')}{', stacks' if o.get('stacks') else ''}]{own}: {o['text']}")
    for i, a in enumerate(legal):
        rows.append(f"  [{i}] {describe(a, state)}")
    return "\n".join(rows)


def describe(a: dict, state: dict) -> str:
    t = a["type"]
    if t == "path":
        if a["choice"] == "clearing":
            who = " and ".join(n["name"] for n in state["clearing"]["folk"])
            return f"A Clearing - spend the evening with a friend instead ({who})"
        if a["choice"] == "hunt":
            return f"Hunt - fight {state['hunt']['display']}, win a free Draft (lose: escape with 25% HP)"
        return {"draft": "Draft - add a new card", "forge": "Forge - upgrade a card",
                "sanctum": "Sanctum - heal 30% of max HP"}[a["choice"]]
    if t == "visit":
        n = next(x for x in state["clearing"]["folk"] if x["id"] == a["npc"])
        if a["gift"]:
            return f"Visit {n['name']} AND give: {n['gift']['text']} (+2 rapport)"
        return f"Visit {n['name']} (+1 rapport)"
    if t == "draft":
        if a.get("skip"):
            return "Skip (+5 max HP, 4 cards next draft)"
        name = state["offers"][a["pick"]]["name"]
        if a["replace"] is None:
            return f"Take {name}"
        return f"Take {name}, replacing {state['deck'][a['replace']]['name']}"
    if t == "forge":
        return f"Upgrade {state['deck'][a['slot']]['name']}"
    if t == "relic":
        rest = "" if state.get("act") else " (then rest: heal 15%)"
        return ("Skip" if a.get("skip") else f"Take {state['offers'][a['pick']]['name']}") + rest
    if t == "map":
        node = next(n for n in state["map"]["nodes"] if n["id"] == a["node"])
        kind = node["kind"]
        if kind == "wolf":
            return "The act boss: the Wolf" if node.get("boss") else "The Wolf stalks you here (optional; pays a keepsake)"
        return {"fight": "A beast (win: a card)", "elite": "An elite beast (win: a card and a keepsake)",
                "treasure": "A chest (a keepsake)", "campfire": "A campfire (rest or forge)",
                "clearing": "A clearing (friendly folk)", "hunt": "A rival hunter", "draft": "A Draft (uncommon+ cards)",
                "forge": "Forge", "sanctum": "Sanctum", "keepsake": "A keepsake",
                "peddler": "The Peddler (spend thread: cards, keepsakes, remove a card)",
                "mystery": "? A mystery (usually a strange meeting; sometimes a beast, a chest or the Peddler)",
                }.get(kind, kind)
    if t == "campfire":
        return {"rest": "Rest by the fire", "forge": "Forge - upgrade a card"}[a["choice"]]
    if t == "buy":
        o = state["peddler"][a["item"] + "s"][a["index"]]
        return f"Buy {o['name']} ({o['price']} thread)"
    if t == "remove":
        return f"Remove {state['deck'][a['slot']]['name']} from your deck ({state['peddler']['remove']['price']} thread)"
    if t == "leave":
        return "Leave the Peddler"
    if t == "mystery":
        if "slot" in a:
            return state["deck"][a["slot"]]["name"]
        c = state["mystery"]["choices"][a["choice"]]
        return f"{c['label']} ({c['hint']})" if c.get("hint") else c["label"]
    return json.dumps(a)


# ---------------------------------------------------------------------------
# Input parsing
# ---------------------------------------------------------------------------
def parse_action(text: str, run: Run, legal: list[dict], json_mode: bool = False) -> dict | None:
    """JSON action, or a number. In JSON mode a number is always an index into legal_actions.
    In human mode during a fight, a number is a card SLOT (easier to read off the screen)."""
    text = text.replace("﻿", "").strip()   # PowerShell pipes can prepend an invisible BOM
    if not text:
        return None
    if text.startswith("{"):
        try:
            a = json.loads(text)
        except json.JSONDecodeError:
            return None
        return a if a in legal else None
    if run.phase == "fight" and not json_mode:
        if text.lower() in ("e", "end"):
            return {"type": "end_turn"}
        if text.isdigit():
            a = {"type": "play", "slot": int(text)}
            return a if a in legal else None
        if text.lower().startswith("h") and text[1:].isdigit():      # a friend's help: h0, h1, ...
            helps = list(run.fight.helps)
            if int(text[1:]) < len(helps):
                a = {"type": "help", "npc": helps[int(text[1:])]}
                return a if a in legal else None
        return None
    if text.isdigit() and int(text) < len(legal):
        return legal[int(text)]
    return None


# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="Play Learned Behavior in the terminal.")
    ap.add_argument("--class", dest="cls", default=None, help="bastion / hexweaver / trickster")
    ap.add_argument("--tier", type=int, default=0)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--json", action="store_true", help="machine-readable mode for agents")
    ap.add_argument("--log-dir", default="data/synthetic")
    ap.add_argument("--boss", choices=("scripted", "neural"), default="scripted",
                    help="the Wolf's policy: scripted CP1 rules (default) or the trained network")
    ap.add_argument("--model", default=None, help="model file for --boss neural (default models/mnemos_cp2.zip)")
    ap.add_argument("--player-model", choices=("counter", "ghost", "ghost-frozen"), default=None,
                    help="how the Wolf predicts you: CP1 frequency counter (default) or the CP3 Ghost network")
    ap.add_argument("--npcs", action="store_true", help="friendly folk can be met in a Clearing (design/NPCS.md)")
    ap.add_argument("--rivals", action="store_true",
                    help="rivals can be hunted after rounds 2, 4, 5 and 7; their Grudge Ledger is saved to "
                         "data/profiles/cli.json between runs (design/RIVALS.md)")
    ap.add_argument("--profile-dir", default="data/profiles")
    ap.add_argument("--map", nargs="?", const="acts", choices=("acts", "stretch"), default=None,
                    help="the roguelike map: 'acts' (default when given: 3 acts, elites, campfires, keepsakes, A-019) "
                         "or 'stretch' (the older A-016 map)")
    args = ap.parse_args(argv)
    if args.player_model is None:
        # The CP4 network was trained reading the Ghost; the scripted wolf was tuned with the counter.
        args.player_model = "ghost" if args.boss == "neural" else "counter"

    seed = args.seed if args.seed is not None else int(time.time()) % 100_000
    cls = args.cls
    if cls is None and not args.json:
        names = sorted(classes())
        print("Choose your class:")
        for i, c in enumerate(names):
            cd = classes()[c]
            print(f"  [{i}] {cd.name} - {cd.title}. Passive: {cd.passive_text}")
        while cls is None:
            pick = input("> ").strip()
            if pick.isdigit() and int(pick) < len(names):
                cls = names[int(pick)]
    cls = cls or "bastion"

    from sim.run import make_predictor, policy_factory
    profile_path = Path(args.profile_dir) / "cli.json"
    profile = None
    if args.rivals:
        profile = json.loads(profile_path.read_text(encoding="utf-8")) if profile_path.exists() else new_profile("cli")
    run = Run(cls, tier=args.tier, seed=seed, policy_factory=policy_factory(args.boss, args.model, sample=True),
              predictor=make_predictor(args.player_model, seed), npcs=args.npcs, rivals=profile,
              map=True if args.map == "acts" else (args.map or False))

    def save_profile():
        """Rivals remember between runs: save the updated Ledger (also when the player quits early)."""
        if args.rivals:
            profile_path.parent.mkdir(parents=True, exist_ok=True)
            profile_path.write_text(json.dumps(run.rival_profile(), indent=1), encoding="utf-8")
    if not args.json:
        cd = classes()[cls]
        print(f"\nYou are Red, {cd.title}: the {cd.name}. Seed {seed}.\nThe path to Grandmother's cottage is long, and Greymaw, the Wolf That Remembers, is watching.")

    while not run.over:
        events = run.pop_events()
        legal = run.legal_actions()
        state = run.public_state()
        if args.json:
            print(json.dumps({"state": state, "legal_actions": legal, "events": events}), flush=True)
        else:
            for e in events:
                line = render_event(e)
                if line:
                    print(line)
            print(render_fight(state) if run.phase == "fight" else render_choice(state, legal))
        while True:
            line = sys.stdin.readline()
            if line == "":          # stdin closed
                print(json.dumps({"done": False, "reason": "input closed"}) if args.json else "\nBye.")
                save_profile()
                return
            if line.strip().lower() in ("q", "quit"):
                if not args.json:
                    print("You turn back toward the village. The Wolf watches you go.")
                save_profile()
                return
            action = parse_action(line, run, legal, json_mode=args.json)
            if action is not None:
                break
            msg = {"error": "illegal or unreadable action", "legal_actions": legal}
            print(json.dumps(msg) if args.json else "  That's not a legal move. Try again.", flush=True)
        run.step(action)

    events = run.pop_events()
    summary = run.summary()
    save_profile()
    log_dir = Path(args.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    path = log_dir / f"cli_{cls}_t{args.tier}_s{seed}_{int(time.time())}.json"
    full = {"summary": summary, "turn_log": run.turn_log, "path_log": run.path_log, "synthetic": True,
            "boss": args.boss}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(full, fh)
    if args.json:
        print(json.dumps({"done": True, "events": events, "summary": summary, "log": str(path)}), flush=True)
    else:
        for e in events:
            line = render_event(e)
            if line:
                print(line)
        verdict = ("VICTORY. You reach Grandmother's cottage. The Wolf forgets you... for now."
                   if summary["won"] else "DEFEAT. The Wolf remembers you.")
        print(f"\n{verdict} Rounds cleared: {summary['rounds_cleared']}/{run.rounds}. Log saved to {path}")


if __name__ == "__main__":
    main()
