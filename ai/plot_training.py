"""Draw the LEARNING CURVES from reports/training/<name>_eval.csv and <name>_train.csv.

A learning curve plots "how good is the network" (y) against "how much has it practised" (x, timesteps).
If it climbs and then flattens, the network learned and then ran out of easy improvements.

    python -m ai.plot_training --name mnemos_cp2
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")                    # draw to files, no window needed
import matplotlib.pyplot as plt  # noqa: E402

# Palette colours from art/palette.json style guide (CLAUDE.md section 6), one per bot
BOT_COLORS = {"random": "#E8B83A", "noisy": "#A77BFF", "greedy": "#D9453B", "turtle": "#4A8FE7",
              "healer": "#5CC46B", "combo": "#8BC34A", "adaptive": "#8A8798"}


def _read(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def plot_all(name: str, csv_dir: str = "reports/training", out_dir: str = "reports/plots",
             target: float = 0.9) -> list[Path]:
    csv_dir, out_dir = Path(csv_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    made = []

    rows = _read(csv_dir / f"{name}_eval.csv")
    bots = list(dict.fromkeys(r["bot"] for r in rows))
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for b in bots:
        pts = [(int(r["timesteps"]), float(r["mnemos_win_rate"])) for r in rows if r["bot"] == b]
        lw = 2.6 if b in ("random", "noisy") else 1.4
        ax.plot([p[0] for p in pts], [p[1] for p in pts], label=b, color=BOT_COLORS.get(b), lw=lw)
    ax.axhline(target, ls="--", color="black", lw=1, label=f"CP2 target ({target:.0%} vs random)")
    ax.set_xlabel("training timesteps (Mnemos decisions)")
    ax.set_ylabel("Mnemos fight win rate (deterministic eval)")
    ax.set_ylim(0, 1)
    ax.set_title(f"Mnemos learning curve per bot ({name})")
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    p = out_dir / f"{name}_winrate_per_bot.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    made.append(p)

    train_path = csv_dir / f"{name}_train.csv"
    if train_path.exists():
        tr = _read(train_path)
        if tr:
            fig, ax = plt.subplots(figsize=(9, 4.5))
            ax.plot([int(r["timesteps"]) for r in tr], [float(r["ep_reward_mean"]) for r in tr], color="#6B3FA0", lw=2)
            ax.axhline(0, color="gray", lw=0.8)
            ax.set_xlabel("training timesteps (Mnemos decisions)")
            ax.set_ylabel("mean episode reward (last 100 training fights)")
            ax.set_ylim(-1, 1)
            ax.set_title("Episode reward during training (+1 = Mnemos won, -1 = Mnemos lost)")
            ax.grid(alpha=0.3)
            fig.tight_layout()
            p = out_dir / f"{name}_episode_reward.png"
            fig.savefig(p, dpi=120)
            plt.close(fig)
            made.append(p)
    return made


def main(argv=None):
    ap = argparse.ArgumentParser(description="Plot Mnemos learning curves.")
    ap.add_argument("--name", default="mnemos_cp2")
    args = ap.parse_args(argv)
    for p in plot_all(args.name):
        print("plot ->", p)


if __name__ == "__main__":
    main()
