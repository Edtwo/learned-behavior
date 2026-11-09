"""Phase change ('The Third Eye Opens') and the Recall intent."""
import random

from engine import statuses as st
from engine.combat import Fight
from engine.content import cards
from engine.mnemos import FixedPolicy, ScriptedPolicy, make_intent
from tests.conftest import make_fight, play


def test_phase_change_below_half_hp():
    f = make_fight(["sharp_recall", "weak_point"], intents=["gather"], mnemos_hp=30)
    play(f, "weak_point")
    play(f, "sharp_recall")      # 18 damage -> 12/30 = 40%
    assert f.mnemos.phase == 2
    assert not st.has(f.mnemos, "exposed")
    assert st.get(f.mnemos, "might") == 1
    assert any(e["type"] == "phase_change" for e in f.events)


def test_phase_change_happens_once():
    f = make_fight(["flicker", "echoing_blow"], intents=["gather"], mnemos_hp=40)
    play(f, "flicker"); play(f, "echoing_blow"); play(f, "echoing_blow")   # 14 -> 26/40
    play_count = sum(1 for e in f.events if e["type"] == "phase_change")
    f.end_turn()
    play(f, "flicker")
    assert play_count + sum(1 for e in f.events if e["type"] == "phase_change") <= 1


def test_tier3_phase_change_at_sixty_percent():
    f = make_fight(["sharp_recall"], intents=["gather"], mnemos_hp=40, tier=3)
    play(f, "sharp_recall")      # 12 -> 28/40 = 70%: not yet
    assert f.mnemos.phase == 1
    f.end_turn()
    play(f, "sharp_recall")      # 16/40 = 40%
    assert f.mnemos.phase == 2


def test_recall_uses_most_played_card():
    f = make_fight(["flicker", "hold_fast"], intents=["gather"])
    for _ in range(2):
        play(f, "flicker")
        f.end_turn()
    it = make_intent("recall", f)
    assert it["recall_card"] == cards()["flicker"].name and it["damage"] == 6 and it["cat"] == "attack"


def test_recall_of_block_card_gives_mnemos_block():
    f = make_fight(["rampart"], intents=["gather", "recall"])
    play(f, "rampart")
    f.end_turn()                 # now Recall is chosen with Rampart as most played
    assert f.mnemos.intent["recall_card"] == cards()["rampart"].name
    f.end_turn()
    assert f.mnemos.block == 12


def test_recall_only_in_phase_two_for_scripted_policy():
    f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=500, policy=ScriptedPolicy(random.Random(0)))
    f.start()
    seen = set()
    for _ in range(40):
        if f.over:
            break
        seen.add(f.mnemos.intent["kind"])
        f.end_turn()
    assert "recall" not in seen


def test_scripted_policy_is_deterministic():
    def run(seed):
        f = Fight.quick("bastion", None, mnemos_hp=500, policy=ScriptedPolicy(random.Random(seed)))
        f.start()
        out = []
        for _ in range(15):
            if f.over:
                break
            out.append(f.mnemos.intent["kind"])
            f.end_turn()
        return out
    assert run(7) == run(7)
    assert run(7) != run(8)


def test_scripted_never_crushes_twice_in_a_row():
    f = Fight.quick("bastion", ["hold_fast"], hp=10_000, mnemos_hp=500, policy=ScriptedPolicy(random.Random(5)))
    f.player.max_hp = 10_000
    f.start()
    kinds = []
    for _ in range(45):
        if f.over:
            break
        kinds.append(f.mnemos.intent["kind"])
        f.end_turn()
    assert all(not (a == b == "crush") for a, b in zip(kinds, kinds[1:]))
