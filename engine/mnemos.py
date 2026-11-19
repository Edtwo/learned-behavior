"""Mnemos's intents and its SCRIPTED policy (Checkpoint 1).

A *policy* is just "the thing that picks Mnemos's action". In CP1 it's hand-written rules plus
seeded randomness. In CP2 a neural network trained with MaskablePPO replaces ScriptedPolicy,
using the same `choose_intent(fight)` interface.
"""
from __future__ import annotations

import random

from engine import statuses as st
from engine.content import TAGS, intel_cfg, mnemos_cfg
from engine.memory import hp_band

ATTACK_KINDS = ("strike", "crush", "barrage", "guarded", "drain")


def mnemos_max_hp(round_no: int, tier: int) -> int:
    cfg = mnemos_cfg()
    base = cfg["base_hp"] + cfg["hp_per_round"] * (round_no - 1)
    return int(round(base * cfg["tiers"][str(tier)]["hp_mult"]))


def make_intent(kind: str, fight, *, prediction: str | None = None, confidence: float = 0.0) -> dict:
    """Build an intent dict with numbers scaled for the current round and tier."""
    cfg = mnemos_cfg()["intents"][kind]
    mult = mnemos_cfg()["tiers"][str(fight.tier)]["dmg_mult"]
    # A-034: in act mode the night makes the Wolf hit harder (1.0 everywhere else, so older seeds are unchanged)
    mult *= getattr(fight.mnemos, "night_dmg_mult", 1.0)
    round_bonus = (fight.round_no - 1) // 2
    it = {"kind": kind, "name": cfg["name"], "cat": cfg["cat"]}
    if "damage" in cfg:
        hits = cfg.get("hits", 1)
        bonus = round_bonus if hits == 1 else (fight.round_no - 1) // 4
        it["damage"] = int(cfg["damage"] * mult) + bonus
        it["hits"] = hits
    # CP4 anti-stall: intents with "repeat_mult" (Bristle, Foul Bite) get weaker for each use RIGHT AFTER
    # the same intent (14 -> 7 -> 3 Block; Poison 4 -> 2 -> 1), so spamming one move stops paying.
    fade = 1.0
    if "repeat_mult" in cfg:
        repeats = 0
        for prev in reversed(fight.mnemos.intent_history):
            if prev != kind:
                break
            repeats += 1
        fade = cfg["repeat_mult"] ** repeats
    if "block" in cfg:
        it["block"] = int(cfg["block"] * fade)   # GDD 6.1: only attacks scale with round/tier
    if "might" in cfg:
        it["might"] = cfg["might"]
    if "apply" in cfg:
        it["apply"] = {name: int(amt * fade) for name, amt in cfg["apply"].items()}
    if kind == "kairos":
        it["prediction"] = prediction
        it["confidence"] = round(confidence, 4)
    if kind == "recall":
        _fill_recall(it, fight, mult)
    return it


def _fill_recall(it: dict, fight, mult: float) -> None:
    """Recall: Mnemos uses the player's most-played card this fight against them."""
    slots = [s for s in fight.player.slots if s.plays > 0]
    if not slots:
        it.update({"cat": "attack", "damage": int(10 * mult), "hits": 1, "recall_card": "nothing"})
        return
    s = max(slots, key=lambda s: s.plays)   # ties -> earliest slot
    card, stats = s.card, s.stats
    it["recall_card"] = stats.name
    dmg = sum(e.get("amount", 0) for e in stats.effects if e["op"] == "damage")
    if any(e["op"] == "damage_equal_block" for e in stats.effects):
        dmg += 8
    block = sum(e["amount"] for e in stats.effects if e["op"] == "block")
    heal = sum(e["amount"] for e in stats.effects if e["op"] == "heal")
    applies = {e["status"]: e["amount"] for e in stats.effects if e["op"] == "apply"}
    if card.tag == "attack":
        it.update({"cat": "attack", "damage": max(1, int(dmg * mult)), "hits": 1})
    elif card.tag == "defend":
        it.update({"cat": "defend", "block": block})
    elif card.tag == "heal":
        it.update({"cat": "buff", "heal": heal // 2})
    elif applies:
        it.update({"cat": "debuff", "apply": applies})
    else:
        it.update({"cat": "buff", "might": 2})


class FixedPolicy:
    """Plays a fixed list of intents in order (looping). Used in tests to control Mnemos exactly.

    Entries are intent kinds ("strike") or ("kairos", "defend") tuples for a Kairos with a set prediction.
    """

    def __init__(self, sequence):
        self.sequence = list(sequence)
        self.i = 0

    def choose_intent(self, fight) -> dict:
        fight.memory.take_scale()
        entry = self.sequence[self.i % len(self.sequence)]
        self.i += 1
        if isinstance(entry, tuple):
            return make_intent(entry[0], fight, prediction=entry[1], confidence=1.0)
        return make_intent(entry, fight)


class ScriptedPolicy:
    """Hand-written Mnemos for CP1 (design/GDD.md section 6.5).

    1. Kairos if it's ready, it's turn 3+, and Mnemos is confident enough (>= 0.55).
    2. Otherwise a seeded weighted random pick from the intent pool, with a few anti-repeat rules.
    3. Unlocked habits (intel lines) shift the weights and Kairos guesses: "It has come prepared."
    """

    def __init__(self, rng: random.Random):
        self.rng = rng

    def choose_intent(self, fight) -> dict:
        m = fight.mnemos
        cfg = mnemos_cfg()
        kcfg = cfg["kairos"]
        scale = fight.memory.take_scale()   # Obscure hook (always consumed, even if Kairos isn't ready)
        used: list[dict] = []
        weight_mult, bias = habit_counters(fight, used)
        # G4: tell the player which shown intel lines shaped this turn's choice ("It has come prepared")
        if hasattr(fight, "prepared_habits"):
            fight.prepared_habits = [habit_line_text(h) for h in used]

        # 1. Kairos?
        cooldown = kcfg["cooldown_phase2"] if m.phase == 2 else kcfg["cooldown"]
        if fight.turn >= kcfg["min_turn"] and fight.turn - m.last_kairos_turn >= cooldown:
            pred = fight.predict_next("kairos")
            if pred.samples:
                scores = {t: pred.probs[t] + bias.get(t, 0.0) + bias.get("all", 0.0) for t in TAGS}
                best = max(TAGS, key=lambda t: scores[t])
                conf = min(1.0, scores[best]) * scale
                # Each miss this fight makes Mnemos more cautious (a hand-written preview of what
                # the CP4 network must LEARN: when not to gamble).
                threshold = kcfg["confidence_threshold"] + kcfg.get("threshold_per_miss", 0.0) * fight.kairos_misses
                if conf >= threshold:
                    # FUN_REPORT F3: Mnemos is SURE enough to gamble, but its guess is SAMPLED from what it
                    # believes (70% "attack" -> guesses attack ~70% of the time), not always the top pick.
                    # That keeps it beatable by a player who is only mostly predictable.
                    if kcfg.get("sample_guess", False):
                        cats = [t for t in TAGS if scores[t] > 0]
                        guess = self.rng.choices(cats, weights=[scores[t] for t in cats])[0]
                    else:
                        guess = best
                    return make_intent("kairos", fight, prediction=guess, confidence=conf)

        # 2. Weighted pick
        w = {k: v for k, v in cfg["scripted_weights"].items() if k != "recall_phase2"}
        hist = m.intent_history
        if hist and hist[-1] == "crush":
            w["crush"] = 0
        if len(hist) >= 2 and hist[-1] == hist[-2] and hist[-1] in ATTACK_KINDS:
            w[hist[-1]] = 0
        if "gather" in hist[-2:]:
            w["gather"] = 0
        if m.phase == 2:
            # Recall gets exactly its GDD share (15%); the other intents shrink proportionally.
            share = cfg["scripted_weights"]["recall_phase2"] / 100
            w["recall"] = sum(w.values()) * share / (1 - share)
        for k, f in weight_mult.items():
            if k in w:
                w[k] *= f
        kinds = sorted(k for k in w if w[k] > 0)
        kind = self.rng.choices(kinds, weights=[w[k] for k in kinds])[0]
        return make_intent(kind, fight)


def habit_line_text(h: dict) -> str:
    """The intel line text for a habit dict like {"id": "favorite_card", "card": "Flicker", ...}."""
    defs = {d["id"]: d for d in intel_cfg()["habits"]}
    tmpl = defs[h["id"]]["text"]
    try:
        return tmpl.format(**h)
    except KeyError:
        return tmpl


def habit_counters(fight, used: list | None = None) -> tuple[dict, dict]:
    """How each unlocked habit changes Mnemos's choices this turn (GDD section 7, 'Scripted counter').

    Returns (weight multipliers per intent kind, Kairos confidence bonus per predicted category).
    If `used` is a list, every habit that actually changed something this turn is appended to it.
    """
    mult: dict[str, float] = {}
    bias: dict[str, float] = {}
    if not fight.habits:
        return mult, bias
    p, m = fight.player, fight.mnemos
    log = fight.turn_log

    def mul(kind, f):
        mult[kind] = mult.get(kind, 1.0) * f

    def add(cat, b):
        bias[cat] = bias.get(cat, 0.0) + b

    for h in fight.habits:
        before = (dict(mult), dict(bias))
        _apply_one_counter(h, fight, p, m, log, mul, add)
        if used is not None and (mult, bias) != before:
            used.append(h)
    return mult, bias


def _apply_one_counter(h, fight, p, m, log, mul, add) -> None:
    hid = h["id"]
    if True:  # (kept as one block so each habit's counter reads like the GDD table)
        if hid == "heal_low" and p.hp_pct < 0.4:
            add("heal", 0.2); mul("blight", 2)
        elif hid == "block_big_attack":
            mul("unravel", 2); mul("blight", 2); add("defend", 0.15)
        elif hid == "strike_first" and fight.turn == 1:
            mul("ward", 4); mul("guarded", 4)
        elif hid == "favorite_card":
            mul("recall", 2); add(h.get("tag", "attack"), 0.1)
        elif hid == "opener_card" and fight.turn == 1:
            tag = h.get("tag", "attack")
            for k in {"attack": ("ward", "guarded"), "defend": ("unravel", "gather"),
                      "heal": ("crush",), "setup": ("crush",)}[tag]:
                mul(k, 4)
        elif hid == "attack_into_ward":
            mul("ward", 0.5); mul("guarded", 2); add("attack", 0.15)
        elif hid == "setup_before_burst" and log and log[-1]["category"] == "setup":
            mul("crush", 2); add("setup", 0.15)
        elif hid == "rituals_early" and fight.turn <= 2:
            mul("crush", 4)
        elif hid == "hide_from_kairos":
            add("defend", 0.25)
        elif hid == "pounce_exposed" and st.has(m, "exposed"):
            mul("ward", 3); add("attack", 0.2)
        elif hid == "turtle_after_hit" and p.hp_lost_last_enemy_turn >= 15:
            mul("unravel", 3); mul("blight", 3); add("defend", 0.2)
        elif hid == "card_pair":
            add(h.get("tag", "attack"), 0.1)
        elif hid == "cornered_attack" and p.hp_pct < 0.3:
            add("attack", 0.25)
        elif hid == "charge_after_miss" and fight.last_kairos_missed:
            mul("ward", 4)
        elif hid == "rhythm" and len(log) >= 2:
            add(log[-2]["category"], 0.15)
        elif hid == "unspent_energy":
            mul("crush", 2)
        elif hid == "sanctum_retreat":
            mul("blight", 2); mul("drain", 2)
        elif hid == "skip_drafts":
            add("all", 0.05)
        elif hid == "always_attack":
            add("attack", 0.15); mul("ward", 2)
