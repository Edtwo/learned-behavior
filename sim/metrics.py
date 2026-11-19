"""Turns a list of run summaries into the metrics every report tracks (CLAUDE.md section 7)."""
from __future__ import annotations

import itertools
import random
from collections import Counter, defaultdict

from engine.content import cards, classes

TARGETS = {
    "close_game_rate": "0.30 to 0.35",     # reframed 2026-11-08 (was >= 0.40)
    "comeback_rate": ">= 0.35",
    "meaningful_choices": ">= 3",
    "avg_fight_turns": "5 to 10",
    "dominant_share": "<= 0.60",
    "dead_card_pick_rate": ">= 0.05",
}


def _mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def _r(x, d=4):
    return None if x is None else round(x, d)


def aggregate(summaries: list[dict], crashes: int = 0, invariant_failures: int = 0, stalls: int = 0) -> dict:
    runs = [s for s in summaries if s is not None]
    fights = [f for s in runs for f in s["fights"]]
    decided = [f for f in fights if f["result"] in ("win", "loss")]
    wins = [s for s in runs if s["won"]]

    # --- fun metrics -----------------------------------------------------
    def winner_end(f):   # winner's HP% at the end
        return f["player_hp_pct"] if f["result"] == "win" else f["mnemos_hp_pct"]

    def winner_min(f):
        return f["player_min_hp_pct"] if f["result"] == "win" else f["mnemos_min_hp_pct"]

    close = _mean(winner_end(f) < 0.25 for f in decided)
    comeback = _mean(winner_min(f) < 0.30 for f in decided)
    meaningful = _mean(t["meaningful"] for s in runs for t in s["turns"])
    turns = _mean(f["turns"] for f in fights)

    # --- dominant strategies (in winning runs) ----------------------------
    win_n = len(wins)
    # Cards from the class's starting deck are always present, so they can't be a "strategy".
    def starting(s):
        return set(classes()[s["class"]].starting_deck)

    card_in_wins = Counter(cid for s in wins for cid in set(c.rstrip("+") for c in s["final_deck"])
                           if cid not in starting(s) and not cards()[cid].starter)
    relic_in_wins = Counter(r for s in wins for r in set(s["relics"]))
    path_counts = Counter(("skip" if p.get("skipped") else p["choice"]) for s in wins for p in s["paths"])
    total_paths = sum(path_counts.values())
    dominant = []
    for cid, n in card_in_wins.items():
        if win_n >= 20 and n / win_n > 0.6:
            dominant.append({"kind": "card", "id": cid, "share": _r(n / win_n)})
    for rid, n in relic_in_wins.items():
        if win_n >= 20 and n / win_n > 0.6:
            dominant.append({"kind": "relic", "id": rid, "share": _r(n / win_n)})
    for ch, n in path_counts.items():
        if total_paths >= 20 and n / total_paths > 0.6:
            dominant.append({"kind": "path", "id": ch, "share": _r(n / total_paths)})

    # --- friendly folk (only in runs played with them; design/NPCS.md balance targets) -------
    folk = None
    folk_runs = [s for s in runs if "folk" in s]
    if folk_runs:
        folk_wins = [s for s in folk_runs if s["won"]]
        met = Counter(n for s in folk_runs for n in s["folk"]["rapport"])
        met_wins = Counter(n for s in folk_wins for n in s["folk"]["rapport"])
        folk = {
            "runs": len(folk_runs),
            "runs_with_a_friend": _r(_mean(bool(s["folk"]["rapport"]) for s in folk_runs)),
            "win_rate_with_a_friend": _r(_mean(s["won"] for s in folk_runs if s["folk"]["rapport"])),
            "win_rate_without": _r(_mean(s["won"] for s in folk_runs if not s["folk"]["rapport"])),
            "met_share": {n: _r(c / len(folk_runs)) for n, c in sorted(met.items())},
            "share_of_winning_runs": {n: _r(c / len(folk_wins)) for n, c in sorted(met_wins.items())}
                                     if folk_wins else {},
            "avg_rapport_when_met": {n: _r(_mean(s["folk"]["rapport"][n] for s in folk_runs
                                                 if n in s["folk"]["rapport"]), 2) for n in sorted(met)},
            "helps_used_per_run": {n: _r(sum(s["folk"]["helps_used"].get(n, 0) for s in folk_runs)
                                         / len(folk_runs), 3) for n in sorted(met)},
            "gift_rate": _r(sum(s["folk"]["gifts"] for s in folk_runs)
                            / max(1, sum(s["folk"]["visits"] for s in folk_runs))),
        }
        for n, c in met_wins.items():
            if len(folk_wins) >= 20 and c / len(folk_wins) > 0.6:
                dominant.append({"kind": "npc", "id": n, "share": _r(c / len(folk_wins))})

    # --- rivals (only in runs played with them; design/RIVALS.md build notes) ----------------------
    rivals = None
    rival_runs = [s for s in runs if "rivals" in s]
    if rival_runs:
        rf = [f for s in rival_runs for f in s["rivals"]["fights"]]
        offered = sum(s["rivals"]["hunts_offered"] for s in rival_runs)
        by_arch = defaultdict(list)
        for f in rf:
            by_arch[f["archetype"]].append(f["result"] == "win")
        rivals = {
            "runs": len(rival_runs), "hunts_offered": offered, "hunts_taken": len(rf),
            "hunt_choice_rate": _r(len(rf) / offered) if offered else None,
            "rival_fight_win_rate": _r(_mean(f["result"] == "win" for f in rf)),
            "by_archetype": {a: {"fights": len(v), "win_rate": _r(_mean(v))} for a, v in sorted(by_arch.items())},
            "avg_rival_fight_turns": _r(_mean(f["turns"] for f in rf), 2),
            "run_win_rate_when_hunted": _r(_mean(s["won"] for s in rival_runs if s["rivals"]["fights"])),
            "run_win_rate_never_hunted": _r(_mean(s["won"] for s in rival_runs if not s["rivals"]["fights"])),
        }

    # --- card stats --------------------------------------------------------
    offered, picked = Counter(), Counter()
    for s in runs:
        for d in s["drafts"]:
            offered.update(d["offers"])
            if d.get("picked"):
                picked[d["picked"]] += 1
    overall_wr = len(wins) / len(runs) if runs else 0.0
    with_card = defaultdict(lambda: [0, 0])
    for s in runs:
        for cid in set(c.rstrip("+") for c in s["final_deck"]):
            with_card[cid][0] += 1
            with_card[cid][1] += s["won"]
    dmg, plays = Counter(), Counter()
    for f in fights:
        dmg.update(f["damage_by_card"])
        plays.update(f["plays_by_card"])
    card_stats = {}
    for cid in sorted(cards()):
        n_with, w_with = with_card.get(cid, (0, 0))
        card_stats[cid] = {
            "offered": offered[cid], "picked": picked[cid],
            "pick_rate": _r(picked[cid] / offered[cid]) if offered[cid] else None,
            "runs_with": n_with,
            "win_contribution": _r(w_with / n_with - overall_wr) if n_with >= 10 else None,
            "plays": plays[cid], "damage_per_play": _r(dmg[cid] / plays[cid], 2) if plays[cid] else None,
        }
    dead = [cid for cid, c in card_stats.items()
            if not cards()[cid].starter and c["offered"] >= 20 and (c["pick_rate"] or 0) < 0.05]

    # --- run variety (mean pairwise Jaccard distance of winning decks) ----
    decks = [frozenset(c.rstrip("+") for c in s["final_deck"]) for s in wins]
    if len(decks) > 200:
        decks = random.Random(0).sample(decks, 200)
    pairs = list(itertools.combinations(decks, 2))
    variety = _mean(1 - len(a & b) / len(a | b) for a, b in pairs) if pairs else None

    # --- Kairos and prediction ----------------------------------------------
    k_att = sum(f["kairos_attempts"] for f in fights)
    k_hit = sum(f["kairos_hits"] for f in fights)
    acc_by_round = defaultdict(list)
    for f in fights:
        if f["prediction_accuracy"] is not None:
            acc_by_round[f["round"]].append(f["prediction_accuracy"])
    win_by_round = defaultdict(list)
    for f in fights:
        win_by_round[f["round"]].append(f["result"] == "win")

    # --- act mode (A-019): how far runs get, every kind of fight, keepsakes in winning runs ---------------
    acts = None
    act_runs = [s for s in runs if "acts" in s]
    if act_runs:
        n_acts = max(s["acts"]["act_reached"] for s in act_runs) or 1
        kinds = sorted({k for s in act_runs for k in s["acts"]["fights"]})
        per_kind = {k: (sum(s["acts"]["fights"].get(k, {}).get("won", 0) for s in act_runs),
                        sum(s["acts"]["fights"].get(k, {}).get("n", 0) for s in act_runs)) for k in kinds}
        boss = [f for s in act_runs for f in s["fights"] if f.get("boss")]
        keep_wins = Counter(r for s in wins if "acts" in s for r in s["acts"]["keepsakes"])
        acts = {
            "act_cleared_rate": {a: _r(_mean(s["acts"]["acts_cleared"] >= a for s in act_runs))
                                 for a in range(1, max(3, n_acts) + 1)},
            "fight_win_rate_by_kind": {k: _r(w / n) if n else None for k, (w, n) in per_kind.items()},
            "fights_per_run_by_kind": {k: _r(n / len(act_runs), 2) for k, (w, n) in per_kind.items()},
            "boss_win_rate_by_act": {a: _r(_mean(f["result"] == "win" for f in boss if f.get("act") == a))
                                     for a in sorted({f.get("act") for f in boss})},
            "avg_keepsakes": _r(_mean(sum(s["acts"]["keepsakes"].values()) for s in act_runs), 2),
            "keepsake_share_in_wins": {r: _r(n / len(wins)) for r, n in keep_wins.most_common()} if wins else {},
        }

    return {
        **({"acts": acts} if acts is not None else {}),
        "runs": len(runs), "fights": len(fights),
        "run_win_rate": _r(overall_wr),
        "avg_rounds_cleared": _r(_mean(s["rounds_cleared"] for s in runs), 2),
        "fight_win_rate": _r(_mean(f["result"] == "win" for f in fights)),
        "timeouts": sum(f["result"] == "timeout" for f in fights),
        "crashes": crashes, "invariant_failures": invariant_failures, "stalls": stalls,
        "fun": {
            "close_game_rate": _r(close),
            "comeback_rate": _r(comeback),
            "meaningful_choices": _r(meaningful, 2),
            "avg_fight_turns": _r(turns, 2),
            "run_variety": _r(variety),
            # sorted so reports are identical run to run (the counts are built from sets, whose order
            # depends on PYTHONHASHSEED)
            "dominant_strategies": sorted(dominant, key=lambda d: (-d["share"], d["kind"], d["id"])),
            "dead_cards": dead,
        },
        "kairos": {"attempts": k_att, "hits": k_hit, "success_rate": _r(k_hit / k_att) if k_att else None},
        "prediction_accuracy_by_round": {r: _r(_mean(v)) for r, v in sorted(acc_by_round.items())},
        "player_win_rate_by_round": {r: _r(_mean(v)) for r, v in sorted(win_by_round.items())},
        "avg_eyes_at_end": _r(_mean(s["eyes"] for s in runs), 2),
        "intel_line_frequency": dict(Counter(i for s in runs for i in s["intel_lines"]).most_common()),
        "path_choice_share": {k: _r(v / sum(Counter(("skip" if p.get("skipped") else p["choice"])
                                                         for s in runs for p in s["paths"]).values()))
                              for k, v in Counter(("skip" if p.get("skipped") else p["choice"])
                                                  for s in runs for p in s["paths"]).items()},
        "relic_pick_counts": dict(Counter(r for s in runs for r in s["relics"])),
        "cards": card_stats,
        **({"folk": folk} if folk is not None else {}),
        **({"rivals": rivals} if rivals is not None else {}),
    }
