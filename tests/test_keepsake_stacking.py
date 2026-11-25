"""Stacking keepsakes (A-019 Phase 1, A-022): ~27 data-driven keepsakes with tiers, copies that scale, the reward
rolls, the boss choice, and the counts the screens show."""
from collections import Counter

import pytest

from engine import keepsakes as ks
from engine import statuses as st
from engine.content import relics
from engine.run import Run
from tests.act_helpers import put_on
from tests.conftest import make_fight, to_hand, play

CLASSIC = ["cracked_hourglass", "mourning_veil", "glass_of_lethe", "ink_of_ruin", "seventh_slot"]


def test_about_25_keepsakes_in_four_tiers_with_the_five_originals_first():
    r = relics()
    assert 60 <= len(r) <= 120                    # A-049: growing toward Slay the Spire's count
    assert list(r)[:5] == CLASSIC and all(r[x].classic for x in CLASSIC)
    tiers = Counter(d.tier for d in r.values())
    assert set(tiers) == {"common", "uncommon", "rare", "boss"} and tiers["boss"] >= 3
    assert any(d.stacks for d in r.values()) and all(not d.stacks for d in r.values() if d.tier == "boss")
    for d in r.values():                          # every non-classic keepsake is pure data with known hooks
        if not d.classic:
            assert d.effects and all(e["hook"] in ks.HOOKS for e in d.effects), d.id


def test_acorn_charm_stacks():
    one = make_fight(["flicker"], relics=("acorn_charm",))
    two = make_fight(["flicker"], relics=("acorn_charm", "acorn_charm"))
    assert one.player.block == 1 and two.player.block == 2
    assert two.player.relic_counts["acorn_charm"] == 2


def test_turn_one_keepsakes_fire_only_on_turn_one():
    f = make_fight(["flicker"] * 5, relics=("tin_thimble", "tin_thimble", "whetstone"))
    assert f.player.block == 10 and st.get(f.player, "might") == 1
    f.step({"type": "end_turn"})
    assert st.get(f.player, "might") == 1          # not again on turn 2
    assert f.player.block < 10


def test_nightshade_and_torn_ribbon_hit_the_enemy_at_the_start():
    f = make_fight(["flicker"], relics=("nightshade_vial", "nightshade_vial", "torn_ribbon"))
    assert st.get(f.mnemos, "venom") == 6 and st.has(f.mnemos, "exposed")


def test_copper_button_every_fourth_card():
    f = make_fight(["flicker"] * 5, relics=("copper_button",))
    f.player.energy = 10
    hand = list(f.player.hand)
    for i, slot in enumerate(hand[:4]):
        before = f.player.block
        f.play(slot)
        gained = f.player.block - before
        assert gained == (4 if i == 3 else 0)


def test_silver_needle_counts_cards_and_deals_its_own_damage():
    f = make_fight(["hold_fast"] * 5, relics=("silver_needle", "silver_needle"), mnemos_hp=100)
    f.player.energy = 10
    for slot in list(f.player.hand):
        f.play(slot)
    assert f.mnemos.hp == 100 - 16                 # 5th card: 8 damage x 2 copies (Block cards deal none)


def test_bramble_pin_pricks_back_when_hit():
    f = make_fight(["flicker"], intents=("strike",), relics=("bramble_pin", "bramble_pin", "bramble_pin"), mnemos_hp=100)
    f.step({"type": "end_turn"})
    assert f.mnemos.hp == 97


def test_healing_keepsakes_change_card_heals():
    f = make_fight(["mend"], hp=50, relics=("drop_of_honey", "drop_of_honey"))
    play(f, "mend")
    assert f.player.hp == 50 + 8 + 4   # A-043: Honey Cake heals 8
    g = make_fight(["mend"], hp=50, relics=("cracked_mirror",))
    play(g, "mend")
    assert g.player.hp == 50 + 4                   # half of 8 (A-043)


def test_boss_energy_and_hand_size():
    f = make_fight(["flicker"] * 9, relics=("moonlit_lantern",))
    assert f.player.energy == 4
    g = make_fight(["flicker"] * 9, relics=("game_bag",))
    assert len(g.player.hand) == 7


def test_milk_tooth_gives_every_enemy_block_and_kettle_makes_red_weary():
    f = make_fight(["flicker"], relics=("milk_tooth",))
    assert f.mnemos.block == 10 and f.player.energy == 4
    g = make_fight(["flicker"], relics=("iron_kettle",))
    assert st.get(g.player, "sapped") == 2


def test_classic_keepsakes_still_behave_and_add_no_data_effects():
    f = make_fight(["flicker"] * 5, relics=("cracked_hourglass",))
    assert f.player.energy == 4
    assert ks.effects_for(Counter(CLASSIC), "turn_start") == []


# --- the run side: pools, rolls, pickups, counts ------------------------------------------------------------
def test_pool_keeps_stackables_and_drops_owned_singles():
    assert "acorn_charm" in ks.pool("common", ["acorn_charm"])            # stacks: offered again
    assert "torn_ribbon" not in ks.pool("uncommon", ["torn_ribbon"])       # does not stack: gone once owned
    assert set(ks.pool("boss", [])) == {k for k, d in relics().items() if d.tier == "boss"}


def test_treasure_rolls_one_keepsake_by_the_50_33_17_weights():
    tiers = Counter()
    for seed in range(300):
        run = Run("bastion", seed=seed, map=True)
        put_on(run, "treasure", row=6)
        assert run.phase == "relic" and len(run.offers) == 1 and run.public_state()["relic_source"] == "treasure"
        tiers[relics()[run.offers[0]].tier] += 1
    assert tiers["boss"] == 0
    assert 0.40 < tiers["common"] / 300 < 0.60 and 0.23 < tiers["uncommon"] / 300 < 0.43 and 0.09 < tiers["rare"] / 300 < 0.26


def test_treasure_pick_is_a_path_log_stop_with_the_act():
    run = Run("bastion", seed=4, map=True)
    put_on(run, "treasure", row=6)
    rid = run.offers[0]
    run.step({"type": "relic", "pick": 0})
    assert run.relics == [rid] and run.phase == "path"
    e = run.path_log[-1]
    assert e["choice"] == "relic" and e["source"] == "treasure" and e["kind"] == "treasure" and e["act"] == 1
    assert run.keepsake_log[-1]["picked"] == rid


def test_boss_offers_three_boss_keepsakes_to_choose_from():
    run = Run("bastion", seed=4, map=True)
    run._pending = [("keepsake", "boss")]
    run._next_step()
    assert run.phase == "relic" and len(run.offers) == 3 and len(set(run.offers)) == 3
    assert all(relics()[r].tier == "boss" for r in run.offers)
    acts = run.legal_actions()
    assert {"type": "relic", "skip": True} in acts and len(acts) == 4


def test_pickup_effects_change_max_hp_once_per_copy():
    run = Run("bastion", seed=4, map=True)
    run.hp = 50
    m0 = run.max_hp
    run._gain_keepsake("rosemary_sprig")
    run._gain_keepsake("rosemary_sprig")
    assert run.max_hp == m0 + 12 and run.hp == 62
    run._gain_keepsake("game_bag")
    assert run.max_hp == m0 + 2 and run.hp == 62


def test_after_fight_heals_and_counts_in_the_public_state():
    run = Run("bastion", seed=4, map=True)
    for r in ("heel_of_bread", "heel_of_bread", "rowan_berries"):
        run._gain_keepsake(r)
    run.hp = 30
    run._keepsakes_fight_won()
    assert run.hp == 30 + 6 + int(run.max_hp * 0.10)
    ks_pub = run.public_state()["keepsakes"]
    assert {k["id"]: k["count"] for k in ks_pub} == {"heel_of_bread": 2, "rowan_berries": 1}
    assert all({"name", "text", "tier", "stacks"} <= set(k) for k in ks_pub)


def test_spinning_wheel_shrinks_card_rewards():
    run = Run("bastion", seed=4, map=True)
    assert run._reward_size() == 3
    run._gain_keepsake("spinning_wheel")
    assert run._reward_size() == 2


@pytest.mark.parametrize("mode", [False, "stretch"])
def test_the_old_modes_only_ever_offer_the_five_classic_keepsakes(mode):
    run = Run("bastion", seed=4, map=mode)
    for _ in range(20):
        run._relic_offers()
        assert set(run.offers) <= set(CLASSIC)
