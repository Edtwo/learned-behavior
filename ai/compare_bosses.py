"""Frozen neural Mnemos vs scripted Mnemos: same full runs (same seeds, classes, tiers, bots), two bosses.

    python -m ai.compare_bosses --games 100 --boss-tier 0 --seed 5000

Runs sim.run twice (scripted, then neural with the network frozen) and writes one JSON with both
results side by side plus the differences. "Frozen" means the network never updates during the run;
the adaptive (between-round fine-tuning) version is CP4. Bot data only: SYNTHETIC, not experiment results.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from sim import run as sim_run


def _bot_view(report: dict) -> dict:
    """Per-bot boss fight win rate (Mnemos's view) averaged over classes/tiers, weighted by fights."""
    out: dict[str, dict] = {}
    for key, m in report["results"].items():
        bot = key.split("/")[-1]
        d = out.setdefault(bot, {"fights": 0, "player_fight_wins": 0, "kairos_attempts": 0, "kairos_hits": 0,
                                 "rounds_cleared": 0.0, "runs": 0})
        fights = m.get("fights") or 0
        d["fights"] += fights
        d["player_fight_wins"] += round((m.get("fight_win_rate") or 0) * fights)
        k = m.get("kairos", {})
        d["kairos_attempts"] += k.get("attempts", 0) or 0
        d["kairos_hits"] += k.get("hits", 0) or 0
        d["rounds_cleared"] += (m.get("avg_rounds_cleared") or 0) * m["runs"]
        d["runs"] += m["runs"]
    view = {}
    for bot, d in out.items():
        view[bot] = {
            "mnemos_fight_win_rate": round(1 - d["player_fight_wins"] / d["fights"], 4) if d["fights"] else None,
            "avg_rounds_cleared_by_player": round(d["rounds_cleared"] / d["runs"], 3) if d["runs"] else None,
            "kairos_success_rate": round(d["kairos_hits"] / d["kairos_attempts"], 4) if d["kairos_attempts"] else None,
            "kairos_per_fight": round(d["kairos_attempts"] / d["fights"], 3) if d["fights"] else None,
        }
    return view


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compare the frozen neural Mnemos with the scripted one.")
    ap.add_argument("--games", type=int, default=100)
    ap.add_argument("--boss-tier", default="0")
    ap.add_argument("--class", dest="cls", default="all")
    ap.add_argument("--opponent", default="all")
    ap.add_argument("--seed", type=int, default=5000)
    ap.add_argument("--model", default="models/mnemos_cp2.zip")
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--out", default="reports/")
    args = ap.parse_args(argv)

    common = ["--class", args.cls, "--boss-tier", args.boss_tier, "--opponent", args.opponent,
              "--games", str(args.games), "--seed", str(args.seed), "--out", args.out]
    if args.workers:
        common += ["--workers", str(args.workers)]
    stem = f"g{args.games}_t{args.boss_tier.replace(',', '-')}_s{args.seed}"
    scripted = sim_run.main(common + ["--boss", "scripted", "--name", f"compare_scripted_{stem}.json"])
    neural = sim_run.main(common + ["--boss", "neural", "--model", args.model, "--name", f"compare_neural_{stem}.json"])

    s_view, n_view = _bot_view(scripted), _bot_view(neural)
    comp = {"config": {**vars(args), "synthetic": True,
                       "note": "Same seeds for both bosses. Frozen = no learning during play."},
            "by_bot": {b: {"scripted": s_view[b], "neural": n_view[b],
                           "delta_mnemos_fight_win_rate": round(n_view[b]["mnemos_fight_win_rate"]
                                                                - s_view[b]["mnemos_fight_win_rate"], 4)}
                       for b in s_view},
            "overall": {"scripted": {k: scripted["overall"].get(k) for k in ("run_win_rate", "fight_win_rate", "avg_rounds_cleared")},
                        "neural": {k: neural["overall"].get(k) for k in ("run_win_rate", "fight_win_rate", "avg_rounds_cleared")},
                        "scripted_fun": scripted["overall"].get("fun"), "neural_fun": neural["overall"].get("fun"),
                        "neural_crashes": neural["overall"].get("crashes"),
                        "neural_invariant_failures": neural["overall"].get("invariant_failures")}}
    path = Path(args.out) / f"compare_frozen_vs_scripted_{stem}.json"
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(comp, fh, indent=1)
    print("\nMnemos FIGHT win rate (full runs)    scripted   neural   delta")
    for b, d in comp["by_bot"].items():
        print(f"  {b:9s}                          {d['scripted']['mnemos_fight_win_rate']:.3f}    "
              f"{d['neural']['mnemos_fight_win_rate']:.3f}   {d['delta_mnemos_fight_win_rate']:+.3f}")
    print(f"comparison -> {path}")
    return comp


if __name__ == "__main__":
    main()
