"""Rules audit v0.0.2: the 2026-11-07 duration rule (Exposed ticks when hit, Sapped when attacking,
Staggered always one/two player turns), Drain as an Attack, Hex Bolt counting only Exposed/Sapped/Venom.

Tests named *_PIN document current behaviour where the GDD is silent; they are not claims of a bug.
"""
import pytest

from engine import statuses as st
from engine.combat import Fight
from engine.content import mnemos_cfg
from sim.invariants import InvariantError, check_fight, check_unit
from tests.conftest import make_fight, play

# These audits check the BASE Pounce counter formulas; the CP4 critical-hit x2 is tested in test_kairos.py.
pytestmark = pytest.mark.usefixtures("no_pounce_crit")



def icfg(kind):
    """Round-1, tier-0 numbers of a Mnemos intent (engine/data/mnemos.json, v1.1)."""
    return mnemos_cfg()["intents"][kind]


SHATTER = mnemos_cfg()["kairos"]["counters"]["defend"]["damage"]


def end(f, n=1):
    for _ in range(n):
        f.end_turn()


def big(f, hp=10_000):
    f.player.max_hp = f.player.hp = hp
    return f


# ======================================================================
# A. Multi-hit and Recall are single "hit turns"
# ======================================================================

def test_barrage_three_hits_tick_player_exposed_once():
    f = big(make_fight(["flicker"], intents=["unravel", "barrage", "barrage"]))
    end(f)                                   # Unravel -> Exposed 2 (fresh)
    assert st.get(f.player, "exposed") == 2
    hp = f.player.hp
    end(f)                                   # Barrage 3x3, each x1.5 (rounded down per hit)
    assert hp - f.player.hp == 3 * int(icfg("barrage")["damage"] * 1.5)
    assert st.get(f.player, "exposed") == 1  # one tick, not three


def test_barrage_blocked_entirely_still_counts_as_hit_PIN():
    """A hit that Block fully absorbs still uses up a turn of Exposed."""
    f = big(make_fight(["hold_fast"], intents=["unravel", "barrage"]))
    end(f)
    f.player.block = 100
    end(f)
    assert st.get(f.player, "exposed") == 1


def test_recall_of_attack_card_counts_as_hit_for_exposed():
    f = big(make_fight(["flicker"], intents=["ward", "unravel", "recall"]))
    play(f, "flicker"); end(f)               # most-played = Flicker
    end(f)                                   # Unravel
    assert st.get(f.player, "exposed") == 2
    assert f.mnemos.intent["kind"] == "recall" and f.mnemos.intent["cat"] == "attack"
    hp = f.player.hp
    end(f)
    assert hp - f.player.hp == 9             # 6 x 1.5
    assert st.get(f.player, "exposed") == 1


def test_recall_of_defend_card_is_not_a_hit_exposed_waits():
    f = big(make_fight(["hold_fast"], intents=["ward", "unravel", "recall", "recall"]))
    play(f, "hold_fast"); end(f)
    end(f)
    assert f.mnemos.intent["cat"] == "defend"
    end(f)
    assert st.get(f.player, "exposed") == 2


def test_recall_with_nothing_played_is_an_attack():
    f = big(make_fight(["flicker"], intents=["unravel", "recall"]))
    end(f)
    assert f.mnemos.intent["cat"] == "attack"
    end(f)
    assert st.get(f.player, "exposed") == 1


# ======================================================================
# B. Drain
# ======================================================================

def test_drain_hits_then_player_sapped_ticks_only_when_player_attacks():
    f = big(make_fight(["flicker"], intents=["drain", "ward", "ward", "ward"]))
    end(f)
    assert st.get(f.player, "sapped") == 2
    end(f)                                   # no attack: waits
    assert st.get(f.player, "sapped") == 2
    f.mnemos.block = 0                       # Ward gave Mnemos Block
    play(f, "flicker")
    assert f.mnemos.hp == 100 - 4            # 6 x 0.75 = 4.5 -> 4
    end(f)
    assert st.get(f.player, "sapped") == 1


def test_drain_on_exposed_player_hits_for_more_and_ticks_exposed_but_not_fresh_sapped():
    f = big(make_fight(["flicker"], intents=["unravel", "drain"]))
    end(f)
    hp = f.player.hp
    end(f)
    assert hp - f.player.hp == int(icfg("drain")["damage"] * 1.5)
    assert st.get(f.player, "exposed") == 1
    assert st.get(f.player, "sapped") == 2   # fresh: no tick this turn


def test_drain_is_attack_category_everywhere():
    from engine.mnemos import ATTACK_KINDS, make_intent
    f = make_fight(["flicker"], intents=["drain"])
    assert "drain" in ATTACK_KINDS
    assert make_intent("drain", f)["cat"] == "attack"


def test_stand_unbroken_bonus_on_drain():
    f = make_fight(["stand_unbroken"], intents=["drain"])
    play(f, "stand_unbroken")
    assert f.player.block == 8      # A-054: Rooted Like Oak has no intent bonus any more


# ======================================================================
# C. Kairos
# ======================================================================

def test_kairos_miss_is_not_an_attack_sapped_on_mnemos_waits():
    f = big(make_fight(["wither_hex", "hold_fast"], class_id="hexweaver",
                       intents=[("kairos", "attack"), "strike"], mnemos_hp=1000))
    play(f, "wither_hex")
    assert st.get(f.mnemos, "sapped") == 3   # Lingering Hex +1
    end(f)                                   # Kairos misses (player did not attack)
    assert f.last_kairos_missed
    assert st.get(f.mnemos, "sapped") == 3   # unchanged: no attack happened
    assert st.get(f.mnemos, "staggered") == 1


def test_kairos_hit_counter_ticks_player_exposed_and_mnemos_sapped():
    # draw pile (A-015): flicker gives a real choice (a one-card hand is "forced" and not a real read)
    f = big(make_fight(["hold_fast", "flicker"], class_id="bastion",
                       intents=["unravel", ("kairos", "defend")]))
    end(f)                                   # Unravel
    st.add(f.mnemos, "sapped", 2)
    play(f, "hold_fast")
    hp = f.player.hp
    end(f)                                   # Shatter hits: base * .75 (sapped) * 1.5 (exposed), rounded down once
    assert f.kairos_hits == 1
    assert hp - f.player.hp == int(SHATTER * 0.75 * 1.5)
    assert st.get(f.player, "exposed") == 1
    assert st.get(f.mnemos, "sapped") == 1


def test_sapped_weakens_kairos_counter_PIN():
    """Sapped Mnemos deals 25% less with a Kairos counter too (counter uses attack_damage)."""
    f = big(make_fight(["hold_fast", "flicker"], intents=["ward", ("kairos", "defend")]))   # A-015: flicker = a real choice
    st.add(f.mnemos, "sapped", 2)
    play(f, "hold_fast"); end(f)
    play(f, "hold_fast")
    hp = f.player.hp
    end(f)
    assert hp - f.player.hp == int(SHATTER * 0.75)


def test_unweave_strips_exposed_so_followup_player_hits_not_boosted():
    f = big(make_fight(["weak_point", "dull_the_blade"], intents=["ward", ("kairos", "setup")], mnemos_hp=1000))
    play(f, "weak_point"); end(f)
    assert st.get(f.mnemos, "exposed") == 2
    play(f, "dull_the_blade")                # setup again -> Kairos hits
    assert st.get(f.mnemos, "exposed") == 2
    end(f)
    assert f.kairos_hits == 1
    assert not st.has(f.mnemos, "exposed")


def test_unweave_does_not_remove_player_statuses_or_flags_leak():
    f = big(make_fight(["flicker"], intents=["unravel", ("kairos", "setup")]))
    end(f)                                   # player Exposed 2
    end(f)                                   # empty turn = defend; Kairos(setup) misses
    assert st.get(f.player, "exposed") == 2  # no hit -> unchanged
    assert st.get(f.mnemos, "staggered") == 1


def test_staggered_trickster_lasts_two_player_turns_even_if_player_never_attacks():
    f = big(make_fight(["hold_fast"], class_id="trickster",
                       intents=[("kairos", "attack"), "ward", "ward", "ward"], mnemos_hp=1000))
    end(f)                                   # miss
    assert st.get(f.mnemos, "staggered") == 2
    end(f)
    assert st.get(f.mnemos, "staggered") == 1
    end(f)
    assert not st.has(f.mnemos, "staggered")


def test_staggered_independent_of_attacks_non_trickster():
    f = big(make_fight(["flicker"], intents=[("kairos", "attack"), "ward", "ward"], mnemos_hp=1000))
    end(f)
    assert st.get(f.mnemos, "staggered") == 1
    play(f, "flicker")
    assert f.mnemos.hp == 1000 - 9
    end(f)
    assert not st.has(f.mnemos, "staggered")


# ======================================================================
# D. Thornwall as a hit/attack source
# ======================================================================

def test_thorns_do_not_use_up_mnemos_exposed():
    f = big(make_fight(["thornwall", "weak_point"], intents=["strike"] * 6, mnemos_hp=1000))
    play(f, "thornwall"); play(f, "weak_point")
    end(f)                                   # Strike hits player, thorns hit Mnemos
    end(f)
    assert st.get(f.mnemos, "exposed") == 2


def test_thorns_damage_ignores_exposed_and_sapped_PIN():
    f = big(make_fight(["thornwall", "weak_point"], intents=["strike"] * 3, mnemos_hp=1000))
    play(f, "thornwall"); play(f, "weak_point")
    st.add(f.player, "sapped", 2)
    end(f)
    assert f.mnemos.hp == 1000 - 3


def test_thorns_do_not_tick_player_sapped():
    f = big(make_fight(["thornwall"], intents=["drain", "strike", "strike"]))
    end(f)
    play(f, "thornwall")
    end(f)                                   # thorns fire, but the player did not "attack"
    assert st.get(f.player, "sapped") == 2


def test_thorns_kill_mid_barrage_stops_remaining_hits_and_applies():
    f = big(make_fight(["thornwall"], intents=["barrage"], mnemos_hp=100))
    play(f, "thornwall")
    f.mnemos.hp = 3
    hp = f.player.hp
    end(f)
    assert f.over and f.result == "win"
    one_hit = icfg("barrage")["damage"]
    assert f.player.hp > hp - 2 * one_hit    # only the first hit landed (bastion block 0)
    assert hp - f.player.hp == one_hit


def test_thorns_kill_on_drain_prevents_sapped_application():
    f = big(make_fight(["thornwall"], intents=["drain"]))
    play(f, "thornwall")
    f.mnemos.hp = 3
    end(f)
    assert f.result == "win"
    assert not st.has(f.player, "sapped")


def test_thorns_can_trigger_phase_change_which_clears_exposed_mid_mnemos_turn():
    f = big(make_fight(["thornwall", "weak_point"], intents=["barrage", "ward"], mnemos_hp=100))
    play(f, "thornwall"); play(f, "weak_point")
    f.mnemos.hp = 51
    end(f)                                   # thorns 3 -> 48 < 50%
    assert f.mnemos.phase == 2
    assert not st.has(f.mnemos, "exposed")


# ======================================================================
# E. Same-turn apply + kill; venom kill
# ======================================================================

def test_apply_then_kill_same_turn_ends_fight_cleanly():
    f = make_fight(["weak_point", "flicker"], intents=["ward"], mnemos_hp=100)
    f.mnemos.hp = 9
    play(f, "weak_point"); play(f, "flicker")
    assert f.result == "win"
    with pytest.raises(ValueError):
        f.end_turn()


def test_venom_kill_at_mnemos_turn_start_leaves_timed_statuses_untouched():
    f = big(make_fight(["seep", "weak_point"], intents=["strike"]))
    play(f, "seep"); play(f, "weak_point")
    f.mnemos.hp = 3
    end(f)
    assert f.result == "win"
    assert st.get(f.mnemos, "exposed") == 2


def test_player_dies_to_venom_at_turn_start_no_crash_on_next_calls():
    f = big(make_fight(["flicker"], intents=["blight", "ward"]))
    end(f)
    f.player.hp = 3                          # Venom 3 (already ticked once) will kill at next turn start
    end(f)
    assert f.result == "loss" and f.over


# ======================================================================
# F. Exposed/Sapped on Mnemos when the player never attacks; permanence
# ======================================================================

def test_exposed_waits_through_venom_and_block_only_turns_then_pays_out_in_full():
    f = big(make_fight(["weak_point", "hold_fast", "flicker"], intents=["gather"], mnemos_hp=1000))
    play(f, "weak_point")
    end(f)
    for _ in range(4):                       # Block-only turns, no attacks
        play(f, "hold_fast") if f.can_play(1) else None
        end(f)
    assert st.get(f.mnemos, "exposed") == 2
    hp = f.mnemos.hp
    play(f, "flicker"); end(f)
    assert hp - f.mnemos.hp == 9
    assert st.get(f.mnemos, "exposed") == 1


def test_total_exposed_payout_is_conserved_two_boosted_attack_turns():
    """Waiting does not create extra boosted hits: still exactly two turns of +50%."""
    f = big(make_fight(["weak_point", "flicker"], intents=["gather"], mnemos_hp=1000))
    play(f, "weak_point"); end(f)
    end(f); end(f); end(f)
    dealt = []
    for _ in range(3):
        before = f.mnemos.hp
        play(f, "flicker"); dealt.append(before - f.mnemos.hp)
        end(f)
        # flicker has cooldown 1, so it is ready again next turn after one idle tick: end an idle turn too
        end(f)
    assert dealt == [9, 9, 6]


def test_sapped_on_mnemos_is_permanent_if_it_only_wards_and_gathers_PIN():
    f = big(make_fight(["wither_hex", "hex_bolt"], class_id="hexweaver",
                       intents=["ward", "gather"], mnemos_hp=1000))
    play(f, "wither_hex")
    end(f, 12)
    assert st.get(f.mnemos, "sapped") == 3   # never ticked: Mnemos never attacked


def test_permanent_sapped_gives_hex_bolt_bonus_every_time_PIN():
    """Exploit check: while Mnemos never attacks, one Wither Hex keeps Hex Bolt at 8 forever."""
    f = big(make_fight(["wither_hex", "hex_bolt"], class_id="hexweaver",
                       intents=["ward", "gather"], mnemos_hp=10_000))
    play(f, "wither_hex"); end(f)
    for _ in range(4):
        f.mnemos.block = 0
        before = f.mnemos.hp
        play(f, "hex_bolt")
        assert before - f.mnemos.hp == 8
        end(f); end(f)


def test_sapped_on_mnemos_does_tick_once_it_attacks():
    f = big(make_fight(["wither_hex"], class_id="hexweaver",
                       intents=["ward", "strike", "strike", "strike"], mnemos_hp=1000))
    play(f, "wither_hex")
    end(f)                                   # Ward
    end(f)                                   # Strike #1: 3 -> 2
    assert st.get(f.mnemos, "sapped") == 2
    end(f)
    assert st.get(f.mnemos, "sapped") == 1


def test_exposed_on_mnemos_is_capped_even_when_player_never_attacks():
    """v1.1 (B3): 'wait until it matters' no longer stacks without limit. Exposed caps at 4 turns and the
    sim's invariant check stays quiet for legal play."""
    f = big(make_fight(["weak_point"], intents=["gather"], mnemos_hp=10_000))
    for _ in range(7):                       # 7 casts x 2 would be 14 without the cap
        play(f, "weak_point")
        end(f, 2)
    assert st.get(f.mnemos, "exposed") == st.MAX_TURNS["exposed"] == 4
    check_fight(f, [])                       # should not raise


def test_mnemos_unravel_spam_is_capped():
    f = big(make_fight(["flicker"], intents=["unravel"]))
    end(f, 7)
    assert st.get(f.player, "exposed") == st.MAX_TURNS["exposed"] == 4
    check_fight(f, [])


# ======================================================================
# G. Hex Bolt / Crescendo status counting
# ======================================================================

def test_hex_bolt_ignores_staggered_and_might():
    f = big(make_fight(["hex_bolt"], class_id="hexweaver", intents=["ward"], mnemos_hp=1000))
    st.add(f.mnemos, "staggered", 1)
    st.add(f.mnemos, "might", 5)
    play(f, "hex_bolt")
    assert f.mnemos.hp == 1000 - int(5 * 1.5)    # no +3; Staggered only multiplies


@pytest.mark.parametrize("status", ["exposed", "sapped", "venom"])
def test_hex_bolt_bonus_for_each_counted_status(status):
    f = big(make_fight(["hex_bolt"], class_id="hexweaver", intents=["ward"], mnemos_hp=1000))
    st.add(f.mnemos, status, 1)
    play(f, "hex_bolt")
    expected = int(8 * 1.5) if status == "exposed" else 8
    assert f.mnemos.hp == 1000 - expected


def test_crescendo_counts_only_three_debuffs():
    f = big(make_fight(["crescendo"], class_id="hexweaver", intents=["ward"], mnemos_hp=1000))
    for n in ("exposed", "sapped", "venom", "staggered", "might"):
        st.add(f.mnemos, n, 3)
    play(f, "crescendo")
    f.end_turn()                                 # A-054: Bitter Harvest is a Brew; it goes off at the start of next turn
    dmg = [e for e in f.events if e["type"] == "damage" and e.get("target") == "mnemos"][-1]
    assert dmg["amount"] == int((14 + 5 * 3) * 2.0)   # 14 + 5x3 counted; Exposed+Staggered add to x2


# ======================================================================
# H. Cleanse / invariants / flags
# ======================================================================

def test_clean_slate_removes_player_exposed_then_hit_no_boost_and_no_stale_fresh():
    f = big(make_fight(["clean_slate"], intents=["unravel", "strike", "strike"]))
    end(f)
    assert st.get(f.player, "exposed") == 2
    play(f, "clean_slate")
    assert not st.has(f.player, "exposed")
    hp = f.player.hp
    end(f)
    assert hp - f.player.hp == icfg("strike")["damage"]     # no Exposed boost
    assert "exposed" not in f.player.fresh


def test_unravel_after_cleanse_same_cycle_is_fresh_again():
    f = big(make_fight(["clean_slate"], intents=["unravel", "unravel", "strike"]))
    end(f)
    play(f, "clean_slate")
    end(f)                                   # second Unravel
    assert st.get(f.player, "exposed") == 2
    hp = f.player.hp
    end(f)
    assert hp - f.player.hp == int(icfg("strike")["damage"] * 1.5)


def test_flags_cleared_every_turn_no_leak_between_turns():
    f = big(make_fight(["flicker", "weak_point"], intents=["strike", "ward", "ward"], mnemos_hp=1000))
    play(f, "weak_point"); play(f, "flicker")
    end(f)
    assert not f.player.was_hit and not f.player.attacked
    assert not f.mnemos.was_hit and not f.mnemos.attacked


def test_player_attack_fully_blocked_by_mnemos_block_still_counts_as_attack():
    f = big(make_fight(["flicker", "weak_point"], intents=["ward"], mnemos_hp=1000))
    f.mnemos.block = 100
    play(f, "weak_point"); play(f, "flicker")
    end(f)
    assert st.get(f.mnemos, "exposed") == 1


def test_zero_damage_attack_counts_as_hit_PIN():
    f = big(make_fight(["flicker"], intents=["unravel", "strike"]))
    end(f)
    f.player.block = 999
    end(f)
    assert st.get(f.player, "exposed") == 1


def test_invariant_tick_check_still_valid_for_all_events_in_long_fight():
    f = big(make_fight(["flicker", "weak_point", "wither_hex", "hold_fast"],
                       intents=["unravel", "drain", "barrage", "ward", "gather", "strike", "recall"],
                       mnemos_hp=100_000))
    for _ in range(14):
        for c in ("weak_point", "flicker", "wither_hex"):
            try:
                play(f, c)
            except ValueError:
                pass
        end(f)
        check_fight(f, f.pop_events())


def test_invariant_does_not_cover_unused_expiry_PIN():
    """The invariant only checks each tick is exactly -1; nothing asserts a status never expires unused.
    Document that a status removed by cleanse/unweave/phase is not flagged."""
    f = big(make_fight(["weak_point"], intents=["ward"]))
    play(f, "weak_point")
    f.mnemos.statuses.pop("exposed")
    check_fight(f, [])


def test_random_policy_fuzz_invariants_hold():
    import random
    from engine.mnemos import ScriptedPolicy
    for seed in range(40):
        cls = ["bastion", "hexweaver", "trickster"][seed % 3]
        f = Fight.quick(cls, tier=seed % 4, round_no=1 + seed % 8, seed=seed, policy=ScriptedPolicy(random.Random(seed)))
        f.start()
        rng = random.Random(seed)
        while not f.over:
            f.step(rng.choice(f.legal_actions()))
            check_fight(f, f.pop_events())
