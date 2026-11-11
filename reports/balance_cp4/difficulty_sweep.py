"""Difficulty what-ifs: full 8-round runs (bots vs the neural wolf with the Ghost) under in-memory rule changes.

    python reports/balance_cp4/difficulty_sweep.py models/mnemos_cp4_r2.zip 0 40 "tiers.0.dmg_mult=0.8" "tiers.0.hp_mult=0.9,tiers.0.dmg_mult=0.8"

Arguments: model, tier, games per (class, bot), then one or more comma-separated override sets ("" = today's rules).
Nothing is saved to the game's data files. All numbers are SYNTHETIC.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, ".")
from engine.content import classes  # noqa: E402
from sim.bots import BOTS  # noqa: E402
from sim.metrics import aggregate  # noqa: E402
from sim.run import run_combo  # noqa: E402


def main():
    model, tier, games = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    sets = sys.argv[4:] or [""]
    with ProcessPoolExecutor(max_workers=6) as pool:
        for spec in sets:
            ov = {k: json.loads(v) for k, v in (x.split("=", 1) for x in spec.split(",") if x)}
            by_class, by_bot, everything = {}, {}, []
            for c in sorted(classes()):
                for b in BOTS:
                    _, sums = run_combo(c, tier, b, games, 0, 6, check=False, boss="neural", model_path=model,
                                        player_model="ghost", executor=pool, overrides=ov)
                    by_class.setdefault(c, []).extend(sums)
                    by_bot.setdefault(b, []).extend(sums)
                    everything += sums
            o = aggregate(everything)
            f = o["fun"]
            print(f"\n== tier {tier}  {spec or '(todays rules)'}")
            print(f"  run wins {o['run_win_rate']:.3f}  rounds cleared {o['avg_rounds_cleared']}  "
                  f"player fight wins {o['fight_win_rate']:.3f}  turns {f['avg_fight_turns']}  "
                  f"close {f['close_game_rate']}  comeback {f['comeback_rate']}  "
                  f"Pounce landed {o['kairos']['success_rate']}")
            print("  player fight wins by round:", {r: round(v, 2) for r, v in o["player_win_rate_by_round"].items()})
            print("  run wins by class:", {c: aggregate(s)["run_win_rate"] for c, s in by_class.items()},
                  " fight wins by class:", {c: aggregate(s)["fight_win_rate"] for c, s in by_class.items()})
            print("  run wins by bot:", {b: aggregate(s)["run_win_rate"] for b, s in by_bot.items()})


if __name__ == "__main__":
    main()
