# CP6 experiment summary (SYNTHETIC bots)

> **SYNTHETIC DATA (scripted bots).** This only tests the pipeline. It is NOT an experiment result.

Players: 60. Runs: adaptive 72, frozen 48.

## Does studying the player help the Wolf read them? (rounds 2+, one number per run)

- Adaptive Ghost: 94.9% of turns read right (68 runs)
- Frozen Ghost: 93.5% (44 runs)
- Difference: +1.4 points, standard error 1.9 points, z = 0.74: **could be luck** (|z| < 2)

For comparison, the naive turn-level test says +1.8 points with SE 1.1 points. Its SE is smaller because it wrongly treats every turn as independent; quote the run-level result.

Sanity check, round 1 (nobody studied yet, the conditions should match): difference +0.2 points (z = 0.12).

## Other results

- Run win rate: adaptive 16.7%, frozen 16.7%
- Distinct final decks: 80 in 120 runs
- Runs per upbringing: {'bastion': 41, 'hexweaver': 39, 'trickster': 40}

Plots: `accuracy_and_wolf_wins_by_round.png`, `survey.png`. Full numbers: `report.json`.
