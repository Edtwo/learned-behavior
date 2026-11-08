"""Venom X: lose X HP at turn start (ignores Block), then X decreases by 1."""
from engine import statuses as st
from tests.conftest import make_fight


def test_blight_venom_ticks_down_each_player_turn():
    f = make_fight(["hold_fast"], intents=["blight", "gather", "gather", "gather", "gather", "gather"])
    f.end_turn()                            # Blight: Venom 4 on player
    assert f.player.hp == f.player.max_hp - 4
    assert st.get(f.player, "venom") == 3
    f.end_turn(); assert f.player.hp == f.player.max_hp - 4 - 3
    f.end_turn(); assert f.player.hp == f.player.max_hp - 4 - 3 - 2
    f.end_turn(); assert f.player.hp == f.player.max_hp - 10
    assert not st.has(f.player, "venom")
    f.end_turn(); assert f.player.hp == f.player.max_hp - 10


def test_venom_ignores_block():
    f = make_fight(["hold_fast"], intents=["blight", "gather"])
    f.end_turn()
    # player's block was reset to 0 then venom hit; give block and check next tick still lands
    f.player.block = 50
    f.end_turn()
    assert f.player.hp == f.player.max_hp - 4 - 3


def test_venom_on_mnemos_ticks_at_its_turn_start():
    f = make_fight(["hold_fast"], intents=["gather"])
    st.add(f.mnemos, "venom", 5)
    f.mnemos.block = 99
    f.end_turn()
    assert f.mnemos.hp == 100 - 5
    assert st.get(f.mnemos, "venom") == 4


def test_venom_can_kill():
    f = make_fight(["hold_fast"], intents=["blight", "gather"], hp=4)   # Venom 4 ticks for exactly 4
    f.end_turn()
    assert f.over and f.result == "loss"


def test_venom_can_win_the_fight():
    f = make_fight(["hold_fast"], intents=["gather"], mnemos_hp=3)
    st.add(f.mnemos, "venom", 3)
    f.end_turn()
    assert f.over and f.result == "win"
