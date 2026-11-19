"""Phase 2 balance probe (thread + the Peddler, A-026..A-030): act-mode runs, neural Wolf + the Ghost, all 7 bots x 3
classes, folk on (the web game's setup). Prints and saves the act metrics, Wolf-boss win rate per act, dominant cards
and how the bots used the Peddler.

    python reports/balance_shop/probe.py NAME TIER GAMES [KEY=VALUE ...]

KEY=VALUE are in-memory what-ifs (same syntax as sim.run --set, e.g. acts.wolf.boss_hp_mult=[1.0,1.6,2.0] or
card.mend.effects=...). Nothing is written to the data files. Writes reports/balance_shop/NAME.json. SYNTHETIC data.
"""
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from sim.bots import BOTS
from sim.metrics import aggregate
from sim.run import apply_overrides, play_game

CLASSES = ("bastion", "hexweaver", "trickster")
SENSIBLE = ("greedy", "turtle", "healer", "combo", "adaptive", "noisy")     # every bot but Random


def _apply(overrides):
    """sim.run's what-ifs, plus "cardheal.ID": [base, plus] = that card's heal amounts (in memory only)."""
    heal = {k.split(".", 1)[1]: v for k, v in overrides.items() if k.startswith("cardheal.")}
    apply_overrides({k: v for k, v in overrides.items() if not k.startswith("cardheal.")})
    if heal:
        from engine.content import cards
        for cid, (base, plus) in heal.items():
            for stats, amt in ((cards()[cid].base, base), (cards()[cid].plus, plus)):
                effs = tuple({**e, "amount": amt} if e["op"] == "heal" else e for e in stats.effects)
                object.__setattr__(stats, "effects", effs)


def _one(args):
    cls, tier, bot, seed, overrides = args
    _apply(overrides)
    r = play_game(cls, tier, bot, seed, check=True, boss="neural", player_model="ghost", npcs=True, node_map=True)
    return cls, bot, r.get("summary"), r.get("error"), r.get("trace")


def _boss(sums):
    m = aggregate(sums)
    return m["acts"]["boss_win_rate_by_act"], m


def main():
    name, tier, games = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    overrides = {k: json.loads(v) for k, v in (x.split("=", 1) for x in sys.argv[4:])}
    jobs = [(c, tier, b, 600_000 + i, overrides) for c in CLASSES for b in BOTS for i in range(games)]
    with ProcessPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(_one, jobs, chunksize=4))
    errs = [r for r in res if r[3]]
    if errs:
        print("ERRORS", len(errs), errs[0][4][-1500:])
    ok = [r for r in res if r[2]]
    out = {"tier": tier, "games_per_combo": games, "overrides": overrides, "errors": len(errs),
           "boss": "neural", "player_model": "ghost", "npcs": True, "synthetic": True, "by_bot": {}, "by_class": {}}
    for b in BOTS:
        bb, m = _boss([r[2] for r in ok if r[1] == b])
        out["by_bot"][b] = {"run_win_rate": m["run_win_rate"], "boss_win_rate_by_act": bb,
                            "act_cleared_rate": m["acts"]["act_cleared_rate"]}
    for c in CLASSES:
        out["by_class"][c] = aggregate([r[2] for r in ok if r[0] == c])["run_win_rate"]
    allm = aggregate([r[2] for r in ok])
    sens, sm = _boss([r[2] for r in ok if r[1] in SENSIBLE])
    shops = [e for r in ok for e in r[2]["acts"]["shop_log"]]
    thread = [r[2]["acts"]["thread"] for r in ok]
    bought = Counter(b["item"] for e in shops for b in e["bought"])
    out["overall"] = {
        "run_win_rate": allm["run_win_rate"], "run_win_rate_sensible_bots": sm["run_win_rate"],
        "boss_win_rate_by_act": allm["acts"]["boss_win_rate_by_act"], "boss_win_rate_by_act_sensible_bots": sens,
        "acts": allm["acts"], "crashes": allm["crashes"], "invariant_failures": allm["invariant_failures"],
        "fun": {k: allm["fun"][k] for k in ("close_game_rate", "comeback_rate", "avg_fight_turns",
                                             "dominant_strategies", "dead_cards", "run_variety")},
        "peddler": {"visits_per_run": round(len(shops) / len(ok), 2),
                    "removals_per_run": round(sum(t["removals"] for t in thread) / len(ok), 2),
                    "bought_per_run": {k: round(v / len(ok), 2) for k, v in bought.items()},
                    "thread_earned_avg": round(sum(t["earned"] for t in thread) / len(ok), 1),
                    "thread_spent_avg": round(sum(t["spent"] for t in thread) / len(ok), 1),
                    "visits_buying_nothing": round(sum(not e["bought"] and e["removed"] is None for e in shops)
                                                   / max(1, len(shops)), 3)},
    }
    out["class_spread"] = round(max(out["by_class"].values()) - min(out["by_class"].values()), 4)
    Path(__file__).with_name(f"{name}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for b, v in out["by_bot"].items():
        print(f"{b:9s} win={v['run_win_rate']} boss={v['boss_win_rate_by_act']} cleared={v['act_cleared_rate']}")
    o = out["overall"]
    print("ALL   boss by act", o["boss_win_rate_by_act"], "run win", o["run_win_rate"])
    print("SENS  boss by act", o["boss_win_rate_by_act_sensible_bots"], "run win", o["run_win_rate_sensible_bots"])
    print("kinds", o["acts"]["fight_win_rate_by_kind"], "fights/run", o["acts"]["fights_per_run_by_kind"])
    print("classes", out["by_class"], "spread", out["class_spread"])
    print("fun", o["fun"])
    print("peddler", o["peddler"])
    print("errors", len(errs))


if __name__ == "__main__":
    main()
