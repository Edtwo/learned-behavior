"""Stray balance probe (A-036): act-mode runs, neural Wolf + Ghost, folk on (the web game's setup), all 7 bots x 3
classes. Per class: run wins, acts cleared, fight win rate and HP left by enemy kind (beast / elite / wolf boss),
and for the Stray the share of winning vs losing runs that hold each Stray card. SYNTHETIC data.

    python reports/balance_stray/probe.py NAME TIER GAMES [KEY=VALUE ...]     (sim.run --set what-ifs, in memory)
"""
import json
import statistics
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
    if "STRAY_SLIP" in over:                       # the A-036 passive on/off (engine.combat.STRAY_SLIP)
        import engine.combat
        engine.combat.STRAY_SLIP = over.pop("STRAY_SLIP")
    apply_overrides(over)
    r = play_game(cls, tier, bot, seed, check=True, boss="neural", player_model="ghost", npcs=True, node_map=True)
    return cls, bot, r.get("summary"), r.get("error")


def main():
    name, tier, games = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    over = {k: json.loads(v) for k, v in (x.split("=", 1) for x in sys.argv[4:])}
    jobs = [(c, tier, b, 800_000 + i, over) for c in CLASSES for b in BOTS for i in range(games)]
    with ProcessPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(_one, jobs, chunksize=4))
    ok = [r for r in res if r[2]]
    out = {"tier": tier, "games_per_combo": games, "overrides": over, "errors": sum(1 for r in res if r[3]),
           "runs": len(ok), "synthetic": True}
    allm = aggregate([r[2] for r in ok])
    out.update(crashes=allm["crashes"], invariant_failures=allm["invariant_failures"], run_win_rate=allm["run_win_rate"])
    out["classes"] = {}
    for c in CLASSES:
        sums = [r[2] for r in ok if r[0] == c]
        m = aggregate(sums)
        kinds = defaultdict(list)
        for s in sums:
            for f in s["acts"]["beast_fights"]:
                kinds[f["enemy"]].append(f)
            for f in s["fights"]:
                kinds["wolf_boss" if f.get("boss") else "wolf_stalk"].append(f)
        out["classes"][c] = {
            "run_win": m["run_win_rate"],
            "run_win_sensible": aggregate([r[2] for r in ok if r[0] == c and r[1] != "random"])["run_win_rate"],
            "act_cleared": m["acts"]["act_cleared_rate"],
            "fights": {k: {"n": len(v), "win": round(sum(f["result"] == "win" for f in v) / len(v), 3),
                           "hp_left": round(statistics.mean(f.get("player_hp_pct", 0) for f in v), 3),
                           "turns": round(statistics.mean(f.get("turns", 0) for f in v), 2)}
                       for k, v in sorted(kinds.items()) if v}}
    st = [r[2] for r in ok if r[0] == "trickster"]
    from engine.content import cards
    tcards = [cid for cid, cd in cards().items() if cd.owner == "trickster" and not cd.starter]
    w, l = [s for s in st if s["won"]], [s for s in st if not s["won"]]
    has = lambda s, cid: any(x.rstrip("+") == cid for x in s["final_deck"])
    out["stray_cards"] = {cid: {"in_wins": round(sum(has(s, cid) for s in w) / max(1, len(w)), 3),
                                "in_losses": round(sum(has(s, cid) for s in l) / max(1, len(l)), 3)} for cid in tcards}
    Path(__file__).with_name(f"{name}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("runs", "errors", "crashes", "invariant_failures", "run_win_rate")}))
    for c, v in out["classes"].items():
        print(c, json.dumps(v))
    print("stray_cards", json.dumps(out["stray_cards"]))


if __name__ == "__main__":
    main()
