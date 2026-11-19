"""Block, HP and the intent system (Mnemos commits before the player acts)."""
from engine.combat import BULWARK_KEEP, Fight
from engine.mnemos import FixedPolicy, mnemos_max_hp
from tests.conftest import make_fight, play


def test_block_absorbs_damage_before_hp():
    f = make_fight(["hold_fast"], intents=["strike"])   # Strike = 7
    play(f, "hold_fast")                                 # 6 Block
    f.end_turn()
    assert f.player.hp == f.player.max_hp - 1


def test_player_block_resets_at_start_of_player_turn():
    f = make_fight(["rampart"], intents=["gather"], class_id="bastion")
    play(f, "rampart")                                   # 12 Block, Mnemos doesn't attack
    f.end_turn()
    assert f.player.block == int(12 * BULWARK_KEEP)      # A-046: Bulwark keeps 15% of 12


def test_non_bastion_block_fully_resets():
    f = Fight.quick("bastion", ["rampart"], mnemos_hp=100, policy=FixedPolicy(["gather"]))
    f.player.class_id = "testclass"                      # pretend: a class without Bulwark
    f.start()
    f.play(0)
    f.end_turn()
    assert f.player.block == 0


def test_bulwark_rounds_down():
    f = make_fight(["hold_fast"], intents=["gather"])
    play(f, "hold_fast")                                 # A-046: 15% of 6 = 0.9 -> rounds down to 0 (rounding to nearest would give 1)
    f.end_turn()
    assert f.player.block == int(6 * BULWARK_KEEP) == 0


def test_mnemos_ward_block_protects_during_next_player_turn_then_resets():
    f = make_fight(["flicker"], intents=["ward", "gather"])
    f.end_turn()                                         # Ward resolves: Mnemos gains 14 Block
    assert f.mnemos.block == 14
    play(f, "flicker")                                   # 6 damage into Block
    assert f.mnemos.block == 8 and f.mnemos.hp == 100
    f.end_turn()                                         # Mnemos turn start: its Block resets
    assert f.mnemos.block == 0


def test_intent_is_chosen_before_the_player_acts():
    f = make_fight(["flicker"], intents=["crush"])
    assert f.mnemos.intent["kind"] == "crush"
    assert f.public_state()["mnemos"]["intent"]["damage"] == 11


def test_intent_resolves_after_player_turn():
    f = make_fight(["hold_fast"], intents=["strike"])
    hp_before = f.player.hp
    play(f, "hold_fast")
    assert f.player.hp == hp_before                      # nothing happens until end of turn
    f.end_turn()
    assert f.player.hp == hp_before - 1


def test_barrage_hits_three_times_and_each_hit_checks_block():
    f = make_fight(["hold_fast"], intents=["barrage"])   # 4 x3
    play(f, "hold_fast")                                 # 6 Block: absorbs 4, then 2 of the next hit
    f.end_turn()
    assert f.player.hp == f.player.max_hp - (9 - 6)


def test_guarded_strike_attacks_and_blocks():
    f = make_fight(["flicker"], intents=["guarded"])
    f.end_turn()
    assert f.player.hp == f.player.max_hp - 5
    assert f.mnemos.block == 7


def test_mnemos_hp_scales_with_round_and_tier():
    assert mnemos_max_hp(1, 0) == 60
    assert mnemos_max_hp(8, 0) == 60 + 4 * 7
    assert mnemos_max_hp(1, 3) == round(60 * 1.45)


def test_attack_intent_scales_with_tier_and_round():
    f = make_fight(["flicker"], intents=["strike"], tier=2, round_no=5)
    assert f.mnemos.intent["damage"] == int(7 * 1.2) + 2


def test_player_win_when_mnemos_hp_zero():
    f = make_fight(["sharp_recall"], mnemos_hp=10)
    play(f, "sharp_recall")
    assert f.over and f.result == "win"
    assert f.legal_actions() == []


def test_player_loss_when_hp_zero():
    f = make_fight(["flicker"], intents=["crush"], hp=5)
    f.end_turn()
    assert f.over and f.result == "loss"
    assert f.player.hp == 0


def test_fight_times_out_at_turn_limit():
    f = make_fight(["hold_fast"], intents=["ward"], mnemos_hp=100)
    for _ in range(60):
        if f.over:
            break
        f.end_turn()
    assert f.over and f.result == "timeout"


def test_empty_turn_counts_as_defend():
    f = make_fight(["flicker"], intents=["ward"])
    f.end_turn()
    assert f.turn_log[-1]["category"] == "defend"


def test_turn_category_is_tag_with_most_energy():
    f = make_fight(["flicker", "rampart"], intents=["ward"])
    play(f, "flicker")    # attack 1
    play(f, "rampart")    # defend 2
    f.end_turn()
    assert f.turn_log[-1]["category"] == "defend"


def test_turn_category_tie_goes_to_first_card():
    f = make_fight(["flicker", "hold_fast"], intents=["ward"])
    play(f, "hold_fast")
    play(f, "flicker")
    f.end_turn()
    assert f.turn_log[-1]["category"] == "defend"


def test_turn_record_logs_visible_intent():
    f = make_fight(["flicker"], intents=["crush"])
    play(f, "flicker")
    f.end_turn()
    rec = f.turn_log[0]
    assert rec["intent_kind"] == "crush" and rec["intent_damage"] == 11
    assert [c["id"] for c in rec["cards"]] == ["flicker"]
