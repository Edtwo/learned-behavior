"""Mnemos's memory (frequency predictor), Trickster hooks, and measured intel lines."""
from engine.content import cards
from engine.habits import IntelTracker, measure_all
from engine.memory import Memory


HEAL_CARD = {"id": "mend", "tag": "heal", "cost": 1, "type": "technique"}


def rec(**kw):
    base = {"fight": 0, "turn": 1, "intent_kind": "strike", "intent_cat": "attack", "intent_damage": 10,
            "hp_pct": 0.9, "hp_band": "high", "mnemos_exposed": False, "after_kairos_miss": False,
            "hp_lost_prev": 0, "cards": [], "category": "attack", "energy_left": 0,
            # draw pile (A-015): habits only count turns where the choice was possible; by default she held an
            # attack, a defend and a heal card on every turn
            "available": ["flicker", "hold_fast", "mend", "last_light", "rampart"]}
    base.update(kw)
    return base


def test_predict_needs_three_samples():
    m = Memory()
    m.record(rec(category="defend"))
    m.record(rec(category="defend"))
    assert m.predict("attack", "high").best is None
    m.record(rec(category="defend"))
    p = m.predict("attack", "high")
    assert p.best == "defend" and p.confidence == 1.0


def test_predict_backs_off_with_lower_confidence():
    m = Memory()
    for _ in range(4):
        m.record(rec(category="heal", intent_cat="attack", hp_band="low"))
    p = m.predict("kairos", "low")          # no kairos records -> uses HP band only (x0.9)
    assert p.best == "heal" and abs(p.confidence - 0.9) < 1e-9


def test_forget_erases_recent_records():
    m = Memory()
    for i in range(5):
        m.record(rec(turn=i))
    assert m.forget_recent(3) == 3
    assert [r["turn"] for r in m.records] == [0, 1]


def test_scale_next_is_used_once():
    m = Memory()
    m.scale_next(0.5)
    assert m.take_scale() == 0.5
    assert m.take_scale() == 1.0


def test_heal_low_habit_measured_from_data():
    records = [rec(hp_pct=0.3, category="heal", cards=[HEAL_CARD], turn=i) for i in range(4)]
    records.append(rec(hp_pct=0.3, category="attack", turn=9))
    m = measure_all(records, [])["heal_low"]
    assert m["n"] == 5 and abs(m["rate"] - 0.8) < 1e-9


def test_intel_unlocks_only_when_threshold_and_sample_met():
    t = IntelTracker()
    few = [rec(hp_pct=0.3, category="heal", cards=[HEAL_CARD], turn=i) for i in range(4)]     # n=4 < min 5
    assert "heal_low" not in [l["id"] for l in t.update(few, [], [])["lines"]]
    enough = few + [rec(hp_pct=0.3, category="heal", cards=[HEAL_CARD], turn=10)]
    out = t.update(enough, [], [])
    line = next(l for l in out["lines"] if l["id"] == "heal_low")
    assert "mend when you bleed" in line["text"] and line["rate"] == 1.0 and line["n"] == 5
    assert "heal_low" in out["new"] and out["eyes"] >= 1


def test_habit_eye_closes_when_pattern_breaks():
    t = IntelTracker()
    heals = [rec(hp_pct=0.3, category="heal", cards=[HEAL_CARD], turn=i) for i in range(5)]
    t.update(heals, [], [])
    broken = heals + [rec(hp_pct=0.3, category="attack", turn=10 + i) for i in range(15)]  # 25% < 35%
    out = t.update(broken, [], [])
    assert "heal_low" in out["lost"]
    assert any("eye in the dark closes" in s or "not who you were" in s for s in out["relearn"])


def test_accuracy_drop_triggers_relearning_line():
    t = IntelTracker()
    out = t.update([], [], [0.8, 0.7, 0.75, 0.4, 0.45])
    assert "Your scent has changed. The Wolf is learning you again." in out["relearn"]


def test_favorite_card_line_uses_card_name():
    records = [rec(turn=i, cards=[{"id": "flicker", "tag": "attack", "cost": 1, "type": "strike"}]) for i in range(10)]
    t = IntelTracker()
    out = t.update(records, [], [])
    assert any(l["text"] == f"The Wolf knows your {cards()['flicker'].name} by heart." for l in out["lines"])


def test_sanctum_retreat_from_path_log():
    paths = [{"choice": "sanctum", "hp_pct": 0.3}] * 3
    m = measure_all([], paths)["sanctum_retreat"]
    assert m["rate"] == 1.0 and m["n"] == 3


def test_no_intel_without_data():
    out = IntelTracker().update([], [], [])
    assert out["lines"] == [] and out["eyes"] == 0
