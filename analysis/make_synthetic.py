"""Make FAKE playtest exports with scripted bots, ONLY to test the analysis pipeline before real data exists.

    python -m analysis.make_synthetic --players 60 --out data/synthetic/playtest_sim

Every file is marked "synthetic": true. analysis/ingest.py refuses them, and analysis/cp6_report.py only reads
them with --allow-synthetic, labelling every output "SYNTHETIC". They never go in data/human/.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from sim.bots import BOTS
from webgame.session import new_session_json
from webgame.survey import SURVEY

STYLES = ["noisy", "adaptive", "healer", "combo", "turtle", "greedy"]


def fake_player(i: int, seed0: int, runs: int) -> dict:
    rng = random.Random(f"synthetic-player-{seed0}-{i}")
    style = STYLES[i % len(STYLES)]
    out = []
    for k in range(runs):
        seed = seed0 + i * 100 + k
        s = new_session_json(rng.choice(["bastion", "hexweaver", "trickster"]), seed)
        bot = BOTS[style](random.Random(seed))
        while not s.run.over:
            s.run.step(bot.act(s.run))
        log = s.log()
        log["started"] = f"r{k}"
        log["survey"] = {q["id"]: (rng.randint(1, 5) if q["type"] == "scale" else rng.choice(q["options"]))
                         for q in SURVEY}
        out.append(log)
    return {"format": "wolf-playtest-1", "player_id": f"synth{i:04d}{seed0 % 1000:03d}", "consent": True,
            "created": "2026-01-01", "runs": out, "synthetic": True}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--players", type=int, default=60)
    ap.add_argument("--runs", type=int, default=2, help="runs per player")
    ap.add_argument("--seed", type=int, default=950000)
    ap.add_argument("--out", default="data/synthetic/playtest_sim")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for i in range(a.players):
        p = fake_player(i, a.seed, a.runs)
        (out / f"{p['player_id']}.json").write_text(json.dumps(p), encoding="utf-8")
    print(f"wrote {a.players} synthetic players to {out}")


if __name__ == "__main__":
    main()
