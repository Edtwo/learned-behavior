"""Trickster cards, its passive (Unreadable) and the memory hooks (Obscure, Forget, Feint)."""
from engine import statuses as st
from engine.content import mnemos_cfg
from engine.memory import Memory
from tests.conftest import make_fight, play


def trick_fight(deck, **kw):
    kw.setdefault("intents", ["gather"])
    return make_fight(deck, class_id="trickster", **kw)


def test_trickster_hp_and_starting_deck():
    from engine.run import Run
    r = Run("trickster", seed=0)
    assert r.max_hp == 80 # A-054: Huntsman (was 90)
    assert [c.card_id for c in r.deck] == ["flicker", "hold_fast", "quick_cut", "feint", "sleight_of_hand", "flicker", "hold_fast"]   # A-015: 7 cards


def test_quick_cut_is_a_shot_costing_one_energy_and_one_arrow():
    # A-054: Loose an Arrow: cost 1 (was 0), deals 7 (was 4), spends 1 of the 6 starting Arrows (A-054 tuning: was 5)
    f = trick_fight(["quick_cut"])
    assert f.player.arrows == 6
    play(f, "quick_cut")
    assert f.player.energy == 2 and f.mnemos.hp == 93 and f.player.arrows == 5


def test_feint_reveals_kairos_prediction():
    f = trick_fight(["feint"], intents=[("kairos", "attack"), "gather"])
    assert "prediction" not in f.public_intent()
    play(f, "feint")
    assert f.public_intent()["prediction"] == "attack"
    assert f.public_intent()["counter"] == mnemos_cfg()["kairos"]["counters"]["attack"]["name"]
    assert f.player.block == 4


def test_feint_against_normal_intent_just_blocks():
    f = trick_fight(["feint"], intents=["strike"])
    play(f, "feint")
    assert "prediction" not in f.public_intent() and f.player.block == 4


def test_feint_lets_player_dodge_kairos():
    f = trick_fight(["feint", "flicker", "quick_cut"], intents=[("kairos", "defend"), "gather"])
    play(f, "feint")            # sees "defend" predicted -> switches to attacking
    play(f, "flicker")
    play(f, "quick_cut")        # attack 1.5 > defend 1 -> attack turn
    f.end_turn()
    assert f.kairos_misses == 1


def test_unreadable_passive_longer_stagger_and_energy():
    f = trick_fight(["flicker"], intents=[("kairos", "defend"), "gather", "gather", "gather"])
    play(f, "flicker")
    f.end_turn()                # Kairos misses
    assert f.player.energy == 4
    assert st.get(f.mnemos, "staggered") == 2
    f.end_turn()
    assert st.has(f.mnemos, "staggered")
    f.end_turn()
    assert not st.has(f.mnemos, "staggered")


def test_slip_away():
    f = trick_fight(["slip_away"])
    play(f, "slip_away")
    assert f.player.block == 10   # A-036 (was 7)


def test_obscure_halves_next_prediction_confidence():
    mem = Memory()
    f = trick_fight(["obscure"], memory=mem)
    play(f, "obscure")
    assert f.player.block == 5
    assert mem.take_scale() == 0.5


def test_exploit_the_gap_triples_on_stagger():
    f = trick_fight(["exploit_the_gap"])
    st.add(f.mnemos, "staggered", 1)
    play(f, "exploit_the_gap")
    assert f.mnemos.hp == 100 - int(10 * 1.5) * 3   # A-054: base 10 (was 11)


def test_patient_knife_grows_with_kairos_misses():
    f = trick_fight(["patient_knife"], intents=[("kairos", "attack"), "gather"])
    f.end_turn()                # empty turn = defend -> miss
    play(f, "patient_knife")    # 3 + 3 = 6, Staggered x1.5 -> 9
    assert f.mnemos.hp == 91


def test_thousand_faces_rewards_three_tags():
    f = trick_fight(["thousand_faces", "quick_cut", "feint", "mend"], hp=50, upgraded=("thousand_faces",))
    play(f, "thousand_faces")   # setup (0 cost)
    play(f, "quick_cut")        # attack
    play(f, "feint")            # defend
    f.end_turn()
    assert f.player.energy == 4


def test_forget_erases_mnemos_memory():
    mem = Memory()
    f = trick_fight(["forget", "flicker"], memory=mem)
    for _ in range(4):
        play(f, "flicker")
        f.end_turn()
    assert len(mem.records) == 4
    play(f, "forget")
    assert len(mem.records) == 1
    assert len(f.turn_log) == 4          # the experiment log is never erased
    assert not f.can_play(0)             # Consume


def test_forget_plus_erases_five():
    mem = Memory()
    for i in range(8):
        mem.record({"turn": i, "intent_cat": "attack", "hp_band": "high", "category": "attack"})
    f = trick_fight(["forget"], memory=mem, upgraded=("forget",))
    play(f, "forget")
    assert len(mem.records) == 3
