"""Hexweaver cards and its passive, Lingering Hex (+1 to every status it applies)."""
from engine import statuses as st
from tests.conftest import make_fight, play


def hex_fight(deck, **kw):
    kw.setdefault("intents", ["gather"])
    return make_fight(deck, class_id="hexweaver", **kw)


def test_hexweaver_hp_and_starting_deck():
    from engine.run import Run
    r = Run("hexweaver", seed=0)
    assert r.max_hp == 80
    assert [c.card_id for c in r.deck] == ["flicker", "hold_fast", "seep", "hex_bolt", "echoing_blow", "flicker", "hold_fast"]   # A-015: 7 cards


def test_seep_applies_venom_plus_passive():
    f = hex_fight(["seep"])
    play(f, "seep")
    assert st.get(f.mnemos, "venom") == 4          # 3 + Lingering Hex


def test_passive_extends_timed_statuses():
    f = hex_fight(["weak_point"])
    play(f, "weak_point")
    assert st.get(f.mnemos, "exposed") == 3


def test_passive_does_not_apply_to_bastion():
    f = make_fight(["weak_point"], intents=["gather"], class_id="bastion")
    play(f, "weak_point")
    assert st.get(f.mnemos, "exposed") == 2


def test_hex_bolt_bonus_when_mnemos_has_a_status():
    f = hex_fight(["hex_bolt", "seep"])
    play(f, "hex_bolt")
    assert f.mnemos.hp == 95
    f.end_turn()
    play(f, "seep")
    play(f, "hex_bolt")
    assert f.mnemos.hp == 95 - 8


def test_wither_hex():
    f = hex_fight(["wither_hex"], upgraded=("wither_hex",))
    play(f, "wither_hex")
    assert st.get(f.mnemos, "sapped") == 4         # 3 + passive


def test_festering_mark():
    f = hex_fight(["festering_mark"])
    play(f, "festering_mark")
    assert st.get(f.mnemos, "exposed") == 2 and st.get(f.mnemos, "venom") == 3


def test_bloom_of_rot_doubles_venom():
    f = hex_fight(["seep", "bloom_of_rot"])
    play(f, "seep")
    play(f, "bloom_of_rot")
    assert st.get(f.mnemos, "venom") == 8


def test_bloom_of_rot_with_no_venom_does_nothing():
    f = hex_fight(["bloom_of_rot"])
    play(f, "bloom_of_rot")
    assert not st.has(f.mnemos, "venom")


def test_venom_shroud_blocks_equal_to_venom():
    f = hex_fight(["seep", "venom_shroud"])
    play(f, "venom_shroud")
    play(f, "seep")                                # Venom 4
    f.end_turn()                                   # Mnemos venom ticks 4 -> 3
    assert f.player.block == 3


def test_crescendo_scales_with_distinct_statuses():
    f = hex_fight(["crescendo"])
    st.add(f.mnemos, "venom", 2)
    st.add(f.mnemos, "sapped", 1)
    play(f, "crescendo")
    assert f.mnemos.hp == 100 - (12 + 10)   # A-043: base 12 (was 10)


def test_crescendo_with_exposed_multiplies():
    f = hex_fight(["crescendo"])
    st.add(f.mnemos, "exposed", 1)
    play(f, "crescendo")
    assert f.mnemos.hp == 100 - int(17 * 1.5)   # A-043: 12 + 5


def test_eclipse_gives_might_and_venom_on_exposed_hits():
    f = hex_fight(["eclipse", "flicker"])
    play(f, "eclipse")
    play(f, "flicker")
    assert f.mnemos.hp == 92 and not st.has(f.mnemos, "venom")
    f.end_turn()
    st.add(f.mnemos, "exposed", 1)
    play(f, "flicker")
    assert st.get(f.mnemos, "venom") == 2          # 1 + Lingering Hex


def test_ink_of_ruin_stacks_with_passive():
    f = hex_fight(["seep"], relics=("ink_of_ruin",))
    play(f, "seep")
    assert st.get(f.mnemos, "venom") == 5
