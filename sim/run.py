"""Headless batch simulator: bots vs Mnemos, no UI.

Examples:
    python -m sim.run --boss-tier 1 --opponent greedy --games 1000 --seed 0 --out reports/
    python -m sim.run --class all --boss-tier all --opponent all --games 1000 --workers 8
    python -m sim.run --boss neural --model models/mnemos_cp2.zip --opponent random --games 300

Every game runs the invariant checks after every action. A crash or invariant failure is counted
(and the first few tracebacks saved), never silently ignored.
Output: one JSON report with metrics per (class, tier, bot) plus totals and class balance.
All data produced here is SYNTHETIC.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from engine.content import classes
from engine.run import Run
from sim.bots import BOTS
from sim.invariants import InvariantError, check_fight, check_run
from sim.metrics import aggregate

MAX_STEPS_PER_RUN = 20_000


def policy_factory(boss: str = "scripted", model_path: str | None = None, sample: bool = False):
    """How Mnemos picks intents: "scripted" (CP1 rules, default) or "neural" (the trained network).
    None means Run's own default (ScriptedPolicy). The ai/ package (and torch) is only imported for neural."""
    if boss == "scripted":
        return None
    if boss == "neural":
        from ai.mnemos_policy import DEFAULT_MODEL, NeuralPolicy, load_model
        model = load_model(model_path or DEFAULT_MODEL)
        # sample=True: "a little random" (seeded) for people; False: always the best move (evaluation)
        return lambda rng: NeuralPolicy(rng, model=model, deterministic=not sample)
    raise ValueError(f"unknown boss {boss!r} (use 'scripted' or 'neural')")


def make_predictor(player_model: str = "counter", seed: int = 0):
    """Mnemos's player model: "counter" (CP1 frequency counter, default) or "ghost" (the CP3 network,
    which also studies the player between rounds). torch is only imported for the Ghost."""
    if player_model == "counter":
        return None
    if player_model in ("ghost", "ghost-frozen"):
        from ai.ghost import GhostPredictor
        # ghost-frozen = the pretrained Ghost that never studies you (the experiment's control condition)
        return GhostPredictor(seed=seed, adapt=(player_model == "ghost"))
    raise ValueError(f"unknown player model {player_model!r} (use 'counter' or 'ghost')")


def play_game(class_id: str, tier: int, bot_name: str, seed: int, check: bool = True,
              boss: str = "scripted", model_path: str | None = None, player_model: str = "counter") -> dict:
    """Play one full run. Returns {"summary": ...} or {"error": kind, "trace": ...}."""
    try:
        run = Run(class_id, tier=tier, seed=seed, policy_factory=policy_factory(boss, model_path),
                  predictor=make_predictor(player_model, seed))
        bot = BOTS[bot_name](random.Random(f"{seed}-bot-{bot_name}"))
        steps = 0
        while not run.over:
            steps += 1
            if steps > MAX_STEPS_PER_RUN:
                return {"error": "stall", "trace": f"run did not finish in {MAX_STEPS_PER_RUN} steps"}
            action = bot.act(run)
            run.step(action)
            events = run.pop_events()
            if check:
                if run.phase == "fight":
                    check_fight(run.fight, events)
                check_run(run)
        return {"summary": run.summary()}
    except InvariantError as e:
        return {"error": "invariant", "trace": f"{e}\n{traceback.format_exc()}"}
    except Exception:  # noqa: BLE001 - any crash is a finding
        return {"error": "crash", "trace": traceback.format_exc()}


def _batch(args):
    class_id, tier, bot, seeds, check, boss, model_path, player_model = args
    return [play_game(class_id, tier, bot, s, check, boss, model_path, player_model) for s in seeds]


def run_combo(class_id, tier, bot, games, seed, workers, check=True, save_logs=None,
              boss="scripted", model_path=None, player_model="counter", executor=None):
    """executor: an already-running process pool to reuse (main() shares one across all combos, so worker
    processes, and heavy imports like torch, start only once instead of once per combo)."""
    seeds = list(range(seed, seed + games))
    chunk = max(1, games // (workers * 4)) if workers > 1 else games
    jobs = [(class_id, tier, bot, seeds[i:i + chunk], check, boss, model_path, player_model)
            for i in range(0, games, chunk)]
    results = []
    if executor is not None:
        for part in executor.map(_batch, jobs):
            results.extend(part)
    elif workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for part in ex.map(_batch, jobs):
                results.extend(part)
    else:
        for j in jobs:
            results.extend(_batch(j))
    summaries = [r["summary"] for r in results if "summary" in r]
    errors = [r for r in results if "error" in r]
    metrics = aggregate(summaries,
                        crashes=sum(e["error"] == "crash" for e in errors),
                        invariant_failures=sum(e["error"] == "invariant" for e in errors),
                        stalls=sum(e["error"] == "stall" for e in errors))
    metrics["error_samples"] = [e["trace"][-1500:] for e in errors[:3]]
    if save_logs:
        tag = "" if boss == "scripted" else f"_{boss}"
        path = Path(save_logs) / f"{class_id}_t{tier}_{bot}_s{seed}{tag}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            for s in summaries:
                f.write(json.dumps(s) + "\n")
    return metrics, summaries


def _expand(value, all_values):
    return list(all_values) if value == "all" else [type(all_values[0])(v) for v in str(value).split(",")]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run bot-vs-Mnemos simulations headlessly.")
    ap.add_argument("--class", dest="cls", default="all", help="class id, comma list, or 'all'")
    ap.add_argument("--boss-tier", default="0", help="0-3, comma list, or 'all'")
    ap.add_argument("--opponent", default="all", help=f"bot name ({', '.join(BOTS)}), comma list, or 'all'")
    ap.add_argument("--games", type=int, default=100, help="runs per (class, tier, bot) combination")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="reports/")
    ap.add_argument("--name", default=None, help="report file name (default: built from the options)")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--save-logs", default=None, help="write per-run summaries (JSONL) to this folder, e.g. data/synthetic/")
    ap.add_argument("--no-checks", action="store_true", help="skip invariant checks (faster; not for testing)")
    ap.add_argument("--boss", choices=("scripted", "neural"), default="scripted",
                    help="Mnemos policy: scripted CP1 rules (default) or the trained network")
    ap.add_argument("--model", default=None, help="model file for --boss neural (default models/mnemos_cp2.zip)")
    ap.add_argument("--player-model", choices=("counter", "ghost", "ghost-frozen"), default="counter",
                    help="how Mnemos predicts the player: CP1 frequency counter (default) or the CP3 Ghost")
    args = ap.parse_args(argv)

    class_ids = _expand(args.cls, sorted(classes()))
    tiers = _expand(args.boss_tier, [0, 1, 2, 3])
    bots = _expand(args.opponent, list(BOTS))

    t0 = time.time()
    report = {"config": {"classes": class_ids, "tiers": tiers, "bots": bots, "games": args.games,
                         "seed": args.seed, "checks": not args.no_checks, "synthetic": True,
                         "boss": args.boss, "model": args.model if args.boss == "neural" else None,
                         "player_model": args.player_model},
              "results": {}}
    all_summaries = []
    by_class = {c: [] for c in class_ids}
    pool = ProcessPoolExecutor(max_workers=args.workers) if args.workers > 1 else None
    combos = [(c, t, b) for c in class_ids for t in tiers for b in bots]
    for c, t, b in combos:
        m, sums = run_combo(c, t, b, args.games, args.seed, args.workers,
                            check=not args.no_checks, save_logs=args.save_logs,
                            boss=args.boss, model_path=args.model, player_model=args.player_model,
                            executor=pool)
        key = f"{c}/t{t}/{b}"
        report["results"][key] = m
        all_summaries.extend(sums)
        by_class[c].extend(sums)
        f = m["fun"]
        print(f"{key:28s} runs={m['runs']:5d} win={m['run_win_rate']!s:7s} rounds={m['avg_rounds_cleared']!s:5s} "
              f"turns={f['avg_fight_turns']!s:6s} close={f['close_game_rate']!s:7s} "
              f"kairos={m['kairos']['success_rate']!s:7s} crash={m['crashes']} inv={m['invariant_failures']}")

    if pool is not None:
        pool.shutdown()
    total_errors = sum(m["crashes"] for m in report["results"].values())
    total_inv = sum(m["invariant_failures"] for m in report["results"].values())
    total_stall = sum(m["stalls"] for m in report["results"].values())
    overall = aggregate(all_summaries, total_errors, total_inv, total_stall)
    report["overall"] = {k: v for k, v in overall.items() if k != "cards"}
    report["overall_cards"] = overall["cards"]
    report["class_balance"] = {c: aggregate(s)["run_win_rate"] for c, s in by_class.items()}
    rates = [r for r in report["class_balance"].values() if r is not None]
    report["class_balance_spread"] = round(max(rates) - min(rates), 4) if rates else None
    report["seconds"] = round(time.time() - t0, 1)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    name = args.name or f"sim_{'-'.join(class_ids)}_t{'-'.join(map(str, tiers))}_{'-'.join(bots)}_g{args.games}_s{args.seed}.json"
    if len(name) > 120:
        name = f"sim_g{args.games}_s{args.seed}.json"
    if args.boss != "scripted" and not args.name:
        name = name.replace("sim_", f"sim_{args.boss}_", 1)
    path = out / name
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1)
    print(f"\nclass balance: {report['class_balance']} (spread {report['class_balance_spread']})")
    print(f"crashes={total_errors} invariant_failures={total_inv} stalls={total_stall}  ({report['seconds']}s)")
    print(f"report -> {path}")
    return report


if __name__ == "__main__":
    main()
