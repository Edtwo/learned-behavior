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

from engine.content import classes
from engine.run import Run

STATUS_ICONS = {"exposed": "Exposed", "sapped": "Sapped", "might": "Might", "venom": "Venom", "staggered": "STAGGERED"}


# ---------------------------------------------------------------------------
# Human-readable rendering
# ---------------------------------------------------------------------------
def fmt_statuses(d: dict) -> str:
    return " ".join(f"[{STATUS_ICONS.get(k, k)} {v}]" for k, v in sorted(d.items())) or ""


def render_event(e: dict) -> str | None:
    t = e["type"]
    if t == "play":
        return f"  > You play {e['card']}."
    if t == "damage":
        who = "Mnemos" if e["target"] == "mnemos" else "You"
        blocked = f" ({e['blocked']} blocked)" if e["blocked"] else ""
        return f"    {who} take{'s' if who == 'Mnemos' else ''} {e['hp_lost']} damage{blocked}."
    if t == "mnemos_acts":
        return f"  < Mnemos uses {e['intent']}."
    if t == "kairos":
        if e["hit"]:
            return (f"  <<< KAIROS: {e['counter'].upper()} >>>  *** PREDICTED ***  "
                    f"(it read you: {e['actual']})")
        why = " (Glass of Lethe)" if e.get("auto_miss") else ""
        return f"  <<< KAIROS MISSES{why} >>> It guessed {e['prediction']}, you played {e['actual']}. Mnemos is STAGGERED!"
    if t == "phase_change":
        return "\n  !!! THE THIRD EYE OPENS. Mnemos grows stronger. !!!\n"
    if t == "prepared":
        return "\n".join(f"  ~ Mnemos has come prepared: \"{h}\"" for h in e["habits"])
    if t == "study":
        if not e.get("turns_studied"):
            return None
        return (f"\n  ~ Mnemos is studying you... ({e['turns_studied']} of your turns, "
                f"{e.get('seconds', 0):.2f}s)")
    if t == "enrage":
        return f"    Mnemos grows impatient: Might {e['might']}."
    if t == "venom":
        return f"    Venom: {'you lose' if e['who'] == 'player' else 'Mnemos loses'} {e['amount']} HP."
    if t == "thorns":
        return f"    Thornwall strikes back for {e['hp_lost']}."
    if t == "heal":
        return f"    You heal {e['amount']}."
    if t == "status":
        who = "Mnemos gains" if e["target"] == "mnemos" else "You suffer"
        return f"    {who} {STATUS_ICONS.get(e['status'], e['status'])} {e['amount']}."
    if t == "reveal":
        return f"    Feint reveals: Kairos predicted **{e['prediction'].upper()}**."
    if t == "forget":
        return f"    Mnemos forgets your last {e['turns']} turns."
    if t == "relic":
        healed = f" You rest and heal {e['healed']}." if e.get("healed") else ""
        return f"    Relic: {e.get('relic') or e.get('picked') or 'skipped'}.{healed}"
    if t == "kairos_reset":
        return "    Mnemos loses its read on you: no Kairos for a while."
    if t == "fight_over":
        return {"win": "\n  Mnemos falls... for now.", "loss": "\n  Mnemos remembers you.",
                "timeout": "\n  The fight drags on forever. (Turn limit reached: counts as a loss.)"}[e["result"]]
    if t == "intel":
        lines = ["", "  ~ Mnemos is studying you... ~"]
        for line in e["lines"]:
            new = "  (NEW EYE OPENS)" if line["id"] in e["new"] else ""
            lines.append(f"    \"{line['text']}\"  [{line['rate']:.0%} of {line['n']}]{new}")
        for r in e["relearn"]:
            lines.append(f"    \"{r}\"")
        if not e["lines"] and not e["relearn"]:
            lines.append("    It has not found a pattern. Yet.")
        if e.get("recent_turns"):
            lines.append(f"    Your last turns, as Mnemos remembers them: {', '.join(e['recent_turns'])}")
        lines.append(f"    Eyes open (habits learned): {e['eyes']}")
        return "\n".join(lines)
    if t == "sanctum":
        return f"  You rest in the Sanctum and heal {e['healed']}."
    if t == "forge":
        return f"  Forged: {e['card']}."
    if t == "draft":
        return "  You skip the draft (+5 max HP, bigger draft next time)." if e.get("skipped") else f"  Drafted {e['picked']}."
    return None


def render_fight(state: dict) -> str:
    f = state["fight"]
    p, m = f["player"], f["mnemos"]
    it = m["intent"]
    if it.get("kind") == "kairos":
        intent = "( ? )  KAIROS - it has predicted your move and committed to a counter"
        if "prediction" in it:
            intent += f"  [Feint: it expects {it['prediction'].upper()} -> {it['counter']}]"
    else:
        intent = it.get("text", "?")
    rows = [
        "",
        f"=== Round {state['round']}/{state['rounds']} | Tier {state['tier']} | Turn {f['turn']} ===",
        f"MNEMOS  {m['hp']}/{m['max_hp']} HP  Block {m['block']}  {fmt_statuses(m['statuses'])}"
        + ("  (Third Eye open)" if m["phase"] == 2 else ""),
        f"  Intent: {intent}",
        f"  Certainty: [{'#' * m['certainty']}{'.' * (3 - m['certainty'])}]  "
        + ("it cannot read you", "it has a guess", "it thinks it knows you", "it is SURE what you'll do")[m["certainty"]]
        + "   |  Kairos: " + ("allowed from next turn" if m["kairos_ready_in"] == 0
                             else f"not allowed for {m['kairos_ready_in']} more turn(s)"),
        f"YOU ({classes()[p['class']].name})  {p['hp']}/{p['max_hp']} HP  Block {p['block']}  "
        f"Energy {p['energy']}  {fmt_statuses(p['statuses'])}",
    ]
    if p["rituals"]:
        rows.append("  Rituals: " + ", ".join(f"{k} {v}" for k, v in p["rituals"].items()))
    if p["relics"]:
        rows.append("  Relics: " + ", ".join(p["relics"]))
    rows.append("Cards:")
    for c in p["cards"]:
        if c["used_up"]:
            status = "used"
        elif c["cooldown_left"]:
            status = f"cooldown {c['cooldown_left']}"
        elif not c["playable"]:
            status = "no energy"
        else:
            status = "READY"
        rows.append(f"  [{c['slot']}] {c['name']:<16s} ({c['cost']}) {c['tag']:<7s} {status:<11s} {c['text']}")
    if f.get("turn_counts_as"):
        if f.get("cards_played_this_turn", 0) == 0:
            rows.append("This turn counts as: nothing played yet (an empty turn counts as DEFEND)")
        else:
            rows.append(f"This turn counts as: {f['turn_counts_as'].upper()}  (the type you spent the most energy on)")
    rows.append("Type a slot number to play, 'e' to end turn, 'q' to quit.")
    return "\n".join(rows)


def render_choice(state: dict, legal: list[dict]) -> str:
    ph = state["phase"]
    rows = ["", f"--- Between rounds (after round {state['round']}) | HP {state['hp']}/{state['max_hp']} ---",
            "Deck: " + ", ".join(c["name"] for c in state["deck"])]
    if ph == "path":
        rows.append("Choose your path:")
    elif ph == "draft":
        rows.append("Draft a card:")
        for o in state["offers"]:
            rows.append(f"    {o['name']} ({o['rarity']}, cost {o['cost']}): {o['text']}")
    elif ph == "forge":
        rows.append("Forge (upgrade) a card:")
    elif ph == "relic":
        rows.append("A relic is offered:")
        for o in state["offers"]:
            rows.append(f"    {o['name']}: {o['text']}")
    for i, a in enumerate(legal):
        rows.append(f"  [{i}] {describe(a, state)}")
    return "\n".join(rows)


def describe(a: dict, state: dict) -> str:
    t = a["type"]
    if t == "path":
        return {"draft": "Draft - add a new card", "forge": "Forge - upgrade a card",
                "sanctum": "Sanctum - heal 30% of max HP"}[a["choice"]]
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
        rest = " (then rest: heal 15%)"
        return ("Skip" if a.get("skip") else f"Take {state['offers'][a['pick']]['name']}") + rest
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
                    help="Mnemos policy: scripted CP1 rules (default) or the trained network")
    ap.add_argument("--model", default=None, help="model file for --boss neural (default models/mnemos_cp2.zip)")
    ap.add_argument("--player-model", choices=("counter", "ghost"), default="counter",
                    help="how Mnemos predicts you: CP1 frequency counter (default) or the CP3 Ghost network")
    args = ap.parse_args(argv)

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
    run = Run(cls, tier=args.tier, seed=seed, policy_factory=policy_factory(args.boss, args.model),
              predictor=make_predictor(args.player_model, seed))
    if not args.json:
        cd = classes()[cls]
        print(f"\nYou are {cd.name}, {cd.title}. Seed {seed}. Mnemos, the One Who Remembers, awaits.")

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
                return
            if line.strip().lower() in ("q", "quit"):
                if not args.json:
                    print("You walk away. Mnemos watches you go.")
                return
            action = parse_action(line, run, legal, json_mode=args.json)
            if action is not None:
                break
            msg = {"error": "illegal or unreadable action", "legal_actions": legal}
            print(json.dumps(msg) if args.json else "  That's not a legal move. Try again.", flush=True)
        run.step(action)

    events = run.pop_events()
    summary = run.summary()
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
        verdict = "VICTORY. Mnemos forgets... for now." if summary["won"] else "DEFEAT."
        print(f"\n{verdict} Rounds cleared: {summary['rounds_cleared']}/{run.rounds}. Log saved to {path}")


if __name__ == "__main__":
    main()
