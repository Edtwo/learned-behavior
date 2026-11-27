"""Rules audit v0.0.3: edge cases for the mechanics added by design/GDD.md v1.1 (FUN_REPORT round 1, A1-E4).

Covers: Exposed/Sapped cap of 4, Unweave halving Venom, the Kairos threshold that rises with each miss,
Forget's Kairos-cooldown reset, the relic-round 15% rest, The Eye level, the intel display rule
(shown / fading / eye), the opener line, status explanations in intent text, and the 'noisy' bot.

Tests named *_AMBIGUITY_PIN document what the engine does where the GDD is silent or unclear;
they are not claims of a bug (see the audit report for the questions).
"""
import random

import pytest

from engine import statuses as st
from engine.combat import Fight, eye_level, intent_text, tier_cfg
from engine.content import cards, classes, intel_cfg, mnemos_cfg
from engine.habits import IntelTracker, measure_all
from engine.memory import Memory
from engine.mnemos import FixedPolicy, ScriptedPolicy, habit_counters
from engine.run import Run
from sim.bots import BOTS
from sim.bots.base import Bot
from sim.bots.noisy import NOISE, NoisyBot
from sim.bots.styles import HealerBot
from sim.run import play_game
from tests.conftest import make_fight, play, slot_of, to_hand

KCFG = mnemos_cfg()["kairos"]
SHATTER = KCFG["counters"]["defend"]["damage"]



@pytest.fixture(autouse=True)
def _deterministic_kairos_guess(monkeypatch):
    """These tests are about other rules, so Mnemos's Kairos guess is pinned to the top pick (F3 is tested in test_audit_v0_4)."""
    monkeypatch.setitem(mnemos_cfg()["kairos"], "sample_guess", False)


def big(f, hp=10_000):
    f.player.max_hp = f.player.hp = hp
    return f


def end(f, n=1):
    for _ in range(n):
        f.end_turn()


# ======================================================================
# 1. Exposed / Sapped cap (B3): max 4 turns, on both sides
# ======================================================================

def test_cap_is_four_for_exposed_and_sapped_only():
    assert st.MAX_TURNS == {"exposed": 4, "sapped": 4}


def test_bastion_weak_point_stacks_to_cap_and_no_further():
    f = big(make_fight(["weak_point"], intents=["gather"], mnemos_hp=1000))
    seen = []
    for _ in range(3):                     # Weak Point is CD 2: cast on turns 1, 3, 5
        play(f, "weak_point")
        seen.append(st.get(f.mnemos, "exposed"))
        end(f, 2)                          # Mnemos never attacks (Gather) and the player never attacks: no ticks
    assert seen == [2, 4, 4]


@pytest.mark.parametrize("class_id,relics,card,upgraded,first", [
    ("bastion", (), "weak_point", (), 2),
    ("hexweaver", (), "weak_point", (), 3),                              # Lingering Hex +1
    ("bastion", ("ink_of_ruin",), "weak_point", (), 3),                  # Ink +1
    ("hexweaver", ("ink_of_ruin",), "weak_point", (), 4),                # +1 +1 lands exactly on the cap
    ("hexweaver", ("ink_of_ruin",), "wither_hex", ("wither_hex",), 4),   # Sapped 3 +1 +1 = 5 -> capped to 4
])
def test_class_and_relic_bonuses_cannot_push_a_single_cast_past_the_cap(class_id, relics, card, upgraded, first):
    f = big(make_fight([card], class_id=class_id, intents=["gather"], mnemos_hp=1000, relics=relics,
                       upgraded=upgraded))
    status = "exposed" if card == "weak_point" else "sapped"
    play(f, card)
    assert st.get(f.mnemos, status) == first
    end(f, 2)
    play(f, card)                          # second cast: still capped at 4
    assert st.get(f.mnemos, status) == 4


def test_two_cards_in_one_turn_share_the_same_cap():
    # A-054: Simmering Hex is a Brew (Torn 2 + 4 Poison next turn), so a Hex Bolt-style cap check uses Weak Point twice
    f = big(make_fight(["festering_mark", "weak_point"], class_id="hexweaver", intents=["gather", "gather"], mnemos_hp=1000))
    st.add(f.mnemos, "exposed", 1)
    play(f, "weak_point")                  # +2 (+1 Witch passive) -> capped at 4
    assert st.get(f.mnemos, "exposed") == 4
    play(f, "festering_mark")              # brewing: nothing yet
    assert st.get(f.mnemos, "exposed") == 4 and st.get(f.mnemos, "venom") == 0
    end(f)
    assert st.get(f.mnemos, "exposed") <= 4     # the Brew goes off but cannot push Torn past the cap
    assert st.get(f.mnemos, "venom") >= 4


def test_dull_the_blade_sapped_caps_for_bastion_too():
    f = big(make_fight(["dull_the_blade"], intents=["gather"], mnemos_hp=1000))
    for _ in range(3):
        play(f, "dull_the_blade")
        end(f, 2)
    assert st.get(f.mnemos, "sapped") == 4


def test_venom_and_might_are_not_capped():
    f = big(make_fight(["bloom_of_rot"], intents=["gather"], mnemos_hp=1000))
    st.add(f.mnemos, "venom", 8)
    play(f, "bloom_of_rot")
    assert st.get(f.mnemos, "venom") == 16
    st.add(f.mnemos, "might", 9)
    assert st.get(f.mnemos, "might") == 9


def test_capped_exposed_gives_exactly_four_boosted_hits_then_normal():
    f = big(make_fight(["flicker"], intents=["gather"], mnemos_hp=1000))
    st.add(f.mnemos, "exposed", 9)         # clamps to 4
    assert st.get(f.mnemos, "exposed") == 4
    hits = []
    for _ in range(5):
        b = f.mnemos.hp
        play(f, "flicker")
        hits.append(b - f.mnemos.hp)
        end(f)
    assert hits == [9, 9, 9, 9, 6]


def test_unravel_on_player_adds_up_to_cap_not_beyond():
    f = big(make_fight(["hold_fast"], intents=["unravel", "unravel", "unravel"]))
    seen = []
    for _ in range(3):
        end(f)
        seen.append(st.get(f.player, "exposed"))
    assert seen == [2, 4, 4]


def test_unravel_at_cap_stays_four_and_is_fresh():
    f = big(make_fight(["hold_fast"], intents=["unravel", "strike"]))
    st.add(f.player, "exposed", 4)
    end(f)
    assert st.get(f.player, "exposed") == 4
    hp = f.player.hp
    end(f)                                  # Strike lands boosted and uses up exactly one turn
    assert hp - f.player.hp == int(mnemos_cfg()["intents"]["strike"]["damage"] * 1.5)
    assert st.get(f.player, "exposed") == 3


def test_drain_sapped_on_player_caps_at_four():
    f = big(make_fight(["hold_fast"], intents=["drain"]))
    st.add(f.player, "sapped", 3)
    end(f)
    assert st.get(f.player, "sapped") == 4


def test_exposed_cap_does_not_touch_staggered_stacking_rule():
    """Exposed (capped) and Staggered still ADD: +50% and +50% = x2."""
    f = big(make_fight(["flicker"], intents=["gather"], mnemos_hp=1000))
    st.add(f.mnemos, "exposed", 9)
    st.add(f.mnemos, "staggered", 1)
    play(f, "flicker")
    assert 1000 - f.mnemos.hp == 12


# ======================================================================
# 2. Unweave halves Venom (B2)
# ======================================================================

def _unweave(venom, *, class_id="bastion", cards=("weak_point",)):
    f = big(make_fight(list(cards), class_id=class_id, intents=[("kairos", "setup"), "gather"], mnemos_hp=1000))
    if venom:
        st.add(f.mnemos, "venom", venom)
    return f


@pytest.mark.parametrize("venom", [1, 2, 3, 4, 5, 6, 7, 8, 9, 12])
def test_unweave_halves_venom_after_this_turns_tick_rounding_down(venom):
    """Order (GDD turn order): Mnemos's turn start ticks Venom first, then the intent (Unweave) resolves."""
    f = _unweave(venom)
    play(f, "weak_point")
    end(f)
    assert f.kairos_hits == 1
    left = (venom - 1) // 2
    assert f.mnemos.hp == 1000 - venom        # the tick came first and was not skipped
    assert f.mnemos.statuses.get("venom", 0) == left
    if left == 0:
        assert "venom" not in f.mnemos.statuses     # removed outright, not stored as 0
    # ...and what is left keeps ticking normally next turn
    hp = f.mnemos.hp
    end(f)
    assert hp - f.mnemos.hp == left


def test_unweave_rounding_is_floor_AMBIGUITY_PIN():
    """GDD says 'halves'. Engine rounds down (after the tick). Venom 4 before the tick -> 3 -> 1."""
    f = _unweave(4)
    play(f, "weak_point")
    end(f)
    assert f.mnemos.statuses["venom"] == 1


def test_unweave_venom_one_is_removed():
    f = _unweave(1)
    play(f, "weak_point")
    end(f)
    assert "venom" not in f.mnemos.statuses


def test_unweave_with_no_venom_does_not_create_venom():
    f = _unweave(0)
    play(f, "weak_point")
    end(f)
    assert f.kairos_hits == 1 and "venom" not in f.mnemos.statuses


def test_unweave_strips_exposed_sapped_staggered_but_only_halves_venom_and_keeps_might():
    f = _unweave(7, cards=("weak_point", "dull_the_blade"))
    f.player.energy = 3
    st.add(f.mnemos, "staggered", 1)
    st.add(f.mnemos, "might", 2)
    play(f, "weak_point"); play(f, "dull_the_blade")
    end(f)
    assert f.kairos_hits == 1
    assert f.mnemos.statuses == {"venom": 3, "might": 2}


def test_unweave_miss_does_not_halve_venom():
    f = big(make_fight(["weak_point"], intents=[("kairos", "attack"), "gather"], mnemos_hp=1000))
    st.add(f.mnemos, "venom", 6)
    play(f, "weak_point")                   # setup turn, attack predicted -> miss
    end(f)
    assert f.kairos_misses == 1
    assert st.get(f.mnemos, "venom") == 5   # only the normal tick


def test_hexweaver_rot_against_unweave_keeps_a_remnant():
    """The point of B2: a read Hexweaver is punished, not reset. Seep (3 + Lingering Hex 1) -> tick 3 -> halve to 1."""
    f = big(make_fight(["seep", "weak_point"], class_id="hexweaver",
                       intents=[("kairos", "setup"), "gather"], mnemos_hp=1000))
    play(f, "seep")
    assert st.get(f.mnemos, "venom") == 4
    play(f, "weak_point")
    end(f)
    assert f.kairos_hits == 1 and st.get(f.mnemos, "venom") == 1


# ======================================================================
# 3. Kairos threshold: +0.10 per Kairos miss this fight (C1)
# ======================================================================

def _mem(defend, total):
    """Memory whose Kairos-situation guess is 'defend' with confidence defend/total (HP band high)."""
    m = Memory()
    for i in range(total):
        m.record({"intent_cat": "kairos", "hp_band": "high", "category": "defend" if i < defend else "attack"})
    return m


def _scripted(deck, *, memory, class_id="bastion", seed=1, upgraded=(), **kw):
    f = Fight.quick(class_id, list(deck), mnemos_hp=5000, policy=ScriptedPolicy(random.Random(seed)),
                    memory=memory, upgraded=upgraded, **kw)
    f.player.max_hp = f.player.hp = 10_000
    f.start()
    return f


def _kairos_turns(f, last_turn, plan=None):
    """Step a fight (default play: Hold Fast) and list the turns on which Mnemos's intent was Kairos."""
    plan = plan or {}
    seen = []
    while f.turn <= last_turn and not f.over:
        if f.mnemos.intent["kind"] == "kairos":
            seen.append(f.turn)
        card = plan.get(f.turn, "hold_fast")
        if card and f.can_play(slot_of(f, card)):
            play(f, card)
        f.end_turn()
    return seen


def test_kairos_threshold_numbers_match_gdd():
    assert KCFG["confidence_threshold"] == 0.80      # raised from 0.55 in CP4 (student-approved)
    assert KCFG["threshold_per_miss"] == 0.10


@pytest.mark.usefixtures("old_scripted_threshold")
def test_threshold_rises_after_a_real_miss_and_blocks_a_borderline_gamble():
    # Control: confidence ~0.6 clears the base threshold 0.55, so Kairos fires on turn 3.
    ctrl = _scripted(["hold_fast"], memory=_mem(12, 20))
    assert _kairos_turns(ctrl, 3) == [3]

    # Same memory, but Mnemos has just been fooled once (a real Kairos miss on turn 3).
    mem = _mem(12, 20)
    f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=5000, memory=mem,
                    policy=FixedPolicy(["strike", "strike", ("kairos", "attack"), "strike", "strike"]))
    f.player.max_hp = f.player.hp = 10_000
    f.start()
    for _ in range(3):
        play(f, "hold_fast")
        f.end_turn()                        # turn 3: Kairos predicted attack, player defended -> miss
    assert f.kairos_misses == 1
    f.policy = ScriptedPolicy(random.Random(1))
    conf = mem.predict("kairos", "high").confidence
    assert 0.55 <= conf < 0.65, conf        # clears the old threshold, not the new one (0.55 + 0.10)
    seen = _kairos_turns(f, 9)
    assert seen == [], seen                 # never gambles again at this confidence


@pytest.mark.usefixtures("old_scripted_threshold")
def test_a_kairos_hit_does_not_raise_the_threshold():
    mem = _mem(12, 20)
    # draw pile (A-015): flicker (never played) makes defend a real choice; a one-card hand would be "forced"
    f = Fight.quick("bastion", ["hold_fast", "flicker"], mnemos_hp=5000, memory=mem,
                    policy=FixedPolicy(["strike", "strike", ("kairos", "defend"), "strike", "strike"]))
    f.player.max_hp = f.player.hp = 10_000
    f.start()
    for _ in range(3):
        play(f, "hold_fast")
        f.end_turn()                        # turn 3: Kairos predicted defend, player defended -> hit
    assert f.kairos_hits == 1 and f.kairos_misses == 0
    f.policy = ScriptedPolicy(random.Random(1))
    assert _kairos_turns(f, 6) == [6]


def test_glass_of_lethe_auto_miss_counts_as_a_miss_for_the_threshold_AMBIGUITY_PIN():
    f = big(make_fight(["hold_fast"], intents=[("kairos", "defend"), "gather"], relics=("glass_of_lethe",)))
    play(f, "hold_fast")
    end(f)
    assert f.kairos_misses == 1             # engine counts the forced miss, so Mnemos gets more cautious


def test_kairos_miss_counter_resets_each_fight_but_memory_persists():
    r = Run("bastion", seed=4)
    r.fight.kairos_misses = 4
    mem = r.memory
    r.fight.mnemos.hp = 1
    r.fight.mnemos.block = 0
    r.step({"type": "play", "slot": to_hand(r.fight, r.fight.player.slots[0].card.id)})   # A-015: put it in hand
    r.step({"type": "path", "choice": "sanctum"})
    assert r.fight.kairos_misses == 0       # a new fight starts with a clean threshold
    assert r.memory is mem and len(mem.records) >= 1


# ======================================================================
# 4. Forget resets Kairos's cooldown (D3)
# ======================================================================

def test_kairos_baseline_every_three_turns_phase_one():
    f = _scripted(["hold_fast"], memory=_mem(20, 20))
    assert _kairos_turns(f, 9) == [3, 6, 9]


def test_forget_on_turn_two_pushes_next_kairos_from_turn_three_to_five():
    f = _scripted(["forget", "hold_fast"], class_id="trickster", memory=_mem(20, 20))
    assert _kairos_turns(f, 9, plan={2: "forget"}) == [5, 8]
    assert f.mnemos.last_kairos_turn == 8


def test_forget_plus_also_resets_kairos():
    f = _scripted(["forget", "hold_fast"], class_id="trickster", memory=_mem(20, 20), upgraded=("forget",))
    assert _kairos_turns(f, 9, plan={2: "forget"}) == [5, 8]
    ev = [e for e in f.events if e["type"] == "forget"]
    assert ev and ev[0]["turns"] == 5       # Forget+ erases 5 turns (memory had 21 records, plenty)


def test_forget_extends_a_cooldown_already_running():
    """Kairos on turn 3 (normally next on 6). Forget on turn 5 restarts the clock: next on turn 8."""
    f = _scripted(["forget", "hold_fast"], class_id="trickster", memory=_mem(20, 20))
    assert _kairos_turns(f, 9, plan={5: "forget"}) == [3, 8]


def test_forget_phase_two_uses_the_two_turn_cooldown():
    ctrl = _scripted(["forget", "hold_fast"], class_id="trickster", memory=_mem(20, 20))
    ctrl.mnemos.phase = 2
    assert _kairos_turns(ctrl, 9) == [3, 5, 7, 9]
    f = _scripted(["forget", "hold_fast"], class_id="trickster", memory=_mem(20, 20))
    f.mnemos.phase = 2
    assert _kairos_turns(f, 9, plan={2: "forget"}) == [4, 6, 8]


def test_forget_sets_last_kairos_turn_and_survives_empty_memory():
    f = make_fight(["forget"], class_id="trickster", intents=["gather"])
    play(f, "forget")
    assert f.mnemos.last_kairos_turn == f.turn == 1
    assert [e["turns"] for e in f.events if e["type"] == "forget"] == [0]   # nothing to forget on turn 1
    assert any(e["type"] == "kairos_reset" for e in f.events)


def test_forget_cannot_cancel_a_kairos_already_chosen_this_turn_AMBIGUITY_PIN():
    """Mnemos commits before the player acts. Playing Forget on a Kairos turn does not cancel that Kairos:
    its prediction (made from memory BEFORE the erase) still resolves. The GDD does not say either way."""
    f = _scripted(["forget", "hold_fast"], class_id="trickster", memory=_mem(20, 20))
    for _ in range(2):
        play(f, "hold_fast")
        f.end_turn()
    assert f.turn == 3 and f.mnemos.intent["kind"] == "kairos" and f.mnemos.intent["prediction"] == "defend"
    play(f, "forget")                       # a pure setup turn, defend was predicted
    f.end_turn()
    assert f.kairos_attempts == 1 and f.kairos_misses == 1
    assert st.get(f.mnemos, "staggered") == 2                    # Trickster passive on a miss
    assert f.mnemos.last_kairos_turn == 3                        # reset did not push the clock beyond this turn


def test_forget_on_a_kairos_turn_still_lets_a_setup_prediction_hit_AMBIGUITY_PIN():
    """Forget's own turn is a `setup` turn, so a Kairos(setup) committed earlier punishes it (Unweave)."""
    f = make_fight(["forget"], class_id="trickster", intents=[("kairos", "setup"), "gather"])
    big(f)
    hp = f.player.hp
    play(f, "forget")
    f.end_turn()
    assert f.kairos_hits == 1 and f.player.hp < hp


# ======================================================================
# 5. Relic rounds heal 15% of max HP (D4)
# ======================================================================

def _win(run):
    assert run.phase == "fight"
    run.fight.mnemos.hp = 1
    run.fight.mnemos.block = 0
    # draw pile (A-015): deck card 0 (flicker) may not be in her hand, so put it there first
    run.step({"type": "play", "slot": to_hand(run.fight, run.fight.player.slots[0].card.id)})


def _advance_to_relic(run, hp=None):
    """Win fights (Sanctum in between) until a relic offer is pending; set HP before winning each relic round."""
    for _ in range(8):
        if hp is not None and run.round in (3, 6):
            run.fight.player.hp = hp
        _win(run)
        if run.phase == "relic":
            return
        assert run.phase == "path"
        run.step({"type": "path", "choice": "sanctum"})
    raise AssertionError("never reached a relic round")


HEAL = mnemos_cfg()["relic_round_heal"]


def _rest(run, tier=0):
    """The post-fight rest heal (A-005) that a won fight adds before the relic/path choice."""
    return int(run.max_hp * tier_cfg(tier)["rest_heal"])


def test_relic_round_heal_is_fifteen_percent():
    assert HEAL == 0.15


@pytest.mark.parametrize("class_id", ["bastion", "hexweaver", "trickster"])
@pytest.mark.parametrize("action", [{"type": "relic", "skip": True}, {"type": "relic", "pick": 0}])
def test_relic_round_heals_whether_you_skip_or_pick(class_id, action):
    r = Run(class_id, seed=6)
    _advance_to_relic(r, hp=10)
    max_hp = r.max_hp
    assert r.hp == 10 + _rest(r)               # the won fight already gave its rest heal
    r.step(action)
    assert r.hp == 10 + _rest(r) + int(max_hp * HEAL)
    assert r.fight.player.hp == r.hp          # the next fight starts with the healed HP


def test_relic_round_heal_is_capped_at_max_hp_and_reports_actual_amount():
    r = Run("bastion", seed=6)
    _advance_to_relic(r, hp=r.max_hp - 5 - _rest(r))   # start lower so the rest heal leaves Red exactly 5 short
    assert r.hp == r.max_hp - 5
    r.step({"type": "relic", "skip": True})
    assert r.hp == r.max_hp == classes()["bastion"].hp
    assert r.path_log[-1]["healed"] == 5
    assert [e for e in r.events if e["type"] == "relic"][-1]["healed"] == 5


def test_relic_round_heal_at_full_hp_is_zero():
    r = Run("bastion", seed=6)
    _advance_to_relic(r, hp=r.max_hp)
    r.step({"type": "relic", "skip": True})
    assert r.hp == r.max_hp and r.path_log[-1]["healed"] == 0


def test_relic_round_heal_rounds_down_hexweaver():
    r = Run("hexweaver", seed=6)               # 15% of max HP, rounded down
    _advance_to_relic(r, hp=20)
    r.step({"type": "relic", "skip": True})
    assert r.hp == 20 + _rest(r) + int(classes()["hexweaver"].hp * HEAL)


def test_relic_round_heal_uses_current_max_hp_after_a_skipped_draft():
    r = Run("bastion", seed=6)
    _win(r)
    r.step({"type": "path", "choice": "draft"})
    r.step({"type": "draft", "skip": True})    # +5 max HP
    assert r.max_hp == classes()["bastion"].hp + 5
    _advance_to_relic(r, hp=10)
    r.step({"type": "relic", "skip": True})
    assert r.hp == 10 + _rest(r) + int(r.max_hp * HEAL)


def test_relic_heal_happens_on_both_relic_rounds_and_is_tier_independent():
    r = Run("bastion", tier=3, seed=6)         # tier 3 Sanctum heals only 25%, relic rest is flat 15%
    _advance_to_relic(r, hp=10)
    r.step({"type": "relic", "skip": True})
    assert r.hp == 10 + _rest(r, 3) + int(r.max_hp * HEAL)
    _advance_to_relic(r, hp=10)
    assert r.round == 6
    r.step({"type": "relic", "skip": True})
    assert r.hp == 10 + _rest(r, 3) + int(r.max_hp * HEAL)


def test_non_relic_choices_do_not_get_the_rest():
    r = Run("bastion", seed=6)
    r.fight.player.hp = 30
    _win(r)
    r.step({"type": "path", "choice": "forge"})
    r.step({"type": "forge", "slot": 0})
    assert r.hp == 30 + _rest(r)               # only the post-fight rest, no relic-round heal


# ======================================================================
# 6. The Eye (C4): level 0-3 in public_state
# ======================================================================

def test_eye_is_zero_with_no_data_and_in_public_state():
    f = make_fight(["hold_fast"], intents=["strike"])
    ps = f.public_state()["mnemos"]
    assert ps["certainty"] == 0 and f.eye_confidence == 0.0


def test_eye_stays_an_int_between_0_and_3_through_a_long_scripted_fight():
    f = _scripted(["hold_fast", "flicker"], memory=_mem(14, 20))
    f.mnemos.hp = f.mnemos.max_hp = 10 ** 6
    levels = set()
    for _ in range(30):
        if f.over:
            break
        eye = f.public_state()["mnemos"]["certainty"]
        assert isinstance(eye, int) and 0 <= eye <= 3
        levels.add(eye)
        play(f, "hold_fast")
        f.end_turn()
    assert len(levels) >= 2                     # it actually moves


def test_eye_on_ordinary_turn_uses_the_frequency_predictor():
    f = _scripted(["hold_fast"], memory=_mem(14, 20))
    it = f.mnemos.intent
    assert it["kind"] != "kairos"
    expect = f.memory.predict(it["cat"], "high").confidence
    assert f.eye_confidence == expect
    assert f.public_state()["mnemos"]["certainty"] == eye_level(expect)


@pytest.mark.usefixtures("old_scripted_threshold")
def test_eye_on_kairos_turn_uses_the_kairos_confidence():
    f = _scripted(["hold_fast"], memory=_mem(14, 20))
    for _ in range(2):
        play(f, "hold_fast")
        f.end_turn()
    it = f.mnemos.intent
    assert it["kind"] == "kairos" and abs(it["confidence"] - 0.7) < 1e-9
    assert f.eye_confidence == it["confidence"]
    assert f.public_state()["mnemos"]["certainty"] == eye_level(0.7) == 2


def test_eye_on_kairos_turn_includes_habit_bias():
    f = _scripted(["hold_fast"], memory=_mem(14, 20), habits=({"id": "hide_from_kairos"},))
    for _ in range(2):
        play(f, "hold_fast")
        f.end_turn()
    it = f.mnemos.intent
    assert it["kind"] == "kairos" and it["confidence"] > 0.9      # 0.7 + 0.25 bias
    assert f.public_state()["mnemos"]["certainty"] == 3


def test_obscure_halves_the_eye_on_a_kairos_turn(monkeypatch):
    """Lower the threshold so a halved-confidence Kairos can still fire; the Eye must show the halved value."""
    monkeypatch.setitem(mnemos_cfg()["kairos"], "confidence_threshold", 0.3)
    ctrl = _scripted(["obscure", "hold_fast"], class_id="trickster", memory=_mem(20, 20))
    ctrl.end_turn(); ctrl.end_turn()
    assert ctrl.mnemos.intent["kind"] == "kairos" and ctrl.mnemos.intent["confidence"] == 1.0
    assert ctrl.public_state()["mnemos"]["certainty"] == 3

    f = _scripted(["obscure", "hold_fast"], class_id="trickster", memory=_mem(20, 20))
    f.end_turn()
    play(f, "obscure")                          # turn 2
    f.end_turn()
    it = f.mnemos.intent
    assert f.turn == 3 and it["kind"] == "kairos"
    assert it["confidence"] == 0.5
    assert f.eye_confidence == 0.5 and f.public_state()["mnemos"]["certainty"] == eye_level(0.5) == 1
    assert f.memory._scale_next == 1.0          # Obscure lasts exactly one intent choice
    f.end_turn(); f.end_turn()
    assert f.mnemos.last_kairos_turn >= 3


def test_obscure_blocks_a_borderline_kairos_with_default_threshold():
    f = _scripted(["obscure", "hold_fast"], class_id="trickster", memory=_mem(20, 20))
    f.end_turn()
    play(f, "obscure")
    f.end_turn()
    assert f.turn == 3 and f.mnemos.intent["kind"] != "kairos"   # 1.0 x 0.5 = 0.5 < 0.55


def test_obscure_does_not_dim_the_eye_on_a_non_kairos_turn_AMBIGUITY_PIN():
    """GDD 4.4: Obscure halves 'Mnemos's prediction confidence' next turn. The scale only touches the Kairos
    decision; on an ordinary turn the Eye (and the logged prediction_conf) still show the unscaled guess."""
    f = _scripted(["obscure", "hold_fast"], class_id="trickster", memory=_mem(20, 20))
    f.end_turn()
    play(f, "obscure")
    f.end_turn()
    it = f.mnemos.intent
    assert it["kind"] != "kairos"
    assert f.eye_confidence == f.memory.predict(it["cat"], "high").confidence


def test_eye_reaches_run_public_state():
    r = Run("bastion", seed=2)
    eye = r.public_state()["fight"]["mnemos"]["certainty"]
    assert isinstance(eye, int) and 0 <= eye <= 3


# ======================================================================
# 7. Intel display rule (E1): shown vs fading vs eye; Mnemos counters only shown habits
# ======================================================================

def rec(**kw):
    base = {"fight": 0, "turn": 1, "intent_kind": "strike", "intent_cat": "attack", "intent_damage": 7,
            "hp_pct": 0.9, "hp_band": "high", "mnemos_exposed": False, "after_kairos_miss": False,
            "hp_lost_prev": 0, "cards": [], "category": "attack", "energy_left": 0,
            # draw pile (A-015): habits only count turns where the choice was possible, so by default she held an
            # attack, a defend and a heal card on every turn
            "available": ["flicker", "hold_fast", "mend"]}
    base.update(kw)
    return base


def heal_card(i):
    """A heal card record; alternates the two real heal cards so favorite_card does not also trigger."""
    return {"id": ("mend", "last_light")[i % 2], "tag": "heal", "type": "technique", "cost": 1}


def low_hp_turns(heals, others):
    """Turns below 40% HP: `heals` heal turns and `others` attack turns (heal_low is 70% over 5+ turns)."""
    out = [rec(hp_pct=0.3, category="heal", turn=i, cards=[heal_card(i)]) for i in range(heals)]
    out += [rec(hp_pct=0.3, category="attack", turn=100 + i) for i in range(others)]
    return out


def ids(lines):
    return [l["id"] for l in lines]


def test_line_shown_exactly_at_the_trigger_rate():
    t = IntelTracker()
    out = t.update(low_hp_turns(7, 3), [], [])              # 7/10 = 0.70 = trigger
    assert ids(out["lines"]) == ["heal_low"] and out["fading"] == [] and out["eyes"] == 1


def test_line_not_shown_just_below_trigger_before_it_ever_unlocked():
    t = IntelTracker()
    out = t.update(low_hp_turns(69, 31), [], [])            # 0.69
    assert out["lines"] == [] and out["fading"] == [] and out["eyes"] == 0


def test_unlock_needs_the_minimum_sample_even_at_100_percent():
    t = IntelTracker()
    assert t.update(low_hp_turns(4, 0), [], [])["eyes"] == 0
    assert t.update(low_hp_turns(5, 0), [], [])["eyes"] == 1


def test_fading_hides_the_line_keeps_the_eye_and_stops_the_counter():
    t = IntelTracker()
    t.update(low_hp_turns(5, 0), [], [])
    assert [h["id"] for h in t.active_habits()] == ["heal_low"]
    out = t.update(low_hp_turns(6, 4), [], [])              # 0.60: below 0.70, above half (0.35)
    assert out["lines"] == [] and out["fading"] == ["heal_low"]
    assert out["eyes"] == 1 and out["new"] == [] and out["lost"] == [] and out["relearn"] == []
    assert t.active_habits() == ()                          # Mnemos does not counter a line the player can't see


def test_fading_habit_comes_back_without_a_new_unlock_announcement():
    t = IntelTracker()
    t.update(low_hp_turns(5, 0), [], [])
    t.update(low_hp_turns(6, 4), [], [])
    out = t.update(low_hp_turns(8, 2), [], [])              # 0.80 again
    assert ids(out["lines"]) == ["heal_low"] and out["fading"] == [] and out["new"] == []
    assert [h["id"] for h in t.active_habits()] == ["heal_low"]


def test_eye_closes_only_strictly_below_half_the_trigger():
    t = IntelTracker()
    t.update(low_hp_turns(5, 0), [], [])
    out = t.update(low_hp_turns(7, 13), [], [])             # 7/20 = 0.35 = exactly half of 0.70: still open
    assert out["fading"] == ["heal_low"] and out["lost"] == [] and out["eyes"] == 1
    out = t.update(low_hp_turns(6, 14), [], [])             # 0.30 < 0.35: the eye closes
    assert out["lost"] == ["heal_low"] and out["eyes"] == 0 and out["fading"] == [] and out["lines"] == []
    assert out["relearn"] == [t.cfg["relearn"]["habit_lost"]]
    assert t.active_habits() == ()


def test_forgotten_records_below_min_sample_keep_the_eye_open_but_hide_the_line():
    """Forget can shrink the sample under min_n: not enough data to show the line, but not proof the habit broke."""
    t = IntelTracker()
    t.update(low_hp_turns(5, 0), [], [])
    out = t.update(low_hp_turns(3, 0), [], [])              # 3 samples (< 5), still 100% heal
    assert out["lines"] == [] and out["fading"] == ["heal_low"] and out["eyes"] == 1 and out["lost"] == []
    out = t.update([], [], [])                              # everything forgotten
    assert out["lost"] == ["heal_low"] and out["eyes"] == 0


def test_two_habits_lost_in_one_update_uses_the_many_lost_line():
    t = IntelTracker()
    first = [rec(hp_pct=0.3, category="heal", cards=[heal_card(i)], energy_left=1, turn=i) for i in range(8)]
    out = t.update(first, [], [])
    assert {"heal_low", "unspent_energy"} <= set(ids(out["lines"]))
    calm = [rec(hp_pct=0.9, category="attack", energy_left=0, turn=i) for i in range(20)]
    out = t.update(calm, [], [])
    assert {"heal_low", "unspent_energy"} <= set(out["lost"])
    assert out["relearn"] == [t.cfg["relearn"]["many_habits_lost"]]


def _habit_fight(habits, hp_pct=0.25):
    f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=500, policy=FixedPolicy(["strike"]), habits=habits)
    f.player.hp = int(f.player.max_hp * hp_pct)
    f.start()
    return f


def test_counter_weights_apply_only_to_shown_habits():
    t = IntelTracker()
    t.update(low_hp_turns(5, 0), [], [])
    mult, bias = habit_counters(_habit_fight(t.active_habits()))
    assert mult.get("blight") == 2 and bias.get("heal") == pytest.approx(0.2)
    t.update(low_hp_turns(6, 4), [], [])                    # now fading
    assert habit_counters(_habit_fight(t.active_habits())) == ({}, {})


def test_run_passes_only_shown_habits_to_the_next_fight():
    r = Run("bastion", seed=3)
    r.memory.records = low_hp_turns(5, 0)
    r._start_next_fight()                                   # round 2: intel.update runs on the memory
    assert [h["id"] for h in r.fight.habits] == ["heal_low"]
    assert r.public_state()["intel"]["eyes"] == 1 and len(r.public_state()["intel"]["lines"]) == 1
    r.memory.records = low_hp_turns(6, 4)                   # habit fades
    r._start_next_fight()
    assert r.fight.habits == ()
    ps = r.public_state()["intel"]
    assert ps["lines"] == [] and ps["eyes"] == 1            # line hidden, eye still open


# ======================================================================
# 8. The opener line measures the FIRST card on turn 1 (E2)
# ======================================================================

def _opener_fights(orders, memory=None):
    """Play one-turn fights with a shared memory. orders: list of lists of card ids to play on turn 1."""
    mem = memory or Memory()
    for i, order in enumerate(orders):
        f = Fight.quick("bastion", ["flicker", "hold_fast"], mnemos_hp=5000, policy=FixedPolicy(["gather"]),
                        memory=mem)
        f.fight_index = i
        f.player.max_hp = f.player.hp = 10_000
        f.start()
        for cid in order:
            play(f, cid)
        f.end_turn()
    return mem


def test_opener_is_the_first_card_played_not_slot_order():
    mem = _opener_fights([["hold_fast", "flicker"]] * 3)
    m = measure_all(mem.records, [])["opener_card"]
    assert m["params"]["card"] == cards()["hold_fast"].name and m["params"]["tag"] == "defend"
    assert m["rate"] == 1.0 and m["n"] == 3


def test_opener_line_text_and_unlock_from_real_fights():
    mem = _opener_fights([["hold_fast", "flicker"]] * 3)
    out = IntelTracker().update(mem.records, [], [])
    texts = [l["text"] for l in out["lines"] if l["id"] == "opener_card"]
    tmpl = next(h["text"] for h in intel_cfg()["habits"] if h["id"] == "opener_card")
    assert texts == [tmpl.format(card=cards()["hold_fast"].name)]


def test_opener_at_exactly_75_percent_unlocks_and_two_thirds_does_not():
    mem = _opener_fights([["flicker"], ["flicker"], ["flicker"], ["hold_fast"]])
    assert "opener_card" in ids(IntelTracker().update(mem.records, [], [])["lines"])
    mem = _opener_fights([["flicker"], ["flicker"], ["hold_fast"]])
    assert "opener_card" not in ids(IntelTracker().update(mem.records, [], [])["lines"])


def test_an_empty_first_turn_counts_as_a_fight_without_the_opener():
    mem = _opener_fights([["flicker"], ["flicker"], []])
    m = measure_all(mem.records, [])["opener_card"]
    assert m["n"] == 3 and abs(m["rate"] - 2 / 3) < 1e-9


def test_opener_ignores_a_fight_whose_turn_one_was_forgotten():
    """If Forget erased turn 1 of the current fight, that fight is neither for nor against the opener."""
    mem = _opener_fights([["flicker"]] * 3)
    mem.records = [r for r in mem.records if not (r["fight"] == 0 and r["turn"] == 1)]
    m = measure_all(mem.records, [])["opener_card"]
    assert m["n"] == 2 and m["rate"] == 1.0


def test_opener_counter_only_fires_on_turn_one():
    habit = ({"id": "opener_card", "tag": "attack", "card": "Flicker"},)
    f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=500, policy=FixedPolicy(["gather"]), habits=habit)
    f.start()
    mult, _ = habit_counters(f)
    assert mult == {"ward": 4, "guarded": 4}
    f.end_turn()
    assert f.turn == 2 and habit_counters(f) == ({}, {})


# ======================================================================
# 9. Intent text explains statuses (E3)
# ======================================================================

def _text(intent, **kw):
    f = make_fight(["hold_fast"], intents=[intent], **kw)
    return f.public_intent()["text"]


def test_exposed_text_matches_the_actual_rule_numbers():
    t = _text("unravel")
    assert t == f"{st.STATUS_NAMES['exposed']} 2 (you take +{round(st.EXPOSED_BONUS * 100)}% damage)"


def test_sapped_text_on_drain_matches_the_actual_rule_numbers():
    dmg = mnemos_cfg()["intents"]["drain"]["damage"]
    assert _text("drain") == f"Attack {dmg} + {st.STATUS_NAMES['sapped']} 2 (you deal -{round(st.SAPPED_PENALTY * 100)}% damage)"


def test_venom_text_explains_the_tick():
    t = _text("blight")
    assert t.startswith(f"{st.STATUS_NAMES['venom']} 4 (") and "HP" in t and "turn" in t


def test_every_status_mnemos_can_inflict_has_a_real_explanation():
    for kind, cfg in mnemos_cfg()["intents"].items():
        for status in cfg.get("apply", {}):
            text = intent_text({"name": cfg["name"], "apply": {status: 1}})
            assert "(debuff)" not in text, (kind, status)      # the generic fallback means a missing explanation


def test_non_status_intents_have_no_parenthetical():
    ic = mnemos_cfg()["intents"]
    assert _text("strike") == f"Attack {ic['strike']['damage']}"
    assert _text("ward") == f"Defend {ic['ward']['block']}"
    assert _text("gather") == f"Buff +{ic['gather']['might']} {st.STATUS_NAMES['might']}"
    assert _text("guarded") == f"Attack {ic['guarded']['damage']} + Defend {ic['guarded']['block']}"
    assert _text("barrage") == f"Attack {ic['barrage']['damage']}x{ic['barrage']['hits']}"
    assert "(" not in _text("strike")


def test_attack_text_shows_damage_after_might_and_exposed():
    f = make_fight(["hold_fast"], intents=["strike"])
    st.add(f.mnemos, "might", 2)
    st.add(f.player, "exposed", 2)
    base = mnemos_cfg()["intents"]["strike"]["damage"]
    expect = st.attack_damage(base, f.mnemos, f.player)
    assert expect == int((base + 2) * 1.5)
    assert f.public_intent()["text"] == f"Attack {expect}" and f.public_intent()["damage_now"] == expect


def test_recall_of_a_status_card_explains_the_status():
    f = make_fight(["weak_point"], intents=["gather", "recall"])
    play(f, "weak_point")
    f.end_turn()
    assert f.public_intent()["text"] == f"Mimicry ({cards()['weak_point'].name}): {st.STATUS_NAMES['exposed']} 2 (you take +{round(st.EXPOSED_BONUS * 100)}% damage)"
    f.end_turn()
    assert st.get(f.player, "exposed") == 2


def test_kairos_text_is_only_a_question_mark_until_feint_reveals():
    f = make_fight(["feint"], class_id="trickster", intents=[("kairos", "heal")])
    pub = f.public_intent()
    assert pub == {"kind": "kairos", "name": mnemos_cfg()["intents"]["kairos"]["name"], "cat": "kairos", "text": "?"}
    play(f, "feint")
    pub = f.public_intent()
    assert pub["text"] == "?" and pub["prediction"] == "heal" and pub["counter"] == mnemos_cfg()["kairos"]["counters"]["heal"]["name"]
    assert "confidence" not in pub


# ======================================================================
# 10. The 'noisy' bot (C3)
# ======================================================================

class _StubRun:
    def __init__(self, actions):
        self._actions = actions

    def legal_actions(self):
        return list(self._actions)


class _StubRng:
    def __init__(self, value):
        self.value = value
        self.chose = 0

    def random(self):
        return self.value

    def choice(self, seq):
        self.chose += 1
        return seq[-1]


BASE = {"type": "from-healer"}
LEGAL = [{"type": "end_turn"}, {"type": "play", "slot": 0}]


def test_noisy_is_registered_and_extends_healer_with_thirty_percent_noise():
    assert BOTS["noisy"] is NoisyBot and NoisyBot.name == "noisy"
    assert issubclass(NoisyBot, HealerBot) and NOISE == 0.30


def test_noisy_boundary_below_thirty_percent_is_random_at_thirty_is_healer(monkeypatch):
    monkeypatch.setattr(Bot, "act", lambda self, run: BASE)
    rng = _StubRng(0.2999)
    assert NoisyBot(rng).act(_StubRun(LEGAL)) == LEGAL[-1] and rng.chose == 1
    rng = _StubRng(0.30)
    assert NoisyBot(rng).act(_StubRun(LEGAL)) == BASE and rng.chose == 0
    rng = _StubRng(0.99)
    assert NoisyBot(rng).act(_StubRun(LEGAL)) == BASE


def test_noisy_noise_rate_is_about_thirty_percent(monkeypatch):
    monkeypatch.setattr(Bot, "act", lambda self, run: BASE)
    bot = NoisyBot(random.Random(7))
    run = _StubRun(LEGAL)
    n = 20_000
    noisy = sum(bot.act(run) != BASE for _ in range(n))
    assert abs(noisy / n - NOISE) < 0.015


def test_noisy_random_choices_are_always_legal_during_a_real_run():
    for seed in range(3):
        run = Run("trickster", tier=1, seed=seed)
        bot = NoisyBot(random.Random(seed))
        steps = 0
        while not run.over and steps < 5000:
            action = bot.act(run)
            assert action in run.legal_actions()
            run.step(action)
            steps += 1
        assert run.over


def test_noisy_games_are_deterministic_per_seed_and_complete_cleanly():
    a = play_game("hexweaver", 1, "noisy", 11)
    assert "summary" in a and a == play_game("hexweaver", 1, "noisy", 11)


# ======================================================================
# 11. Starting loadouts and class HP in v1.2 (F1) (B1, A4)
# ======================================================================

GDD_LOADOUTS = {
    # draw pile (A-015): the starting deck is the old 5 cards + flicker + hold_fast
    "bastion": (90, ("flicker", "hold_fast", "rampart", "answer_in_kind", "shield_bash", "flicker", "hold_fast")),
    # A-054: Hedge Witch HP 72 (Kettle replaces Pebble Toss); Huntsman HP 80 (Nock replaces Pebble Toss)
    "hexweaver": (72, ("flicker", "hold_fast", "seep", "hex_bolt", "bubbling_kettle", "flicker", "hold_fast")),
    "trickster": (80, (
        "flicker", "hold_fast", "quick_cut", "feint", "sleight_of_hand", "flicker", "hold_fast")),
}


@pytest.mark.parametrize("cid", sorted(GDD_LOADOUTS))
def test_class_hp_and_starting_loadout_match_gdd(cid):
    hp, deck = GDD_LOADOUTS[cid]
    c = classes()[cid]
    assert c.hp == hp and c.starting_deck == deck
    r = Run(cid)
    assert [x.card_id for x in r.deck] == list(deck) and r.max_hp == r.hp == hp
    assert len(r.fight.player.slots) == 7 and r.max_slots is None   # A-015: no deck cap
