"""CP4 report card: does Greymaw gamble on the Pounce sensibly, and are the three upbringings balanced?

Examples:
    python -m ai.cp4_report --model models/mnemos_cp4.zip
    python -m ai.cp4_report --model models/mnemos_cp4.zip --force-conf 0.9      # the forced-Pounce probe
    python -m ai.cp4_report --model models/mnemos_cp4.zip --set kairos.max_damage=40   # a "what if" rule change
    python -m ai.cp4_report --model models/mnemos_cp4.zip --set class.bastion.hp=82    # a "what if" class change

It plays the CP4 training setup (3 fights in a row, the Ghost studying in between) with the network playing
deterministically, and breaks every number down PER CLASS and PER BOT (averages hid a Bastion stall for two
checkpoints: learning/NOTES.md concept 34).

Two cheap experiments that avoid a 16-minute retrain:
  --force-conf X   Whenever the Pounce is allowed and the Ghost is at least X sure, FORCE a Pounce (once per
                   fight with --force-once). Comparing the damage of those turns with the network's own choices
                   on the same kind of turn tells us what a Pounce is really worth.
  --set a.b=v      Change a number of engine/data/mnemos.json in memory only (nothing is saved).
                   "class.<id>.hp=v" changes a class's HP the same way.

All data here is SYNTHETIC (bots, not humans).
"""
from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

CONF_BUCKETS = ((0.0, 0.6), (0.6, 0.8), (0.8, 0.95), (0.95, 1.01))


def _apply_overrides(overrides: dict) -> None:
    """In-memory rule changes like {"kairos.max_damage": 40} (the JSON file is never written)."""
    from sim.run import apply_overrides
    apply_overrides(overrides)


def run_cell(args: tuple) -> dict:
    """One (class, tier, bot) cell. Runs in a worker process."""
    model_path, cls, tier, bot, episodes, seed, force_conf, force_once, overrides = args
    import torch
    torch.set_num_threads(1)
    from ai.gym_env import A_KAIROS, ACTIONS, MnemosEnv
    from ai.mnemos_policy import load_model
    _apply_overrides(overrides)
    model = load_model(model_path)
    env = MnemosEnv(tier=tier, opponents=[bot], classes=[cls], fights_per_episode=3,
                    player_model="ghost", study=True)
    fights, steps = [], []
    for i in range(episodes):
        obs, _ = env.reset(seed=seed + i)
        forced_fight = -1
        prev = None                                  # the previous step of the SAME fight
        while True:
            f = env.fight
            mask = env.action_masks()
            conf = f.predict_next("kairos").confidence
            action = int(model.predict(obs, action_masks=mask, deterministic=True)[0])
            forced = False
            if (force_conf is not None and mask[A_KAIROS] and conf >= force_conf
                    and not (force_once and forced_fight == env.fight_index)):
                forced, action, forced_fight = action != A_KAIROS, A_KAIROS, env.fight_index
            p_hp, m_hp = f.player.hp, f.mnemos.hp
            obs, _, term, trunc, info = env.step(action)
            step = {"kind": ACTIONS[action], "allowed": bool(mask[A_KAIROS]), "conf": conf, "forced": forced,
                    "p_lost": p_hp - f.player.hp, "m_lost": m_hp - f.mnemos.hp, "m_lost_next": None,
                    "hit": None}
            if action == A_KAIROS and f.turn_log:
                k = [r for r in f.turn_log if "kairos" in r]
                step["hit"] = bool(k and k[-1]["kairos"]["hit"])
            if prev is not None:
                prev["m_lost_next"] = step["m_lost"]
            steps.append(step)
            prev = step
            if "fight_done" in info:
                fights.append(info["fight_done"])
                prev = None
            if term or trunc:
                break
    return {"cls": cls, "tier": tier, "bot": bot, "fights": fights, "steps": steps}


def _mean(xs) -> float | None:
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 3) if xs else None


def _fight_stats(fights: list[dict]) -> dict:
    n = len(fights)
    att = sum(x["kairos_attempts"] for x in fights)
    return {"fights": n,
            "player_fight_win": round(sum(x["result"] == "win" for x in fights) / n, 4) if n else None,
            "turns": _mean([x["turns"] for x in fights]),
            "pounce_per_fight": round(att / n, 3) if n else None,
            "pounce_success": round(sum(x["kairos_hits"] for x in fights) / att, 3) if att else None}


def summarize(cells: list[dict]) -> dict:
    by_class, by_bot, steps = defaultdict(list), defaultdict(list), []
    for c in cells:
        by_class[c["cls"]] += c["fights"]
        by_bot[c["bot"]] += c["fights"]
        steps += c["steps"]
    out = {"overall": _fight_stats([x for c in cells for x in c["fights"]]),
           "by_class": {k: _fight_stats(v) for k, v in sorted(by_class.items())},
           "by_bot": {k: _fight_stats(v) for k, v in by_bot.items()}}
    grid = defaultdict(list)
    for c in cells:
        grid[(c["cls"], c["bot"])] += c["fights"]
    out["player_win_by_class_and_bot"] = {
        cls: {bot: _fight_stats(grid[(cls, bot)])["player_fight_win"] for bot in by_bot}
        for cls in sorted(by_class)}
    wins = [v["player_fight_win"] for v in out["by_class"].values()]
    out["class_gap_points"] = round(100 * (max(wins) - min(wins)), 1)
    # Does it gamble MORE when the Ghost is surer? (share of Pounce-allowed turns where it Pounced)
    out["pounce_share_by_confidence"] = {}
    for lo, hi in CONF_BUCKETS:
        s = [x for x in steps if x["allowed"] and lo <= x["conf"] < hi]
        out["pounce_share_by_confidence"][f"{lo:.2f}-{min(hi, 1.0):.2f}"] = {
            "allowed_turns": len(s),
            "pounce_share": round(sum(x["kind"] == "kairos" for x in s) / len(s), 3) if s else None}
    # What is a turn worth? Damage dealt to Red on that turn, and the damage Greymaw takes on the NEXT turn
    # (a missed Pounce leaves it Startled), on turns where the Pounce was allowed and the Ghost was >= 80% sure.
    worth = defaultdict(list)
    for x in steps:
        if x["allowed"] and x["conf"] >= 0.8:
            key = x["kind"] if x["kind"] != "kairos" else ("kairos_forced" if x["forced"] else "kairos")
            worth[key].append(x)
    out["turn_worth_when_confident"] = {
        k: {"n": len(v), "red_hp_lost": _mean([x["p_lost"] for x in v]),
            "wolf_hp_lost_next_turn": _mean([x["m_lost_next"] for x in v]),
            "landed": _mean([float(x["hit"]) for x in v if x["hit"] is not None])}
        for k, v in sorted(worth.items(), key=lambda kv: -len(kv[1]))}
    return out


def report(model: str, episodes: int = 30, tiers=(0, 1), seed: int = 500_000, force_conf: float | None = None,
           force_once: bool = False, overrides: dict | None = None, workers: int = 7, bots=None) -> dict:
    from ai.gym_env import CLASS_IDS
    from sim.bots import BOTS
    jobs = [(model, c, t, b, episodes, seed, force_conf, force_once, overrides or {})
            for c in CLASS_IDS for t in tiers for b in (bots or BOTS)]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        cells = list(pool.map(run_cell, jobs))
    res = summarize(cells)
    res["config"] = {"model": model, "episodes_per_cell": episodes, "tiers": list(tiers), "seed": seed,
                     "force_conf": force_conf, "force_once": force_once, "overrides": overrides or {},
                     "synthetic": True, "seconds": round(time.time() - t0, 1)}
    return res


def print_report(res: dict) -> None:
    o = res["overall"]
    print(f"model {res['config']['model']}  overrides={res['config']['overrides']}  "
          f"force_conf={res['config']['force_conf']}  ({res['config']['seconds']}s)")
    print(f"overall: Greymaw fight wins {1 - o['player_fight_win']:.3f}  turns {o['turns']}  "
          f"Pounce/fight {o['pounce_per_fight']}  landed {o['pounce_success']}")
    for k, v in res["by_class"].items():
        print(f"  {k:10s} player wins {v['player_fight_win']:.3f}  turns {v['turns']}  "
              f"Pounce/fight {v['pounce_per_fight']}  landed {v['pounce_success']}")
    print(f"  class gap: {res['class_gap_points']} points (target <= 10)")
    for cls, row in res["player_win_by_class_and_bot"].items():
        print(f"    {cls:10s} " + "  ".join(f"{b}={w:.2f}" for b, w in row.items()))
    for k, v in res["by_bot"].items():
        print(f"  vs {k:9s} Greymaw wins {1 - v['player_fight_win']:.3f}  Pounce/fight {v['pounce_per_fight']}")
    print("  Pounce share of allowed turns by Ghost confidence:",
          {k: v["pounce_share"] for k, v in res["pounce_share_by_confidence"].items()})
    print("  turn worth when the Ghost is >= 80% sure (Red HP lost / wolf HP lost next turn):")
    for k, v in res["turn_worth_when_confident"].items():
        print(f"    {k:14s} n={v['n']:5d}  red_lost={v['red_hp_lost']}  wolf_lost_next={v['wolf_hp_lost_next_turn']}"
              + (f"  landed={v['landed']}" if v["landed"] is not None else ""))


def _parse_value(s: str):
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        return s


def main(argv=None):
    ap = argparse.ArgumentParser(description="CP4 report: Pounce use by confidence, per-class balance, probes.")
    ap.add_argument("--model", default="models/mnemos_cp4.zip")
    ap.add_argument("--episodes", type=int, default=30, help="3-fight episodes per (class, tier, bot)")
    ap.add_argument("--tiers", default="0,1")
    ap.add_argument("--seed", type=int, default=500_000)
    ap.add_argument("--force-conf", type=float, default=None)
    ap.add_argument("--force-once", action="store_true")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--out", default=None, help="write the full JSON here")
    args = ap.parse_args(argv)
    overrides = {k: _parse_value(v) for k, v in (s.split("=", 1) for s in args.set)}
    res = report(args.model, args.episodes, [int(t) for t in args.tiers.split(",")], args.seed,
                 args.force_conf, args.force_once, overrides, args.workers)
    print_report(res)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
    return res


if __name__ == "__main__":
    main()
