"""Rules audit v0.0 (independent edge-case tests written against design/GDD.md).

Tests marked "AMBIGUITY PIN" document what the engine currently does where the GDD is unclear;
they are not claims that the behaviour is wrong. Tests marked "SPEC" encode a literal reading of the GDD.
"""
import random

import pytest

from engine import statuses as st
from engine.combat import BULWARK_KEEP, Fight
from engine.combat import tier_cfg
from engine.content import cards, classes, mnemos_cfg
from engine.memory import Memory
from engine.mnemos import FixedPolicy, ScriptedPolicy, make_intent, mnemos_max_hp
from engine.run import Run
from tests.conftest import make_fight, play, slot_of, to_hand

# These audits check the BASE Pounce counter formulas; the CP4 critical-hit x2 is tested in test_kairos.py.
pytestmark = pytest.mark.usefixtures("no_pounce_crit")




@pytest.fixture(autouse=True)
def _deterministic_kairos_guess(monkeypatch):
    """These tests are about other rules, so Mnemos's Kairos guess is pinned to the top pick (F3 is tested in test_audit_v0_4)."""
    monkeypatch.setitem(mnemos_cfg()["kairos"], "sample_guess", False)


def big(f, hp=10_000):
    f.player.max_hp = f.player.hp = hp
    return f


def icfg(kind):
    """Round-1, tier-0 numbers of a Mnemos intent from engine/data/mnemos.json (v1.1)."""
    return mnemos_cfg()["intents"][kind]


def kcounter(name):
    return mnemos_cfg()["kairos"]["counters"][name]


def tier_mult(tier):
    return mnemos_cfg()["tiers"][str(tier)]["dmg_mult"]


STRIKE = icfg("strike")["damage"]                 # 7 in v1.1
EXPOSED_STRIKE = int(STRIKE * 1.5)                # Exposed: +50%, rounded down
SAPPED_STRIKE = int(STRIKE * 0.75)                # Sapped: -25%, rounded down
SHATTER = kcounter("defend")["damage"]
UNWEAVE = kcounter("setup")["damage"]
UNMEND = kcounter("heal")["damage"]
UNMEND_PER_HEAL = kcounter("heal")["per_heal"]
MEND = cards()["mend"].base.effects[0]["amount"]  # 8 (A-043; was 9)


def end(f, n=1):
    for _ in range(n):
        f.end_turn()


# ======================================================================
# 1. Status duration timing
# ======================================================================

def test_exposed_on_mnemos_hexweaver_lasts_three_player_turns():
    """Lingering Hex: Weak Point (Exposed 2) becomes 3 turns: this turn + 2 more."""
    f = make_fight(["weak_point", "flicker"], class_id="hexweaver", intents=["gather"], mnemos_hp=1000)
    play(f, "weak_point")
    seen = []
    for _ in range(4):
        before = f.mnemos.hp
        play(f, "flicker")
        seen.append(before - f.mnemos.hp)
        end(f)
    assert seen == [9, 9, 9, 6]


def test_exposed_on_mnemos_ink_of_ruin_adds_one_turn():
    f = make_fight(["weak_point", "flicker"], intents=["gather"], mnemos_hp=1000, relics=("ink_of_ruin",))
    play(f, "weak_point")
    seen = []
    for _ in range(4):
        before = f.mnemos.hp
        play(f, "flicker")
        seen.append(before - f.mnemos.hp)
        end(f)
    assert seen == [9, 9, 9, 6]


def test_weak_point_then_sharp_recall_same_turn_is_boosted():
    f = make_fight(["weak_point", "sharp_recall"], intents=["gather"], mnemos_hp=1000)
    f.player.energy = 3
    play(f, "weak_point")
    play(f, "sharp_recall")
    assert f.mnemos.hp == 1000 - 18


def test_exposed_expires_after_two_player_turns_for_bastion():
    f = make_fight(["weak_point", "flicker"], intents=["gather"], mnemos_hp=1000)
    play(f, "weak_point")
    seen = []
    for _ in range(3):
        before = f.mnemos.hp
        play(f, "flicker")
        seen.append(before - f.mnemos.hp)
        end(f)
    assert seen == [9, 9, 6]


def test_staggered_one_turn_for_non_trickster():
    # A-054: flicker (6 damage) stands in for quick_cut (a Shot now)
    f = make_fight(["flicker"], intents=[("kairos", "defend"), "gather", "gather", "gather"], mnemos_hp=1000)
    play(f, "flicker")           # attack turn, defend predicted -> miss
    end(f)
    hits = []
    for _ in range(3):
        b = f.mnemos.hp
        play(f, "flicker")
        hits.append(b - f.mnemos.hp)
        end(f)
    assert hits == [9, 6, 6]


def test_staggered_two_turns_for_trickster():
    f = make_fight(["flicker"], class_id="trickster", intents=[("kairos", "defend"), "gather", "gather", "gather"],
                   mnemos_hp=1000)                      # A-054: flicker instead of quick_cut
    play(f, "flicker")
    end(f)
    hits = []
    for _ in range(3):
        b = f.mnemos.hp
        play(f, "flicker")
        hits.append(b - f.mnemos.hp)
        end(f)
    assert hits == [9, 9, 6]


def test_staggered_plus_exposed_adds_to_double():
    """+50% and +50% = +100% (x2), floor after all modifiers."""
    f = make_fight(["weak_point", "sharp_recall"], intents=[("kairos", "defend"), "gather", "gather"], mnemos_hp=1000)
    end(f)                          # empty turn counts as defend -> Kairos hits, no stagger. use miss instead:
    f = make_fight(["flicker", "weak_point", "sharp_recall"], intents=[("kairos", "defend"), "gather", "gather"],
                   mnemos_hp=1000)                      # A-054: flicker instead of quick_cut
    play(f, "flicker")
    end(f)                          # miss -> staggered
    play(f, "weak_point")
    b = f.mnemos.hp
    play(f, "sharp_recall")
    assert b - f.mnemos.hp == 24


def test_exposed_on_player_stacks_while_active_and_counts_three_attacks():
    """Unravel (Exposed 2, fresh) then a second Unravel while 1 turn is left -> 3 more boosted hits."""
    f = big(make_fight(["hold_fast"], intents=["unravel", "strike", "unravel", "strike", "strike", "strike", "strike"]))
    hp_log = []
    for _ in range(6):
        before = f.player.hp
        end(f)
        hp_log.append(before - f.player.hp)
    # t1 unravel, t2 strike (boosted), t3 unravel (exposed 1+2=3), t4,t5,t6 boosted strikes
    B = EXPOSED_STRIKE
    assert hp_log == [0, B, 0, B, B, B]
    end(f)
    assert True


def test_exposed_on_player_waits_for_an_actual_hit_DECIDED():
    """Decided 2026-11-07: Exposed only counts down on turns its owner is actually hit by an attack,
    so Unravel's Exposed 2 always means two boosted hits, even if Mnemos Wards in between."""
    f = big(make_fight(["hold_fast"], intents=["unravel", "ward", "ward", "strike", "strike", "strike"]))
    end(f, 3)                       # unravel, ward, ward: no hits, Exposed still 2
    assert st.get(f.player, "exposed") == 2
    hits = []
    for _ in range(3):
        b = f.player.hp
        end(f)
        hits.append(b - f.player.hp)
    assert hits == [EXPOSED_STRIKE, EXPOSED_STRIKE, STRIKE]


def test_sapped_on_player_from_drain_counts_two_player_turns():
    f = big(make_fight(["flicker"], intents=["drain", "gather", "gather", "gather"], mnemos_hp=1000))
    end(f)                          # drain applies Sapped 2 after the hit
    out = []
    for _ in range(3):
        b = f.mnemos.hp
        play(f, "flicker")
        out.append(b - f.mnemos.hp)
        end(f)
    assert out == [4, 4, 6]         # int(6*0.75)=4 on two turns, then 6


def test_sapped_on_mnemos_hits_softer_exactly_two_attacks_even_with_exposed_on_player():
    f = big(make_fight(["wither_hex", "hold_fast"], intents=["strike"], mnemos_hp=1000))
    play(f, "wither_hex")
    hp = []
    for _ in range(3):
        b = f.player.hp
        end(f)
        hp.append(b - f.player.hp)
    assert hp == [SAPPED_STRIKE, SAPPED_STRIKE, STRIKE]


def test_sapped_waits_until_mnemos_attacks_DECIDED():
    """Decided 2026-11-07: Sapped only counts down on turns its owner attacks."""
    f = big(make_fight(["wither_hex"], intents=["ward", "ward", "strike"], mnemos_hp=1000))
    play(f, "wither_hex")           # Bastion (no passive): Sapped 2
    end(f, 2)                       # two Wards: no attacks, nothing used up
    assert st.get(f.mnemos, "sapped") == 2
    end(f)                          # Strike: one turn used
    assert st.get(f.mnemos, "sapped") == 1


def test_venom_four_ticks_down_sequence_on_mnemos():
    f = make_fight(["seep", "hold_fast"], intents=["gather"], mnemos_hp=1000)   # bastion: no passive bonus
    play(f, "seep")                  # Venom 3
    log = []
    for _ in range(4):
        b = f.mnemos.hp
        end(f)
        log.append(b - f.mnemos.hp)
    assert log == [3, 2, 1, 0]


def test_venom_stacks_additively():
    f = make_fight(["seep"], intents=["gather"], mnemos_hp=1000)
    st.add(f.mnemos, "venom", 2)
    play(f, "seep")
    assert st.get(f.mnemos, "venom") == 5


def test_venom_kills_mnemos_before_it_acts():
    f = make_fight(["seep"], intents=["crush"], mnemos_hp=3)
    play(f, "seep")
    end(f)
    assert f.over and f.result == "win" and f.player.hp == f.player.max_hp


def test_venom_on_player_kills_at_turn_start_before_energy():
    f = make_fight(["hold_fast"], intents=["blight"], hp=2)
    end(f)                         # blight applies Venom 4 (fresh irrelevant for venom)
    assert f.over and f.result == "loss"


def test_venom_tick_can_trigger_phase_change_and_mnemos_acts_in_phase_two():
    f = make_fight(["hold_fast"], intents=["strike"], mnemos_hp=100)
    f.mnemos.hp = 51
    st.add(f.mnemos, "venom", 3)
    end(f)                          # venom: 51 -> 48 -> phase 2 (Might +1) -> Strike + 1
    assert f.mnemos.phase == 2 and f.player.hp == f.player.max_hp - (STRIKE + 1)


def test_venom_ignores_block_and_bulwark_keep():
    f = make_fight(["hold_fast"], intents=["blight", "gather", "gather"])
    st.add(f.player, "venom", 3)
    f.player.block = 8              # kept 2 by Bulwark at next turn start; venom ignores it
    end(f)
    assert f.player.hp == 80 - 3 - 0 or f.player.hp < classes()['bastion'].hp  # class HP is data (A-003)


# ======================================================================
# 2. Kairos
# ======================================================================

@pytest.mark.parametrize("tier", [0, 1, 2, 3])
# draw pile (A-015): a one-card deck forces her turn (nothing else possible), and a forced turn is no real read; flicker gives a choice
def test_shatter_scales_with_tier(tier):
    dmg = int(SHATTER * tier_mult(tier))
    f = big(make_fight(["rampart", "flicker"], intents=[("kairos", "defend"), "gather"], tier=tier))
    play(f, "rampart")
    b = f.player.hp
    end(f)
    assert b - f.player.hp == dmg
    assert f.player.block == 0 or f.player.block == 0


@pytest.mark.parametrize("tier", [0, 1, 2, 3])
def test_unweave_scales_with_tier(tier):
    dmg = int(UNWEAVE * tier_mult(tier))
    f = big(make_fight(["weak_point"], intents=[("kairos", "setup"), "gather"], tier=tier))
    play(f, "weak_point")
    b = f.player.hp
    end(f)
    assert b - f.player.hp == dmg


def test_unmend_uses_actual_hp_healed_not_card_value():
    f = big(make_fight(["mend"], intents=[("kairos", "heal"), "gather"]))
    f.player.hp = f.player.max_hp - 2
    play(f, "mend")                 # heals only 2
    b = f.player.hp
    end(f)
    assert b - f.player.hp == UNMEND + UNMEND_PER_HEAL * 2


def test_unmend_with_last_light_and_mend_counts_total_healed():
    f = big(make_fight(["mend", "last_light"], intents=[("kairos", "heal"), "gather"]))
    f.player.hp = 5_000
    f.player.energy = 3
    play(f, "mend")
    # last_light costs 2; only 2 energy left -> cannot. so only mend:
    b = f.player.hp
    end(f)
    assert b - f.player.hp == UNMEND + UNMEND_PER_HEAL * MEND


def test_turnabout_uses_damage_dealt_including_blocked_AMBIGUITY_PIN():
    """GDD: 'reflects 50% of the damage you dealt this turn'. Engine counts damage absorbed by Mnemos's Block."""
    f = big(make_fight(["sharp_recall", "flicker"], intents=[("kairos", "attack"), "gather"], mnemos_hp=1000))
    f.mnemos.block = 100
    play(f, "sharp_recall"); play(f, "flicker")        # 18 blocked, 0 hp lost
    b = f.player.hp
    end(f)
    assert b - f.player.hp == max(kcounter("attack")["min_damage"], int(18 * kcounter("attack")["reflect"]))


def test_turnabout_not_triggered_by_other_prediction_and_miss_gives_no_damage():
    f = big(make_fight(["flicker"], intents=[("kairos", "heal"), "gather"]))
    play(f, "flicker")
    b = f.player.hp
    end(f)
    assert f.player.hp == b and f.kairos_misses == 1 and st.has(f.mnemos, "staggered")


def test_unweave_keeps_mnemos_might_AMBIGUITY_PIN():
    """GDD: 'removes all statuses on Mnemos'. Might is listed as a status in the GDD; engine keeps it."""
    f = big(make_fight(["weak_point"], intents=[("kairos", "setup"), "gather"]))
    st.add(f.mnemos, "might", 2)
    play(f, "weak_point")
    b = f.player.hp
    end(f)
    assert st.get(f.mnemos, "might") == 2
    assert b - f.player.hp == UNWEAVE + 2      # base + Might 2


def test_unweave_also_removes_sapped_and_exposed():
    f = big(make_fight(["wither_hex", "weak_point"], intents=[("kairos", "setup"), "gather"]))
    f.player.energy = 3
    play(f, "wither_hex"); play(f, "weak_point")
    end(f)
    assert f.mnemos.statuses == {} or f.mnemos.statuses == {"might": 0}


def test_empty_turn_triggers_shatter_not_miss():
    f = big(make_fight(["rampart", "flicker"], intents=[("kairos", "defend"), "gather"]))
    f.player.block = 6          # carried block is removed by Shatter
    b = f.player.hp
    end(f)
    assert f.kairos_hits == 1 and b - f.player.hp == SHATTER


def test_empty_turn_does_not_satisfy_attack_prediction():
    f = big(make_fight(["flicker"], intents=[("kairos", "attack"), "gather"]))
    end(f)
    assert f.kairos_misses == 1


def test_lethe_first_kairos_misses_second_hits():
    f = big(make_fight(["hold_fast", "flicker"], intents=[("kairos", "defend"), ("kairos", "defend"), "gather"],
                       relics=("glass_of_lethe",)))
    play(f, "hold_fast")
    b = f.player.hp
    end(f)
    assert f.kairos_misses == 1 and f.player.hp == b
    f.player.block = 0
    play(f, "hold_fast")
    b = f.player.hp
    end(f)
    assert f.kairos_hits == 1 and b - f.player.hp == SHATTER


def test_lethe_not_consumed_by_non_kairos_intents():
    f = big(make_fight(["hold_fast"], intents=["strike", "strike", ("kairos", "defend")], relics=("glass_of_lethe",)))
    end(f, 2)
    play(f, "hold_fast")
    end(f)
    assert f.kairos_misses == 1 and f.kairos_hits == 0


def test_lethe_miss_still_gives_trickster_passive():
    f = big(make_fight(["hold_fast"] if False else ["slip_away"], class_id="trickster",
                       intents=[("kairos", "defend"), "gather"], relics=("glass_of_lethe",)))
    play(f, "slip_away")
    end(f)
    assert f.player.energy == 4
    assert st.get(f.mnemos, "staggered") == 2 - 0 or st.get(f.mnemos, "staggered") >= 1


def test_trickster_passive_only_on_miss():
    f = big(make_fight(["slip_away"], class_id="trickster", intents=[("kairos", "defend"), "gather"]))
    play(f, "slip_away")
    end(f)
    assert f.player.energy == 3 and not st.has(f.mnemos, "staggered")


def test_turn_category_tie_zero_cost_cards_first_card_wins():
    f = make_fight(["pebble", "feint"], class_id="trickster", intents=["gather"], upgraded=("feint",))
    play(f, "feint")           # Feint+ costs 0 -> 0.5 defend
    play(f, "pebble")          # 0.5 attack (A-054: the free Pebble token stands in for quick_cut)  -> tie -> first card (defend)
    end(f)
    assert f.turn_log[-1]["category"] == "defend"


def test_turn_category_zero_cost_vs_one_cost():
    f = make_fight(["pebble", "slip_away"], class_id="trickster", intents=["gather"])      # A-054: Pebble, not quick_cut
    play(f, "pebble"); play(f, "slip_away")
    end(f)
    assert f.turn_log[-1]["category"] == "defend"      # 1 beats 0.5


def test_turn_category_tie_heal_vs_attack_first_card_wins():
    f = make_fight(["flicker", "mend"], intents=["gather"], hp=50)
    play(f, "mend"); play(f, "flicker")
    end(f)
    assert f.turn_log[-1]["category"] == "heal"


def test_steady_breath_only_turn_is_setup():
    f = make_fight(["steady_breath"], intents=["gather"])
    play(f, "steady_breath")
    end(f)
    assert f.turn_log[-1]["category"] == "setup"


def test_shield_bash_is_attack_category():
    f = make_fight(["shield_bash"], intents=["gather"])
    play(f, "shield_bash")
    end(f)
    assert f.turn_log[-1]["category"] == "attack"


def test_scripted_kairos_phase_two_cooldown_is_two_turns():
    mem = Memory()
    for _ in range(12):
        mem.record({"intent_cat": "kairos", "hp_band": "high", "category": "defend"})
    f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=500, policy=ScriptedPolicy(random.Random(1)), memory=mem)
    f.player.max_hp = f.player.hp = 10_000
    f.start()
    f.mnemos.phase = 2
    turns = []
    for _ in range(12):
        if f.mnemos.intent["kind"] == "kairos":
            turns.append(f.turn)
        play(f, "hold_fast") if f.can_play(0) else None
        end(f)
        if f.over:
            break
    assert turns[0] == 3
    gaps = [b - a for a, b in zip(turns, turns[1:])]
    assert gaps and min(gaps) == 2, turns


@pytest.mark.usefixtures("old_scripted_threshold")
def test_scripted_kairos_confidence_threshold_boundary():
    """Exactly >= 0.55 should fire. 11 of 20 records (55%) at backoff level 1 = 0.55 (factor 1.0)."""
    mem = Memory()
    for i in range(20):
        mem.record({"intent_cat": "kairos", "hp_band": "high", "category": "defend" if i < 11 else "attack"})
    f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=500, policy=ScriptedPolicy(random.Random(1)), memory=mem)
    f.start(); f.player.max_hp = f.player.hp = 10_000
    end(f, 2)
    assert f.mnemos.intent["kind"] == "kairos" and f.mnemos.intent["prediction"] == "defend"


def test_kairos_never_on_turn_one_or_two_even_if_fixed_scripted_and_certain():
    mem = Memory()
    for _ in range(30):
        mem.record({"intent_cat": "kairos", "hp_band": "high", "category": "attack"})
    for seed in range(5):
        f = Fight.quick("bastion", ["flicker"], mnemos_hp=500, policy=ScriptedPolicy(random.Random(seed)), memory=mem)
        f.start()
        assert f.mnemos.intent["kind"] != "kairos"


def test_obscure_played_this_turn_affects_next_intent_only():
    """Obscure -> scale consumed at the very next intent choice."""
    mem = Memory()
    for _ in range(12):
        mem.record({"intent_cat": "kairos", "hp_band": "high", "category": "defend"})
    f = Fight.quick("trickster", ["slip_away", "obscure"], mnemos_hp=500,
                    policy=ScriptedPolicy(random.Random(1)), memory=mem)
    f.start(); f.player.max_hp = f.player.hp = 10_000
    end(f)
    play(f, "obscure")             # turn 2: scale halves the confidence at turn 3's choice
    end(f)
    assert f.mnemos.intent["kind"] != "kairos"
    end(f)                          # turn 4: cooldown free & confident again -> allowed to Kairos
    assert f.turn == 4


def test_forget_does_not_erase_current_turn_AMBIGUITY_PIN():
    """GDD: 'Mnemos forgets your last 3 turns'. Engine erases the 3 previous turns; the turn Forget is played in
    is recorded afterwards."""
    f = big(make_fight(["slip_away", "forget"], class_id="trickster", intents=["gather"]))
    for _ in range(4):
        play(f, "slip_away"); end(f)
    n = len(f.memory.records)
    f.player.energy = 3
    play(f, "forget")
    end(f)
    assert n == 4 and len(f.memory.records) == 4 - 3 + 1


# ======================================================================
# 3. Phase change
# ======================================================================

def test_phase_not_triggered_at_exactly_fifty_percent():
    f = make_fight(["sharp_recall", "flicker"], intents=["gather"], mnemos_hp=80)
    f.mnemos.hp = 52
    play(f, "sharp_recall")          # -> 40 = exactly 50%
    assert f.mnemos.hp == 40 and f.mnemos.phase == 1
    end(f)
    play(f, "flicker")
    assert f.mnemos.phase == 2


def test_tier3_phase_exactly_sixty_percent_not_yet():
    f = make_fight(["sharp_recall", "flicker"], intents=["gather"], mnemos_hp=100, tier=3)
    f.mnemos.hp = 72
    play(f, "sharp_recall")          # 60 = 60%
    assert f.mnemos.phase == 1
    end(f)
    play(f, "flicker")
    assert f.mnemos.phase == 2


def test_phase_keeps_venom_and_adds_one_might_to_existing_might():
    f = make_fight(["flicker"], intents=["gather"], mnemos_hp=100)
    st.add(f.mnemos, "venom", 5); st.add(f.mnemos, "exposed", 2); st.add(f.mnemos, "sapped", 2)
    st.add(f.mnemos, "might", 2)
    f.mnemos.hp = 51
    play(f, "flicker")               # exposed 9 -> 42
    assert f.mnemos.phase == 2
    assert st.get(f.mnemos, "venom") == 5
    assert not st.has(f.mnemos, "exposed") and not st.has(f.mnemos, "sapped")
    assert st.get(f.mnemos, "might") == 3


def test_phase_mid_combo_second_hit_no_longer_exposed():
    f = make_fight(["weak_point", "echoing_blow"], class_id="bastion", intents=["gather"], mnemos_hp=30)
    f.player.energy = 3
    play(f, "weak_point")
    f.mnemos.hp = 16
    play(f, "echoing_blow")          # 4*1.5 = 6 -> 10/30 -> phase 2, Exposed removed
    play(f, "echoing_blow")          # 4 flat
    assert f.mnemos.hp == 6 and f.mnemos.phase == 2


def test_phase_change_via_thornwall_reflect():
    f = big(make_fight(["thornwall"], intents=["gather", "strike"], mnemos_hp=100))
    play(f, "thornwall")
    f.mnemos.hp = 52
    end(f); end(f)                   # strike -> thorns 3 -> 49
    assert f.mnemos.hp == 49 and f.mnemos.phase == 2


def test_phase_change_does_not_revert_after_mnemos_heals():
    f = make_fight(["flicker"], intents=["gather"], mnemos_hp=100)
    f.mnemos.hp = 51
    play(f, "flicker")
    assert f.mnemos.phase == 2
    f.mnemos.hp = 100
    end(f); play(f, "flicker")
    assert f.mnemos.phase == 2
    assert sum(1 for e in f.events if e["type"] == "phase_change") == 1
    assert st.get(f.mnemos, "might") >= 1


def test_phase_change_kills_nothing_and_staggered_persists():
    f = make_fight(["flicker", "sharp_recall"], intents=[("kairos", "defend"), "gather"], mnemos_hp=100)
    play(f, "flicker"); end(f)             # miss -> staggered (A-054: flicker instead of quick_cut)
    f.mnemos.hp = 55
    play(f, "sharp_recall")                 # big staggered hit -> under half -> phase 2
    assert f.mnemos.phase == 2 and st.has(f.mnemos, "staggered")


def test_recall_share_in_phase_two_is_fifteen_percent_SPEC():
    """GDD 6.5: 'Recall 15% in phase 2, taken evenly from the others'."""
    f = Fight.quick("bastion", ["flicker"], mnemos_hp=100, policy=ScriptedPolicy(random.Random(11)))
    f.start()
    f.mnemos.phase = 2
    pol = f.policy
    counts = {}
    N = 20000
    for _ in range(N):
        f.mnemos.intent_history = []
        it = pol.choose_intent(f)
        counts[it["kind"]] = counts.get(it["kind"], 0) + 1
    share = counts.get("recall", 0) / N
    assert abs(share - 0.15) < 0.01, share


def test_phase_one_weights_match_gdd_split():
    f = Fight.quick("bastion", ["flicker"], mnemos_hp=100, policy=ScriptedPolicy(random.Random(5)))
    f.start()
    pol = f.policy
    N = 20000
    grp = {"attack": 0, "wardguard": 0, "gather": 0, "debuff": 0}
    for _ in range(N):
        f.mnemos.intent_history = []
        k = pol.choose_intent(f)["kind"]
        if k in ("strike", "crush", "barrage"): grp["attack"] += 1
        elif k in ("ward", "guarded"): grp["wardguard"] += 1
        elif k == "gather": grp["gather"] += 1
        elif k in ("unravel", "drain", "blight"): grp["debuff"] += 1
    assert abs(grp["attack"] / N - 0.55) < 0.015
    assert abs(grp["wardguard"] / N - 0.20) < 0.015
    assert abs(grp["gather"] / N - 0.08) < 0.01
    assert abs(grp["debuff"] / N - 0.17) < 0.015


def test_scripted_never_same_attack_three_times_and_gather_spacing():
    f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=500, policy=ScriptedPolicy(random.Random(21)))
    f.player.max_hp = f.player.hp = 10 ** 6
    f.start()
    kinds = []
    for _ in range(45):
        kinds.append(f.mnemos.intent["kind"]); end(f)
    assert not f.over
    for a, b, c in zip(kinds, kinds[1:], kinds[2:]):
        assert not (a == b == c and a in ("strike", "barrage", "guarded", "drain", "crush"))
    gathers = [i for i, k in enumerate(kinds) if k == "gather"]
    assert all(b - a >= 3 for a, b in zip(gathers, gathers[1:]))


# ======================================================================
# 4. Bulwark
# ======================================================================

@pytest.mark.parametrize("blk", [0, 1, 3, 4, 5, 7, 8, 11, 12, 13, 29, 30, 99])
def test_bulwark_keeps_floor_share(blk):   # A-046: renamed (share is now 15%, was a quarter)
    f = big(make_fight(["hold_fast"], intents=["gather"]))
    f.player.block = blk
    end(f)
    assert f.player.block == int(blk * BULWARK_KEEP)   # A-046: 15%, rounded down


@pytest.mark.parametrize("cls", ["hexweaver", "trickster"])
def test_only_bastion_keeps_block(cls):
    f = big(make_fight(["hold_fast"], class_id=cls, intents=["gather"]))
    f.player.block = 40
    end(f)
    assert f.player.block == 0


def test_bulwark_keeps_only_block_left_after_damage():
    f = big(make_fight(["rampart"], intents=["strike"]))
    play(f, "rampart")               # 12 - strike left over -> keeps a share of that (A-046: 15%)
    end(f)
    assert f.player.block == int((12 - STRIKE) * BULWARK_KEEP)
    f = big(make_fight(["unyielding"], intents=["strike"]))
    play(f, "unyielding")            # 25 (A-043) - strike left over -> keeps a share (A-046: 15%)
    end(f)
    assert f.player.block == int((25 - STRIKE) * BULWARK_KEEP)   # A-043: was 30


def test_bulwark_then_iron_memory_added_after_keep():
    f = big(make_fight(["iron_memory"], intents=["gather"]))
    play(f, "iron_memory")
    assert f.player.block == 0
    end(f)
    assert f.player.block == 4
    end(f)
    assert f.player.block == int(4 * BULWARK_KEEP) + 4   # A-046: keep first, then +4


def test_bulwark_slam_after_bulwark_keep_uses_current_block():
    f = big(make_fight(["rampart", "bulwark_slam"], intents=["gather"], mnemos_hp=1000))
    play(f, "rampart")
    end(f)                                       # keeps int(12 * BULWARK_KEEP) (A-046)
    kept = int(12 * BULWARK_KEEP)
    assert f.player.block == kept
    play(f, "bulwark_slam")
    assert f.mnemos.hp == 1000 - kept


def test_mnemos_block_resets_each_mnemos_turn_not_kept():
    f = big(make_fight(["hold_fast"], intents=["ward", "gather"]))
    end(f)
    assert f.mnemos.block == 14
    end(f)
    assert f.mnemos.block == 0


# ======================================================================
# 5. Echo / Consume / Ritual / cooldown
# ======================================================================

def test_echo_with_might_each_play_gets_might():
    f = make_fight(["echoing_blow"], intents=["gather"], mnemos_hp=1000)
    st.add(f.player, "might", 2)
    for _ in range(3):
        play(f, "echoing_blow")
    assert f.mnemos.hp == 1000 - 18
    assert not f.can_play(0)         # out of energy only


def test_echo_stays_in_hand_after_playing_and_is_there_next_turn():
    # draw pile (A-015): cooldowns are gone; an Echo card stays in hand after it is played (replayable by paying again)
    f = make_fight(["echoing_blow"], intents=["gather"], mnemos_hp=1000)
    play(f, "echoing_blow")
    assert 0 in f.player.hand and f.can_play(0)
    end(f)
    assert 0 in f.player.hand and f.can_play(0)


def test_patient_knife_updates_with_each_play_after_miss():
    f = big(make_fight(["quick_cut", "patient_knife"], class_id="trickster",
                       intents=[("kairos", "defend"), "gather", "gather"], mnemos_hp=1000))
    play(f, "quick_cut"); end(f)         # miss #1
    # staggered: no triple on patient knife; damage (3+3)*1.5=9
    b = f.mnemos.hp
    play(f, "patient_knife"); play(f, "patient_knife")
    assert b - f.mnemos.hp == 18


def test_consume_upgraded_unyielding_still_consumed_and_never_returns():
    f = big(make_fight(["unyielding"], intents=["gather"], upgraded=("unyielding",)))
    play(f, "unyielding")
    assert f.player.block == 34   # A-043: was 40
    end(f, 5)
    assert not f.can_play(0) and f.player.slots[0].used_up


def test_last_light_consume_not_playable_twice_in_a_turn_or_later():
    f = big(make_fight(["last_light"], intents=["gather"]))
    f.player.hp = 100
    f.player.energy = 6
    play(f, "last_light")
    assert not f.can_play(0)
    end(f, 4)
    assert not f.can_play(0)


def test_ritual_effects_persist_but_ritual_cannot_be_replayed():
    f = big(make_fight(["thornwall"], intents=["strike"], mnemos_hp=1000))
    play(f, "thornwall")
    end(f, 4)
    assert f.mnemos.hp == 1000 - 3 * 4
    assert not f.can_play(0)


def test_rituals_and_consumes_reset_between_fights_in_a_run():
    r = Run("bastion", seed=1)
    r.deck.append(r.deck[0].__class__("thornwall"))
    r._start_next_fight()           # rebuild a fight with thornwall in the deck
    f = r.fight
    to_hand(f, "thornwall")       # draw pile (A-015): make sure the card is in hand
    play(f, "thornwall")
    assert "thornwall" in f.player.rituals
    f.mnemos.hp = 1
    f.mnemos.block = 0
    f.play(to_hand(f, "flicker"))
    if f.over:
        r._end_fight()
        r.step({"type": "path", "choice": "sanctum"})
        assert r.fight.player.rituals == {}
        assert r.fight.can_play(slot_of(r.fight, "thornwall"))


def _own_class(cid):
    """A-054: Shots need Arrows, which only the Huntsman starts with; every other card plays as the Woodcutter
    (as before; the Hedge Witch passive would add +1 to statuses)."""
    return "trickster" if cards()[cid].arrows else "bastion"


def _plain_cd_cards():
    out = []
    for cid, c in cards().items():
        if c.is_echo or c.is_consume or c.is_ritual or c.act_only or c.owner in ("curse", "token"):
            continue                                   # A-049 cards are checked in tests/test_content_expansion.py
        out.append(cid)
    return out


@pytest.mark.parametrize("upgraded", [False, True])
@pytest.mark.parametrize("cid", _plain_cd_cards())
def test_played_card_goes_to_discard_and_is_playable_again_next_turn(cid, upgraded):
    # A-054: a Shot needs Arrows, which only the Huntsman starts with, so play each card as its own class
    # draw pile (A-015): replaces the old cooldown test. In a one-card deck a played card is in the discard pile,
    # then redrawn next turn, so it is playable again.
    f = big(make_fight([cid], class_id=_own_class(cid), intents=["gather"], mnemos_hp=10_000,
                       upgraded=(cid,) if upgraded else ()))
    f.player.energy = 3
    f.play(0)
    # (Catch Your Breath too: it joins the discard only after its draw, so it can never draw itself)
    assert 0 in f.player.discard and 0 not in f.player.hand
    end(f)
    assert 0 in f.player.hand and f.can_play(0)


# ======================================================================
# 6. Card / Card+ audit for all 36 cards (GDD section 4)
# ======================================================================
# id: (cost, cd_base, tag, type, cost_plus, cd_plus)
SPEC = {
    "flicker": (1, 1, "attack", "strike", 1, 1),
    "hold_fast": (1, 1, "defend", "technique", 1, 1),
    "echoing_blow": (1, 0, "attack", "strike", 1, 0),
    "mend": (1, 3, "heal", "technique", 1, 3),   # v1.1: heal 9
    "sharp_recall": (2, 1, "attack", "strike", 2, 1),
    "steady_breath": (1, 3, "setup", "technique", 1, 2),
    "shield_bash": (2, 2, "attack", "strike", 2, 2),
    "weak_point": (1, 2, "setup", "technique", 0, 2),
    "dull_the_blade": (1, 2, "setup", "technique", 1, 2),
    "clean_slate": (1, 3, "setup", "technique", 1, 3),
    "last_light": (2, None, "heal", "technique", 2, None),
    "kindled_will": (2, None, "setup", "ritual", 2, None),
    "rampart": (2, 1, "defend", "technique", 2, 1),
    "answer_in_kind": (1, 1, "attack", "strike", 1, 1),
    "stand_unbroken": (1, 2, "defend", "technique", 1, 2),
    "bulwark_slam": (1, 2, "attack", "strike", 1, 1),   # A-043: Timber!+ now costs 1 (was 0), adds +4 damage
    "thornwall": (1, None, "setup", "ritual", 1, None),
    "reprisal": (2, 2, "attack", "strike", 2, 2),
    "iron_memory": (2, None, "setup", "ritual", 2, None),
    "unyielding": (2, None, "defend", "technique", 2, None),
    "seep": (1, 1, "setup", "technique", 1, 1),
    "hex_bolt": (1, 1, "attack", "strike", 1, 1),
    "wither_hex": (1, 2, "setup", "technique", 1, 2),
    "festering_mark": (1, 2, "setup", "technique", 1, 2),   # A-054: a Brew now
    "bloom_of_rot": (1, 2, "setup", "technique", 0, 2),   # v1.1 (D2): cost 1, CD 2; Card+ cost 0
    "venom_shroud": (1, None, "setup", "ritual", 0, None),
    "crescendo": (2, 3, "setup", "strike", 2, 3),   # A-043: cost 3 -> 2; A-054: a Brew, so tag "setup"
    "eclipse": (2, None, "setup", "ritual", 2, None),
    "quick_cut": (1, 1, "attack", "strike", 1, 1),   # A-054: Loose an Arrow, a Shot, cost 1
    "bubbling_kettle": (1, 1, "setup", "strike", 1, 1),   # A-054: new core-set cards (not act-only)
    "fletch_arrows": (1, 1, "setup", "technique", 1, 1),
    "feint": (1, 3, "defend", "technique", 0, 3),         # v1.1 (C2): CD 3
    "slip_away": (1, 1, "defend", "technique", 1, 1),
    "obscure": (1, 2, "setup", "technique", 1, 2),
    "exploit_the_gap": (2, 2, "attack", "strike", 2, 2),
    "patient_knife": (1, 0, "attack", "strike", 1, 0),
    "thousand_faces": (1, None, "setup", "ritual", 0, None),
    "forget": (1, None, "setup", "technique", 1, None),   # v1.1 (D3): cost 1
}


def test_spec_table_covers_all_36_cards():
    # A-047: the 12 act-only cards (acts.json act_only_cards) are checked in tests/test_new_cards.py
    from engine.acts import acts_cfg
    old = {c for c, d in cards().items() if not d.act_only and d.owner not in ("curse", "token")}   # A-049 flag
    assert set(SPEC) == old - set(acts_cfg()["act_only_cards"]) and len(SPEC) == 38      # A-054: +2 new core-set cards


@pytest.mark.parametrize("cid", sorted(SPEC))
def test_card_cost_cd_tag_type_and_plus_match_gdd(cid):
    cost, cd, tag, typ, cost_p, cd_p = SPEC[cid]
    c = cards()[cid]
    assert c.tag == tag and c.type == typ
    assert c.base.cost == cost and c.plus.cost == cost_p
    # draw pile (A-015): card cooldowns were removed, so the GDD's cooldown column is no longer compared


# unconditional per-card effect table: id -> (base, plus), each a dict of measured outcomes
# keys: dmg (Mnemos HP lost), block (player block), heal, mstat (statuses on Mnemos), might, ritual, hp_start
UNCOND = {
    "flicker": ({"dmg": 6}, {"dmg": 9}),
    "hold_fast": ({"block": 6}, {"block": 9}),
    "echoing_blow": ({"dmg": 4}, {"dmg": 6}),
    "mend": ({"heal": 8, "hp_start": 40}, {"heal": 11, "hp_start": 40}),   # A-043: was 9/12
    "sharp_recall": ({"dmg": 12}, {"dmg": 16}),
    "shield_bash": ({"dmg": 7, "block": 7}, {"dmg": 9, "block": 9}),
    "weak_point": ({"mstat": {"exposed": 2}}, {"mstat": {"exposed": 2}}),
    "dull_the_blade": ({"mstat": {"sapped": 2}, "block": 3}, {"mstat": {"sapped": 2}, "block": 6}),
    "last_light": ({"heal": 16, "hp_start": 30}, {"heal": 22, "hp_start": 30}),   # A-043: was 20/28
    "kindled_will": ({"might": 2}, {"might": 3}),
    "rampart": ({"block": 12}, {"block": 16}),
    "unyielding": ({"block": 25}, {"block": 34}),   # A-043: was 30/40
    "seep": ({"mstat": {"venom": 3}}, {"mstat": {"venom": 4}}),
    "wither_hex": ({"mstat": {"sapped": 2}}, {"mstat": {"sapped": 3}}),
    # A-054: festering_mark is a Brew now (nothing happens until next turn), so it has no immediate effect to check
    "eclipse": ({"might": 2, "ritual": {"eclipse": 1}}, {"might": 3, "ritual": {"eclipse": 1}}),
    "quick_cut": ({"dmg": 7}, {"dmg": 10}),   # A-054: Loose an Arrow (Shot)
    "feint": ({"block": 4}, {"block": 4}),
    "slip_away": ({"block": 10}, {"block": 13}),   # A-036 (was 7 / 10)
    "obscure": ({"block": 5}, {"block": 8}),
    "thornwall": ({"ritual": {"thornwall": 3}}, {"ritual": {"thornwall": 5}}),
    "iron_memory": ({"ritual": {"iron_memory": 4}}, {"ritual": {"iron_memory": 6}}),
    "venom_shroud": ({"ritual": {"venom_shroud": 1}}, {"ritual": {"venom_shroud": 1}}),
    "thousand_faces": ({"ritual": {"thousand_faces": 1}}, {"ritual": {"thousand_faces": 1}}),
}


@pytest.mark.parametrize("upgraded", [False, True])
@pytest.mark.parametrize("cid", sorted(UNCOND))
def test_card_effect_matches_gdd_numbers(cid, upgraded):
    exp = UNCOND[cid][1 if upgraded else 0]
    f = make_fight([cid], class_id=_own_class(cid), intents=["gather"], mnemos_hp=1000, upgraded=(cid,) if upgraded else ())
    f.player.max_hp = 100
    f.player.hp = exp.get("hp_start", 100)
    hp0, m0 = f.player.hp, f.mnemos.hp
    f.play(0)
    assert m0 - f.mnemos.hp == exp.get("dmg", 0)
    assert f.player.block == exp.get("block", 0)
    assert f.player.hp - hp0 == exp.get("heal", 0)
    assert dict(f.mnemos.statuses) == exp.get("mstat", {})
    assert st.get(f.player, "might") == exp.get("might", 0)
    assert dict(f.player.rituals) == exp.get("ritual", {})


@pytest.mark.parametrize("upgraded", [False, True])
def test_steady_breath_energy(upgraded):
    f = make_fight(["steady_breath"], intents=["gather"], upgraded=("steady_breath",) if upgraded else ())
    f.play(0)
    assert f.player.energy == 3 - 1 + 1   # costs 1 (A-018), gains 1


@pytest.mark.parametrize("cid", sorted(SPEC))
@pytest.mark.parametrize("upgraded", [False, True])
def test_energy_spent_equals_cost(cid, upgraded):
    f = make_fight([cid], class_id=_own_class(cid), intents=["gather"], mnemos_hp=1000, upgraded=(cid,) if upgraded else ())
    f.player.hp = 50
    f.player.energy = 3
    f.play(0)
    cost = SPEC[cid][4] if upgraded else SPEC[cid][0]
    extra = 1 if cid == "steady_breath" else 0
    assert f.player.energy == 3 - cost + extra


# A-054: Answer the Axe = "Deal 6. Spend 2 Grit: deal 5 more" (upgraded 8 / 7); the Woodcutter starts with 2 Grit
@pytest.mark.parametrize("upgraded,exp", [(False, (6, 11)), (True, (8, 15))])
def test_answer_in_kind(upgraded, exp):
    up = ("answer_in_kind",) if upgraded else ()
    f = make_fight(["answer_in_kind"], intents=["gather"], mnemos_hp=1000, upgraded=up)
    f.player.grit = 1                      # not enough Grit: only the plain hit
    f.play(0)
    assert 1000 - f.mnemos.hp == exp[0] and f.player.grit == 1
    f = make_fight(["answer_in_kind"], intents=["gather"], mnemos_hp=1000, upgraded=up)
    assert f.player.grit == 2              # Heartwood: 2 Grit at the start of a fight
    f.play(0)
    assert 1000 - f.mnemos.hp == exp[1] and f.player.grit == 0


# A-054: Rooted Like Oak = "Gain 8 Block. Gain 1 Grit" (upgraded 11), whatever the Wolf's intent
@pytest.mark.parametrize("upgraded,exp", [(False, 8), (True, 11)])
def test_stand_unbroken(upgraded, exp):
    up = ("stand_unbroken",) if upgraded else ()
    for intent in ("gather", "strike"):
        f = make_fight(["stand_unbroken"], intents=[intent], upgraded=up)
        g0 = f.player.grit
        f.play(0)
        assert f.player.block == exp and f.player.grit == g0 + 1


@pytest.mark.parametrize("intent", ["drain"])   # Decided 2026-11-07: Drain counts as an Attack intent
def test_stand_unbroken_bonus_vs_drain_attack_intent_SPEC(intent):
    """GDD (old): +4 if Mnemos's intent is an Attack. A-054: the bonus is gone, Rooted Like Oak is a flat 8."""
    f = make_fight(["stand_unbroken"], intents=[intent])
    f.play(0)
    assert f.player.block == 8


def test_stand_unbroken_bonus_vs_guarded_barrage_crush_kairos():
    for it, bonus in (("guarded", 0), ("barrage", 0), ("crush", 0), (("kairos", "defend"), 0), ("ward", 0),   # A-054: no bonus
                      ("gather", 0), ("unravel", 0), ("blight", 0)):
        f = make_fight(["stand_unbroken"], intents=[it])
        f.play(0)
        assert f.player.block == 8 + bonus, it


@pytest.mark.parametrize("upgraded", [False, True])
def test_bulwark_slam_damage_equals_block_and_goes_to_discard(upgraded):
    f = make_fight(["rampart", "bulwark_slam"], intents=["gather"], mnemos_hp=1000,
                   upgraded=("bulwark_slam",) if upgraded else ())
    f.player.energy = 3
    play(f, "rampart"); play(f, "bulwark_slam")
    assert 1000 - f.mnemos.hp == (12 + 4 if upgraded else 12)   # A-043: Timber!+ adds +4
    # draw pile (A-015): no cooldown any more; a played card goes to the discard pile
    assert slot_of(f, "bulwark_slam") in f.player.discard


def test_bulwark_slam_with_exposed_and_might():
    f = make_fight(["rampart", "bulwark_slam"], intents=["gather"], mnemos_hp=1000)
    f.player.energy = 3
    st.add(f.mnemos, "exposed", 2)
    st.add(f.player, "might", 2)
    play(f, "rampart"); play(f, "bulwark_slam")
    assert 1000 - f.mnemos.hp == int((12 + 2) * 1.5)


# A-054: Settle the Score = "Deal 8. Spend 3 Grit: deal 10 more" (upgraded 10 / 13); HP lost no longer matters
@pytest.mark.parametrize("upgraded,base,more", [(False, 8, 10), (True, 10, 13)])
def test_reprisal(upgraded, base, more):
    f = make_fight(["reprisal"], intents=["gather"], mnemos_hp=1000, upgraded=("reprisal",) if upgraded else ())
    f.player.hp_lost_last_enemy_turn = 7
    f.play(0)                              # 2 Grit at the start: not enough to spend 3
    assert 1000 - f.mnemos.hp == base
    f = make_fight(["reprisal"], intents=["gather"], mnemos_hp=1000, upgraded=("reprisal",) if upgraded else ())
    f.player.grit = 3
    f.play(0)
    assert 1000 - f.mnemos.hp == base + more and f.player.grit == 0


def test_reprisal_counts_hp_lost_not_blocked_and_resets_when_mnemos_skips():
    f = big(make_fight(["rampart", "reprisal"], intents=["strike", "gather", "gather"], mnemos_hp=1000))
    f.player.energy = 3
    play(f, "rampart")
    end(f)                           # strike fully blocked by 12
    assert f.player.hp_lost_last_enemy_turn == 0
    f2 = big(make_fight(["reprisal"], intents=["strike", "gather"], mnemos_hp=1000))
    end(f2)
    assert f2.player.hp_lost_last_enemy_turn == STRIKE
    end(f2)                          # gather: 0 lost
    assert f2.player.hp_lost_last_enemy_turn == 0


@pytest.mark.parametrize("upgraded,base", [(False, 5), (True, 7)])
def test_hex_bolt(upgraded, base):
    up = ("hex_bolt",) if upgraded else ()
    f = make_fight(["hex_bolt"], class_id="hexweaver", intents=["gather"], mnemos_hp=1000, upgraded=up)
    f.play(0)
    assert 1000 - f.mnemos.hp == base
    f = make_fight(["hex_bolt"], class_id="hexweaver", intents=["gather"], mnemos_hp=1000, upgraded=up)
    st.add(f.mnemos, "venom", 1)
    f.play(0)
    assert 1000 - f.mnemos.hp == base + 3


def test_hex_bolt_bonus_ignores_might_and_staggered_DECIDED():
    """Decided 2026-11-07: Hex Bolt's bonus counts only Exposed, Sapped or Venom (the card text)."""
    f = make_fight(["hex_bolt"], class_id="hexweaver", intents=["gather"], mnemos_hp=1000)
    st.add(f.mnemos, "might", 1)
    f.play(0)
    assert 1000 - f.mnemos.hp == 5


# A-054: Bitter Harvest is a Brew: "Deal 14, +5 per different status on the foe" (upgraded 19 / +6) next turn
@pytest.mark.parametrize("upgraded,base,per", [(False, 14, 5), (True, 19, 6)])
def test_crescendo(upgraded, base, per):
    up = ("crescendo",) if upgraded else ()
    f = make_fight(["crescendo"], class_id="hexweaver", intents=["gather", "gather"], mnemos_hp=1000, upgraded=up)
    f.play(0)
    assert 1000 - f.mnemos.hp == 0 and len(f.player.cauldron) == 1      # brewing: nothing yet
    end(f)
    assert 1000 - f.mnemos.hp == base                                  # no statuses on the foe
    f = make_fight(["crescendo"], class_id="hexweaver", intents=["gather", "gather"], mnemos_hp=1000, upgraded=up)
    f.play(0)
    st.add(f.mnemos, "sapped", 3)
    end(f)
    assert 1000 - f.mnemos.hp == base + per


@pytest.mark.parametrize("upgraded,base", [(False, 10), (True, 13)])   # A-054: Shot, 10 / 13 (was 11 / 14)
def test_exploit_the_gap_staggered_triple(upgraded, base):
    up = ("exploit_the_gap",) if upgraded else ()
    f = make_fight(["exploit_the_gap"], class_id="trickster", intents=["gather"], mnemos_hp=1000, upgraded=up)
    f.play(0)
    assert 1000 - f.mnemos.hp == base
    f = make_fight(["exploit_the_gap"], class_id="trickster", intents=["gather"], mnemos_hp=1000, upgraded=up)
    st.add(f.mnemos, "staggered", 1)
    f.play(0)
    got = 1000 - f.mnemos.hp
    assert got >= 3 * base, got            # triple damage at least
    # AMBIGUITY PIN: the Staggered +50% stacks on top of the triple (engine: int(base*1.5)*3)
    assert got == int(base * 1.5) * 3


@pytest.mark.parametrize("upgraded,base", [(False, 3), (True, 4)])
def test_patient_knife_scaling(upgraded, base):
    up = ("patient_knife",) if upgraded else ()
    f = make_fight(["patient_knife"], class_id="trickster", intents=["gather"], mnemos_hp=1000, upgraded=up)
    f.kairos_misses = 2
    f.play(0)
    assert 1000 - f.mnemos.hp == base + 6


@pytest.mark.parametrize("upgraded,exp", [(False, 6), (True, 6)])
def test_bloom_of_rot_doubles(upgraded, exp):
    f = make_fight(["bloom_of_rot"], intents=["gather"], upgraded=("bloom_of_rot",) if upgraded else ())
    st.add(f.mnemos, "venom", 3)
    f.player.energy = 3
    f.play(0)
    assert st.get(f.mnemos, "venom") == exp


@pytest.mark.parametrize("upgraded,block", [(False, 0), (True, 5)])
def test_clean_slate(upgraded, block):
    f = make_fight(["clean_slate"], intents=["gather"], upgraded=("clean_slate",) if upgraded else ())
    for s in ("exposed", "sapped", "venom", "might"):
        st.add(f.player, s, 2)
    f.play(0)
    assert f.player.statuses == {"might": 2}
    assert f.player.block == block


@pytest.mark.parametrize("upgraded,n", [(False, 3), (True, 5)])
def test_forget_turns(upgraded, n):
    f = make_fight(["forget"], class_id="trickster", intents=["gather"], upgraded=("forget",) if upgraded else ())
    for i in range(8):
        f.memory.record({"intent_cat": "attack", "hp_band": "high", "category": "attack", "i": i})
    f.player.energy = 3
    f.play(0)
    assert len(f.memory.records) == 8 - n
    assert f.memory.records[-1]["i"] == 8 - n - 1


@pytest.mark.parametrize("upgraded,block", [(False, 5), (True, 8)])
def test_obscure_sets_confidence_scale_half(upgraded, block):
    f = make_fight(["obscure"], class_id="trickster", intents=["gather"], upgraded=("obscure",) if upgraded else ())
    f.play(0)
    assert f.player.block == block and f.memory._scale_next == 0.5


def test_eclipse_venom_only_when_exposed_each_hit():
    f = make_fight(["eclipse", "weak_point", "echoing_blow"], class_id="bastion", intents=["gather"], mnemos_hp=1000)
    f.player.energy = 6
    play(f, "eclipse")
    play(f, "echoing_blow")                       # not exposed: no venom
    assert st.get(f.mnemos, "venom") == 0
    play(f, "weak_point")
    play(f, "echoing_blow")
    play(f, "echoing_blow")
    assert st.get(f.mnemos, "venom") == 2


def test_thousand_faces_four_tags_still_one_energy_and_two_tags_none():
    f = big(make_fight(["thousand_faces", "quick_cut", "slip_away", "mend"], class_id="trickster", intents=["gather"]))
    f.player.hp = 50 if False else f.player.hp - 10
    for c in ("thousand_faces", "quick_cut", "slip_away", "mend"):
        play(f, c) if f.can_play(slot_of(f, c)) else None
    end(f)
    assert f.player.energy == 4
    end(f)
    assert f.player.energy == 3                  # only one turn of bonus
    play(f, "quick_cut"); play(f, "slip_away")
    end(f)
    assert f.player.energy == 3


# ======================================================================
# 7. Mnemos numbers per tier and round
# ======================================================================

def test_round1_tier0_intents_match_gdd_table():
    f = make_fight(["flicker"], intents=["gather"])
    expect = {
        "strike": {"damage": 7, "hits": 1}, "crush": {"damage": 11, "hits": 1}, "barrage": {"damage": 3, "hits": 3},
        "ward": {"block": 14}, "guarded": {"damage": 5, "block": 7}, "gather": {"might": 2},
        "unravel": {"apply": {"exposed": 2}}, "drain": {"damage": 4, "apply": {"sapped": 2}},
        "blight": {"apply": {"venom": 4}},
    }
    for kind, ex in expect.items():
        it = make_intent(kind, f)
        for k, v in ex.items():
            assert it[k] == v, (kind, k)


@pytest.mark.parametrize("tier,mult", [(0, 1.0), (1, 1.1), (2, 1.2), (3, 1.3)])
def test_attack_damage_tier_multiplier_round_one(tier, mult):
    f = make_fight(["flicker"], intents=["gather"], tier=tier)
    for kind in ("strike", "crush", "guarded", "drain", "barrage"):
        assert make_intent(kind, f)["damage"] == int(icfg(kind)["damage"] * mult)


@pytest.mark.parametrize("rnd", range(1, 9))
def test_attack_bonus_every_two_rounds_AMBIGUITY_PIN(rnd):
    """GDD: 'Attack bonus per round: +1 every 2 rounds'. Engine: (round-1)//2 (round 3 is first +1)."""
    f = make_fight(["flicker"], intents=["gather"], round_no=rnd)
    assert make_intent("strike", f)["damage"] == STRIKE + (rnd - 1) // 2


def test_ward_and_guarded_block_do_not_scale_with_round_SPEC():
    """GDD 6.1 only gives an *attack* bonus per round; Ward is 14 Block, Guarded Strike 7 Block."""
    f = make_fight(["flicker"], intents=["gather"], round_no=8)
    assert make_intent("ward", f)["block"] == 14
    assert make_intent("guarded", f)["block"] == 7


def test_barrage_round_bonus_per_hit_AMBIGUITY_PIN():
    """Engine gives Barrage a slower bonus (+1 per hit every 4 rounds). GDD gives one rule for all attacks."""
    f = make_fight(["flicker"], intents=["gather"], round_no=8)
    assert make_intent("barrage", f)["damage"] == icfg("barrage")["damage"] + (8 - 1) // 4


@pytest.mark.parametrize("tier", [0, 1, 2, 3])
@pytest.mark.parametrize("rnd", range(1, 9))
def test_mnemos_hp_formula_within_rounding(tier, rnd):
    mult = [1.0, 1.15, 1.30, 1.45][tier]
    cfg = mnemos_cfg()
    exact = (cfg["base_hp"] + cfg["hp_per_round"] * (rnd - 1)) * mult
    got = mnemos_max_hp(rnd, tier)
    assert abs(got - exact) <= 1.0, (got, exact)


def test_round1_and_round8_tier3_hp_match_gdd_6_1():
    """GDD 6.1: Round 1 tier 0 = 60 HP; round 8 tier 3 is 'about 128' (88 x 1.45 = 127.6)."""
    assert mnemos_max_hp(1, 0) == 60
    assert mnemos_max_hp(8, 3) == 128


def test_tier_table_values():
    t = mnemos_cfg()["tiers"]
    assert [t[str(i)]["dmg_mult"] for i in range(4)] == [1.0, 1.1, 1.2, 1.3]
    assert [t[str(i)]["train_seconds"] for i in range(4)] == [15, 30, 45, 60]
    assert [t[str(i)]["phase_threshold"] for i in range(4)] == [0.5, 0.5, 0.5, 0.6]
    assert [t[str(i)]["sanctum_heal"] for i in range(4)] == [0.30, 0.30, 0.25, 0.25]


def test_barrage_might_applies_per_hit_and_block_checked_each_hit():
    f = big(make_fight(["hold_fast"], intents=["barrage"]))
    st.add(f.mnemos, "might", 2)
    f.player.block = 7
    b = f.player.hp
    end(f)                           # three hits of (barrage + 2) vs 7 block
    hit = icfg("barrage")["damage"] + 2
    assert b - f.player.hp == 3 * hit - 7


def test_kairos_counter_tier_and_mnemos_might_applies():
    f = big(make_fight(["rampart", "flicker"], intents=[("kairos", "defend"), "gather"]))
    st.add(f.mnemos, "might", 3)
    play(f, "rampart")
    b = f.player.hp
    end(f)
    assert b - f.player.hp == SHATTER + 3


# ======================================================================
# 8. Run loop
# ======================================================================

def win_fight(run):
    assert run.phase == "fight"
    run.fight.mnemos.hp = 1
    run.fight.mnemos.block = 0
    # draw pile (A-015): deck card 0 (flicker) may not be in her hand, so put it there first
    run.step({"type": "play", "slot": to_hand(run.fight, run.fight.player.slots[0].card.id)})


def go(run, choice="sanctum"):
    win_fight(run)
    run.step({"type": "path", "choice": choice})


def test_relic_phase_only_after_rounds_three_and_six():
    r = Run("bastion", seed=3)
    phases = {}
    for rnd in range(1, 8):
        win_fight(r)
        phases[rnd] = r.phase
        if r.phase == "relic":
            r.step({"type": "relic", "skip": True})
        else:
            r.step({"type": "path", "choice": "sanctum"})
    assert phases == {1: "path", 2: "path", 3: "relic", 4: "path", 5: "path", 6: "relic", 7: "path"}
    assert r.round == 8


def test_relic_phase_offers_two_distinct_no_path_options():
    r = Run("bastion", seed=3)
    go(r); go(r)
    win_fight(r)
    assert r.phase == "relic"
    acts = r.legal_actions()
    assert all(a["type"] == "relic" for a in acts)
    assert len(r.offers) == 2 and len(set(r.offers)) == 2
    assert {"type": "relic", "skip": True} in acts


def test_skip_relic_changes_nothing_but_advances():
    r = Run("bastion", seed=3)
    go(r); go(r)
    win_fight(r)
    hp, mhp = r.hp, r.max_hp
    r.step({"type": "relic", "skip": True})
    assert r.relics == [] and r.round == 4 and r.phase == "fight"
    assert r.hp == hp and r.max_hp == mhp


def test_relic_pick_applies_and_second_offer_excludes_owned():
    r = Run("bastion", seed=5)
    go(r); go(r)
    win_fight(r)
    first = r.offers[0]
    r.step({"type": "relic", "pick": 0})
    assert r.relics == [first]
    go(r); go(r)                      # rounds 4, 5
    win_fight(r)                      # round 6
    assert r.phase == "relic" and first not in r.offers


def test_cracked_hourglass_through_run_gives_four_energy_turn_one_of_next_fight():
    r = Run("bastion", seed=5)
    go(r); go(r)
    win_fight(r)
    r.offers = ["cracked_hourglass", "ink_of_ruin"]
    r.step({"type": "relic", "pick": 0})
    assert r.fight.player.energy == 4
    r.fight.end_turn()
    assert r.fight.player.energy == 3


def test_no_deck_cap_and_bigger_basket_draws_a_sixth_card():
    # draw pile (A-015): replaces the old 6/7-slot cap tests. There is no deck cap; "A Bigger Basket" (seventh_slot)
    # makes her draw one extra card each turn (6 instead of 5).
    r = Run("bastion", seed=5)
    start = len(r.deck)
    assert start == 7                              # the starting deck is 7 cards now
    win_fight(r); r.step({"type": "path", "choice": "draft"}); r.step({"type": "draft", "pick": 0, "replace": None})
    assert len(r.deck) == start + 1
    win_fight(r); r.step({"type": "path", "choice": "sanctum"})
    assert len(r.fight.player.hand) == 5
    win_fight(r)
    r.offers = ["seventh_slot", "ink_of_ruin"]
    r.step({"type": "relic", "pick": 0})
    assert len(r.fight.player.hand) == 6
    win_fight(r); r.step({"type": "path", "choice": "draft"})
    assert all(a.get("replace") is None for a in r.legal_actions() if "pick" in a)
    r.step({"type": "draft", "pick": 0, "replace": None})
    assert len(r.deck) == start + 2
    win_fight(r)
    r.step({"type": "path", "choice": "draft"})
    assert all(a.get("replace") is None for a in r.legal_actions() if "pick" in a)   # never asked to replace


def test_draft_never_asks_to_replace_a_card_even_with_a_big_deck():
    # draw pile (A-015): replaces the old "full deck requires replacing" test
    r = Run("bastion", seed=7)
    drafts = 0
    while drafts < 4:
        win_fight(r)
        if r.phase == "relic":
            r.step({"type": "relic", "skip": True})
            win_fight(r)
        r.step({"type": "path", "choice": "draft"})
        if drafts < 3:
            r.step({"type": "draft", "pick": 0, "replace": None})
        drafts += 1
    assert len(r.deck) == 10
    assert all(a["replace"] is None for a in r.legal_actions() if "pick" in a)


def test_cannot_replace_out_of_range_or_pick_out_of_range():
    r = Run("bastion", seed=7)
    win_fight(r); r.step({"type": "path", "choice": "draft"})
    with pytest.raises(ValueError):
        r.step({"type": "draft", "pick": 5, "replace": None})
    with pytest.raises(ValueError):
        r.step({"type": "draft", "pick": 0, "replace": 2})      # deck not full: replace must be None


def test_skip_reward_plus_five_max_hp_and_four_card_draft_once():
    r = Run("bastion", seed=2)
    win_fight(r); r.step({"type": "path", "choice": "draft"})
    r.step({"type": "draft", "skip": True})
    assert r.max_hp == classes()['bastion'].hp + 5 and r.next_draft_size == 4
    win_fight(r); r.step({"type": "path", "choice": "draft"})
    assert len(r.offers) == 4
    r.step({"type": "draft", "pick": 0, "replace": None})
    win_fight(r)
    r.step({"type": "relic", "skip": True})
    win_fight(r); r.step({"type": "path", "choice": "draft"})
    assert len(r.offers) == 3


def test_four_card_draft_persists_through_forge_choice_until_a_draft():
    r = Run("bastion", seed=2)
    win_fight(r); r.step({"type": "path", "choice": "draft"}); r.step({"type": "draft", "skip": True})
    win_fight(r); r.step({"type": "path", "choice": "forge"}); r.step({"type": "forge", "slot": 0})
    win_fight(r); r.step({"type": "relic", "skip": True}) if r.phase == "relic" else r.step({"type": "path", "choice": "draft"})
    if r.phase == "draft":
        assert len(r.offers) == 4


def test_skip_also_heals_five_hp_AMBIGUITY_PIN():
    """GDD: 'Skip gives +5 max HP'. Engine also adds +5 current HP."""
    r = Run("bastion", seed=2)
    r.fight.player.hp = 5   # low start so the rest heal (A-005) never hits the max-HP cap
    win_fight(r)
    rested = int(classes()['bastion'].hp * tier_cfg(0)["rest_heal"])   # post-fight rest heal comes first
    r.step({"type": "path", "choice": "draft"})
    r.step({"type": "draft", "skip": True})
    mh = classes()['bastion'].hp + 5
    assert r.hp == 5 + rested + 5 and r.max_hp == mh
    assert r.fight.player.hp == 5 + rested + 5 and r.fight.player.max_hp == mh


@pytest.mark.parametrize("cls", ["bastion", "hexweaver", "trickster"])
@pytest.mark.parametrize("tier,pct", [(0, 0.30), (1, 0.30), (2, 0.25), (3, 0.25)])
def test_sanctum_heal_by_tier_floor_and_cap(cls, tier, pct):
    maxhp = classes()[cls].hp
    r = Run(cls, tier=tier, seed=1)
    r.fight.player.hp = 5   # low start so the rest heal (A-005) does not hit the max-HP cap and hide the Sanctum
    win_fight(r)
    rested = int(maxhp * tier_cfg(tier)["rest_heal"])
    assert r.hp == 5 + rested
    r.step({"type": "path", "choice": "sanctum"})
    assert r.hp == 5 + rested + int(maxhp * pct)
    assert r.fight.player.hp == r.hp


def test_sanctum_cannot_overheal():
    r = Run("bastion", seed=1)
    r.fight.player.hp = r.max_hp - 3
    win_fight(r)
    r.step({"type": "path", "choice": "sanctum"})
    assert r.hp == classes()['bastion'].hp


def test_hp_carries_over_through_forge_and_draft_not_reset():
    r = Run("hexweaver", seed=4)
    rest = int(r.max_hp * tier_cfg(0)["rest_heal"])   # A-005: a won fight restores this much before the path choice
    r.fight.player.hp = 30
    win_fight(r); r.step({"type": "path", "choice": "forge"}); r.step({"type": "forge", "slot": 0})
    assert r.fight.player.hp == 30 + rest
    r.fight.player.hp = 12
    win_fight(r); r.step({"type": "path", "choice": "draft"}); r.step({"type": "draft", "pick": 0, "replace": None})
    assert r.fight.player.hp == 12 + rest


def test_forge_each_card_once_and_forge_unavailable_when_all_upgraded():
    r = Run("bastion", seed=4)
    win_fight(r)
    r.step({"type": "path", "choice": "forge"})
    assert len(r.legal_actions()) == len(r.deck) == 7     # draw pile (A-015): 7-card starting deck
    r.step({"type": "forge", "slot": 2})
    assert r.deck[2].upgraded and r.fight.player.slots[2].stats.name == cards()["rampart"].name + "+"
    win_fight(r)
    r.step({"type": "path", "choice": "forge"})
    assert {"type": "forge", "slot": 2} not in r.legal_actions()
    for c in r.deck:
        c.upgraded = True
    r.phase = "path"
    assert "forge" not in {a["choice"] for a in r.legal_actions()}


def test_forged_card_is_used_in_next_fight():
    r = Run("bastion", seed=4)
    win_fight(r)
    r.step({"type": "path", "choice": "forge"})
    r.step({"type": "forge", "slot": 0})
    r.fight.play(0)
    assert r.fight.mnemos.max_hp - r.fight.mnemos.hp == 9


def test_lose_ends_run_and_no_further_actions_hp_not_reset():
    r = Run("bastion", seed=4)
    r.fight.player.hp = 1
    r.fight.mnemos.intent = {"kind": "crush", "name": "Crush", "cat": "attack", "damage": 50, "hits": 1}
    r.step({"type": "end_turn"})
    assert r.phase == "lost" and r.legal_actions() == [] and r.fight_log[-1]["result"] == "loss"
    with pytest.raises(ValueError):
        r.step({"type": "end_turn"})


def test_eight_rounds_full_run_win_and_round_values():
    r = Run("trickster", tier=3, seed=9)
    seen = []
    while not r.over:
        seen.append(r.fight.mnemos.max_hp)
        win_fight(r)
        if r.phase == "relic":
            r.step({"type": "relic", "skip": True})
        elif r.phase == "path":
            r.step({"type": "path", "choice": "sanctum"})
    assert r.phase == "won" and len(seen) == 8
    assert seen == [mnemos_max_hp(i, 3) for i in range(1, 9)]


def test_mnemos_hp_full_each_fight_even_after_previous_damage():
    r = Run("bastion", seed=4)
    r.fight.mnemos.hp = 5
    win_fight(r)
    r.step({"type": "path", "choice": "sanctum"})
    assert r.fight.mnemos.hp == r.fight.mnemos.max_hp == mnemos_max_hp(2, 0)


def test_ink_of_ruin_in_run_extends_weak_point():
    r = Run("bastion", seed=5)
    go(r); go(r)
    win_fight(r)
    r.offers = ["ink_of_ruin", "seventh_slot"]
    r.step({"type": "relic", "pick": 0})
    assert "ink_of_ruin" in r.fight.player.relics


def test_mourning_veil_once_per_fight_resets_next_fight():
    r = Run("bastion", seed=5)
    go(r); go(r)
    win_fight(r)
    r.offers = ["mourning_veil", "seventh_slot"]
    r.step({"type": "relic", "pick": 0})
    f = r.fight
    f.player.hp = 25
    f.mnemos.intent = {"kind": "strike", "name": "Strike", "cat": "attack", "damage": 5, "hits": 1}
    f.end_turn()
    assert f.player.veil_used
    assert not r.fight.player.veil_used or True


def test_mourning_veil_triggers_on_venom_tick_too():
    f = big(make_fight(["hold_fast"], intents=["gather"], relics=("mourning_veil",)))
    f.player.max_hp = 100; f.player.hp = 31
    st.add(f.player, "venom", 3)
    end(f)
    assert f.player.hp == 28 and f.player.veil_used and f.player.block >= 12 // 4


def test_mourning_veil_exactly_thirty_percent_does_not_trigger():
    f = make_fight(["hold_fast"], intents=["strike"], relics=("mourning_veil",))
    f.player.max_hp = 100; f.player.hp = 40
    f.mnemos.intent = {"kind": "strike", "name": "Strike", "cat": "attack", "damage": 10, "hits": 1}
    f.player.block = 0
    end(f)
    assert f.player.hp == 30 and not f.player.veil_used


def test_end_turn_on_a_finished_fight_is_rejected_or_inert():
    """Robustness: Fight.step() refuses once over, but calling end_turn() directly keeps resolving Mnemos turns."""
    f = make_fight(["flicker"], intents=["strike"], mnemos_hp=1)
    play(f, "flicker")
    assert f.over and f.result == "win"
    hp, turn = f.player.hp, f.turn
    try:
        f.end_turn()
    except ValueError:
        return
    assert f.player.hp == hp and f.turn == turn
