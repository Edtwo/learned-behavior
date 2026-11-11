"""CP4 experiment: does Greymaw get better at reading you when the Ghost STUDIES you between rounds?

    python -m ai.experiment_cp4 --model models/mnemos_cp4.zip --games 40 --seed 700000

Two conditions, played on EXACTLY the same seeds (same classes, decks, bots, dice):
  adaptive   the Ghost fine-tunes on the player's turns between rounds ("The Wolf circles. It is learning
             your scent...")
  frozen     the same pretrained Ghost, but it never studies (it only knows players "in general")
Everything else is identical: the same trained Greymaw network, frozen weights, deterministic moves.
Changing only ONE thing between conditions is what makes the comparison fair (a controlled experiment).

Measured per round of the run (1-8):
  prediction accuracy   how often Greymaw's read of the player's turn was right
  Greymaw fight wins    how often the player lost that round's fight
  Pounce use / success  how often it gambled on the Pounce, and how often the gamble paid off
All players here are scripted bots (SYNTHETIC data): this tests the machinery. The real experiment uses
human playtesters (data/human/) in CP5-CP6.
"""
from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from engine.content import classes
from sim.run import play_game

CONDITIONS = {"adaptive": "ghost", "frozen": "ghost-frozen"}


def _job(args):
    cond, class_id, tier, bot, seeds, model = args
    out = []
    for s in seeds:
        r = play_game(class_id, tier, bot, s, check=True, boss="neural", model_path=model,
                      player_model=CONDITIONS[cond])
        out.append(r.get("summary") or {"error": r.get("error"), "trace": r.get("trace", "")[-400:]})
    return cond, bot, out


def summarize(runs: list[dict]) -> dict:
    by_round = defaultdict(lambda: {"fights": 0, "mnemos_wins": 0, "acc_sum": 0.0, "acc_n": 0,
                                    "k_att": 0, "k_hit": 0})
    for s in runs:
        for f in s["fights"]:
            d = by_round[f["round"]]
            d["fights"] += 1
            d["mnemos_wins"] += f["result"] != "win"
            if f["prediction_accuracy"] is not None:
                d["acc_sum"] += f["prediction_accuracy"]
                d["acc_n"] += 1
            d["k_att"] += f["kairos_attempts"]
            d["k_hit"] += f["kairos_hits"]

    def rate(a, b):
        return round(a / b, 4) if b else None

    rounds = {r: {"fights": d["fights"], "prediction_accuracy": rate(d["acc_sum"], d["acc_n"]),
                  "mnemos_fight_win_rate": rate(d["mnemos_wins"], d["fights"]),
                  "pounce_per_fight": rate(d["k_att"], d["fights"]),
                  "pounce_success": rate(d["k_hit"], d["k_att"])} for r, d in sorted(by_round.items())}
    tot = {k: sum(d[k] for d in by_round.values()) for k in ("fights", "mnemos_wins", "acc_sum", "acc_n", "k_att", "k_hit")}
    return {"runs": len(runs),
            "player_run_win_rate": rate(sum(s["won"] for s in runs), len(runs)),
            "avg_rounds_cleared": rate(sum(s["rounds_cleared"] for s in runs), len(runs)),
            "prediction_accuracy": rate(tot["acc_sum"], tot["acc_n"]),
            "mnemos_fight_win_rate": rate(tot["mnemos_wins"], tot["fights"]),
            "pounce_per_fight": rate(tot["k_att"], tot["fights"]),
            "pounce_success": rate(tot["k_hit"], tot["k_att"]),
            "by_round": rounds}


def plot(result: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.3))
    panels = (("prediction_accuracy", "How often Greymaw reads you right"),
              ("mnemos_fight_win_rate", "How often Greymaw wins the fight"),
              ("pounce_success", "How often a Pounce lands"))
    for ax, (key, title) in zip(axes, panels):
        for cond in CONDITIONS:
            br = result["overall"][cond]["by_round"]
            rounds = [int(r) for r in br if br[r]["fights"] >= 20]
            ax.plot(rounds, [br[r][key] if isinstance(next(iter(br)), int) else br[str(r)][key] for r in rounds],
                    marker="o", label=f"{cond} Ghost")
        ax.set_xlabel("round of the run"); ax.set_title(title); ax.set_ylim(0, 1); ax.legend()
    fig.suptitle("Adaptive vs frozen Ghost (synthetic bots, same seeds)")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Adaptive vs frozen Ghost with the trained Greymaw.")
    ap.add_argument("--model", default="models/mnemos_cp4.zip")
    ap.add_argument("--games", type=int, default=40, help="runs per (condition, class, tier, bot)")
    ap.add_argument("--tiers", default="0,1")
    ap.add_argument("--bots", default="noisy,adaptive,healer,combo,turtle,greedy,random")
    ap.add_argument("--seed", type=int, default=700_000)
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--out", default="reports/experiment_cp4.json")
    args = ap.parse_args(argv)
    tiers = [int(t) for t in args.tiers.split(",")]
    bots = args.bots.split(",")
    seeds = list(range(args.seed, args.seed + args.games))
    jobs = [(cond, c, t, b, seeds, args.model) for cond in CONDITIONS for c in sorted(classes())
            for t in tiers for b in bots]
    t0 = time.time()
    runs = defaultdict(list)
    per_bot = defaultdict(list)
    errors = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for cond, bot, out in ex.map(_job, jobs):
            for s in out:
                if "error" in s:
                    errors.append(s)
                else:
                    runs[cond].append(s)
                    per_bot[(cond, bot)].append(s)
    result = {
        "config": {**vars(args), "conditions": CONDITIONS, "synthetic": True},
        "overall": {cond: summarize(rs) for cond, rs in runs.items()},
        "by_bot": {bot: {cond: {k: v for k, v in summarize(per_bot[(cond, bot)]).items() if k != "by_round"}
                         for cond in CONDITIONS} for bot in bots},
        "errors": len(errors), "error_samples": errors[:3], "seconds": round(time.time() - t0, 1),
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, indent=1))
    result["overall"] = json.loads(json.dumps(result["overall"]))   # string round keys, same as the file
    plot(result, Path("reports/plots/experiment_cp4_adaptive_vs_frozen.png"))
    for cond in CONDITIONS:
        o = result["overall"][cond]
        print(f"{cond:9s} runs={o['runs']} read={o['prediction_accuracy']} greymaw_wins={o['mnemos_fight_win_rate']} "
              f"pounce/fight={o['pounce_per_fight']} pounce_lands={o['pounce_success']} "
              f"player_run_win={o['player_run_win_rate']}")
    print("errors:", len(errors), "| seconds:", result["seconds"])


if __name__ == "__main__":
    main()
