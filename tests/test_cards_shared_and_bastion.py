"""Every shared-pool and Bastion card does what design/GDD.md section 4 says."""
from engine import statuses as st
from engine.combat import BULWARK_KEEP
from tests.conftest import make_fight, play
from engine.content import classes as _classes

CLASS_HP = _classes()["bastion"].hp        # class HP is data (decision A-003)


# ---------------- shared pool ----------------
def test_flicker_and_upgrade():
    f = make_fight(["flicker"], upgraded=("flicker",))
    play(f, "flicker")
    assert f.mnemos.hp == 100 - 9


def test_hold_fast():
    f = make_fight(["hold_fast"])
    play(f, "hold_fast")
    assert f.player.block == 6


def test_mend_heals_but_not_above_max():
    f = make_fight(["mend"], hp=CLASS_HP - 2)       # 2 below max: the heal must stop at max HP
    play(f, "mend")
    assert f.player.hp == f.player.max_hp
    f2 = make_fight(["mend"], hp=50)
    play(f2, "mend")
    assert f2.player.hp == 58   # A-043: Honey Cake heals 8 (was 9)


def test_sharp_recall():
    f = make_fight(["sharp_recall"], upgraded=("sharp_recall",))
    play(f, "sharp_recall")
    assert f.mnemos.hp == 100 - 16


def test_shield_bash_deals_and_blocks():
    f = make_fight(["shield_bash"])
    play(f, "shield_bash")
    assert f.mnemos.hp == 93 and f.player.block == 7


def test_weak_point_plus_costs_zero():
    f = make_fight(["weak_point"], upgraded=("weak_point",))
    play(f, "weak_point")
    assert f.player.energy == 3 and st.get(f.mnemos, "exposed") == 2


def test_dull_the_blade():
    f = make_fight(["dull_the_blade"])
    play(f, "dull_the_blade")
    assert st.get(f.mnemos, "sapped") == 2 and f.player.block == 3


def test_clean_slate_removes_debuffs_only():
    f = make_fight(["clean_slate"], upgraded=("clean_slate",))
    for name in ("exposed", "sapped", "venom", "might"):
        st.add(f.player, name, 2)
    play(f, "clean_slate")
    assert f.player.statuses == {"might": 2}
    assert f.player.block == 5


def test_last_light_heals_sixteen():
    f = make_fight(["last_light"], hp=30)
    play(f, "last_light")
    assert f.player.hp == 46   # A-043: heals 16 (was 20)


# ---------------- Bastion ----------------
def test_rampart():
    f = make_fight(["rampart"], upgraded=("rampart",))
    play(f, "rampart")
    assert f.player.block == 16


def test_answer_in_kind_bonus_only_with_block():
    # A-054: Answer the Axe = Deal 6, and Spend 2 Grit (Heartwood starts with 2) to deal 5 more
    f = make_fight(["answer_in_kind", "hold_fast"])
    play(f, "answer_in_kind")
    assert f.mnemos.hp == 100 - 11 and f.player.grit == 0     # A-054 tuning: 6 + 5
    f.end_turn()                            # Ward intent; Bulwark keeps 0 of 0
    play(f, "hold_fast")
    play(f, "answer_in_kind")               # no Grit left: only the plain 6, all absorbed by the Wolf's 14 Block
    assert f.mnemos.hp == 100 - 11
    assert f.mnemos.block == 14 - 6


def test_stand_unbroken_bonus_vs_attack_intent():
    f = make_fight(["stand_unbroken"], intents=["strike"])
    play(f, "stand_unbroken")
    assert f.player.block == 8              # A-054: no intent bonus any more (and +1 Grit)
    f2 = make_fight(["stand_unbroken"], intents=["gather"])
    play(f2, "stand_unbroken")
    assert f2.player.block == 8


def test_bulwark_slam_uses_block():
    f = make_fight(["rampart", "bulwark_slam"], intents=["gather"])
    play(f, "rampart")
    play(f, "bulwark_slam")
    assert f.mnemos.hp == 100 - 12
    assert f.player.block == 12             # Block is not spent


def test_bulwark_slam_plus_has_cooldown_one():
    f = make_fight(["bulwark_slam"], intents=["gather"], upgraded=("bulwark_slam",))
    play(f, "bulwark_slam")
    f.end_turn()
    assert f.can_play(0)


def test_thornwall_hits_back_on_every_hit():
    f = make_fight(["thornwall"], intents=["barrage"])
    play(f, "thornwall")
    f.end_turn()
    assert f.mnemos.hp == 100 - 9           # 3 hits x 3


def test_thornwall_is_absorbed_by_mnemos_block():
    f = make_fight(["thornwall"], intents=["guarded", "strike"])
    play(f, "thornwall")
    f.end_turn()                            # Guarded: hit first (block not yet gained) -> 3 thorns land
    assert f.mnemos.hp == 97 and f.mnemos.block == 7


def test_reprisal_adds_hp_lost_last_enemy_turn():
    f = make_fight(["reprisal"], intents=["crush", "gather"])
    f.end_turn()                            # lose 11 -> +1 Grit (2 -> 3)
    play(f, "reprisal")
    assert f.mnemos.hp == 100 - (8 + 10)    # A-054: Deal 8, Spend 3 Grit: 10 more (was: + HP lost)


def test_iron_memory_gives_block_each_turn():
    f = make_fight(["iron_memory"], intents=["gather"])
    play(f, "iron_memory")
    f.end_turn()
    assert f.player.block == 4
    f.end_turn()
    assert f.player.block == int(4 * BULWARK_KEEP) + 4   # A-046: Bulwark keeps 15% of 4 (0), then +4


def test_unyielding_is_consumed():
    f = make_fight(["unyielding"], intents=["gather"])
    play(f, "unyielding")
    assert f.player.block == 25   # A-043: was 30
    f.end_turn()
    assert not f.can_play(0)
