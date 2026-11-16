"""Pretrain the Ghost with BEHAVIOR CLONING on synthetic bot games (CP3).

    python -m ai.train_ghost --runs-per-combo 60 --seed 100000            (draw pile: --name ghost_draw, the default)

Steps:
  1. Play runs with every bot x class x tier (scripted Mnemos). At each player turn, the Ghost's recorder
     snapshots what the player saw (231 numbers); after the turn we know what they did (the label).
     -> data/synthetic/ghost/ghost_data_s<seed>.npz   (SYNTHETIC, never experiment data)
  2. Split BY RUN into train (90%) and validation (10%). Never by turn: turns from one run are similar,
     so a turn-level split would let the network be graded on near-copies of its homework (data leakage).
  3. Train with cross-entropy loss and Adam. After every epoch measure validation loss; keep the best
     weights and stop when validation stops improving for `patience` epochs (EARLY STOPPING).
  4. Save models/<name>.pt and the learning curve (reports/training/<name>_curve.csv + plot).

Draw pile (A-015): forced turns (only one kind of turn was possible) are dropped, and every turn is used twice, once
with the hand shown and once hidden (ai.ghost.hide_hand), so the Ghost learns both "what did she choose from this
hand" and "what will she do, cards unseen" (the Wolf's question). Validation reports both accuracies.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from engine.content import TAGS, classes
from sim.bots import BOTS

DATA_DIR = Path("data/synthetic/ghost")
BOT_NAMES = tuple(sorted(BOTS))
CLASS_IDS = tuple(sorted(classes()))


# ---------------------------------------------------------------------------
# 1. Data collection
# ---------------------------------------------------------------------------
def play_and_record(class_id: str, tier: int, bot: str, seed: int, boss: str = "scripted") -> list[dict]:
    """Play one run; return one row per player turn: features, label, and context for evaluation."""
    from ai.ghost import GhostPredictor
    from engine.run import Run
    policy_factory = None
    if boss == "neural":
        from ai.mnemos_policy import NeuralPolicy
        policy_factory = lambda rng: NeuralPolicy(rng)          # noqa: E731
    run = Run(class_id, tier=tier, seed=seed, policy_factory=policy_factory,
              predictor=GhostPredictor(record_only=True))
    b = BOTS[bot](random.Random(f"{seed}-bot-{bot}"))
    steps = 0
    while not run.over and steps < 20_000:
        run.step(b.act(run))
        run.pop_events()
        steps += 1
    rows = []
    for r in run.turn_log:
        if "ghost_x" not in r or r.get("category") not in TAGS or r.get("forced"):
            continue
        rows.append({"x": r["ghost_x"], "y": TAGS.index(r["category"]), "round": r["round"], "turn": r["turn"],
                     "baseline": TAGS.index(r["prediction"]) if r.get("prediction") in TAGS else -1})
    return rows


def _job(args):
    class_id, tier, bot, seeds, boss = args
    out = []
    for s in seeds:
        for row in play_and_record(class_id, tier, bot, s, boss):
            row.update(run=s, bot=BOT_NAMES.index(bot), cls=CLASS_IDS.index(class_id), tier=tier)
            out.append(row)
    return out


def collect(runs_per_combo: int, seed: int, workers: int, boss: str = "scripted", bots=BOT_NAMES,
            tiers=(0, 1, 2, 3)) -> dict:
    jobs, s = [], seed
    for c in CLASS_IDS:
        for t in tiers:
            for b in bots:
                jobs.append((c, t, b, list(range(s, s + runs_per_combo)), boss))
                s += runs_per_combo
    rows = []
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for part in ex.map(_job, jobs):
                rows.extend(part)
    else:
        for j in jobs:
            rows.extend(_job(j))
    return {
        "X": np.asarray([r["x"] for r in rows], dtype=np.float32),
        "y": np.asarray([r["y"] for r in rows], dtype=np.int64),
        "run": np.asarray([r["run"] for r in rows], dtype=np.int64),
        "round": np.asarray([r["round"] for r in rows], dtype=np.int16),
        "turn": np.asarray([r["turn"] for r in rows], dtype=np.int16),
        "bot": np.asarray([r["bot"] for r in rows], dtype=np.int16),
        "cls": np.asarray([r["cls"] for r in rows], dtype=np.int16),
        "tier": np.asarray([r["tier"] for r in rows], dtype=np.int16),
        "baseline": np.asarray([r["baseline"] for r in rows], dtype=np.int16),
    }


def split_by_run(run_ids: np.ndarray, val_frac: float = 0.1, seed: int = 0):
    """Boolean masks (train, val). Every turn of a run lands on the SAME side, so no leakage."""
    runs = np.unique(run_ids)
    rng = np.random.default_rng(seed)
    val_runs = set(rng.choice(runs, size=max(1, int(len(runs) * val_frac)), replace=False).tolist())
    val = np.isin(run_ids, list(val_runs))
    return ~val, val


# ---------------------------------------------------------------------------
# 2. Training
# ---------------------------------------------------------------------------
def train(X, y, run_ids, *, seed=0, epochs=60, batch=512, lr=1e-3, patience=5, hidden=(128, 64),
          dropout=0.1, threads=8, log=print):
    import torch
    from ai.ghost import build_net, with_hidden_copies
    torch.manual_seed(seed)
    torch.set_num_threads(threads)
    tr, va = split_by_run(run_ids, seed=seed)
    # every turn twice: hand shown + hand hidden (both halves of a turn stay on the same side of the split)
    Xtr, ytr = (torch.as_tensor(a) for a in with_hidden_copies(X[tr], y[tr]))
    Xva, yva = (torch.as_tensor(a) for a in with_hidden_copies(X[va], y[va]))
    net = build_net(X.shape[1], hidden, dropout)
    opt = torch.optim.Adam(net.parameters(), lr=lr)
    loss_fn = torch.nn.CrossEntropyLoss()
    gen = torch.Generator().manual_seed(seed)
    curve, best, best_state, bad = [], float("inf"), None, 0

    def evaluate(Xs, ys):
        net.eval()
        with torch.no_grad():
            out = net(Xs)
            return float(loss_fn(out, ys)), float((out.argmax(1) == ys).float().mean())

    for epoch in range(1, epochs + 1):
        net.train()
        perm = torch.randperm(len(Xtr), generator=gen)
        for i in range(0, len(Xtr), batch):
            idx = perm[i:i + batch]
            opt.zero_grad()
            loss = loss_fn(net(Xtr[idx]), ytr[idx])
            loss.backward()                 # backpropagation: how much did each weight cause the error?
            opt.step()                      # gradient descent step: nudge every weight to reduce it
        tl, ta = evaluate(Xtr, ytr)
        vl, vacc = evaluate(Xva, yva)
        curve.append({"epoch": epoch, "train_loss": round(tl, 4), "val_loss": round(vl, 4),
                      "train_acc": round(ta, 4), "val_acc": round(vacc, 4)})
        log(f"epoch {epoch:3d}  train loss {tl:.4f} acc {ta:.3f}  |  val loss {vl:.4f} acc {vacc:.3f}")
        if vl < best - 1e-4:
            best, best_state, bad = vl, {k: v.clone() for k, v in net.state_dict().items()}, 0
        else:
            bad += 1
            if bad >= patience:
                log(f"early stopping: validation loss hasn't improved for {patience} epochs")
                break
    net.load_state_dict(best_state)
    net.eval()
    return net, curve, (tr, va)


def plot_curve(curve: list[dict], path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ep = [c["epoch"] for c in curve]
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4))
    a.plot(ep, [c["train_loss"] for c in curve], label="training data")
    a.plot(ep, [c["val_loss"] for c in curve], label="validation (unseen runs)")
    a.set_xlabel("epoch"); a.set_ylabel("cross-entropy loss"); a.set_title("Ghost loss (lower = better)"); a.legend()
    b.plot(ep, [c["train_acc"] for c in curve], label="training data")
    b.plot(ep, [c["val_acc"] for c in curve], label="validation (unseen runs)")
    b.set_xlabel("epoch"); b.set_ylabel("accuracy"); b.set_title("Ghost accuracy"); b.legend()
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Pretrain the Ghost player model (behavior cloning).")
    ap.add_argument("--runs-per-combo", type=int, default=60)
    ap.add_argument("--seed", type=int, default=100_000)
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--name", default="ghost_draw", help="model name: models/<name>.pt and reports/training/<name>_*")
    ap.add_argument("--reuse-data", action="store_true", help="reuse the saved .npz instead of replaying games")
    args = ap.parse_args(argv)

    from ai.ghost import N_FEATURES, hide_hand, numpy_forward, numpy_layers, save_ghost
    out_path = f"models/{args.name}.pt"
    data_path = DATA_DIR / f"ghost_draw_data_s{args.seed}_r{args.runs_per_combo}.npz"
    t0 = time.time()
    if args.reuse_data and data_path.exists():
        d = dict(np.load(data_path))
    else:
        d = collect(args.runs_per_combo, args.seed, args.workers)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(data_path, **d)
    print(f"data: {len(d['y'])} turns from {len(np.unique(d['run']))} runs  ({time.time() - t0:.0f}s)  -> {data_path}")
    print("label share:", {t: round(float((d['y'] == i).mean()), 3) for i, t in enumerate(TAGS)})

    t1 = time.time()
    net, curve, (tr, va) = train(d["X"], d["y"], d["run"], seed=args.seed % 1000, epochs=args.epochs)
    base_va = d["baseline"][va]
    has = base_va >= 0
    baseline_acc = float((base_va[has] == d["y"][va][has]).mean())
    best = min(curve, key=lambda c: c["val_loss"])
    layers = numpy_layers(net)
    Xv, yv = d["X"][va], d["y"][va]
    acc_shown = float((numpy_forward(layers, Xv).argmax(1) == yv).mean())
    acc_hidden = float((numpy_forward(layers, hide_hand(Xv)).argmax(1) == yv).mean())
    meta = {"n_features": N_FEATURES, "hidden": [128, 64], "dropout": 0.1, "tags": list(TAGS),
            "train_turns": int(tr.sum()), "val_turns": int(va.sum()), "data": str(data_path),
            "best_epoch": best["epoch"], "val_acc": best["val_acc"],
            "val_acc_hand_shown": round(acc_shown, 4), "val_acc_hand_hidden": round(acc_hidden, 4),
            "always_attack_acc": round(float((yv == 0).mean()), 4), "hand_input": True,
            "val_baseline_acc_frequency_counter": round(baseline_acc, 4),
            "train_seconds": round(time.time() - t1, 1), "synthetic": True}
    save_ghost(net, out_path, meta)
    rep = Path("reports/training")
    rep.mkdir(parents=True, exist_ok=True)
    with open(rep / f"{args.name}_curve.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(curve[0]))
        w.writeheader(); w.writerows(curve)
    (rep / f"{args.name}_meta.json").write_text(json.dumps(meta, indent=1))
    plot_curve(curve, Path(f"reports/plots/{args.name}_learning_curve.png"))
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
