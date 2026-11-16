"""Rules audit v0.4: edge cases for GDD v1.2 fun-round-2 changes F2-F6.

F2 Enrage (turn 15+, +2 Might per Mnemos turn)      F3 Kairos guess sampled from beliefs
F4 heal_low counts any heal card + always_attack     F5 public_state 'turn_counts_as'
F6 'certainty' + 'kairos_ready_in'

Tests named *_AMBIGUITY_PIN document what the engine does where the GDD is silent or unclear.
"""
import random

import pytest

from engine import statuses as st
from engine.combat import Fight
from engine.content import mnemos_cfg
from engine.habits import IntelTracker, measure_all
from engine.memory import Memory
from engine.mnemos import FixedPolicy, ScriptedPolicy, habit_counters
from tests.conftest import make_fight, play

# These audits check the BASE Pounce counter formulas; the CP4 critical-hit x2 is tested in test_kairos.py.
pytestmark = pytest.mark.usefixtures("no_pounce_crit")


ENRAGE = mnemos_cfg()["enrage"]
FROM = ENRAGE["from_turn"]
STEP = ENRAGE["might_per_turn"]
KC = mnemos_cfg()["kairos"]
STRIKE = mnemos_cfg()["intents"]["strike"]["damage"]
UNWEAVE = KC["counters"]["setup"]["damage"]
PHASE2_MIGHT = mnemos_cfg()["phase2"]["might"]


def big(f, hp=100_000):
    f.player.max_hp = f.player.hp = hp
    return f


def advance_to(f, turn):
    """End turns until the player's turn `turn` has begun."""
    while f.turn < turn and not f.over:
        f.end_turn()
    return f


# ======================================================================
# F2 Enrage
# ======================================================================

def test_enrage_config_values_match_gdd():
    assert (FROM, STEP) == (15, 2)


def test_enrage_first_fires_on_mnemos_response_to_player_turn_15_not_before():
    f = big(make_fight(["hold_fast"], intents=["ward"], mnemos_hp=10_000))
    advance_to(f, FROM - 1)                 # player turn 14 is starting
    assert f.turn == FROM - 1 and st.get(f.mnemos, "might") == 0
    f.end_turn()                            # Mnemos acts after player turn 14: no enrage
    assert st.get(f.mnemos, "might") == 0
    f.pop_events()
    f.end_turn()                            # Mnemos acts after player turn 15: first enrage
    assert f.turn == FROM + 1
    assert st.get(f.mnemos, "might") == STEP
    assert [e for e in f.pop_events() if e["type"] == "enrage"] == [{"type": "enrage", "might": STEP}]


def test_enrage_stacks_every_turn_after_the_first():
    f = big(make_fight(["hold_fast"], intents=["ward"], mnemos_hp=10_000))
    advance_to(f, FROM)
    for k in range(1, 6):
        f.end_turn()
        assert st.get(f.mnemos, "might") == STEP * k


def test_enrage_applies_before_the_intent_so_the_first_enraged_strike_already_hits_harder():
    f = big(make_fight(["hold_fast"], intents=["ward"] * (FROM - 1) + ["strike"], mnemos_hp=10_000))
    advance_to(f, FROM)
    assert f.mnemos.intent["kind"] == "strike"
    hp = f.player.hp
    f.end_turn()
    assert hp - f.player.hp == STRIKE + STEP


def test_enrage_might_applies_to_every_barrage_hit():
    f = big(make_fight(["hold_fast"], intents=["ward"] * (FROM - 1) + ["barrage"], mnemos_hp=10_000))
    advance_to(f, FROM)
    it = f.mnemos.intent
    hp = f.player.hp
    f.end_turn()
    assert hp - f.player.hp == (it["damage"] + STEP) * it["hits"]


def test_enrage_telegraph_includes_the_pending_might_DECIDED():
    """Decided 2026-11-08 (FUN_REPORT G1): the shown intent damage includes the enrage Might that will be
    added before the attack resolves, so the number on the intent is the damage the player takes."""
    f = big(make_fight(["hold_fast"], intents=["ward"] * (FROM - 1) + ["strike"], mnemos_hp=10_000))
    advance_to(f, FROM)
    intent = f.public_state()["mnemos"]["intent"]
    shown = intent["damage_now"]
    hp = f.player.hp
    f.end_turn()
    assert shown == STRIKE + STEP and hp - f.player.hp == shown
    assert f"+{STEP} {st.STATUS_NAMES['might']}]" in intent["text"] and "Starving" in intent["text"]


def test_enrage_stacks_with_gather_and_phase_two_might():
    f = big(make_fight(["hold_fast"], intents=["ward"] * (FROM - 1) + ["gather"], mnemos_hp=1000))
    f.mnemos.hp = 400
    f._after_mnemos_hp_loss()               # phase 2: +1 Might
    assert f.mnemos.phase == 2 and st.get(f.mnemos, "might") == PHASE2_MIGHT
    advance_to(f, FROM)
    f.end_turn()                            # enrage +2, then Gather +2
    assert st.get(f.mnemos, "might") == PHASE2_MIGHT + STEP + 2


def test_venom_phase_change_on_the_enrage_turn_applies_phase_might_then_enrage_then_the_intent():
    f = big(make_fight(["hold_fast"], intents=["ward"] * (FROM - 1) + ["strike"], mnemos_hp=100))
    advance_to(f, FROM)
    f.mnemos.hp = 51
    st.add(f.mnemos, "venom", 3)
    hp = f.player.hp
    f.end_turn()                            # venom 51 -> 48 (phase 2, +1) -> enrage +2 -> Strike with 3 Might
    assert f.mnemos.phase == 2
    assert st.get(f.mnemos, "might") == PHASE2_MIGHT + STEP
    assert hp - f.player.hp == STRIKE + PHASE2_MIGHT + STEP


def test_mnemos_dying_to_venom_on_the_enrage_turn_never_enrages():
    f = big(make_fight(["hold_fast"], intents=["ward"] * (FROM - 1) + ["strike"], mnemos_hp=100))
    advance_to(f, FROM)
    f.mnemos.hp = 2
    st.add(f.mnemos, "venom", 2)
    hp = f.player.hp
    f.pop_events()
    f.end_turn()
    assert f.over and f.result == "win" and f.player.hp == hp
    assert st.get(f.mnemos, "might") == 0
    assert not [e for e in f.pop_events() if e["type"] == "enrage"]


def test_unweave_does_not_remove_enrage_might():
    seq = ["ward"] * (FROM - 1) + [("kairos", "setup")]
    f = big(make_fight(["seep"], intents=seq, mnemos_hp=10_000))
    advance_to(f, FROM)
    assert f.mnemos.intent["kind"] == "kairos"
    play(f, "seep")                         # setup turn: Kairos predicted correctly; Venom 3 on Mnemos
    hp = f.player.hp
    f.end_turn()                            # venom tick -> enrage +2 -> Unweave halves venom, hits for 8 + Might
    assert st.get(f.mnemos, "might") == STEP
    assert st.get(f.mnemos, "venom") == (3 - 1) // 2
    assert hp - f.player.hp == UNWEAVE + STEP


def test_kairos_miss_on_enrage_turn_still_enrages_and_staggers():
    seq = ["ward"] * (FROM - 1) + [("kairos", "attack")]
    f = big(make_fight(["hold_fast"], intents=seq, mnemos_hp=10_000))
    advance_to(f, FROM)
    play(f, "hold_fast")
    hp = f.player.hp
    f.end_turn()
    assert f.player.hp == hp and st.get(f.mnemos, "might") == STEP and st.has(f.mnemos, "staggered")


def test_enrage_is_independent_of_tier_and_round():
    for tier, rnd in ((0, 1), (3, 8)):
        f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=10_000, tier=tier, round_no=rnd,
                        policy=FixedPolicy(["ward"]))
        f.start()
        big(f)
        advance_to(f, FROM)
        f.end_turn()
        assert st.get(f.mnemos, "might") == STEP


# ======================================================================
# F3 Kairos guess is sampled
# ======================================================================

def mem_mix(**counts):
    """Memory whose Kairos situation (intent_cat 'kairos', HP band high) has the given category counts."""
    m = Memory()
    for cat, n in counts.items():
        for _ in range(n):
            m.record({"intent_cat": "kairos", "hp_band": "high", "category": cat})
    return m


def kairos_guess(memory, seed, habits=()):
    """One ScriptedPolicy decision (turn 3, Kairos cooldown ready) with this seed. Returns the intent."""
    f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=5000, memory=memory, habits=habits,
                    policy=FixedPolicy(["ward"]))
    f.start()
    f.turn = 3
    f.mnemos.last_kairos_turn = 0
    return ScriptedPolicy(random.Random(seed)).choose_intent(f)


def test_sample_guess_is_on_in_the_shipped_config():
    assert KC["sample_guess"] is True


@pytest.mark.usefixtures("old_scripted_threshold")
def test_sampling_is_deterministic_per_seed():
    a = [kairos_guess(mem_mix(defend=14, attack=6), s)["prediction"] for s in range(60)]
    b = [kairos_guess(mem_mix(defend=14, attack=6), s)["prediction"] for s in range(60)]
    assert a == b and set(a) == {"defend", "attack"}


@pytest.mark.usefixtures("old_scripted_threshold")
def test_sampling_follows_the_belief_distribution():
    guesses = [kairos_guess(mem_mix(defend=14, attack=6), s) for s in range(600)]
    assert all(g["kind"] == "kairos" for g in guesses)
    frac = sum(g["prediction"] == "defend" for g in guesses) / len(guesses)
    assert 0.62 < frac < 0.78               # belief is 0.70


@pytest.mark.usefixtures("old_scripted_threshold")
def test_sampling_never_guesses_a_zero_probability_category():
    for s in range(300):
        it = kairos_guess(mem_mix(defend=14, attack=6), s)
        assert it["prediction"] in ("defend", "attack")      # heal / setup have no evidence at all


def test_certain_memory_always_guesses_the_one_category():
    assert {kairos_guess(mem_mix(defend=20), s)["prediction"] for s in range(200)} == {"defend"}


@pytest.mark.usefixtures("old_scripted_threshold")
def test_confidence_is_still_the_top_belief_even_when_the_sample_picks_a_minority_guess():
    seen = {}
    for s in range(200):
        it = kairos_guess(mem_mix(defend=14, attack=6), s)
        seen.setdefault(it["prediction"], set()).add(it["confidence"])
    assert set(seen) == {"defend", "attack"}
    assert seen["defend"] == seen["attack"] and abs(next(iter(seen["attack"])) - 0.7) < 1e-9


@pytest.mark.usefixtures("old_scripted_threshold")
def test_sample_guess_false_always_guesses_the_top_category(monkeypatch):
    monkeypatch.setitem(KC, "sample_guess", False)
    assert {kairos_guess(mem_mix(defend=14, attack=6), s)["prediction"] for s in range(200)} == {"defend"}


def test_uncertain_memory_does_not_gamble_so_no_sampling_happens():
    for s in range(50):
        it = kairos_guess(mem_mix(defend=8, attack=6, heal=3, setup=3), s)     # top belief 0.4 < 0.55
        assert it["kind"] != "kairos"


@pytest.mark.usefixtures("old_scripted_threshold")
def test_habit_bias_shifts_the_sampling_weights():
    base = [kairos_guess(mem_mix(defend=14, attack=6), s)["prediction"] for s in range(800)]
    hab = [kairos_guess(mem_mix(defend=14, attack=6), s, habits=({"id": "hide_from_kairos"},))["prediction"]
           for s in range(800)]
    f0 = base.count("defend") / 800
    f1 = hab.count("defend") / 800
    assert f1 > f0 + 0.03                    # 0.95 / (0.95 + 0.30) = 0.76 vs 0.70
    assert set(hab) == {"defend", "attack"}


def test_habit_bias_on_a_zero_belief_category_makes_it_guessable_AMBIGUITY_PIN():
    """Scores are belief + habit bias, and the sampler keeps every category with score > 0. So a habit that adds
    bias to a category the memory has NO evidence for lets Mnemos guess it. (The 'all' bias of skip_drafts
    touches every category.) GDD 6.3 says 'drawn from its beliefs', which is silent on bias."""
    guesses = {kairos_guess(mem_mix(defend=20), s, habits=({"id": "skip_drafts"},))["prediction"]
               for s in range(400)}
    assert "defend" in guesses and len(guesses) > 1


def test_habit_bias_can_push_confidence_over_the_gate_and_cap_at_one():
    it = kairos_guess(mem_mix(defend=20), 1, habits=({"id": "hide_from_kairos"},))
    assert it["kind"] == "kairos" and it["confidence"] == 1.0     # min(1, 1.25)


# ======================================================================
# F4 heal_low (any heal card) and always_attack
# ======================================================================

def rec(**kw):
    base = {"fight": 0, "turn": 1, "intent_kind": "strike", "intent_cat": "attack", "intent_damage": 7,
            "hp_pct": 0.9, "hp_band": "high", "mnemos_exposed": False, "after_kairos_miss": False,
            "hp_lost_prev": 0, "cards": [], "category": "attack", "energy_left": 0,
            # draw pile (A-015): by default she held an attack, a defend and a heal card (habits only count turns
            # where the choice was possible)
            "available": ["flicker", "hold_fast", "mend", "last_light"]}
    base.update(kw)
    return base


MEND = {"id": "mend", "tag": "heal", "type": "technique", "cost": 1}
LAST_LIGHT = {"id": "last_light", "tag": "heal", "type": "technique", "cost": 2}
FLICKER = {"id": "flicker", "tag": "attack", "type": "strike", "cost": 0}
HOLD = {"id": "hold_fast", "tag": "defend", "type": "guard", "cost": 1}


def heal_low(records):
    return measure_all(records, [])["heal_low"]


def test_heal_low_counts_a_heal_card_even_when_another_tag_dominates_the_turn():
    r = rec(hp_pct=0.2, category="attack", cards=[MEND, FLICKER, FLICKER])
    m = heal_low([r])
    assert m["n"] == 1 and m["rate"] == 1.0


def test_heal_low_counts_a_turn_with_a_heal_available_but_unused_and_ignores_one_with_no_heal_card():
    # draw pile (A-015): a turn where she held no heal card is not a choice, so it is left out of the denominator
    recs = [rec(hp_pct=0.2, cards=[MEND, HOLD], category="defend"),
            rec(hp_pct=0.2, cards=[HOLD], category="defend"),                          # heal was in hand, not used
            rec(hp_pct=0.2, cards=[], category="defend", available=["hold_fast"])]      # no heal card held: ignored
    m = heal_low(recs)
    assert m["n"] == 2 and m["rate"] == pytest.approx(1 / 2)


def test_heal_low_is_strictly_below_40_percent():
    recs = [rec(hp_pct=0.4, cards=[MEND]), rec(hp_pct=0.39, cards=[MEND]), rec(hp_pct=0.41, cards=[MEND])]
    assert heal_low(recs)["n"] == 1


def test_heal_low_from_a_real_fight_when_healing_is_not_the_main_category():
    f = make_fight(["mend", "hold_fast", "flicker"], intents=["ward"], hp=20)
    assert f.player.hp_pct < 0.4
    play(f, "mend")
    play(f, "hold_fast")
    play(f, "flicker")
    f.end_turn()
    r = f.turn_log[-1]
    assert any(c["tag"] == "heal" for c in r["cards"])
    m = measure_all(f.turn_log, [])["heal_low"]
    assert m["n"] == 1 and m["rate"] == 1.0


def test_heal_low_with_a_heal_card_at_full_hp_is_not_a_low_hp_sample():
    f = make_fight(["mend", "hold_fast"], intents=["ward"])
    play(f, "mend")
    f.end_turn()
    assert measure_all(f.turn_log, [])["heal_low"]["n"] == 0


def test_heal_low_unlocks_through_the_tracker_with_mixed_heal_turns():
    t = IntelTracker()
    recs = [rec(hp_pct=0.2, turn=i, cards=[LAST_LIGHT if i % 2 else MEND, FLICKER], category="attack")
            for i in range(1, 6)]
    out = t.update(recs, [], [])
    assert "heal_low" in out["new"] and "heal_low" in [l["id"] for l in out["lines"]]


def attack_turns(attacks, others):
    out = [rec(turn=i + 1, category="attack") for i in range(attacks)]
    out += [rec(turn=attacks + i + 1, category="defend", cards=[HOLD]) for i in range(others)]
    return out


def always_attack(records):
    return measure_all(records, [])["always_attack"]


def test_always_attack_rate_is_the_share_of_attack_category_turns():
    m = always_attack(attack_turns(9, 1))
    assert m["n"] == 10 and m["rate"] == pytest.approx(0.9)


def test_always_attack_unlock_needs_threshold_and_min_sample():
    t = IntelTracker()
    d = t.defs["always_attack"]
    assert (d["threshold"], d["min_n"]) == (0.85, 10)
    assert "always_attack" not in t.update(attack_turns(9, 0), [], [])["new"]        # n=9 < 10
    t = IntelTracker()
    assert "always_attack" not in t.update(attack_turns(8, 2), [], [])["new"]        # 0.80
    t = IntelTracker()
    out = t.update(attack_turns(17, 3), [], [])                                      # exactly 0.85
    assert "always_attack" in out["new"] and "always_attack" in [l["id"] for l in out["lines"]]


def test_always_attack_fades_then_closes_the_eye_below_half_the_trigger():
    t = IntelTracker()
    t.update(attack_turns(10, 0), [], [])
    out = t.update(attack_turns(8, 2), [], [])               # 0.80: line hidden, eye open
    assert "always_attack" in out["fading"] and "always_attack" not in [l["id"] for l in out["lines"]]
    assert all(h["id"] != "always_attack" for h in t.active_habits())
    out = t.update(attack_turns(4, 6), [], [])               # 0.40 < 0.425: lost
    assert "always_attack" in out["lost"] and "always_attack" not in t.unlocked


def test_always_attack_counter_is_attack_bias_and_double_ward():
    f = make_fight(["hold_fast"], intents=["ward"], habits=({"id": "always_attack"},))
    mult, bias = habit_counters(f)
    assert mult == {"ward": 2.0} and bias == {"attack": pytest.approx(0.15)}


# ======================================================================
# F5 turn_counts_as
# ======================================================================

def test_turn_counts_as_is_top_level_and_defend_before_any_card_is_played():
    f = make_fight(["flicker", "hold_fast"], intents=["ward"])
    ps = f.public_state()
    assert "turn_counts_as" in ps and "turn_counts_as" not in ps["mnemos"]
    assert ps["turn_counts_as"] == "defend"                  # empty turn counts as defend (turn_category)


def test_turn_counts_as_tracks_each_play_and_matches_what_memory_records():
    f = make_fight(["flicker", "hold_fast"], intents=["ward"])
    play(f, "flicker")
    assert f.public_state()["turn_counts_as"] == "attack"
    play(f, "hold_fast")                                     # 1 energy each: tie goes to the first card played
    shown = f.public_state()["turn_counts_as"]
    assert shown == "attack"
    f.end_turn()
    assert f.turn_log[-1]["category"] == shown


def test_turn_counts_as_tie_goes_to_the_first_card_whichever_order():
    f = make_fight(["flicker", "hold_fast"], intents=["ward"])
    play(f, "hold_fast")
    play(f, "flicker")
    assert f.public_state()["turn_counts_as"] == "defend"


def test_turn_counts_as_resets_for_the_new_turn():
    f = make_fight(["flicker", "hold_fast"], intents=["ward"])
    play(f, "flicker")
    assert f.public_state()["turn_counts_as"] == "attack"
    f.end_turn()
    assert f.public_state()["turn_counts_as"] == "defend"


def test_turn_counts_as_is_none_after_the_player_wins_mid_turn():
    f = make_fight(["flicker"], intents=["ward"], mnemos_hp=1)
    play(f, "flicker")
    ps = f.public_state()
    assert f.over and ps["over"] and ps["turn_counts_as"] is None
    assert len(f.turn_log) == 1                              # the killing turn was still logged exactly once


def test_turn_counts_as_is_none_after_the_player_loses_on_mnemos_turn():
    f = make_fight(["hold_fast"], intents=["crush"], hp=1)
    f.end_turn()
    assert f.over and f.result == "loss" and f.public_state()["turn_counts_as"] is None


def test_turn_counts_as_is_none_after_a_timeout():
    f = big(make_fight(["hold_fast"], intents=["ward"], mnemos_hp=10_000))
    f.turn_limit = 3
    advance_to(f, 10)
    assert f.over and f.result == "timeout" and f.public_state()["turn_counts_as"] is None


# ======================================================================
# F6 kairos_ready_in
# ======================================================================

def ready(f):
    return f.public_state()["mnemos"]["kairos_ready_in"]


def test_ready_in_counts_down_to_the_first_allowed_turn_three():
    f = make_fight(["hold_fast"], intents=["ward"])
    assert (f.turn, ready(f)) == (1, 1)                      # next turn is 2: Kairos needs turn 3+
    f.end_turn()
    assert (f.turn, ready(f)) == (2, 0)                      # Kairos possible next turn
    f.end_turn()
    assert (f.turn, ready(f)) == (3, 0)


def test_ready_in_after_a_kairos_phase_one_uses_cooldown_three():
    f = big(make_fight(["hold_fast"], intents=["ward", "ward", ("kairos", "attack")], mnemos_hp=10_000))
    advance_to(f, 3)
    assert f.mnemos.intent["kind"] == "kairos"
    cd = KC["cooldown"]
    assert ready(f) == cd - 1                                # used this turn: allowed again at turn 6, i.e. in 2
    for expect in range(cd - 2, -1, -1):
        f.end_turn()
        assert ready(f) == expect


def test_ready_in_after_a_kairos_in_phase_two_uses_cooldown_two():
    f = big(make_fight(["hold_fast"], intents=["ward", "ward", ("kairos", "attack")], mnemos_hp=1000))
    f.mnemos.hp = 400
    f._after_mnemos_hp_loss()
    assert f.mnemos.phase == 2
    advance_to(f, 3)
    assert f.mnemos.intent["kind"] == "kairos"
    assert ready(f) == KC["cooldown_phase2"] - 1 == 1


def test_ready_in_drops_when_the_phase_changes_mid_cooldown():
    f = big(make_fight(["hold_fast"], intents=["ward", "ward", ("kairos", "attack")], mnemos_hp=1000))
    advance_to(f, 3)
    assert ready(f) == 2
    f.mnemos.hp = 400
    f._after_mnemos_hp_loss()                                # phase 2: cooldown 3 -> 2
    assert ready(f) == 1


def test_forget_resets_kairos_ready_in_and_the_hud_shows_it():
    f = big(make_fight(["forget", "hold_fast"], intents=["ward"], class_id="trickster", mnemos_hp=10_000))
    advance_to(f, 2)
    assert ready(f) == 0                                     # Kairos would be allowed next turn
    play(f, "forget")
    assert ready(f) == KC["cooldown"] - 1                    # cooldown restarted from this turn


def test_forget_in_phase_two_restarts_the_shorter_cooldown():
    f = big(make_fight(["forget", "hold_fast"], intents=["ward"], class_id="trickster", mnemos_hp=1000))
    f.mnemos.hp = 400
    f._after_mnemos_hp_loss()
    advance_to(f, 4)
    play(f, "forget")
    assert ready(f) == KC["cooldown_phase2"] - 1


def test_forget_on_turn_one_is_limited_by_the_cooldown_not_min_turn():
    f = big(make_fight(["forget"], intents=["ward"], class_id="trickster", mnemos_hp=10_000))
    play(f, "forget")
    assert ready(f) == KC["cooldown"] - 1                    # last=1, cd 3 -> allowed turn 4; now turn 1 -> 2 away


def test_ready_in_never_negative_and_present_in_run_state():
    f = big(make_fight(["hold_fast"], intents=["ward"], mnemos_hp=10_000))
    for _ in range(20):
        assert ready(f) >= 0
        f.end_turn()
    from engine.run import Run
    r = Run("bastion", seed=1)
    m = r.public_state()["fight"]["mnemos"]
    assert "kairos_ready_in" in m and "certainty" in m and "eye" not in m
    assert "turn_counts_as" in r.public_state()["fight"]
