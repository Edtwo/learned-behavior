"""Does the Ghost predict players better than the CP1 frequency counter? (the CP3 question)

    python -m ai.evaluate_ghost --runs-per-combo 15 --seed 900000

Plays FRESH runs (seeds never used in training), records every player turn, then scores three predictors
on exactly the same turns:
  counter       the CP1 frequency counter, i.e. what Mnemos actually predicted in that game (the BASELINE)
  ghost         the pretrained Ghost alone
  ghost+study   the Ghost fine-tuned, before each round, on that same player's earlier rounds of the run
                ("Mnemos is studying you"). Round 1 has nothing to study, so it equals the pretrained Ghost.
Draw pile (A-015): "ghost" and "ghost+study" predict with the hand HIDDEN, exactly what the Wolf uses to Pounce.
"ghost_hand_shown" is the same network with the hand shown: how well it models her CHOICES given her cards.
A prediction counts as correct if its top guess equals the turn's real category. When the counter has no
guess yet (too little data), that counts as wrong: Mnemos had nothing to bet on.
All data here is SYNTHETIC (scripted bots), so it shows the method works, not how humans play.
"""
from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from ai.train_ghost import BOT_NAMES, CLASS_IDS, collect


def _score_bot(args):
    bot_idx, d, model_path = args
    from ai.ghost import GhostPredictor, fine_tune, hide_hand, load_ghost, with_hidden_copies
    net, _ = load_ghost(model_path)
    g = GhostPredictor(net=net)
    sel = d["bot"] == bot_idx
    X, y, runs, rounds, base = d["X"][sel], d["y"][sel], d["run"][sel], d["round"][sel], d["baseline"][sel]
    shown = g.predict_proba(X).argmax(1)
    Xh = hide_hand(X)                                     # the Wolf's view: no hand
    pre = g.predict_proba(Xh).argmax(1)
    study = pre.copy()
    seconds = []
    for run in np.unique(runs):
        idx = np.flatnonzero(runs == run)                 # this run's turns, in play order
        for r in np.unique(rounds[idx]):
            if r == 1:
                continue
            past = idx[rounds[idx] < r]
            now = idx[rounds[idx] == r]
            if len(past) < g.min_study_turns:
                continue
            t0 = time.perf_counter()
            adapted = fine_tune(net, *with_hidden_copies(X[past], y[past]), steps=g.adapt_steps, lr=g.adapt_lr,
                                seed=int(run) + int(r))
            seconds.append(time.perf_counter() - t0)
            g.net = adapted
            study[now] = g.predict_proba(Xh[now]).argmax(1)
            g.net = net
    # The dumbest possible predictor: always guess "attack" (the most common turn type, ~80% of turns).
    # Any real model must beat this, or its "accuracy" is just the class imbalance talking.
    always_attack = np.zeros_like(y)
    return bot_idx, {"y": y, "rounds": rounds, "cls": d["cls"][sel], "counter": base, "ghost": pre,
                     "ghost+study": study, "ghost_hand_shown": shown, "always_attack": always_attack, "study_seconds": seconds}


def _acc(pred, y):
    return round(float((pred == y).mean()), 4) if len(y) else None


def summarize(per_bot: dict) -> dict:
    methods = ("always_attack", "counter", "ghost", "ghost+study", "ghost_hand_shown")
    out = {"by_bot": {}, "by_round": {}, "by_class": {}, "overall": {}}
    pooled = defaultdict(list)
    for b, r in per_bot.items():
        name = BOT_NAMES[b]
        out["by_bot"][name] = {m: _acc(r[m], r["y"]) for m in methods}
        out["by_bot"][name]["turns"] = int(len(r["y"]))
        out["by_bot"][name]["by_round"] = {
            int(rd): {m: _acc(r[m][r["rounds"] == rd], r["y"][r["rounds"] == rd]) for m in methods}
            for rd in np.unique(r["rounds"])}
        for k in ("y", "rounds", "cls") + methods:
            pooled[k].append(r[k])
        pooled["study_seconds"].extend(r["study_seconds"])
    P = {k: (np.concatenate(v) if k != "study_seconds" else v) for k, v in pooled.items()}
    out["overall"] = {m: _acc(P[m], P["y"]) for m in methods}
    out["overall"]["turns"] = int(len(P["y"]))
    for rd in np.unique(P["rounds"]):
        s = P["rounds"] == rd
        out["by_round"][int(rd)] = {m: _acc(P[m][s], P["y"][s]) for m in methods} | {"turns": int(s.sum())}
    for ci, c in enumerate(CLASS_IDS):
        s = P["cls"] == ci
        out["by_class"][c] = {m: _acc(P[m][s], P["y"][s]) for m in methods}
    # RECALL per turn category: of all the turns that really were heal (say), how many did it predict as heal?
    # Rare categories (heal, setup) drive intel lines and Kairos counters, so they matter more than their share.
    from engine.content import TAGS
    out["share_of_turns"] = {t: round(float((P["y"] == i).mean()), 4) for i, t in enumerate(TAGS)}
    out["recall_by_category"] = {
        t: {m: _acc(P[m][P["y"] == i], P["y"][P["y"] == i]) for m in methods} | {"turns": int((P["y"] == i).sum())}
        for i, t in enumerate(TAGS)}
    st_ = P["study_seconds"]
    out["study_time_seconds"] = {"mean": round(float(np.mean(st_)), 4) if st_ else None,
                                 "max": round(float(np.max(st_)), 4) if st_ else None, "count": len(st_)}
    return out


def plot(summary: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    methods = ("counter", "ghost", "ghost+study")
    labels = {"counter": "frequency counter (CP1)", "ghost": "Ghost (pretrained)", "ghost+study": "Ghost + studying you"}
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.5))
    rounds = sorted(summary["by_round"])
    for m in methods:
        a.plot(rounds, [summary["by_round"][r][m] for r in rounds], marker="o", label=labels[m])
    a.set_xlabel("round of the run"); a.set_ylabel("prediction accuracy"); a.set_ylim(0, 1)
    a.set_title("How well Mnemos predicts the player, by round"); a.legend()
    bots = list(summary["by_bot"])
    w = 0.27
    for i, m in enumerate(methods):
        b.bar([j + (i - 1) * w for j in range(len(bots))], [summary["by_bot"][x][m] for x in bots], w, label=labels[m])
    b.set_xticks(range(len(bots))); b.set_xticklabels(bots, rotation=20); b.set_ylim(0, 1)
    b.set_ylabel("prediction accuracy"); b.set_title("By bot style (synthetic players)"); b.legend(fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Score the Ghost against the frequency-counter baseline.")
    ap.add_argument("--runs-per-combo", type=int, default=15)
    ap.add_argument("--seed", type=int, default=900_000)
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--model", default="models/ghost_draw.pt")
    ap.add_argument("--out", default="reports/eval_ghost_draw.json")
    args = ap.parse_args(argv)
    t0 = time.time()
    cache = Path(f"data/synthetic/ghost/eval_draw_s{args.seed}_r{args.runs_per_combo}.npz")
    if cache.exists():
        d = dict(np.load(cache))
    else:
        d = collect(args.runs_per_combo, args.seed, args.workers)
        cache.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(cache, **d)
    jobs = [(b, d, args.model) for b in range(len(BOT_NAMES))]
    with ProcessPoolExecutor(max_workers=min(args.workers, len(jobs))) as ex:
        per_bot = dict(ex.map(_score_bot, jobs))
    summary = summarize(per_bot)
    summary["config"] = {"runs_per_combo": args.runs_per_combo, "seed": args.seed, "model": args.model,
                         "seconds": round(time.time() - t0, 1), "synthetic": True}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(summary, indent=1))
    plot(summary, Path(f"reports/plots/{Path(args.model).stem}_accuracy.png"))
    print(json.dumps({k: summary[k] for k in ("overall", "by_round", "study_time_seconds")}, indent=1))
    for b, v in summary["by_bot"].items():
        print(f"{b:9s} counter {v['counter']}  ghost {v['ghost']}  ghost+study {v['ghost+study']}  "
              f"hand shown {v['ghost_hand_shown']}  ({v['turns']} turns)")


if __name__ == "__main__":
    main()
