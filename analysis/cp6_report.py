"""CP6: the experiment's results from playtest data. Does the Wolf read you better when its Ghost STUDIES you?

    python -m analysis.cp6_report                                   # real data in data/human/
    python -m analysis.cp6_report --data data/synthetic/playtest_sim --allow-synthetic --out reports/cp6_synthetic

Writes report.json, SUMMARY.md and plots into --out (default reports/cp6/).

Two ways to compare adaptive vs frozen, and why the report shows both:
  * TURN level (naive): pool every predicted turn. Looks very precise, but turns from the same run are not
    independent (a predictable player gives many "easy" turns), so its standard error is too small.
  * RUN level (the honest one): one number per run (that run's prediction accuracy from round 2 on, after the
    first study), then compare the two groups of runs. This is the result to quote.
Round 1 is identical in both conditions (nobody has been studied yet), so it is a sanity check: the two
conditions should match there.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from webgame.session import CONDITIONS
from webgame.survey import SURVEY


# ---------------------------------------------------------------------------
# Small statistics helpers, written out so every step is visible (NOTES concept 37)
# ---------------------------------------------------------------------------
def mean_se(xs: list[float]) -> tuple[float | None, float | None, int]:
    """Mean and its standard error (sample standard deviation / sqrt(n))."""
    n = len(xs)
    if n == 0:
        return None, None, 0
    m = sum(xs) / n
    if n < 2:
        return m, None, n
    var = sum((x - m) ** 2 for x in xs) / (n - 1)
    return m, math.sqrt(var / n), n


def compare_means(a: list[float], b: list[float]) -> dict:
    """Difference of two group means, its standard error, and z = difference / SE."""
    ma, sa, na = mean_se(a)
    mb, sb, nb = mean_se(b)
    res = {"adaptive": ma, "frozen": mb, "n_adaptive": na, "n_frozen": nb,
           "difference": None, "se": None, "z": None, "likely_real": None}
    if None in (ma, mb, sa, sb):
        return res
    se = math.sqrt(sa ** 2 + sb ** 2)
    diff = ma - mb
    z = diff / se if se > 0 else 0.0
    res.update(difference=diff, se=se, z=z, likely_real=abs(z) >= 2)
    return res


def compare_props(ka: int, na: int, kb: int, nb: int) -> dict:
    """Two-proportion comparison (the naive turn-level test)."""
    if not na or not nb:
        return {"difference": None, "se": None, "z": None}
    pa, pb = ka / na, kb / nb
    se = math.sqrt(pa * (1 - pa) / na + pb * (1 - pb) / nb)
    return {"adaptive": pa, "frozen": pb, "n_adaptive": na, "n_frozen": nb, "difference": pa - pb, "se": se,
            "z": (pa - pb) / se if se else 0.0}


def entropy(counts: Counter) -> float:
    """How varied the moves were, in bits (0 = always the same kind of turn, 2 = all four kinds equally)."""
    n = sum(counts.values())
    return -sum(c / n * math.log2(c / n) for c in counts.values() if c) if n else 0.0


# ---------------------------------------------------------------------------
def load_runs(data_dir: Path, allow_synthetic: bool) -> tuple[list[dict], dict]:
    runs, info = [], {"players": 0, "synthetic": False, "files": 0}
    for f in sorted(data_dir.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        info["files"] += 1
        if d.get("synthetic"):
            if not allow_synthetic:
                raise SystemExit(f"{f} is SYNTHETIC; rerun with --allow-synthetic (and never quote it as results)")
            info["synthetic"] = True
        info["players"] += 1
        for r in d["runs"]:
            r["_player"] = d["player_id"]
            runs.append(r)
    return runs, info


def _run_accuracy(turns: list[dict], min_round: int) -> float | None:
    # forced turns (her hand allowed one kind of turn only, A-015) are not predictions of a choice: left out
    ts = [t for t in turns if _rd(t) >= min_round and t.get("prediction") is not None and t.get("category")
          and not t.get("forced")]
    return sum(t["prediction"] == t["category"] for t in ts) / len(ts) if len(ts) >= 3 else None


NOT_WOLF = ("rival", "beast", "elite")       # engine.run.NOT_WOLF: fights and turns that are not the Wolf


def _rd(x: dict) -> int:
    """The Wolf fight's number in the run. Old runs: the round (one Wolf fight per round). Act mode (A-019): the
    Wolf fights in order ("wolf_fight"), since a run has many beast fights in between. Note: in act mode the Ghost
    has already studied the beast fights before Wolf fight 1, so round 1 is no longer identical by construction."""
    return x.get("wolf_fight", x["round"])


def analyze(runs: list[dict]) -> dict:
    # Rival fights (design/RIVALS.md) are logged with "enemy": "rival". The experiment is about the WOLF, so drop
    # them here once: every number below is about wolf fights only.
    runs = [{**r, "turn_log": [t for t in r["turn_log"] if t.get("enemy") not in NOT_WOLF],
             "fight_log": [f for f in r["fight_log"] if f.get("enemy") not in NOT_WOLF]} for r in runs]
    by_cond = {c: [r for r in runs if r["condition"] == c] for c in CONDITIONS}
    out: dict = {"runs": {c: len(v) for c, v in by_cond.items()},
                 "players": {c: len({r["_player"] for r in v}) for c, v in by_cond.items()}}

    # --- prediction accuracy by round (turn level, for the plot) ---
    acc = {c: defaultdict(lambda: [0, 0]) for c in CONDITIONS}
    for c, rs in by_cond.items():
        for r in rs:
            for t in r["turn_log"]:
                if t.get("prediction") is not None and t.get("category") and not t.get("forced"):
                    a = acc[c][_rd(t)]
                    a[0] += t["prediction"] == t["category"]
                    a[1] += 1
    rounds = sorted({rd for c in CONDITIONS for rd in acc[c]})
    out["accuracy_by_round"] = {rd: {c: [acc[c][rd][0] / acc[c][rd][1] if acc[c][rd][1] else None, acc[c][rd][1]]
                                     for c in CONDITIONS} for rd in rounds}

    # --- the headline: one accuracy per run, rounds 2+ (after the first study) ---
    per_run = {c: [x for x in (_run_accuracy(r["turn_log"], 2) for r in rs) if x is not None]
               for c, rs in by_cond.items()}
    out["headline_run_level"] = compare_means(per_run["adaptive"], per_run["frozen"])
    tl = {c: [sum(acc[c][rd][i] for rd in rounds if rd >= 2) for i in (0, 1)] for c in CONDITIONS}
    out["naive_turn_level"] = compare_props(tl["adaptive"][0], tl["adaptive"][1], tl["frozen"][0], tl["frozen"][1])
    r1 = {c: [x for x in (_run_accuracy([t for t in r["turn_log"] if _rd(t) == 1], 1) for r in rs)
              if x is not None] for c, rs in by_cond.items()}
    out["round1_sanity_check"] = compare_means(r1["adaptive"], r1["frozen"])

    # --- the wolf's results and the Pounce, by round ---
    wolf = {c: defaultdict(lambda: [0, 0, 0, 0]) for c in CONDITIONS}     # wolf wins, fights, pounces, landed
    for c, rs in by_cond.items():
        for r in rs:
            for f in (x for x in r["fight_log"] if x.get("enemy") not in NOT_WOLF):     # rival fights are not the Wolf
                w = wolf[c][_rd(f)]
                w[0] += f["result"] != "win"
                w[1] += 1
                w[2] += f.get("kairos_attempts", 0)
                w[3] += f.get("kairos_hits", 0)

    def ratio(a, b):
        return a / b if b else None
    out["wolf_by_round"] = {rd: {c: {"fights": wolf[c][rd][1],
                                     "wolf_win_rate": ratio(wolf[c][rd][0], wolf[c][rd][1]),
                                     "pounce_per_fight": ratio(wolf[c][rd][2], wolf[c][rd][1]),
                                     "pounce_landed": ratio(wolf[c][rd][3], wolf[c][rd][2])}
                                 for c in CONDITIONS}
                            for rd in sorted({rd for c in CONDITIONS for rd in wolf[c]})}
    out["run_win_rate"] = {c: ratio(sum(bool(r.get("summary") and r["summary"]["won"]) for r in rs), len(rs))
                           for c, rs in by_cond.items()}
    out["rounds_cleared"] = {c: mean_se([r["summary"]["rounds_cleared"] for r in rs if r.get("summary")])[0]
                             for c, rs in by_cond.items()}

    # --- diversity ---
    out["move_entropy_bits"] = {
        c: mean_se([entropy(Counter(t["category"] for t in r["turn_log"] if t.get("category") and t.get("enemy") not in NOT_WOLF)) for r in rs])[0]
        for c, rs in by_cond.items()}
    decks = Counter(tuple(sorted(r["summary"]["final_deck"])) for r in runs if r.get("summary"))
    out["distinct_final_decks"] = {"distinct": len(decks), "runs": sum(decks.values())}
    out["by_class"] = {cls: len([r for r in runs if r["class"] == cls]) for cls in sorted({r["class"] for r in runs})}

    # --- survey ---
    surv: dict = {}
    for q in SURVEY:
        surv[q["id"]] = {"text": q["text"]}
        for c, rs in by_cond.items():
            ans = [r["survey"][q["id"]] for r in rs if r.get("survey") and q["id"] in r["survey"]]
            if q["type"] == "scale":
                m, se, n = mean_se([float(x) for x in ans])
                surv[q["id"]][c] = {"mean": m, "se": se, "n": n}
            else:
                surv[q["id"]][c] = dict(Counter(ans))
    out["survey"] = surv
    return out


def plot(res: dict, out: Path, label: str) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    files = []
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    rounds = sorted(res["accuracy_by_round"])
    wr = sorted(res["wolf_by_round"])
    for c in CONDITIONS:
        axes[0].plot(rounds, [res["accuracy_by_round"][r][c][0] for r in rounds], marker="o", label=f"{c} Ghost")
        axes[1].plot(wr, [res["wolf_by_round"][r][c]["wolf_win_rate"] for r in wr], marker="o", label=f"{c} Ghost")
    axes[0].set_title("How often the Wolf read the player right")
    axes[1].set_title("How often the Wolf won the fight")
    for ax in axes:
        ax.set_xlabel("round of the run")
        ax.set_ylim(0, 1)
        ax.legend()
    fig.suptitle(f"Adaptive vs frozen Ghost ({label})")
    fig.tight_layout()
    p = out / "accuracy_and_wolf_wins_by_round.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    files.append(p.name)

    scale = [q for q in SURVEY if q["type"] == "scale"]
    fig, ax = plt.subplots(figsize=(10, 4))
    w = 0.38
    for k, c in enumerate(CONDITIONS):
        ms = [res["survey"][q["id"]][c]["mean"] or 0 for q in scale]
        es = [res["survey"][q["id"]][c]["se"] or 0 for q in scale]
        ax.bar([i + (k - 0.5) * w for i in range(len(scale))], ms, w, yerr=es, capsize=3, label=f"{c} Ghost")
    ax.set_xticks(range(len(scale)), [q["id"] for q in scale])
    ax.set_ylim(0, 5)
    ax.set_title(f"Survey answers, 1-5 ({label})")
    ax.legend()
    fig.tight_layout()
    p = out / "survey.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    files.append(p.name)
    return files


def _pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def _pts(x):
    return "n/a" if x is None else f"{100 * x:+.1f} points"


def _se(x):
    return "n/a" if x is None else f"{100 * x:.1f} points"


def _z(x):
    return "n/a" if x is None else f"{x:.2f}"


def summary_md(res: dict, info: dict, label: str) -> str:
    h, n, s1 = res["headline_run_level"], res["naive_turn_level"], res["round1_sanity_check"]
    if h["likely_real"] is None:
        verdict = "not enough data"
    elif h["likely_real"]:
        verdict = "**likely real** (|z| >= 2)"
    else:
        verdict = "**could be luck** (|z| < 2)"
    lines = [f"# CP6 experiment summary ({label})", ""]
    if info["synthetic"]:
        lines += ["> **SYNTHETIC DATA (scripted bots).** This only tests the pipeline. It is NOT an experiment result.", ""]
    lines += [
        f"Players: {info['players']}. Runs: adaptive {res['runs']['adaptive']}, frozen {res['runs']['frozen']}.", "",
        "## Does studying the player help the Wolf read them? (rounds 2+, one number per run)", "",
        f"- Adaptive Ghost: {_pct(h['adaptive'])} of turns read right ({h['n_adaptive']} runs)",
        f"- Frozen Ghost: {_pct(h['frozen'])} ({h['n_frozen']} runs)",
        f"- Difference: {_pts(h['difference'])}, standard error {_se(h['se'])}, z = {_z(h['z'])}: {verdict}", "",
        f"For comparison, the naive turn-level test says {_pts(n.get('difference'))} with SE {_se(n.get('se'))}. "
        "Its SE is smaller because it wrongly treats every turn as independent; quote the run-level result.", "",
        f"Sanity check, round 1 (nobody studied yet, the conditions should match): difference "
        f"{_pts(s1['difference'])} (z = {_z(s1['z'])}).", "",
        "## Other results", "",
        f"- Run win rate: adaptive {_pct(res['run_win_rate']['adaptive'])}, frozen {_pct(res['run_win_rate']['frozen'])}",
        f"- Distinct final decks: {res['distinct_final_decks']['distinct']} in {res['distinct_final_decks']['runs']} runs",
        f"- Runs per upbringing: {res['by_class']}", "",
        "Plots: `accuracy_and_wolf_wins_by_round.png`, `survey.png`. Full numbers: `report.json`."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", default="data/human")
    ap.add_argument("--out", default="reports/cp6")
    ap.add_argument("--allow-synthetic", action="store_true")
    a = ap.parse_args(argv)
    runs, info = load_runs(Path(a.data), a.allow_synthetic)
    if not runs:
        raise SystemExit(f"no runs found in {a.data}")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    label = "SYNTHETIC bots" if info["synthetic"] else "human playtesters"
    res = analyze(runs)
    res["info"] = info
    (out / "report.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    plot(res, out, label)
    (out / "SUMMARY.md").write_text(summary_md(res, info, label), encoding="utf-8")
    print((out / "SUMMARY.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
