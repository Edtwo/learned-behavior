"""Read-only: how Pounce use and win rate moved DURING training, for each archived CP4 model."""
import csv
import sys
from collections import defaultdict

for name in sys.argv[1:]:
    rows = list(csv.DictReader(open(f"reports/training/{name}_eval.csv")))
    by_t = defaultdict(list)
    for r in rows:
        by_t[int(r["timesteps"])].append(r)
    print(f"== {name}")
    for t in sorted(by_t)[::3]:
        rs = by_t[t]
        k = sum(float(r["kairos_per_fight"]) for r in rs) / len(rs)
        w = sum(float(r["mnemos_win_rate"]) for r in rs) / len(rs)
        ln = sum(float(r["mean_episode_length"]) for r in rs) / len(rs)
        print(f"  {t:>8} win={w:.3f} kairos/fight={k:.2f} ep_len={ln:.1f}")
