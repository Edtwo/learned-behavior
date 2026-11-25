"""Folk of the Wood: rivals and the Grudge Ledger (design/RIVALS.md, "Build notes" at its end). Pure rules, no UI.

A rival is a hunter of the wood who waits by the path ("Hunt", offered after rounds 2, 4, 5 and 7). Each fights
with a SCRIPTED policy and one gimmick. They never use the Pounce, have no second phase and no eyes.

What a rival remembers is plain bookkeeping, not AI: the **Grudge Ledger** lists every meeting (who won, how it
ended, how many turns, whether it was close, which upbringing Red had). Traits, epithets and taunts are
all read off the Ledger, so a taunt can only say something that is TRUE (like the Wolf's intel lines).

Rules that protect the AI and the experiment:
  * Own seeded random stream per decision (`<seed>-rivals-...`): rivals never change the Wolf's dice, the draft
    or the folk, and the same seed + the same profile + the same choices give the same rivals and taunts.
  * Rival fights use a throw-away Memory and no Ghost, so they never feed the Wolf's memory, the Ghost's study
    or the intel habits. Their turns are still logged (`"enemy": "rival"`) so analysis can leave them out.
  * The profile is a plain JSON-able dict (`new_profile()`), so it can be saved between runs.
Off by default (`Run(rivals=None)`), so every older seed, test and baseline plays out exactly as before.
"""
from __future__ import annotations

import copy
import random
from functools import lru_cache

from engine import statuses as st
from engine.content import _load, classes
from engine.state import Mnemos

OUTCOME_WON = "PLAYER_WON"        # Red beat the rival
OUTCOME_LOST = "PLAYER_LOST"      # Red was driven off (the run goes on)
PROFILE_VERSION = 1


@lru_cache(maxsize=None)
def rivals_cfg() -> dict:
    return _load("rivals.json")


def archetypes() -> dict:
    return rivals_cfg()["archetypes"]


def hunt_rounds() -> tuple:
    return tuple(rivals_cfg()["hunt_rounds"])


# ---------------------------------------------------------------------------
# The fighter and its scripted policy
# ---------------------------------------------------------------------------
class RivalFighter(Mnemos):
    """A rival inside one fight. It is a Mnemos-shaped enemy (HP, Block, statuses, intent) with `enemy = "rival"`
    so the battle engine knows: no Pounce, no phase 2, and its gimmick applies."""
    enemy = "rival"

    def __init__(self, max_hp: int, *, rival_id: str, display: str, archetype: str, start_block: int = 0):
        super().__init__(max_hp)
        self.name = display
        self.rival_id = rival_id
        self.archetype = archetype
        self.gimmick = dict(archetypes()[archetype]["gimmick"])
        self.fury_gained = 0               # Gamekeeper: Fury earned from broken Block (capped by the gimmick)
        self.block = start_block


def rival_max_hp(archetype: str, round_no: int, tier: int, ascendant: bool = False) -> int:
    """HP scales with the round and the tier exactly like the Wolf's (same hp_mult), +10% if Ascendant."""
    from engine.content import mnemos_cfg
    a = archetypes()[archetype]
    base = a["hp"] + a["hp_per_round"] * (round_no - 1)
    hp = base * mnemos_cfg()["tiers"][str(tier)]["hp_mult"]
    if ascendant:
        hp *= rivals_cfg()["ascendant_hp_mult"]
    return int(round(hp))


def make_rival_intent(spec: dict, fight) -> dict:
    """Build an intent dict from a data spec. Attacks scale with round and tier like the Wolf's."""
    from engine.content import mnemos_cfg
    mult = mnemos_cfg()["tiers"][str(fight.tier)]["dmg_mult"]
    it = {"kind": spec["kind"], "name": spec["name"], "cat": spec["cat"]}
    if "damage" in spec:
        hits = spec.get("hits", 1)
        bonus = (fight.round_no - 1) // 2 if hits == 1 else (fight.round_no - 1) // 4
        # dmg_scale: act mode scales beasts and elites by act (engine/data/acts.json); rivals have none (1.0)
        it["damage"] = int(spec["damage"] * mult * getattr(fight.mnemos, "dmg_scale", 1.0)) + bonus
        it["hits"] = hits
    if "block" in spec:
        it["block"] = spec["block"]
    if "apply" in spec:
        it["apply"] = dict(spec["apply"])
    if spec.get("cleanse_self"):
        it["cleanse_self"] = True
    for k in ("might", "heal", "add_cards"):           # A-052: the new beasts buff, heal, and add junk cards
        if k in spec:
            it[k] = spec[k]
    return it


class RivalPolicy:
    """The scripted rival: a seeded weighted pick from its archetype's intent pool.
    Anti-repeat: no defend/buff twice in a row, no attack three times in a row. The Hedge-Witch's Antidote is
    chosen (instead of the dice) whenever she is Torn, but never twice in a row."""

    def __init__(self, rng: random.Random, archetype: str):
        self.rng = rng
        self.archetype = archetype
        self.spec = archetypes()[archetype]

    def choose_intent(self, fight) -> dict:
        m = fight.mnemos
        hist = m.intent_history
        by_kind = {s["kind"]: s for s in self.spec["intents"]}
        if m.gimmick["op"] == "antidote" and st.has(m, "exposed") and not (hist and hist[-1] == "antidote"):
            return make_rival_intent(by_kind["antidote"], fight)
        w = {s["kind"]: s["weight"] for s in self.spec["intents"] if s["weight"] > 0}
        if hist:
            if by_kind[hist[-1]]["cat"] in ("defend", "buff"):
                w.pop(hist[-1], None)
            if len(hist) >= 2 and hist[-1] == hist[-2]:
                w.pop(hist[-1], None)
        kinds = sorted(w)
        kind = self.rng.choices(kinds, weights=[w[k] for k in kinds])[0]
        return make_rival_intent(by_kind[kind], fight)


# ---------------------------------------------------------------------------
# The Grudge Ledger
# ---------------------------------------------------------------------------
def new_profile(profile_id: str = "") -> dict:
    """A fresh, empty profile (plain JSON-able dict). The shape is meant to grow: scars, returns from death
    and fleeing (design/RIVALS.md) can be added as new keys without breaking old files."""
    return {"version": PROFILE_VERSION, "profile_id": profile_id, "runs_played": 0, "rivals": []}


def _new_ledger() -> dict:
    return {"encounters": [], "player_wins": 0, "rival_wins": 0, "flees": 0, "last_seen_run": -1, "grudge": 0}


def grudge_score(ledger: dict, run_index: int) -> int:
    """design/RIVALS.md section 7 (no flee terms): 10*rival_wins + 6*player_wins + 5*close_calls + 3*encounters
    - 4*runs_since_last_seen, clamped to 0..100. `run_index` is the run being played now (0 = the first run)."""
    g = rivals_cfg()["grudge"]
    enc = ledger["encounters"]
    close = sum(1 for e in enc if e["close_call"])
    since = max(0, run_index - ledger["last_seen_run"]) if enc else 0
    raw = (g["rival_win"] * ledger["rival_wins"] + g["player_win"] * ledger["player_wins"]
           + g["close_call"] * close + g["encounter"] * len(enc) - g["absent_run"] * since)
    return max(0, min(g["max"], raw))


def _matches(when: dict, rival: dict, current_class: str) -> bool:
    """Is every condition of an epithet/taunt TRUE for this rival's Ledger? (the honesty rule)"""
    led = rival["ledger"]
    enc = led["encounters"]
    last = enc[-1] if enc else None
    for key, val in when.items():
        if key == "has_trait":
            ok = val in rival["traits"]
        elif key == "archetype":
            ok = rival["archetype"] == val
        elif key == "min_encounters":
            ok = len(enc) >= val
        elif key == "max_encounters":
            ok = len(enc) <= val
        elif key == "min_rival_wins":
            ok = led["rival_wins"] >= val
        elif key == "min_player_wins":
            ok = led["player_wins"] >= val
        elif key == "any_close_call":
            ok = any(e["close_call"] for e in enc) == val
        elif key == "any_player_win_finisher":
            ok = any(e["outcome"] == OUTCOME_WON and e["finisher"] in val for e in enc)
        elif last is None:
            ok = False                      # every remaining condition talks about the last meeting
        elif key == "last_outcome":
            ok = last["outcome"] == val
        elif key == "last_close_call":
            ok = last["close_call"] == val
        elif key == "last_finisher":
            ok = last["finisher"] in val
        elif key == "last_turns_max":
            ok = last["turns"] <= val
        elif key == "class_switch":
            ok = (last["player_class"] != current_class) == val
        else:
            raise ValueError(f"unknown condition {key!r}")
        if not ok:
            return False
    return True


# ---------------------------------------------------------------------------
class RivalBook:
    """Everything a run knows about the rivals: the saved profile plus this run's own bookkeeping."""

    def __init__(self, seed, profile: dict | None):
        self.seed = seed
        self.profile = copy.deepcopy(profile) if profile else new_profile()
        self.profile.setdefault("version", PROFILE_VERSION)
        self.profile.setdefault("profile_id", "")
        self.profile.setdefault("runs_played", 0)
        self.profile.setdefault("rivals", [])
        self.run_index = self.profile["runs_played"]        # 0 = the first run this profile has played
        self.faced: set[str] = set()                        # rivals already fought in THIS run
        self.log: list[dict] = []                           # every hunt offered / fought, in order

    # ------------------------------------------------------------------ reading
    def get(self, rival_id: str) -> dict:
        for r in self.profile["rivals"]:
            if r["rival_id"] == rival_id:
                return r
        raise KeyError(rival_id)

    def grudge(self, rival: dict) -> int:
        return grudge_score(rival["ledger"], self.run_index)

    @staticmethod
    def display_name(rival: dict) -> str:
        if rival["epithet"]:
            return f"{rival['name']} {rival['epithet']}"
        return f"{rival['name']}, {archetypes()[rival['archetype']]['title']}"

    def describe(self, rival: dict) -> dict:
        """What the screen may show about a rival (all measured from the Ledger)."""
        led = rival["ledger"]
        a = archetypes()[rival["archetype"]]
        return {"rival_id": rival["rival_id"], "name": rival["name"], "display": self.display_name(rival),
                "title": a["title"], "archetype": rival["archetype"], "blurb": a["blurb"],
                "gimmick": a["gimmick"]["text"], "epithet": rival["epithet"], "traits": list(rival["traits"]),
                "encounters": len(led["encounters"]), "player_wins": led["player_wins"],
                "rival_wins": led["rival_wins"], "grudge": self.grudge(rival), "new": not led["encounters"]}

    # ------------------------------------------------------------------ who waits by the path
    def draw_hunt(self, round_no: int) -> dict:
        """Decide which rival waits at this path choice (design/RIVALS.md section 7, steps 1-2).
        With probability 0.25 + grudge/200 an existing rival (weighted by grudge) comes back; otherwise a new
        one is made. A brand-new rival only joins the profile if the player actually hunts it."""
        cfg = rivals_cfg()
        rng = random.Random(f"{self.seed}-rivals-draw-{round_no}")
        roster = self.profile["rivals"]
        fresh = [r for r in roster if r["alive"] and r["rival_id"] not in self.faced]
        taken = {r["archetype"] for r in roster}
        free = sorted(a for a in archetypes() if a not in taken)
        pool = fresh
        if not fresh and not free:
            pool = [r for r in roster if r["alive"]]          # everyone already met this run: allow a rematch
        use_existing = bool(pool)
        if pool and free:
            top = max(self.grudge(r) for r in pool)
            use_existing = rng.random() < cfg["existing_base_chance"] + cfg["existing_chance_per_grudge"] * top
        if use_existing:
            rival = rng.choices(pool, weights=[self.grudge(r) + 1 for r in pool])[0]
        else:
            used = {r["name"] for r in roster}
            names = [n for n in cfg["names"] if n not in used] or list(cfg["names"])
            arch = rng.choice(free)
            rival = {"rival_id": f"{arch}-{len(roster) + 1}", "name": rng.choice(names), "archetype": arch,
                     "epithet": None, "traits": [], "scars": [], "alive": True, "returned_once": False,
                     "recent_taunts": [], "ledger": _new_ledger()}
        self.log.append({"event": "offered", "round": round_no, "rival": rival["rival_id"],
                         "new": not rival["ledger"]["encounters"]})
        return rival

    # ------------------------------------------------------------------ a fight
    def pick_taunt(self, rival: dict, round_no: int, current_class: str) -> dict:
        """The most specific TRUE taunt, avoiding the ones used recently (seeded)."""
        cfg = rivals_cfg()
        true_ones = [t for t in cfg["taunts"] if _matches(t["when"], rival, current_class)]
        recent = rival["recent_taunts"]
        fresh = [t for t in true_ones if t["id"] not in recent] or true_ones
        top = max(t["priority"] for t in fresh)
        best = [t for t in fresh if t["priority"] == top]
        chosen = random.Random(f"{self.seed}-rivals-taunt-{round_no}-{rival['rival_id']}").choice(best)
        enc = rival["ledger"]["encounters"]
        last_class = classes()[enc[-1]["player_class"]].name if enc else ""
        text = chosen["text"].format(name=self.display_name(rival), n=len(enc) + 1, last_class=last_class)
        rival["recent_taunts"] = (recent + [chosen["id"]])[-cfg["recent_taunts_kept"]:]
        return {"id": chosen["id"], "text": text}

    def begin_fight(self, rival: dict, round_no: int, tier: int, current_class: str):
        """Make the rival join the profile (if new), pick its taunt, and build its fighter and policy.
        Returns (fighter, policy, intro) where intro is the event the screens show."""
        cfg = rivals_cfg()
        if all(r["rival_id"] != rival["rival_id"] for r in self.profile["rivals"]):
            self.profile["rivals"].append(rival)
        taunt = self.pick_taunt(rival, round_no, current_class)
        a = archetypes()[rival["archetype"]]
        ascendant = "ascendant" in rival["traits"]
        fighter = RivalFighter(rival_max_hp(rival["archetype"], round_no, tier, ascendant),
                               rival_id=rival["rival_id"], display=self.display_name(rival),
                               archetype=rival["archetype"], start_block=a["start_block"])
        if "obsessed" in rival["traits"]:
            st.add(fighter, "might", cfg["obsessed"]["might"])
        policy = RivalPolicy(random.Random(f"{self.seed}-rivals-fight-{round_no}-{rival['rival_id']}"),
                             rival["archetype"])
        intro = {**self.describe(rival), "taunt_id": taunt["id"], "taunt": taunt["text"], "hp": fighter.max_hp}
        self.log.append({"event": "fight", "round": round_no, "rival": rival["rival_id"], "taunt": taunt["id"]})
        return fighter, policy, intro

    def record(self, rival: dict, *, outcome: str, finisher: str | None, round_no: int, current_class: str,
               turns: int, player_hp_pct: float, rival_hp_pct: float) -> dict:
        """Write one meeting into the Ledger, then recompute traits, epithet and grudge."""
        cfg = rivals_cfg()
        led = rival["ledger"]
        won = outcome == OUTCOME_WON
        winner_pct = player_hp_pct if won else rival_hp_pct
        rec = {"run_id": self.run_index, "round_no": round_no, "outcome": outcome, "finisher": finisher,
               "player_class": current_class, "turns": turns,
               "player_hp_left_pct": round(player_hp_pct, 4), "rival_hp_left_pct": round(rival_hp_pct, 4),
               "close_call": winner_pct < cfg["close_call_pct"]}
        led["encounters"].append(rec)
        led["player_wins" if won else "rival_wins"] += 1
        led["last_seen_run"] = self.run_index
        self.faced.add(rival["rival_id"])
        if not won and "ascendant" not in rival["traits"]:
            rival["traits"].append("ascendant")             # it drove Red off: +10% HP and bragging taunts
        if len(led["encounters"]) >= cfg["obsessed"]["encounters"] and "obsessed" not in rival["traits"]:
            rival["traits"].append("obsessed")
        earned = [e for e in cfg["epithets"] if _matches(e["when"], rival, current_class)]
        if earned:
            rival["epithet"] = max(earned, key=lambda e: e["priority"])["text"]
        led["grudge"] = grudge_score(led, self.run_index)
        self.log.append({"event": "result", "round": round_no, "rival": rival["rival_id"], "outcome": outcome,
                         "finisher": finisher, "turns": turns})
        return rec

    # ------------------------------------------------------------------ saving
    def export(self) -> dict:
        """The updated profile, ready to save as JSON. This run counts as played (idempotent)."""
        out = copy.deepcopy(self.profile)
        out["runs_played"] = self.run_index + 1
        return out
