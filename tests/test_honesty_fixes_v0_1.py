"""Honesty fixes G1-G4 before v0.1 (design/FUN_REPORT.md section R3.4, approved 2026-11-08)."""
from engine.habits import IntelTracker
from engine.run import Run
from sim.play_cli import render_event, render_fight
from tests.conftest import make_fight, play, to_hand
from tests.test_memory_and_intel import rec


# G1: the shown intent damage is the damage that lands, including enrage
def test_enraged_intent_shows_true_damage():
    f = make_fight(["hold_fast"], intents=["ward"] * 14 + ["strike"], mnemos_hp=10_000)
    for _ in range(14):
        f.end_turn()
    assert f.turn == 15
    shown = f.public_intent()["damage_now"]
    hp = f.player.hp
    f.end_turn()
    assert hp - f.player.hp == shown == 7 + 2


def test_no_enrage_label_before_turn_15():
    f = make_fight(["hold_fast"], intents=["strike"])
    assert "Enraged" not in f.public_intent()["text"]


# G2 / G3: CLI wording
def test_cli_says_nothing_played_yet():
    r = Run("bastion", seed=1)
    text = render_fight(r.public_state())
    assert "nothing played yet" in text
    assert "Pounce: allowed from next turn" in text or "Pounce: not allowed for" in text
    r.step({"type": "play", "slot": to_hand(r.fight, r.fight.player.slots[0].card.id)})   # A-015: put it in hand
    assert "This turn counts as: ATTACK" in render_fight(r.public_state())


# G4: when a shown habit shapes Mnemos's choice, the game says so
def test_prepared_event_names_the_shown_habit():
    t = IntelTracker()
    t.update([rec(turn=i, category="attack") for i in range(10)], [], [])     # unlocks "always_attack"
    from engine.combat import Fight
    import random
    from engine.mnemos import ScriptedPolicy
    f = Fight.quick("bastion", ["flicker"], mnemos_hp=500, policy=ScriptedPolicy(random.Random(0)),
                    habits=t.active_habits())
    f.start()
    ev = [e for e in f.events if e["type"] == "prepared"]
    assert ev and "You only know how to bite back." in ev[0]["habits"]
    assert "The Wolf remembers" in render_event(ev[0])


def test_no_prepared_event_without_habits():
    f = make_fight(["flicker"])
    assert not [e for e in f.events if e["type"] == "prepared"]
