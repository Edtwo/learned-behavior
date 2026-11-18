"""Friendly folk and rapport (design/NPCS.md). Pure rules, no UI.

Red meets helpers in "a Clearing", a fourth path choice next to Draft, Forge and Sanctum. Spending a path
choice on someone raises RAPPORT (0-3). Every helper follows the same ladder:
    rapport 1 = a small standing perk
    rapport 2 = their signature help, once per RUN
    rapport 3 = their signature help, once per FIGHT

Rules that protect the AI and the experiment:
  * Who is in the Clearing comes from its OWN seeded random stream ("<seed>-npc"), so meeting folk never
    changes the Wolf's dice or the draft, and the adaptive and frozen conditions see the same Clearing.
  * Signature helps only use hooks that already exist (Obscure's confidence scale, a Poison cleanse, the
    Pounce reveal, a plain hit). Nothing reaches into the Ghost or the network.
  * Everything is logged (`Folk.log`) with the round, so it can be a variable in the analysis.
  * What a helper TELLS you is measured from the run's own data, never invented (like intel lines).
"""
from __future__ import annotations

import random
from collections import Counter
from functools import lru_cache

from engine.content import _load


@lru_cache(maxsize=None)
def npcs_cfg() -> dict:
    return _load("npcs.json")


@lru_cache(maxsize=None)
def npc_defs() -> dict[str, dict]:
    return {n["id"]: n for n in npcs_cfg()["npcs"]}


class Folk:
    """Everything a run remembers about the friendly folk."""

    def __init__(self, seed):
        self.rng = random.Random(f"{seed}-npc")
        self.rapport: dict[str, int] = {}          # only folk you have met; insertion order = meeting order
        self.last_visit: dict[str, int] = {}       # npc -> round of the latest visit
        self.help_rounds: dict[str, list[int]] = {}  # npc -> rounds in which their signature help was used
        self.present: list[str] = []               # who is in the current Clearing
        self.log: list[dict] = []                  # every visit, gift and help, in order

    # ------------------------------------------------------------------ reading
    def level(self, npc_id: str) -> int:
        return self.rapport.get(npc_id, 0)

    def has_perk(self, npc_id: str) -> bool:
        return self.level(npc_id) >= 1

    def sanctum_bonus(self) -> int:
        """Extra Sanctum healing from the Beekeeper's jar (0 without it)."""
        return sum(d["perk"]["amount"] for nid, d in npc_defs().items()
                   if d["perk"]["op"] == "sanctum_bonus" and self.has_perk(nid))

    def fight_helps(self) -> dict[str, int]:
        """Signature-help charges for the fight that is about to start: {npc: uses}."""
        out = {}
        for nid in self.rapport:
            lvl = self.level(nid)
            if lvl >= 3 or (lvl == 2 and not self.help_rounds.get(nid)):
                out[nid] = 1
        return out

    # ------------------------------------------------------------------ the Clearing
    def _can_appear(self, npc_id: str, run) -> bool:
        need = npc_defs()[npc_id].get("appears", {})
        forges = sum(1 for p in run.path_log if p["choice"] == "forge")
        return forges >= need.get("forge_visits", 0)

    def draw_clearing(self, run) -> list[str]:
        """Decide who is in the Clearing for this path choice. Friends you can still grow closer to come
        back first (most recently visited first); free places go to a seeded pick of folk you have not met."""
        cfg = npcs_cfg()
        size = cfg["clearing_size"]
        friends = [n for n in self.rapport if self.level(n) < cfg["max_rapport"]]
        friends.sort(key=lambda n: -self.last_visit.get(n, 0))
        present = friends[:size]
        strangers = sorted(n for n in npc_defs() if n not in self.rapport and self._can_appear(n, run))
        free = size - len(present)
        if free > 0 and strangers:
            present += self.rng.sample(strangers, k=min(free, len(strangers)))
        self.present = present
        return present

    def can_gift(self, npc_id: str, run) -> bool:
        """The gift must be affordable (it can never kill you) and must still be worth something."""
        if self.level(npc_id) + 1 >= npcs_cfg()["max_rapport"]:
            return False                               # the visit alone already reaches the top
        g = npc_defs()[npc_id]["gift"]
        if g["op"] == "hp":
            return run.hp > g["amount"]
        if g["op"] == "max_hp":
            return run.max_hp - g["amount"] >= 20
        if g["op"] == "next_draft":
            return run.next_draft_size + g["amount"] >= 2
        return False

    def visit(self, npc_id: str, gift: bool, run) -> dict:
        """Spend this round's path choice with someone. Returns what happened (for events and the log)."""
        if npc_id not in self.present:
            raise ValueError(f"{npc_id!r} is not in the Clearing")
        if gift and not self.can_gift(npc_id, run):
            raise ValueError(f"cannot give {npc_id!r} their gift right now")
        d = npc_defs()[npc_id]
        cfg = npcs_cfg()
        before = self.level(npc_id)
        first = npc_id not in self.rapport
        out = {"npc": npc_id, "name": d["name"], "first_meeting": first, "gift": gift,
               "rapport_before": before, "healed": 0, "sharpened": None}

        if gift:
            g = d["gift"]
            if g["op"] == "hp":
                run.hp -= g["amount"]
            elif g["op"] == "max_hp":
                run.max_hp -= g["amount"]
                run.hp = min(run.hp, run.max_hp)
            elif g["op"] == "next_draft":
                run.next_draft_size += g["amount"]
            out["gift_cost"] = {"op": g["op"], "amount": g["amount"]}

        after = min(cfg["max_rapport"], before + 1 + (1 if gift else 0))
        self.rapport[npc_id] = after
        self.last_visit[npc_id] = run.round
        out["rapport"] = after

        if d.get("visit_heal"):                        # the Beekeeper feeds you every time
            hp0 = run.hp
            run.hp = min(run.max_hp, run.hp + d["visit_heal"])
            out["healed"] = run.hp - hp0
        if before < 1 <= after and d["perk"]["op"] == "sharpen":
            plain = [i for i, c in enumerate(run.deck) if not c.upgraded]
            if plain:
                i = self.rng.choice(plain)
                run.deck[i].upgraded = True
                out["sharpened"] = run.deck[i].card_id

        lines = [d["lines"]["meet"]] if first else []
        lines += d["lines"]["rapport"][before:after]
        if gift:
            lines.append(d["gift"]["thanks"])
        out["lines"] = lines
        self.log.append({"event": "visit", "round": run.round,
                         **{k: out[k] for k in ("npc", "gift", "rapport_before", "rapport", "healed", "sharpened")}})
        self.present = []
        return out

    def record_help(self, npc_id: str, round_no: int, turn: int) -> None:
        self.help_rounds.setdefault(npc_id, []).append(round_no)
        self.log.append({"event": "help", "round": round_no, "turn": turn, "npc": npc_id,
                         "rapport": self.level(npc_id)})

    # ------------------------------------------------------------------ what they tell you (measured)
    def tells(self, run) -> list[dict]:
        """Rapport-1 perks that speak before a fight. Every number comes from this run's own logs."""
        out = []
        cfg = npcs_cfg()
        for nid, d in npc_defs().items():
            if not self.has_perk(nid):
                continue
            op = d["perk"]["op"]
            if op == "tell_predictability":
                wolf = [f for f in run.fight_log if f.get("enemy") not in ("rival", "beast", "elite")]     # rival and beast fights are not the Wolf
                last = wolf[-1] if wolf else None
                recs = [r for r in run.turn_log if last and r["round"] == last["round"] and r["prediction"]
                        and r.get("enemy") not in ("rival", "beast", "elite")]
                if not last or last.get("prediction_accuracy") is None or not recs:
                    out.append({"npc": nid, "text": d["lines"]["tell_none"]})
                    continue
                cat = Counter(r["prediction"] for r in recs).most_common(1)[0][0]
                acc = last["prediction_accuracy"]
                out.append({"npc": nid, "accuracy": round(acc, 3), "expects": cat, "n": len(recs),
                            "text": d["lines"]["tell"].format(pct=round(100 * acc),
                                                              category=cfg["category_words"][cat])})
            elif op == "tell_next_habit":
                best = self._closest_habit(run)
                if best is None:
                    out.append({"npc": nid, "text": d["lines"]["tell_none"]})
                else:
                    out.append({"npc": nid, **best,
                                "text": d["lines"]["tell"].format(done=best["done"], n=best["n"],
                                                                  habit=best["habit_text"])})
        return out

    @staticmethod
    def _closest_habit(run) -> dict | None:
        """The habit the Wolf has NOT learned yet but is closest to: highest (rate / trigger) x (samples / needed)."""
        tracker = run.intel
        best, best_score = None, 0.0
        for hid in sorted(tracker.last_measured):
            m, d = tracker.last_measured[hid], tracker.defs.get(hid)
            if d is None or hid in tracker.unlocked or m["n"] == 0 or m["rate"] <= 0:
                continue
            score = min(1.0, m["rate"] / d["threshold"]) * min(1.0, m["n"] / d["min_n"])
            if score > best_score:
                try:
                    text = d["text"].format(**m["params"])
                except (KeyError, IndexError):
                    text = d["text"]
                best_score = score
                best = {"habit": hid, "habit_text": text, "rate": round(m["rate"], 3), "n": m["n"],
                        "done": round(m["rate"] * m["n"]), "threshold": d["threshold"], "min_n": d["min_n"]}
        return best

    def notices(self) -> list[dict]:
        """'The Wolf notices' lines: shown only once a help was really used in enough different fights."""
        need = npcs_cfg()["notice_min_fights"]
        out = []
        for nid, rounds in self.help_rounds.items():
            fights = len(set(rounds))
            if fights >= need:
                out.append({"id": f"npc_{nid}", "text": npc_defs()[nid]["notice"], "n": fights})
        return out

    def summary(self) -> dict:
        return {"rapport": dict(self.rapport),
                "helps_used": {n: len(r) for n, r in self.help_rounds.items()},
                "visits": sum(1 for e in self.log if e["event"] == "visit"),
                "gifts": sum(1 for e in self.log if e["event"] == "visit" and e["gift"]),
                "log": list(self.log)}
