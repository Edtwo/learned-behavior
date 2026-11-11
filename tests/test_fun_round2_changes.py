"""Changes approved in design/FUN_REPORT.md round 1 (2026-11-07)."""
import random

from engine import statuses as st
from engine.combat import Fight, eye_level
from engine.content import cards
from engine.habits import IntelTracker, measure_all
from engine.memory import Memory
from engine.mnemos import FixedPolicy, ScriptedPolicy
from engine.run import Run
from tests.conftest import make_fight, play
from tests.test_memory_and_intel import HEAL_CARD, rec
from tests.test_run_loop import win_fight
from engine.content import mnemos_cfg


# B3: Exposed and Sapped capped at 4
def test_exposed_capped_at_four():
    f = make_fight(["weak_point"], intents=["gather"])
    for _ in range(3):
        play(f, "weak_point")
        f.end_turn(); f.end_turn()
    assert st.get(f.mnemos, "exposed") == 4


def test_unravel_spam_capped_at_four():
    f = make_fight(["hold_fast"], intents=["unravel"])
    for _ in range(5):
        f.end_turn()
    assert st.get(f.player, "exposed") == 4


# C1: each Kairos miss raises the confidence Mnemos needs
def _confident_memory():
    mem = Memory()
    for _ in range(10):
        mem.record({"intent_cat": "kairos", "hp_band": "high", "category": "defend"})
    return mem


def test_kairos_threshold_rises_after_misses():
    f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=500, policy=ScriptedPolicy(random.Random(1)),
                    memory=_confident_memory())
    f.start()
    f.kairos_misses = 5                       # threshold 0.55 + 0.5 = 1.05: can never fire
    f.end_turn(); f.end_turn()
    assert f.mnemos.intent["kind"] != "kairos"


def test_kairos_still_fires_with_no_misses():
    f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=500, policy=ScriptedPolicy(random.Random(1)),
                    memory=_confident_memory())
    f.start()
    f.end_turn(); f.end_turn()
    assert f.mnemos.intent["kind"] == "kairos"


# C2: Feint cooldown 3
def test_feint_cooldown_three():
    f = make_fight(["feint"], class_id="trickster", intents=["gather"])
    play(f, "feint")
    f.end_turn(); assert not f.can_play(0)
    f.end_turn(); assert not f.can_play(0)
    f.end_turn(); assert f.can_play(0)


# C4: The Eye
def test_eye_levels():
    assert [eye_level(c) for c in (0.0, 0.39, 0.4, 0.55, 0.74, 0.75, 1.0)] == [0, 0, 1, 2, 2, 3, 3]


def test_eye_in_public_state_tracks_confidence():
    f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=500, policy=FixedPolicy(["strike"]),
                    memory=_confident_memory())
    f.start()
    # No records match an 'attack' intent exactly, so the guess backs off to the HP band: 1.0 x 0.9 = 0.9
    assert abs(f.eye_confidence - 0.9) < 1e-9
    assert f.public_state()["mnemos"]["certainty"] == 3


# D3: Forget also resets Kairos's cooldown
def test_forget_blocks_kairos_for_three_turns():
    f = Fight.quick("trickster", ["forget", "hold_fast"], mnemos_hp=500,
                    policy=ScriptedPolicy(random.Random(1)), memory=_confident_memory())
    f.start()
    f.end_turn()                               # turn 2
    f.play(0)                                  # Forget on turn 2
    for _ in range(2):
        f.end_turn()                           # turns 3, 4: still on cooldown
        assert f.mnemos.intent["kind"] != "kairos"


# D4: relic rounds include a 15% rest
def test_relic_round_heals_fifteen_percent():
    r = Run("bastion", seed=8)
    for _ in range(2):
        win_fight(r)
        r.step({"type": "path", "choice": "forge"} if any(not c.upgraded for c in r.deck) else
               {"type": "path", "choice": "sanctum"})
        if r.phase == "forge":
            r.step(r.legal_actions()[0])
    r.fight.player.hp = 5          # low, so the post-fight rest (A-005) plus the 15% stay under the cap
    win_fight(r)
    assert r.phase == "relic"
    rested = int(r.max_hp * mnemos_cfg()["tiers"]["0"]["rest_heal"])
    assert r.hp == 5 + rested
    r.step({"type": "relic", "skip": True})
    assert r.hp == 5 + rested + int(r.max_hp * 0.15)           # 15% of max HP on top of the rest


# E1: lines shown only while currently true
def test_line_hidden_when_below_threshold_but_eye_stays():
    t = IntelTracker()
    heals = [rec(hp_pct=0.3, category="heal", cards=[HEAL_CARD], turn=i) for i in range(5)]
    t.update(heals, [], [])
    weaker = heals + [rec(hp_pct=0.3, category="attack", turn=10 + i) for i in range(3)]   # 5/8 = 62% < 70%
    out = t.update(weaker, [], [])
    assert "heal_low" not in [l["id"] for l in out["lines"]]
    assert "heal_low" in out["fading"] and out["eyes"] >= 1


# E2: opener = first card on turn 1
def test_opener_uses_first_card_only():
    card = lambda cid, tag="attack", typ="strike": {"id": cid, "tag": tag, "cost": 1, "type": typ}
    recs = [rec(fight=i, turn=1, cards=[card("hold_fast", "defend", "technique"), card("flicker")]) for i in range(4)]
    m = measure_all(recs, [])["opener_card"]
    assert m["params"]["card"] == cards()["hold_fast"].name and m["rate"] == 1.0


# E3: intent text explains statuses
def test_intent_text_explains_exposed():
    f = make_fight(["hold_fast"], intents=["unravel"])
    assert "+50% damage" in f.public_intent()["text"]
