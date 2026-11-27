"""Rules audit of act mode (A-019/A-020..A-025, design/PROGRESSION_ROGUELIKE.md, GDD 9b): rewards, healing, the Wolf as
act boss, escapes, light study, keepsake edge cases. Written independently of the feature author's tests."""
import math
import random

import pytest

from engine import statuses as st
from engine.acts import act_level, acts_cfg
from engine.beasts import begin_beast_fight, pick_beast
from engine.content import TAGS, cards, relics
from engine.memory import Prediction
from engine.mnemos import mnemos_max_hp
from engine.run import Run
from tests.act_helpers import make_act_run, put_on
from tests.conftest import make_fight, to_hand


def win_now(run):
    """Test shortcut: the current enemy dies to venom at the start of its turn (a won fight)."""
    m = run.fight.mnemos
    m.hp = 1
    st.add(m, "venom", 3)
    while run.phase == "fight" and not run.fight.over:
        run.step({"type": "end_turn"})
    assert run.fight.result == "win"


def lose_now(run):
    run.fight.player.hp = 1
    while run.phase == "fight" and not run.fight.over:
        run.step({"type": "end_turn"})
    assert run.fight.result == "loss"


def pick_first_card(run):
    assert run.phase == "draft"
    run.step({"type": "draft", "pick": 0, "replace": None})


# ---------------------------------------------------------------- the act boss
def test_act_boss_win_pays_rare_card_then_boss_keepsake_choice_then_full_heal_and_next_act():
    run, _ = make_act_run(seed=2)
    run.hp = 20
    put_on(run, "wolf", row=13, boss=True, act=1, round=3)
    win_now(run)
    assert run.phase == "draft" and run.public_state()["draft_source"] == "boss"
    assert len(run.offers) == 3 and all(cards()[c].rarity == "rare" for c in run.offers)
    pick_first_card(run)
    assert run.phase == "relic" and len(run.offers) == 3 and len(set(run.offers)) == 3
    assert all(relics()[r].tier == "boss" for r in run.offers)
    assert run.hp == run.max_hp                              # tier 0: healed to full BEFORE the screens
    run.step({"type": "relic", "pick": 1})
    assert run.phase == "path" and run.act == 2 and run.pos == "a2s" and run.acts_cleared == 1


def test_boss_keepsake_taken_in_act_one_is_not_offered_in_act_two():
    run, _ = make_act_run(seed=5)
    put_on(run, "wolf", row=13, boss=True, act=1, round=3)
    win_now(run)
    pick_first_card(run)
    run.step({"type": "relic", "pick": 0})
    taken = run.relics[-1]
    put_on(run, "wolf", row=13, boss=True, act=2, round=6)
    win_now(run)
    pick_first_card(run)
    assert taken not in run.offers and len(run.offers) == 3


def test_final_boss_win_ends_run_with_no_rewards():
    run, _ = make_act_run(seed=2)
    run.act = 3
    run.hp = 10
    put_on(run, "wolf", row=13, boss=True, act=3, round=8)
    win_now(run)
    assert run.phase == "won" and not run.offers


@pytest.mark.parametrize("boss", [True, False])
def test_losing_to_the_wolf_ends_the_run_boss_or_stalk(boss):
    run, _ = make_act_run(seed=3)
    put_on(run, "wolf", row=7, boss=boss, act=1, round=3 if boss else 2)
    lose_now(run)
    assert run.phase == "lost"


def test_stalk_wolf_pays_like_an_elite_and_does_not_heal_or_advance_act():
    run, _ = make_act_run(seed=4)
    run.hp = 30
    put_on(run, "wolf", row=7, boss=False, act=1, round=2)
    win_now(run)
    hp_after = run.fight.player.hp
    pick_first_card(run)
    assert run.phase == "relic" and run.act == 1 and run.acts_cleared == 0
    run.step({"type": "relic", "pick": 0})
    assert run.phase == "path" and run.hp == hp_after


@pytest.mark.parametrize("act", [1, 2, 3])
@pytest.mark.parametrize("boss", [True, False])
def test_wolf_hp_uses_the_node_round_and_the_act_multiplier(act, boss):
    run, _ = make_act_run(seed=1, tier=1)
    run.act = act
    w = acts_cfg()["wolf"]
    rnd = (w["boss_round"] if boss else w["stalk_round"])[act - 1]
    mult = (w["boss_hp_mult"] if boss else w["stalk_hp_mult"])[act - 1]
    put_on(run, "wolf", row=13 if boss else 7, boss=boss, act=act, round=rnd)
    assert run.fight.mnemos.max_hp == int(round(mnemos_max_hp(rnd, 1) * mult))
    assert run.public_state()["wolf"]["age"] == w["ages"][act - 1]


def test_wolf_fight_log_numbers_wolf_fights_in_order_with_act_and_boss_flags():
    run, _ = make_act_run(seed=6)
    put_on(run, "wolf", row=7, boss=False, act=1, round=2)
    win_now(run)
    pick_first_card(run)
    run.step({"type": "relic", "pick": 0})
    put_on(run, "wolf", row=13, boss=True, act=1, round=3)
    win_now(run)
    wolves = [f for f in run.fight_log if f["enemy"] == "wolf"]
    assert [(f["wolf_fight"], f["boss"], f["act"]) for f in wolves] == [(1, False, 1), (2, True, 1)]


# ---------------------------------------------------------------- escapes, light study
class Spy:
    def __init__(self):
        self.studies = []

    def on_turn_open(self, fight, rec):
        rec["ghost_x"] = [0.0]

    def predict(self, fight, intent_cat):
        return Prediction({t: (0.9 if t == "attack" else 0.1 / 3) for t in TAGS}, samples=5)

    def adapt(self, records, steps=None):
        self.studies.append(steps)
        return {"turns_studied": len(records), "seconds": 0.0}


@pytest.mark.parametrize("kind", ["fight", "elite"])
def test_escape_leaves_no_rewards_and_still_studies_lightly(kind):
    spy = Spy()
    run = Run("bastion", seed=9, map=True, predictor=spy)
    put_on(run, kind, row=2)
    lose_now(run)
    assert run.phase == "path" and not run.offers and not run._pending
    assert run.hp == math.ceil(0.25 * run.max_hp)
    assert spy.studies == [3]


def test_wolf_fights_get_no_light_study_afterwards_only_the_full_one_before():
    spy = Spy()
    run = Run("bastion", seed=9, map=True, predictor=spy)
    put_on(run, "fight", row=1)
    win_now(run)
    pick_first_card(run)
    assert spy.studies == [3]
    put_on(run, "wolf", row=7, boss=False, act=1, round=2)
    assert spy.studies == [3, None]                 # full study before the Wolf fight
    win_now(run)
    assert spy.studies == [3, None]                 # nothing extra after it


def test_escape_hp_uses_current_max_hp_after_game_bag():
    run, _ = make_act_run(seed=1)
    start = run.max_hp                              # A-049: act mode adds a per-playstyle HP bonus
    run._gain_keepsake("game_bag")
    put_on(run, "fight", row=1)
    lose_now(run)
    assert run.max_hp == start - 10 and run.hp == math.ceil(0.25 * (start - 10))


# ---------------------------------------------------------------- keepsake pickups and rewards
def test_game_bag_at_full_hp_clamps_hp_to_the_new_max():
    run, _ = make_act_run(seed=1)
    start = run.max_hp
    run._gain_keepsake("game_bag")
    assert run.max_hp == start - 10 and run.hp == start - 10


def test_rosemary_stacks_max_hp_and_heals_per_copy():
    run, _ = make_act_run(seed=1)
    start = run.max_hp
    run.hp = 50
    run._gain_keepsake("rosemary_sprig")
    run._gain_keepsake("rosemary_sprig")
    assert run.max_hp == start + 12 and run.hp == 62


def test_heel_of_bread_x2_and_rowan_heal_exact_amounts_after_a_win():
    run, _ = make_act_run(seed=1)
    run.relics = ["heel_of_bread", "heel_of_bread", "rowan_berries"]
    put_on(run, "fight", row=1)
    run.fight.player.hp = 40
    win_now(run)
    assert run.hp == 40 + 6 + int(run.max_hp * 0.10)


def test_skip_a_card_then_spinning_wheel_still_offers_three():
    run, _ = make_act_run(seed=1)
    run.relics = ["spinning_wheel"]
    put_on(run, "fight", row=1)
    win_now(run)
    assert len(run.offers) == 2
    run.step({"type": "draft", "skip": True})
    put_on(run, "fight", row=2)
    win_now(run)
    assert len(run.offers) == 3                     # 4 after a Skip, minus the wheel's 1


def test_boss_pool_empty_is_skipped_not_stuck():
    run, _ = make_act_run(seed=1)
    run.relics = [k for k, d in relics().items() if d.tier == "boss"]
    put_on(run, "wolf", row=13, boss=True, act=1, round=3)
    win_now(run)
    pick_first_card(run)
    assert run.phase == "path" and run.act == 2     # no keepsake screen, the next act still opens


def test_treasure_offers_skip_and_the_log_records_a_skip():
    run, _ = make_act_run(seed=1)
    put_on(run, "treasure", row=6)
    assert {"type": "relic", "skip": True} in run.legal_actions()
    run.step({"type": "relic", "skip": True})
    assert run.relics == [] and run.phase == "path"
    assert run.path_log[-1]["picked"] is None and run.path_log[-1]["choice"] == "relic"


def test_keepsake_rolls_do_not_move_the_draft_dice():
    a, _ = make_act_run(seed=7)
    b, _ = make_act_run(seed=7)
    put_on(b, "treasure", row=6)
    b.step({"type": "relic", "pick": 0})
    assert a._draft_offers() == b._draft_offers()


def test_non_stacking_keepsake_never_offered_twice_over_many_rolls():
    owned = ["torn_ribbon", "rowan_berries", "ember_jar"]
    for seed in range(60):
        run, _ = make_act_run(seed=seed)
        run.relics = list(owned)
        put_on(run, "treasure", row=6)
        assert not set(run.offers) & set(owned)


# ---------------------------------------------------------------- levels past round 8
@pytest.mark.parametrize("kind", ["fight", "elite"])
def test_act_three_late_rows_can_be_fought(kind):
    run, _ = make_act_run(seed=1)
    run.act = 3
    put_on(run, kind, row=11)
    assert run.phase == "fight" and run.fight.mnemos.max_hp > 0
    win_now(run)


def test_act3_late_beasts_are_not_tougher_than_the_act3_boss():
    lvl = act_level(3, 11)
    sc = acts_cfg()["beasts"]
    boss_hp = mnemos_max_hp(acts_cfg()["wolf"]["boss_round"][2], 0) * acts_cfg()["wolf"]["boss_hp_mult"][2]
    for b in {pick_beast(random.Random(i)) for i in range(40)}:
        f, _, _ = begin_beast_fight(b, 1, lvl, 0, hp_scale=sc["hp_mult"][2], dmg_scale=sc["dmg_mult"][2])
        assert f.max_hp < boss_hp


# ---------------------------------------------------------------- data keepsake edge cases (combat)
# A-054: quick_cut is a Shot now (needs Arrows), so these two stand-ins use flicker
def test_copper_button_two_copies_gives_eight_block_on_the_fourth_card():
    f = make_fight(["flicker"] * 6, relics=("copper_button", "copper_button"))
    f.player.energy = 99                              # A-054: flicker costs 1 (quick_cut was free)
    b0 = f.player.block
    for _ in range(3):
        f.play(to_hand(f, "flicker"))
    assert f.player.block == b0
    f.play(to_hand(f, "flicker"))
    assert f.player.block == b0 + 8


def test_bramble_pin_triggers_even_when_block_absorbs_the_hit_and_stacks():
    f = make_fight(["flicker"], relics=("bramble_pin", "bramble_pin"), intents=("strike",))
    f.player.block = 99
    hp = f.mnemos.hp
    f.step({"type": "end_turn"})
    assert f.mnemos.hp == hp - 2


def test_wren_feather_only_when_a_hit_takes_hp():
    for block, expect in ((99, 0), (0, 2)):
        f = make_fight(["flicker"], relics=("wren_feather",), intents=("strike",))
        f.player.block = block
        seen = []
        orig = f._keepsakes
        f._keepsakes = lambda hook, card=None: (seen.append(hook), orig(hook, card))[1]
        f.step({"type": "end_turn"})
        assert seen.count("hp_hit") == (1 if expect else 0)


def test_torn_ribbon_makes_the_first_strike_hit_harder():
    base = make_fight(["flicker"] * 3)
    ribbon = make_fight(["flicker"] * 3, relics=("torn_ribbon",))
    h0, h1 = base.mnemos.hp, ribbon.mnemos.hp
    base.play(to_hand(base, "flicker"))
    ribbon.play(to_hand(ribbon, "flicker"))
    assert h1 - ribbon.mnemos.hp > h0 - base.mnemos.hp


def test_silver_needle_deals_exactly_8_ignoring_fury():
    f = make_fight(["flicker"] * 6, relics=("silver_needle",), mnemos_hp=200)
    f.player.energy = 99                              # A-054: flicker costs 1 (quick_cut was free)
    for _ in range(4):
        f.play(to_hand(f, "flicker"))
    st.add(f.player, "might", 5)
    f.mnemos.block = 0
    before = f.mnemos.hp
    f.play(to_hand(f, "flicker"))
    assert before - f.mnemos.hp == (6 + 5) + 8       # the card (6 + Fury 5; A-054: flicker) plus exactly 8 from the needle


def test_milk_tooth_enemy_block_absorbs_red_turn_one_strike():
    f = make_fight(["flicker"] * 3, relics=("milk_tooth",))
    assert f.mnemos.block == 10
    hp = f.mnemos.hp
    f.play(to_hand(f, "flicker"))
    assert f.mnemos.hp == hp


def test_iron_kettle_weary_two_turns_and_extra_energy():
    f = make_fight(["flicker"] * 4, relics=("iron_kettle",))
    assert st.get(f.player, "sapped") == 2
    assert f.player.energy == 4


def test_drop_of_honey_and_mirror_order_is_bonus_then_half():
    f = make_fight(["flicker"], relics=("drop_of_honey", "cracked_mirror"), hp=40)
    f.player.hp = 10
    f._heal_player(10)
    assert f.player.hp == 10 + int((10 + 2) * 0.5)


def test_moonlit_lantern_leaves_only_forge_at_the_campfire():
    run, _ = make_act_run(seed=1)
    run.relics = ["moonlit_lantern"]
    put_on(run, "campfire", row=12)
    assert {a["choice"] for a in run.legal_actions()} == {"forge"}


# ---------------------------------------------------------------- fuzz: full bot runs keep their invariants
@pytest.mark.parametrize("flags", [dict(), dict(npcs=True), dict(rivals={})])
def test_full_bot_runs_keep_hp_and_log_invariants(flags):
    from engine.rivals import new_profile
    from sim.bots import BOTS
    for seed in range(6):
        kw = dict(flags)
        if "rivals" in kw:
            kw["rivals"] = new_profile()
        run = Run(["bastion", "hexweaver", "trickster"][seed % 3], tier=seed % 4, seed=seed, map=True,
                  opening_draft=True, **kw)
        bot = BOTS[["healer", "greedy", "random"][seed % 3]](random.Random(seed))
        for _ in range(60000):
            if run.over:
                break
            run.step(bot.act(run))
            assert 0 <= run.hp <= run.max_hp or run.phase == "fight"
        assert run.over
        assert 0 <= run.acts_cleared <= 3 and (run.phase == "won") == (run.acts_cleared == 3)
        if run.phase == "lost":
            assert run.fight_log[-1]["enemy"] == "wolf" or run.fight_log[-1]["result"] != "win"
        counts = {}
        for r in run.relics:
            counts[r] = counts.get(r, 0) + 1
        assert all(n == 1 or relics()[k].stacks for k, n in counts.items())
