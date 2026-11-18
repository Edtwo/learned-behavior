"""Rules audit of the draw pile (A-015): edge cases beyond tests/test_draw_pile.py."""
import random

import pytest

from engine.combat import HAND_MAX, Fight
from engine.content import classes, mnemos_cfg
from engine.combat import tier_cfg
from engine.habits import measure_all
from engine.memory import Memory
from engine.mnemos import FixedPolicy
from engine.run import Run
from tests.conftest import make_fight, to_hand


def started(deck, seed=0, relics=(), intents=("gather",), upgraded=()):
    f = Fight.quick("bastion", list(deck), mnemos_hp=10_000, policy=FixedPolicy(intents), seed=seed,
                    relics=relics, upgraded=upgraded)
    f.start()
    return f


def piles_ok(f):
    p = f.player
    assert sorted(p.draw_pile + p.hand + p.discard + p.spent) == list(range(len(p.slots)))


def test_global_random_state_untouched_by_a_whole_fight():
    random.seed(77)
    expect = random.getstate()
    f = started(["flicker"] * 12, seed=4)
    for _ in range(6):
        f.end_turn()
    assert random.getstate() == expect


def test_piles_invariant_over_many_turns_with_plays():
    f = started(["flicker", "hold_fast", "echoing_blow", "last_light", "steady_breath", "mend", "rampart",
                 "flicker", "hold_fast"], seed=2)
    for _ in range(8):
        f.player.energy = 10
        for a in f.legal_actions():
            if a["type"] == "play" and f.can_play(a["slot"]) and not f.over:
                f.play(a["slot"])
                piles_ok(f)
                break
        if f.over:
            break
        f.end_turn()
        piles_ok(f)
        assert len(f.player.hand) <= HAND_MAX


def test_bigger_basket_hand_is_six_every_turn_and_never_above_7():
    f = started(["flicker"] * 12, relics=("seventh_slot",))
    for _ in range(4):
        assert len(f.player.hand) == 6
        f.end_turn()
    f.draw(5)
    assert len(f.player.hand) == HAND_MAX


def test_spent_cards_are_never_reshuffled_back():
    f = started(["last_light"] + ["flicker"] * 5, seed=1)
    i = to_hand(f, "last_light")
    f.player.energy = 10
    f.play(i)
    for _ in range(6):
        f.end_turn()
        assert i not in f.player.hand and i not in f.player.draw_pile and i not in f.player.discard
    piles_ok(f)


def test_ritual_is_spent_for_the_fight():
    ritual = next(cid for cid, c in __import__("engine.content", fromlist=["cards"]).cards().items()
                  if c.is_ritual and c.owner in ("bastion", "shared"))
    f = started([ritual] + ["flicker"] * 5, seed=1)
    i = to_hand(f, ritual)
    f.player.energy = 10
    f.play(i)
    assert i in f.player.spent
    for _ in range(5):
        f.end_turn()
        assert i not in f.player.hand + f.player.draw_pile + f.player.discard


def test_echo_returns_to_discard_at_end_of_turn_and_can_be_redrawn():
    f = started(["echoing_blow"] * 1 + ["flicker"] * 5, seed=1)
    i = to_hand(f, "echoing_blow")
    f.player.energy = 10
    f.play(i)
    assert i in f.player.hand
    f.end_turn()
    assert i in f.player.discard or i in f.player.hand or i in f.player.draw_pile
    piles_ok(f)


def test_catch_your_breath_never_draws_itself_even_with_empty_piles():
    # Deck = only Catch Your Breath + 1 other: after playing it, draw pile empty and the only discard is itself.
    f = started(["steady_breath", "flicker"], seed=0)
    i = to_hand(f, "steady_breath")
    f.player.energy = 3
    hand_before = len(f.player.hand)
    f.play(i)
    assert i not in f.player.hand, "Catch Your Breath drew itself from the reshuffled discard"
    piles_ok(f)


def test_catch_your_breath_with_nothing_to_draw_is_safe():
    f = started(["steady_breath"], seed=0)
    e = f.player.energy
    f.play(f.player.hand[0])
    assert f.player.energy == e - 1 + 1   # costs 1 (A-018), gains 1
    piles_ok(f)


def test_catch_your_breath_plus_draws_two():
    f = started(["steady_breath"] + ["flicker"] * 9, seed=0, upgraded=("steady_breath",))
    i = to_hand(f, "steady_breath")
    f.player.hand = [i] + f.player.hand[:3] if i not in f.player.hand[:3] else f.player.hand[:4]
    f.player.draw_pile = [x for x in range(10) if x not in f.player.hand and x not in f.player.discard]
    n = len(f.player.hand)
    f.play(i)
    assert len(f.player.hand) == n - 1 + 2


def test_draw_when_hand_is_full_leaves_cards_in_pile():
    f = started(["flicker"] * 12)
    f.draw(10)
    assert len(f.player.hand) == HAND_MAX
    piles_ok(f)
    assert f.draw(1) == 0


def test_record_forced_equals_one_possible_and_could_spend_present():
    f = started(["flicker"] * 6 + ["hold_fast"] * 4, seed=3)
    for _ in range(6):
        f.end_turn()
    for r in f.turn_log:
        assert r["forced"] == (len(r["possible"]) == 1)
        assert "could_spend" in r and isinstance(r["could_spend"], bool)
        assert set(r["available"]) <= set(r["hand"])


def test_possible_ignores_unaffordable_cards():
    f = started(["flicker", "hold_fast"], seed=0)
    f.player.energy = 0
    cost_ok = [i for i in f.player.hand if f.can_play(i)]
    assert f.possible_categories() == ["defend"] or all(
        f.player.slots[i].stats.cost == 0 for i in cost_ok)


def test_forced_pounce_damage_uses_base_and_tier_mult_no_crit_no_effect():
    # crit multiplier left ON on purpose: a forced Pounce must not apply it
    f = make_fight(["hold_fast", "rampart"], intents=(("kairos", "defend"),), hp=100, tier=2)
    f.player.max_hp = 100
    f.player.block = 0
    hp = f.player.hp
    f.end_turn()
    c = mnemos_cfg()["kairos"]["counters"]["defend"]
    expect = int(c["damage"] * tier_cfg(2)["dmg_mult"])
    assert f.kairos_forced == 1 and f.kairos_attempts == 0
    assert f.kairos_hits == 0 and f.kairos_misses == 0
    assert hp - f.player.hp <= expect          # no x2
    assert "staggered" not in f.mnemos.statuses


def test_forced_pounce_does_not_break_block_or_apply_extras():
    f = make_fight(["hold_fast", "rampart"], intents=(("kairos", "defend"),), hp=100)
    f.player.max_hp = 100
    f.play(0)
    blk = f.player.block
    assert blk > 0
    f.end_turn()
    # Shatter (break all block) is the counter's special effect: a plain hit must not do it
    assert f.turn_log[-1]["kairos"]["forced"] is True
    ev = [e for e in f.events if e["type"] == "block_reset"]
    # block absorbs part of the hit instead of being deleted first
    from engine.combat import tier_cfg
    dmg = int(mnemos_cfg()["kairos"]["counters"]["defend"]["damage"] * tier_cfg(0)["dmg_mult"])
    assert f.player.hp == 100 - max(0, dmg - blk)      # Block absorbed the plain hit (no Shatter, no x2)


def test_forced_wrong_prediction_is_a_normal_miss():
    # Wolf predicted attack but the forced turn was defend: a real miss (Staggered), not a free pass.
    f = make_fight(["hold_fast", "rampart"], intents=(("kairos", "attack"),), hp=100)
    f.end_turn()
    assert f.kairos_misses == 1 and f.kairos_forced == 0
    assert f.mnemos.statuses.get("staggered")


def test_lethe_auto_miss_beats_forced():
    f = make_fight(["hold_fast", "rampart"], intents=(("kairos", "defend"),), relics=("glass_of_lethe",))
    f.end_turn()
    assert f.kairos_misses == 1 and f.kairos_forced == 0


def test_memory_includes_unforced_but_not_forced_in_predict():
    m = Memory()
    base = {"intent_cat": "attack", "hp_band": "high"}
    for _ in range(4):
        m.record(dict(base, category="attack", forced=False))
    for _ in range(10):
        m.record(dict(base, category="defend", forced=True))
    p = m.predict("attack", "high")
    assert p.best == "attack" and p.samples == 4


def _rec(**kw):
    base = {"fight": 0, "turn": 1, "round": 1, "category": "attack", "cards": [], "intent_kind": "strike",
            "intent_cat": "attack", "intent_damage": 6, "hp_pct": 0.3, "mnemos_exposed": False,
            "after_kairos_miss": False, "hp_lost_prev": 0, "energy_left": 0, "hand": ["flicker"],
            "available": ["flicker"], "possible": ["attack", "defend"], "forced": False, "could_spend": False}
    base.update(kw)
    return base


def test_forced_turns_excluded_from_habit_rates():
    recs = [_rec(turn=1, category="attack"), _rec(turn=2, category="attack"),
            _rec(turn=3, category="defend", possible=["defend"], forced=True, available=[], hand=[])]
    m = measure_all(recs, [])
    assert m["always_attack"]["n"] == 2 and m["always_attack"]["rate"] == 1.0


def test_block_big_attack_denominator_needs_a_defend_possible():
    # defend is always possible, so a big-attack turn counts even with no block card; check n only counts big attacks
    recs = [_rec(turn=t, intent_damage=14, available=["hold_fast"], hand=["hold_fast"]) for t in range(1, 4)] + [_rec(turn=9, intent_damage=3)]
    m = measure_all(recs, [])
    assert m["block_big_attack"]["n"] == 3


def test_opening_draft_flow_and_log():
    r = Run("hexweaver", seed=1, opening_draft=True)
    assert r.phase == "draft"
    offers_seen = []
    for _ in range(3):
        assert len(r.offers) == 3
        offers_seen.append(list(r.offers))
        r.step({"type": "draft", "pick": 0, "replace": None})
    assert r.phase == "fight"
    assert len(r.deck) == 7 + 3
    assert all(d["source"] == "opening" and not d["skipped"] for d in r.draft_log)
    assert r.path_log == []
    assert r.round == 1


def test_opening_draft_skip_is_rejected_or_not_offered():
    r = Run("bastion", seed=1, opening_draft=True)
    assert {"type": "draft", "skip": True} not in r.legal_actions()
    try:
        r.step({"type": "draft", "skip": True})
    except (ValueError, KeyError, TypeError):
        return
    assert len(r.deck) > 7 or r.phase == "draft", "opening draft allowed a Skip"


def test_opening_draft_false_starts_in_fight_with_7():
    r = Run("bastion", seed=1, opening_draft=False)
    assert r.phase == "fight" and len(r.deck) == 7


def test_fight_deck_matches_run_deck_with_copies():
    r = Run("bastion", seed=1, opening_draft=False)
    r.deck += [r.deck[0].__class__("flicker") for _ in range(3)]
    r._start_next_fight()
    assert len(r.fight.player.slots) == len(r.deck)
    piles_ok(r.fight)


def test_skip_gives_max_hp_and_next_draft_has_four():
    r = Run("bastion", seed=2, opening_draft=False)
    r.deck += [r.deck[0].__class__("flicker") for _ in range(5)]
    r.offers, r.phase = r._draft_offers(), "draft"
    mhp, n = r.max_hp, len(r.deck)
    r.step({"type": "draft", "skip": True})
    assert r.max_hp == mhp + 5 and len(r.deck) == n
    r.offers = r._draft_offers()
    assert len(r.offers) == 4


def test_same_seed_same_actions_same_hands():
    def hands(seed):
        f = started(["flicker", "hold_fast", "rampart", "mend", "sharp_recall", "steady_breath", "flicker",
                     "shield_bash"], seed=seed)
        out = []
        for _ in range(5):
            out.append(list(f.player.hand))
            f.end_turn()
        return out
    assert hands(5) == hands(5)


def test_run_fight_accuracy_ignores_forced_turns():
    import inspect
    import engine.run as er
    src = inspect.getsource(er)
    assert 'not r.get("forced")' in src
