"""Sapped: deals 25% less damage for 2 turns."""
from engine import statuses as st
from tests.conftest import make_fight, play


def test_sapped_mnemos_hits_softer_for_two_of_its_turns():
    f = make_fight(["dull_the_blade"], intents=["strike", "strike", "strike"])
    play(f, "dull_the_blade")              # Sapped 2 on Mnemos, 3 Block
    f.end_turn()
    assert f.player.hp == f.player.max_hp - (5 - 3)      # int(7 * 0.75) = 5
    hp = f.player.hp
    f.end_turn(); assert f.player.hp == hp - 5; hp = f.player.hp
    f.end_turn(); assert f.player.hp == hp - 7


def test_sapped_player_from_drain_lasts_two_player_turns():
    f = make_fight(["flicker"], intents=["drain", "gather", "gather", "gather"])
    f.end_turn()                            # Drain: 6 damage + Sapped 2
    assert st.get(f.player, "sapped") == 2
    play(f, "flicker"); assert f.mnemos.hp == 100 - 4     # int(6 * 0.75)
    f.end_turn()
    play(f, "flicker"); assert f.mnemos.hp == 100 - 8
    f.end_turn()
    play(f, "flicker"); assert f.mnemos.hp == 100 - 14


def test_sapped_and_exposed_combine():
    f = make_fight(["weak_point", "flicker"], intents=["gather"])
    st.add(f.player, "sapped", 1)
    play(f, "weak_point")
    play(f, "flicker")
    assert f.mnemos.hp == 100 - int(6 * 0.75 * 1.5)
