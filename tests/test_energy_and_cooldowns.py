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


def test_played_card_leaves_the_hand_and_is_back_next_turn():
    # draw pile (A-015): replaces "cooldown 1 means once per turn". A played card goes to the discard pile; in a
    # one-card deck it is redrawn next turn.
    f = make_fight(["flicker"])
    play(f, "flicker")
    assert not f.can_play(0) and 0 in f.player.discard
    f.end_turn()
    assert f.can_play(0)


def test_with_a_bigger_deck_a_played_card_waits_for_the_reshuffle():
    # draw pile (A-015): replaces the cooldown tests. 6 cards, hand of 5: a card played this turn is in the discard
    # pile and cannot come back until the draw pile runs out (then the discard is reshuffled in).
    f = make_fight(["flicker", "hold_fast", "rampart", "mend", "seep", "hex_bolt"], hp=50)
    played = f.player.hand[0]
    f.play(played)
    assert played in f.player.discard and played not in f.player.hand
    left_in_pile = list(f.player.draw_pile)
    assert len(left_in_pile) == 1                                # 6 cards - 5 dealt
    f.end_turn()
    assert len(f.player.hand) == 5
    assert left_in_pile[0] in f.player.hand                      # the last card of the pile comes first, then a reshuffle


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
    assert f.player.energy == 3 - 1 + 1   # costs 1 (A-018), gains 1
