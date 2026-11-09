"""Measures the player's habits and turns them into intel lines (design/GDD.md section 7).

RULE: an intel line is never hardcoded. It appears only when the measurement below says the
habit is real: rate >= threshold over at least min_n samples. Every line carries its numbers
(rate, n) so you can check it against the logs.

Input data:
  records: Mnemos's memory of player turns (engine/memory.py). Forget can erase some!
  paths:   between-round choices, e.g. {"choice": "sanctum", "hp_pct": 0.32} or {"choice": "draft", "skipped": True}
"""
from __future__ import annotations

from collections import Counter, defaultdict

from engine.content import cards, intel_cfg


def _rate(subset, pred) -> tuple[float, int]:
    n = len(subset)
    return ((sum(1 for r in subset if pred(r)) / n) if n else 0.0), n


def _by_fight(records):
    fights = defaultdict(list)
    for r in records:
        fights[r["fight"]].append(r)
    for recs in fights.values():
        recs.sort(key=lambda r: r["turn"])
    return fights


def _name(card_id: str) -> str:
    return cards()[card_id].name


def measure_all(records: list[dict], paths: list[dict]) -> dict[str, dict]:
    """Return {habit_id: {"rate", "n", "params"}} for every habit we can measure."""
    out: dict[str, dict] = {}
    R = records
    fights = _by_fight(R)

    def put(hid, rate_n, **params):
        out[hid] = {"rate": rate_n[0], "n": rate_n[1], "params": params}

    # F4: a low-HP turn counts as healing if ANY heal card was played (not only if healing was the majority)
    put("heal_low", _rate([r for r in R if r["hp_pct"] < 0.4], lambda r: any(c["tag"] == "heal" for c in r["cards"])))
    put("always_attack", _rate(R, lambda r: r["category"] == "attack"))
    put("block_big_attack", _rate([r for r in R if r["intent_cat"] == "attack" and r["intent_damage"] >= 12],
                                  lambda r: r["category"] == "defend"))
    firsts = [recs[0] for recs in fights.values() if recs[0]["turn"] == 1 and recs[0]["cards"]]
    put("strike_first", _rate(firsts, lambda r: r["cards"][0]["type"] == "strike"))

    # favorite card: played in the most turns
    # dict.fromkeys = de-duplicate but keep play order. (A set's order changes with PYTHONHASHSEED, which made
    # ties between equally common cards break differently on each run: a reproducibility bug.)
    per_turn = Counter(cid for r in R for cid in dict.fromkeys(c["id"] for c in r["cards"]))
    if per_turn:
        cid, cnt = per_turn.most_common(1)[0]
        out["favorite_card"] = {"rate": cnt / len(R), "n": len(R),
                                "params": {"card": _name(cid), "tag": cards()[cid].tag}}

    # opener: the FIRST card played on turn 1 (not just any card that turn)
    openers = [recs[0] for recs in fights.values() if recs[0]["turn"] == 1]
    op_counts = Counter(r["cards"][0]["id"] for r in openers if r["cards"])
    if op_counts:
        cid, cnt = op_counts.most_common(1)[0]
        out["opener_card"] = {"rate": cnt / len(openers), "n": len(openers),
                              "params": {"card": _name(cid), "tag": cards()[cid].tag}}

    put("attack_into_ward", _rate([r for r in R if r["intent_kind"] == "ward"], lambda r: r["category"] == "attack"))

    # setup before a big strike: look at the previous turn in the same fight
    burst, prev_setup = 0, 0
    for recs in fights.values():
        for prev, cur in zip(recs, recs[1:]):
            if cur["turn"] != prev["turn"] + 1:
                continue
            if any(c["type"] == "strike" and c["cost"] >= 2 for c in cur["cards"]):
                burst += 1
                prev_setup += prev["category"] == "setup"
    out["setup_before_burst"] = {"rate": prev_setup / burst if burst else 0.0, "n": burst, "params": {}}

    ritual_fights = [recs for recs in fights.values() if any(c["type"] == "ritual" for r in recs for c in r["cards"])]
    early = sum(1 for recs in ritual_fights
                if all(r["turn"] <= 2 for r in recs if any(c["type"] == "ritual" for c in r["cards"])))
    out["rituals_early"] = {"rate": early / len(ritual_fights) if ritual_fights else 0.0,
                            "n": len(ritual_fights), "params": {}}

    put("hide_from_kairos", _rate([r for r in R if r["intent_kind"] == "kairos"], lambda r: r["category"] == "defend"))
    put("pounce_exposed", _rate([r for r in R if r["mnemos_exposed"]], lambda r: r["category"] == "attack"))
    put("turtle_after_hit", _rate([r for r in R if r["hp_lost_prev"] >= 15], lambda r: r["category"] == "defend"))

    # card pair: A then B in the same turn, out of turns where both were available
    both, ordered = Counter(), Counter()
    for r in R:
        avail = list(dict.fromkeys(r["available"]))     # ordered, not a set (see note above)
        seq = [c["id"] for c in r["cards"]]
        for a in avail:
            for b in avail:
                if a == b:
                    continue
                both[(a, b)] += 1
                if a in seq and b in seq and seq.index(a) < seq.index(b):
                    ordered[(a, b)] += 1
    best = None
    for pair, n in both.items():
        if n >= 6:
            rate = ordered[pair] / n
            if best is None or rate > best[0]:
                best = (rate, n, pair)
    if best:
        a, b = best[2]
        out["card_pair"] = {"rate": best[0], "n": best[1],
                            "params": {"cardA": _name(a), "cardB": _name(b), "tag": cards()[a].tag}}

    put("cornered_attack", _rate([r for r in R if r["hp_pct"] < 0.3], lambda r: r["category"] == "attack"))
    put("charge_after_miss", _rate([r for r in R if r["after_kairos_miss"]], lambda r: r["category"] == "attack"))

    # rhythm: when the last two turns differed, does this turn repeat the one two turns ago?
    hits, n = 0, 0
    for recs in fights.values():
        for a, b, c in zip(recs, recs[1:], recs[2:]):
            if c["turn"] - a["turn"] != 2 or a["category"] == b["category"]:
                continue
            n += 1
            hits += c["category"] == a["category"]
    out["rhythm"] = {"rate": hits / n if n else 0.0, "n": n, "params": {}}

    put("unspent_energy", _rate(R, lambda r: r["energy_left"] >= 1))
    put("sanctum_retreat", _rate([p for p in paths if p["hp_pct"] < 0.5 and p["choice"] in ("draft", "forge", "sanctum")],
                                 lambda p: p["choice"] == "sanctum"))
    put("skip_drafts", _rate([p for p in paths if p["choice"] == "draft"], lambda p: p.get("skipped", False)))
    return out


def _format(template: str, params: dict) -> str:
    return template.format(**{k: v for k, v in params.items()}) if "{" in template else template


class IntelTracker:
    """Keeps track of which habits Mnemos has 'learned' across a run, and produces the Intel screen."""

    def __init__(self):
        self.cfg = intel_cfg()
        self.defs = {h["id"]: h for h in self.cfg["habits"]}
        self.unlocked: list[str] = []          # in unlock order -> eye anchor order
        self.shown: list[str] = []             # unlocked AND currently true -> displayed + countered
        self.last_measured: dict = {}

    def _met(self, hid: str, m: dict) -> bool:
        d = self.defs[hid]
        return m["n"] >= d["min_n"] and m["rate"] >= d["threshold"]

    def update(self, records: list[dict], paths: list[dict], fight_accuracies: list[float]) -> dict:
        measured = measure_all(records, paths)
        self.last_measured = measured
        new, lost = [], []

        for hid, m in measured.items():
            if self._met(hid, m) and hid not in self.unlocked:
                self.unlocked.append(hid)
                new.append(hid)
        for hid in list(self.unlocked):
            m = measured.get(hid)
            d = self.defs[hid]
            # Forgotten or clearly broken habit (below HALF the threshold) -> the eye closes
            if m is None or m["n"] == 0 or (m["n"] >= d["min_n"] and m["rate"] < d["threshold"] / 2):
                self.unlocked.remove(hid)
                lost.append(hid)

        relearn = []
        rl = self.cfg["relearn"]
        if len(lost) >= 2:
            relearn.append(rl["many_habits_lost"])
        elif lost:
            relearn.append(rl["habit_lost"])
        if len(fight_accuracies) >= 3:
            recent = sum(fight_accuracies[-2:]) / 2
            earlier = fight_accuracies[:-2]
            avg_earlier = sum(earlier) / len(earlier)
            if avg_earlier - recent >= self.cfg["accuracy_drop_points"]:
                relearn.append(rl["accuracy_drop"])
            if recent < 0.4 and max(earlier) >= 0.6:
                relearn.append(rl["lost_track"])

        def line(hid):
            m = measured[hid]
            return {"id": hid, "text": _format(self.defs[hid]["text"], m["params"]),
                    "rate": round(m["rate"], 3), "n": m["n"], "params": m["params"]}

        # Honesty rule (FUN_REPORT E1): a line is SHOWN only while it is currently true.
        # Its eye stays open (hysteresis) until the habit falls below half its trigger.
        self.shown = [h for h in self.unlocked if self._met(h, measured[h])]
        return {
            "lines": [line(h) for h in self.shown],
            "fading": [h for h in self.unlocked if h not in self.shown],
            "new": new,
            "lost": lost,
            "relearn": relearn,
            "eyes": min(self.cfg["max_eyes"], len(self.unlocked)),
        }

    def active_habits(self) -> tuple:
        """Habits the scripted Mnemos counters this fight (with params like the favorite card's tag)."""
        out = []
        for hid in self.shown:
            params = self.last_measured.get(hid, {}).get("params", {})
            out.append({"id": hid, **params})
        return tuple(out)
