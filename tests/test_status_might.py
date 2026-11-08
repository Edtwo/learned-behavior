"""Might X: +X damage on attacks, permanent for the fight."""
from engine import statuses as st
from tests.conftest import make_fight, play


def test_kindled_will_adds_might_to_attacks():
    f = make_fight(["kindled_will", "flicker"], intents=["gather"])
    play(f, "kindled_will")
    play(f, "flicker")
    assert f.mnemos.hp == 100 - 8


def test_might_is_permanent():
    f = make_fight(["kindled_will", "flicker"], intents=["gather"])
    play(f, "kindled_will")
    for _ in range(5):
        f.end_turn()
    assert st.get(f.player, "might") == 2


def test_might_applies_to_every_hit():
    f = make_fight(["kindled_will", "echoing_blow"], intents=["gather"])
    play(f, "kindled_will")                 # 2 energy
    play(f, "echoing_blow")                 # 4 + 2
    assert f.mnemos.hp == 100 - 6


def test_mnemos_gather_buffs_its_attacks():
    f = make_fight(["flicker"], intents=["gather", "barrage"])
    f.end_turn()
    assert st.get(f.mnemos, "might") == 2
    f.end_turn()
    assert f.player.hp == f.player.max_hp - 3 * (3 + 2)


def test_upgraded_kindled_will_gives_three():
    f = make_fight(["kindled_will"], intents=["gather"], upgraded=("kindled_will",))
    play(f, "kindled_will")
    assert st.get(f.player, "might") == 3
