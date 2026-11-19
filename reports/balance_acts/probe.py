"""Act-mode balance probe (A-019 Phase 1). Runs sim.run's play_game for a few bots/classes and prints the act metrics.

    python reports/balance_acts/probe.py NAME TIER GAMES [KEY=VALUE ...]

KEY=VALUE are in-memory what-ifs (same syntax as sim.run --set, plus acts.* and beasts.*). Writes NAME.json here.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from sim.metrics import aggregate
from sim.run import apply_overrides, play_game

BOTS = ("greedy", "combo", "turtle", "healer")
CLASSES = ("bastion", "hexweaver", "trickster")


def _one(args):
    cls, tier, bot, seed, overrides = args
    apply_overrides(overrides)
    r = play_game(cls, tier, bot, seed, check=False, boss="neural", player_model="ghost", npcs=True, node_map=True)
    return cls, bot, r.get("summary"), r.get("error"), r.get("trace")


def main():
    name, tier, games = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    overrides = {k: json.loads(v) for k, v in (x.split("=", 1) for x in sys.argv[4:])}
    jobs = [(c, tier, b, 500_000 + i, overrides) for c in CLASSES for b in BOTS for i in range(games)]
    with ProcessPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(_one, jobs, chunksize=4))
    errs = [r for r in res if r[3]]
    if errs:
        print("ERRORS", len(errs), errs[0][4][-1500:])
    out = {"tier": tier, "games_per_combo": games, "overrides": overrides, "by_bot": {}, "by_class": {}}
    for b in BOTS:
        m = aggregate([r[2] for r in res if r[1] == b and r[2]])
        out["by_bot"][b] = {"run_win_rate": m["run_win_rate"], "acts": m["acts"],
                            "close": m["fun"]["close_game_rate"], "turns": m["fun"]["avg_fight_turns"]}
    for c in CLASSES:
        out["by_class"][c] = aggregate([r[2] for r in res if r[0] == c and r[2]])["run_win_rate"]
    allm = aggregate([r[2] for r in res if r[2]])
    out["overall"] = {"run_win_rate": allm["run_win_rate"], "acts": allm["acts"], "fun": {
        k: allm["fun"][k] for k in ("close_game_rate", "comeback_rate", "avg_fight_turns", "dominant_strategies")}}
    Path(__file__).with_name(f"{name}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for b, v in out["by_bot"].items():
        a = v["acts"]
        print(f"{b:7s} win={v['run_win_rate']} cleared={a['act_cleared_rate']} kinds={a['fight_win_rate_by_kind']} "
              f"boss={a['boss_win_rate_by_act']} n={a['fights_per_run_by_kind']}")
    print("classes", out["by_class"], "keepsakes/run", allm["acts"]["avg_keepsakes"])
    print("top keepsakes in wins", list(allm["acts"]["keepsake_share_in_wins"].items())[:5])


if __name__ == "__main__":
    main()
