"""Exposed: takes 50% more damage for 2 turns."""
from engine import statuses as st
from engine.state import Combatant
from tests.conftest import make_fight, play


def test_exposed_applies_this_turn():
    f = make_fight(["weak_point", "flicker"], intents=["gather"])
    play(f, "weak_point")
    play(f, "flicker")
    assert f.mnemos.hp == 100 - 9          # 6 x 1.5


def test_player_applied_exposed_lasts_two_attacking_turns():
    f = make_fight(["weak_point", "flicker"], intents=["gather"])
    play(f, "weak_point")
    play(f, "flicker")                      # attack this turn -> uses 1
    f.end_turn()
    assert st.get(f.mnemos, "exposed") == 1
    play(f, "flicker")
    assert f.mnemos.hp == 100 - 9 - 9
    f.end_turn()
    assert not st.has(f.mnemos, "exposed")
    play(f, "flicker")
    assert f.mnemos.hp == 100 - 9 - 9 - 6


def test_exposed_not_used_up_on_turns_without_attacks():
    f = make_fight(["weak_point", "flicker"], intents=["gather"])
    play(f, "weak_point")
    f.end_turn()                            # no attack: Exposed waits
    f.end_turn()
    assert st.get(f.mnemos, "exposed") == 2


def test_mnemos_applied_exposed_covers_two_of_its_attacks():
    f = make_fight(["flicker"], intents=["unravel", "strike", "strike", "strike"])
    f.end_turn()                            # Unravel: Exposed 2 (fresh, doesn't tick this turn)
    assert st.get(f.player, "exposed") == 2
    hp = f.player.hp
    f.end_turn(); assert f.player.hp == hp - 10; hp = f.player.hp   # int(7 * 1.5)
    f.end_turn(); assert f.player.hp == hp - 10; hp = f.player.hp
    f.end_turn(); assert f.player.hp == hp - 7


def test_exposed_and_staggered_add_not_multiply():
    a, d = Combatant("a", 50), Combatant("d", 50)
    st.add(d, "exposed", 1)
    st.add(d, "staggered", 1)
    assert st.attack_damage(10, a, d) == 20    # 10 x (1 + 0.5 + 0.5), not 22


def test_exposed_durations_stack():
    f = make_fight(["weak_point"], intents=["gather"])
    play(f, "weak_point")
    f.end_turn(); f.end_turn()
    play(f, "weak_point")
    assert st.get(f.mnemos, "exposed") == 4
