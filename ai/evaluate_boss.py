"""Evaluate a trained Mnemos: how often does it win, against whom, and how does it use Kairos?

Examples:
    python -m ai.evaluate_boss --model models/mnemos_cp2.zip --episodes 200 --seed 10000
    python -m ai.evaluate_boss --model models/mnemos_cp2.zip --opponent random,noisy --tier 0

Each EVALUATION episode is one fight (same randomized setup as training), but the network plays
DETERMINISTICALLY: it always picks its single most likely intent instead of sampling. That measures what
it has learned, without the exploration dice. Seeds here are far from training seeds, so the fights are
ones it has (almost certainly) never seen: this guards against OVERFITTING (see learning/NOTES.md).

"Win" below always means MNEMOS won (the player lost). All data is SYNTHETIC (bots, not humans).
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from ai.gym_env import A_KAIROS, CLASS_IDS, MnemosEnv
from sim.bots import BOTS


def run_episode(model, env: MnemosEnv, seed: int, deterministic: bool = True) -> dict:
    """Play one fight with the model choosing every intent. Returns what happened."""
    obs, info = env.reset(seed=seed)
    total, steps, kairos_uses = 0.0, 0, 0
    fights = []                              # one entry per fight (CP4 episodes can hold several)
    while True:
        mask = env.action_masks()
        action, _ = model.predict(obs, action_masks=mask, deterministic=deterministic)
        action = int(action)
        kairos_uses += action == A_KAIROS
        obs, r, term, trunc, info = env.step(action)
        total += r
        steps += 1
        if "fight_done" in info:
            fights.append(info["fight_done"])
        if term or trunc:
            break
    f = env.fight
    return {"mnemos_won": f.result == "loss", "result": f.result, "reward": total, "steps": steps,
            "turns": f.turn, "kairos_uses": kairos_uses,
            "kairos_hits": sum(x["kairos_hits"] for x in fights),
            "kairos_attempts": sum(x["kairos_attempts"] for x in fights),
            "class": f.player.class_id, "tier": f.tier, "fights": fights}


def summarize(eps: list[dict]) -> dict:
    """Turn a list of episode results into rates."""
    n = len(eps)
    fights = [x for e in eps for x in e.get("fights", [])] or [
        {"result": e["result"], "kairos_attempts": e["kairos_attempts"], "kairos_hits": e["kairos_hits"]} for e in eps]
    nf = len(fights)
    att = sum(x["kairos_attempts"] for x in fights)
    return {
        "episodes": n,
        "fights": nf,
        # per FIGHT (with one fight per episode this equals the CP2 per-episode number)
        "mnemos_win_rate": round(sum(x["result"] == "loss" for x in fights) / nf, 4),
        "timeout_rate": round(sum(x["result"] == "timeout" for x in fights) / nf, 4),
        "mean_reward": round(float(np.mean([e["reward"] for e in eps])), 4),
        "mean_episode_length": round(float(np.mean([e["steps"] for e in eps])), 3),
        "kairos_per_fight": round(att / nf, 4),
        "kairos_success_rate": round(sum(x["kairos_hits"] for x in fights) / att, 4) if att else None,
    }


def evaluate_bot(model, bot: str, episodes: int, seed: int, tier=None, classes=None, **env_kwargs) -> dict:
    """env_kwargs go to MnemosEnv (e.g. fights_per_episode=3, player_model="ghost", study=True)."""
    env = MnemosEnv(tier=tier, opponents=[bot], classes=classes, **env_kwargs)
    return summarize([run_episode(model, env, seed + i) for i in range(episodes)])


def evaluate(model, bots=None, classes=None, tiers=None, episodes: int = 200, seed: int = 10_000) -> dict:
    """Full grid: every bot x class x tier, `episodes` fights each, plus per-bot and overall totals."""
    bots = list(bots or BOTS)
    classes = list(classes or CLASS_IDS)
    tiers = list(tiers if tiers is not None else [0, 1, 2, 3])
    grid, by_bot, all_eps = {}, {b: [] for b in bots}, []
    for b in bots:
        for c in classes:
            for t in tiers:
                env = MnemosEnv(tier=t, opponents=[b], classes=[c])
                eps = [run_episode(model, env, seed + i) for i in range(episodes)]
                grid[f"{b}/{c}/t{t}"] = summarize(eps)
                by_bot[b] += eps
                all_eps += eps
    return {"by_bot": {b: summarize(e) for b, e in by_bot.items()},
            "by_bot_class_tier": grid,
            "overall": summarize(all_eps)}


def load_model(path: str):
    from sb3_contrib import MaskablePPO
    return MaskablePPO.load(path, device="cpu")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Evaluate a trained Mnemos model against the scripted bots.")
    ap.add_argument("--model", default="models/mnemos_cp2.zip")
    ap.add_argument("--opponent", default="all", help=f"bot name(s), comma list, or 'all' ({', '.join(BOTS)})")
    ap.add_argument("--class", dest="cls", default="all")
    ap.add_argument("--tier", default="all", help="0-3, comma list, or 'all'")
    ap.add_argument("--episodes", type=int, default=200, help="fights per (bot, class, tier)")
    ap.add_argument("--seed", type=int, default=10_000)
    ap.add_argument("--out", default="reports/")
    ap.add_argument("--name", default=None)
    args = ap.parse_args(argv)

    bots = list(BOTS) if args.opponent == "all" else args.opponent.split(",")
    classes = list(CLASS_IDS) if args.cls == "all" else args.cls.split(",")
    tiers = [0, 1, 2, 3] if args.tier == "all" else [int(t) for t in args.tier.split(",")]

    t0 = time.time()
    model = load_model(args.model)
    res = evaluate(model, bots, classes, tiers, args.episodes, args.seed)
    report = {"config": {"model": args.model, "bots": bots, "classes": classes, "tiers": tiers,
                         "episodes": args.episodes, "seed": args.seed, "deterministic": True,
                         "synthetic": True, "win_means": "Mnemos won the fight"},
              **res, "seconds": round(time.time() - t0, 1)}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / (args.name or f"eval_{Path(args.model).stem}_s{args.seed}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1)
    for b, m in res["by_bot"].items():
        print(f"{b:9s} mnemos_win={m['mnemos_win_rate']:.3f} len={m['mean_episode_length']:.1f} "
              f"kairos/fight={m['kairos_per_fight']:.2f} kairos_success={m['kairos_success_rate']}")
    print(f"overall mnemos_win={res['overall']['mnemos_win_rate']:.3f}  ({report['seconds']}s) -> {path}")
    return report


if __name__ == "__main__":
    main()
