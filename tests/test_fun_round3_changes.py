import pytest
"""Changes approved in design/FUN_REPORT.md round 2, section R2.4 (F1-F8, 2026-11-08)."""
import random
from collections import Counter

from engine import statuses as st
from engine.combat import Fight
from engine.content import classes
from engine.habits import IntelTracker, measure_all
from engine.memory import Memory
from engine.mnemos import FixedPolicy, ScriptedPolicy
from tests.conftest import make_fight, play
from tests.test_memory_and_intel import HEAL_CARD, rec


# F1: class HP
def test_class_hp_90_80_84():
    assert {c: classes()[c].hp for c in classes()} == {"bastion": 90, "hexweaver": 72, "trickster": 80}   # decision A-003; A-036 (Stray 90); A-054 Classes v2: Witch 72, Huntsman 80


# F2: enrage from turn 15
def test_enrage_starts_on_turn_15():
    f = make_fight(["hold_fast"], intents=["ward"], mnemos_hp=500)
    for _ in range(13):
        f.end_turn()                       # Mnemos has acted on turns 1..13
    assert not st.has(f.mnemos, "might")
    f.end_turn()                           # turn 14
    assert not st.has(f.mnemos, "might")
    f.end_turn()                           # turn 15: enrage
    assert st.get(f.mnemos, "might") == 2
    f.end_turn()                           # turn 16
    assert st.get(f.mnemos, "might") == 4


def test_enrage_ends_turtle_stalls():
    f = make_fight(["rampart", "hold_fast"], intents=["strike"], mnemos_hp=500)
    for _ in range(50):
        if f.over:
            break
        play(f, "rampart"); play(f, "hold_fast")
        f.end_turn()
    assert f.result == "loss"              # pure blocking can no longer survive forever


# F3: Kairos guess is sampled from beliefs
@pytest.mark.usefixtures("old_scripted_threshold")
def test_kairos_guess_is_sampled_not_always_top():
    guesses = Counter()
    for seed in range(200):
        mem = Memory()
        for cat in ["attack"] * 7 + ["defend"] * 3:          # belief: attack 70%, defend 30%
            mem.record({"intent_cat": "kairos", "hp_band": "high", "category": cat})
        f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=500,
                        policy=ScriptedPolicy(random.Random(seed)), memory=mem)
        f.start(); f.end_turn(); f.end_turn()
        if f.mnemos.intent["kind"] == "kairos":
            guesses[f.mnemos.intent["prediction"]] += 1
    total = sum(guesses.values())
    assert total > 150
    assert 0.55 < guesses["attack"] / total < 0.85          # about 70%, not 100%
    assert guesses["defend"] > 0


# F4: heal habit counts any heal card; new 'always attack' line
def test_heal_low_counts_mend_plus_attacks():
    atk = {"id": "flicker", "tag": "attack", "cost": 1, "type": "strike"}
    recs = [rec(hp_pct=0.3, category="attack", cards=[HEAL_CARD, atk, atk], turn=i) for i in range(5)]
    assert measure_all(recs, [])["heal_low"]["rate"] == 1.0


def test_always_attack_line():
    recs = [rec(turn=i, category="attack") for i in range(10)]
    out = IntelTracker().update(recs, [], [])
    assert "always_attack" in [l["id"] for l in out["lines"]]
    assert "You only know how to bite back." in [l["text"] for l in out["lines"]]


# F5/F6: what the player can see
def test_turn_counts_as_updates_live():
    f = make_fight(["flicker", "rampart"], intents=["gather"])
    assert f.public_state()["turn_counts_as"] == "defend"     # empty turn = defend
    play(f, "flicker")
    assert f.public_state()["turn_counts_as"] == "attack"
    play(f, "rampart")
    assert f.public_state()["turn_counts_as"] == "defend"


def test_kairos_ready_in_counts_down():
    f = make_fight(["hold_fast"], intents=[("kairos", "attack"), "gather", "gather", "gather"], mnemos_hp=500)
    # FixedPolicy forced Kairos on turn 1, so with cooldown 3 the next is allowed on turn 4
    assert f.public_state()["mnemos"]["kairos_ready_in"] == 2
    f.end_turn()
    assert f.public_state()["mnemos"]["kairos_ready_in"] == 1
    f.end_turn()
    assert f.public_state()["mnemos"]["kairos_ready_in"] == 0


def test_certainty_key_replaces_eye():
    f = make_fight(["hold_fast"])
    m = f.public_state()["mnemos"]
    assert "certainty" in m and "eye" not in m


# F7: honest card text
def test_forget_and_obscure_text_match_behaviour():
    from engine.content import cards
    assert "next 2 turns" in cards()["forget"].base.text
    assert "too unsure" in cards()["obscure"].base.text
