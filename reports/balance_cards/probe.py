"""Card balance probe (A-043), Slay the Spire style: for every card, how often it is PICKED when offered and how it
relates to winning. Act mode, neural Wolf + Ghost, folk on (the web game's setup), 7 bots x 3 classes. SYNTHETIC.

    python reports/balance_cards/probe.py NAME TIER GAMES [KEY=VALUE ...]   (sim.run --set what-ifs, in memory)

Per card: offered, pick rate, share of winning runs that end with it, run win rate WITH it vs WITHOUT it (same class),
and lift = with - without. Pick rates are the bots' taste, not people's; the win numbers are the ones to trust.
"""
import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from sim.bots import BOTS
from sim.metrics import aggregate
from sim.run import apply_overrides, play_game

CLASSES = ("bastion", "hexweaver", "trickster")


def _one(args):
    cls, tier, bot, seed, over = args
    over = dict(over)
    web = bool(over.pop("WEB", False))                 # WEB=true: Mother's gift + remedies, as in the web game
    import engine.combat
    for k in [k for k in over if k.startswith("combat.")]:   # combat.NAME=value: an engine constant, in memory only
        setattr(engine.combat, k.split(".", 1)[1], over.pop(k))
    apply_overrides(over)
    r = play_game(cls, tier, bot, seed, check=True, boss="neural", player_model="ghost", npcs=True, node_map=True, web=web)
    return cls, bot, r.get("summary"), r.get("error")


def main():
    name, tier, games = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    over = {k: json.loads(v) for k, v in (x.split("=", 1) for x in sys.argv[4:])}
    jobs = [(c, tier, b, 800_000 + i, over) for c in CLASSES for b in BOTS for i in range(games)]
    with ProcessPoolExecutor(max_workers=8) as ex:
        res = [r for r in ex.map(_one, jobs, chunksize=4)]
    ok = [r for r in res if r[2]]
    from engine.content import cards
    stats = defaultdict(lambda: {"offered": 0, "picked": 0})
    for _, _, s, _ in ok:
        for d in s["drafts"]:
            for cid in set(d.get("offers") or []):
                stats[cid]["offered"] += 1
            if d.get("picked"):
                stats[d["picked"]]["picked"] += 1
    by_class = {c: [s for cc, _, s, _ in ok if cc == c] for c in CLASSES}
    rows = []
    for cid, cd in cards().items():
        if cd.starter or cd.owner in ("token", "curse"):
            continue
        classes = CLASSES if cd.owner == "shared" else (cd.owner,)
        runs = [s for c in classes for s in by_class[c]]
        has = lambda s: any(x.rstrip("+") == cid for x in s["final_deck"])
        w = [s for s in runs if has(s)]
        wo = [s for s in runs if not has(s)]
        wins = [s for s in runs if s["won"]]
        rate = lambda xs: sum(s["won"] for s in xs) / len(xs) if xs else None
        st = stats[cid]
        rows.append({"card": cid, "name": cd.name, "owner": cd.owner, "rarity": cd.rarity, "tag": cd.tag,
                     "offered": st["offered"], "pick_rate": round(st["picked"] / st["offered"], 3) if st["offered"] else None,
                     "in_win_share": round(sum(has(s) for s in wins) / len(wins), 3) if wins else None,
                     "win_with": round(rate(w), 3) if w else None, "win_without": round(rate(wo), 3) if wo else None,
                     "n_with": len(w)})
    for r in rows:
        r["lift"] = round(r["win_with"] - r["win_without"], 3) if r["win_with"] is not None and r["win_without"] is not None else None
    rows.sort(key=lambda r: -(r["lift"] or -9))
    m = aggregate([r[2] for r in ok])
    out = {"tier": tier, "games_per_combo": games, "overrides": over, "runs": len(ok), "errors": sum(1 for r in res if r[3]),
           "run_win_rate": m["run_win_rate"], "by_class": {c: aggregate(by_class[c])["run_win_rate"] for c in CLASSES},
           "synthetic": True, "cards": rows}
    Path(__file__).with_name(f"{name}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("runs", "errors", "run_win_rate", "by_class")}))
    print(f"{'card':18} {'own':9} {'rar':8} {'pick':>5} {'winshr':>6} {'with':>5} {'w/o':>5} {'lift':>6} {'n':>4}")
    for r in rows:
        print(f"{r['card'][:18]:18} {r['owner'][:9]:9} {r['rarity'][:8]:8} {r['pick_rate'] or 0:5.2f} {r['in_win_share'] or 0:6.2f} "
              f"{r['win_with'] or 0:5.2f} {r['win_without'] or 0:5.2f} {r['lift'] or 0:6.2f} {r['n_with']:4}")


if __name__ == "__main__":
    main()
