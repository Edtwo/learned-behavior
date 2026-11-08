"""Energy, cooldowns, Echo, Consume and Ritual rules."""
import pytest

from tests.conftest import make_fight, play, slot_of


def test_energy_starts_at_three():
    f = make_fight(["flicker"])
    assert f.player.energy == 3


def test_playing_a_card_spends_its_cost():
    f = make_fight(["sharp_recall"])
    play(f, "sharp_recall")
    assert f.player.energy == 1


def test_unspent_energy_is_lost():
    f = make_fight(["flicker"])
    f.end_turn()
    assert f.player.energy == 3   # refilled to 3, not 3 + leftover


def test_cannot_play_without_enough_energy():
    f = make_fight(["sharp_recall", "rampart"])
    play(f, "sharp_recall")             # 3 -> 1
    assert not f.can_play(slot_of(f, "rampart"))
    with pytest.raises(ValueError):
        play(f, "rampart")


def test_illegal_cards_are_not_in_legal_actions():
    f = make_fight(["sharp_recall", "rampart"])
    play(f, "sharp_recall")
    slots = [a["slot"] for a in f.legal_actions() if a["type"] == "play"]
    assert slot_of(f, "rampart") not in slots
    assert {"type": "end_turn"} in f.legal_actions()


def test_cooldown_1_means_once_per_turn():
    f = make_fight(["flicker"])
    play(f, "flicker")
    assert not f.can_play(0)
    f.end_turn()
    assert f.can_play(0)


def test_cooldown_3_skips_two_turns():
    f = make_fight(["mend"], hp=50)
    play(f, "mend")
    f.end_turn()
    assert not f.can_play(0)
    f.end_turn()
    assert not f.can_play(0)
    f.end_turn()
    assert f.can_play(0)


def test_upgrade_can_change_cooldown():
    f = make_fight(["steady_breath"], upgraded=("steady_breath",))
    play(f, "steady_breath")
    f.end_turn()
    assert not f.can_play(0)
    f.end_turn()
    assert f.can_play(0)


def test_echo_can_be_played_repeatedly_in_one_turn():
    f = make_fight(["echoing_blow"])
    for _ in range(3):
        play(f, "echoing_blow")
    assert f.player.energy == 0
    assert f.mnemos.hp == 100 - 12


def test_consume_card_is_gone_for_the_fight():
    f = make_fight(["last_light"], hp=40)
    play(f, "last_light")
    for _ in range(4):
        f.end_turn()
        assert not f.can_play(0)


def test_ritual_can_only_be_played_once_per_fight():
    f = make_fight(["kindled_will"])
    play(f, "kindled_will")
    f.end_turn()
    f.end_turn()
    assert not f.can_play(0)


def test_steady_breath_gives_energy():
    f = make_fight(["steady_breath"])
    play(f, "steady_breath")
    assert f.player.energy == 4
