"""A-034 night probe (the night reaches the Wolf, campfires burn low): a copy of reports/balance_events/probe.py with
the night_off control extended to the new keys. Act-mode runs, neural Wolf + the Ghost, all 7 bots x 3 classes, folk
on (the web game's setup). SYNTHETIC data.

    python reports/balance_night/probe.py NAME TIER GAMES [night_off] [heal=W] [stage.KEY=a,b,c,d] [KEY=VALUE ...]

night_off  = the night changes nothing: every stage gives +0% to beasts AND the Wolf and a rest heals campfire.rest
             (the timer still counts, so routes can be compared with and without it)
stage.KEY=a,b,c,d = set night stage KEY (boss_hp, boss_dmg, rest, hp, dmg, from ...) for the 4 stages, in memory only
heal=W     = acts.json heal_offer_weight W (1.0 = heal cards as common as any other card: the "before")
KEY=VALUE  = sim.run --set what-ifs (in memory only; nothing is written to the data files)

Writes reports/balance_events/NAME.json: run/boss win rates, crashes, invariant failures, stalls, events, the night,
the SHORT vs LONG route comparison and the heal-card share of winning runs.
"""
import json
import statistics
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from sim.bots import BOTS
from sim.metrics import aggregate
from sim.run import apply_overrides, play_game

CLASSES = ("bastion", "hexweaver", "trickster")
SENSIBLE = ("greedy", "turtle", "healer", "combo", "adaptive", "noisy")     # every bot but Random
HEAL_CARDS = ("mend", "last_light")


def _apply(opts):
    from engine.acts import acts_cfg
    if opts.get("night_off"):
        for s in acts_cfg()["night"]["stages"]:
            s.update(hp=0.0, dmg=0.0, thread=0.0, boss_hp=0.0, boss_dmg=0.0, rest=acts_cfg()["campfire"]["rest"])
    for key, vals in (opts.get("stage") or {}).items():
        for s, v in zip(acts_cfg()["night"]["stages"], vals):
            s[key] = v
    if "heal" in opts:
        acts_cfg()["heal_offer_weight"] = opts["heal"]
    apply_overrides(opts.get("set") or {})


def _one(args):
    cls, tier, bot, seed, opts = args
    _apply(opts)
    r = play_game(cls, tier, bot, seed, check=True, boss="neural", player_model="ghost", npcs=True, node_map=True)
    return cls, bot, r.get("summary"), r.get("error"), r.get("trace")


def _route_rows(s):
    """One row per act that reached its boss: fights taken on the way (the route's 'length'), the night at the boss,
    HP% when the boss fight began, and whether the boss was beaten."""
    out = []
    nights = {n["act"]: n["night"] for n in s["acts"]["nights"]}
    for a, night in nights.items():
        fights = [f for f in s["acts"]["beast_fights"] if f.get("act") == a and f["enemy"] in ("beast", "elite")]
        boss = [p for p in s["paths"] if p.get("act") == a and p.get("choice") == "wolf" and p.get("boss")]
        if not boss:
            continue
        out.append({"act": a, "fights": len(fights), "night": night, "hp_at_boss": boss[0]["hp_pct"],
                    "boss_won": boss[0].get("result") == "win"})
    return out


def main():
    name, tier, games = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    opts = {"set": {}}
    for x in sys.argv[4:]:
        if x == "night_off":
            opts["night_off"] = True
        elif x.startswith("stage."):
            k, v = x[6:].split("=", 1)
            opts.setdefault("stage", {})[k] = [float(t) for t in v.split(",")]
        elif x.startswith("heal="):
            opts["heal"] = float(x[5:])
        else:
            k, v = x.split("=", 1)
            opts["set"][k] = json.loads(v)
    jobs = [(c, tier, b, 800_000 + i, opts) for c in CLASSES for b in BOTS for i in range(games)]
    with ProcessPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(_one, jobs, chunksize=4))
    errs = [r for r in res if r[3]]
    if errs:
        print("ERRORS", len(errs), (errs[0][4] or "")[-1500:])
    ok = [r for r in res if r[2]]
    sums = [r[2] for r in ok]
    allm = aggregate(sums)
    sens = aggregate([r[2] for r in ok if r[1] in SENSIBLE])
    out = {"tier": tier, "games_per_combo": games, "options": opts, "errors": len(errs), "runs": len(sums),
           "boss": "neural", "player_model": "ghost", "npcs": True, "synthetic": True,
           "crashes": allm["crashes"], "invariant_failures": allm["invariant_failures"],
           "stalls": allm.get("stalls", 0),
           "run_win_rate": allm["run_win_rate"], "run_win_rate_sensible_bots": sens["run_win_rate"],
           "boss_win_rate_by_act": allm["acts"]["boss_win_rate_by_act"],
           "boss_win_rate_by_act_sensible_bots": sens["acts"]["boss_win_rate_by_act"],
           "act_cleared_rate": allm["acts"]["act_cleared_rate"],
           "fight_win_rate_by_kind": allm["acts"]["fight_win_rate_by_kind"],
           "fights_per_run_by_kind": allm["acts"]["fights_per_run_by_kind"],
           "by_bot": {b: aggregate([r[2] for r in ok if r[1] == b])["run_win_rate"] for b in BOTS},
           "by_class": {c: aggregate([r[2] for r in ok if r[0] == c])["run_win_rate"] for c in CLASSES},
           "fun": {k: allm["fun"][k] for k in ("close_game_rate", "comeback_rate", "avg_fight_turns",
                                                "dominant_strategies", "dead_cards")}}
    # ? events
    became = Counter(p.get("mystery") for s in sums for p in s["paths"] if p.get("kind") == "mystery"
                     and p.get("choice") in ("event", "fight", "peddler", "relic"))
    options = Counter(f"{e['event']}:{e['option']}" for s in sums for e in s["acts"]["events"])
    out["mysteries"] = {"per_run": round(sum(became.values()) / len(sums), 2), "became": dict(became),
                        "events_per_run": round(sum(len(s["acts"]["events"]) for s in sums) / len(sums), 2),
                        "choices": dict(options.most_common())}
    # the night and the routes
    rows = [row for s in sums for row in _route_rows(s)]
    nights = [r["night"] for r in rows]
    out["night"] = {"at_boss_mean": round(statistics.mean(nights), 2) if nights else None,
                    "at_boss_by_act": {a: round(statistics.mean([r["night"] for r in rows if r["act"] == a]), 2)
                                       for a in (1, 2, 3) if any(r["act"] == a for r in rows)},
                    "stage_at_boss": dict(Counter(_stage(n) for n in nights))}
    by_len = defaultdict(list)
    for r in rows:
        by_len["short (<=3 fights)" if r["fights"] <= 3 else "medium (4-5)" if r["fights"] <= 5 else "long (6+)"].append(r)
    out["routes"] = {k: {"acts": len(v), "night": round(statistics.mean(x["night"] for x in v), 2),
                         "hp_at_boss": round(statistics.mean(x["hp_at_boss"] for x in v), 4),
                         "boss_win": round(statistics.mean(x["boss_won"] for x in v), 4)}
                     for k, v in sorted(by_len.items())}
    # A-034: Wolf fights (boss and stalk) by the night stage they were met at
    wolves = [f for s in sums for f in s["fights"] if f.get("night_stage") is not None]
    out["wolf_fights_by_night_stage"] = {
        f"{'boss' if b else 'stalk'}@{st}": {"n": len(v), "win": round(sum(f["result"] == "win" for f in v) / len(v), 4)}
        for (b, st), v in sorted(_group2(wolves).items())}
    # routes by the night at the boss (slow = late), the other way to call a route long
    by_night = defaultdict(list)
    for r in rows:
        by_night[_stage(r["night"])].append(r)
    out["routes_by_stage_at_boss"] = {st: {"acts": len(v), "boss_win": round(statistics.mean(x["boss_won"] for x in v), 4),
                                           "hp_at_boss": round(statistics.mean(x["hp_at_boss"] for x in v), 4)}
                                      for st, v in sorted(by_night.items())}
    beasts = [f for s in sums for f in s["acts"]["beast_fights"] if f["enemy"] in ("beast", "elite")]
    out["beast_fights_by_night_stage"] = {
        st: {"n": len(v), "win": round(sum(f["result"] == "win" for f in v) / len(v), 4),
             "hp_left": round(statistics.mean(f["player_hp_pct"] for f in v), 4)}
        for st, v in sorted(_group(beasts, "night_stage").items())}
    # heal cards (A-033): share of WINNING runs that end with each heal card in the deck
    wins = [s for s in sums if s["won"]]
    out["heal_cards_in_winning_runs"] = {c: round(sum(any(x.rstrip("+") == c for x in s["final_deck"]) for s in wins)
                                                  / max(1, len(wins)), 4) for c in HEAL_CARDS}
    out["winning_runs"] = len(wins)
    Path(__file__).with_name(f"{name}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k in ("runs", "errors", "crashes", "invariant_failures", "stalls", "run_win_rate", "run_win_rate_sensible_bots",
              "boss_win_rate_by_act", "act_cleared_rate", "by_class", "by_bot", "fights_per_run_by_kind",
              "night", "routes", "routes_by_stage_at_boss", "wolf_fights_by_night_stage", "heal_cards_in_winning_runs",
              "winning_runs"):
        v = out[k]
        if k == "mysteries":
            v = {kk: vv for kk, vv in v.items() if kk != "choices"}
        print(f"{k}: {v}")


def _stage(n):
    from engine.acts import acts_cfg
    st = acts_cfg()["night"]["stages"]
    return max(i for i, s in enumerate(st) if n >= s["from"])


def _group2(fights):
    g = defaultdict(list)
    for f in fights:
        g[(bool(f.get("boss")), f["night_stage"])].append(f)
    return g


def _group(rows, key):
    g = defaultdict(list)
    for r in rows:
        g[r.get(key)].append(r)
    return g


if __name__ == "__main__":
    main()
