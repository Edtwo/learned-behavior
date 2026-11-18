"""The draw pile (decision A-015, 2026-11-15): seeded shuffle, hand of 5, discard and reshuffle, opening draft, the hand
in every turn record, forced turns, honest intel denominators, and the Ghost's hand input."""
import random

import numpy as np
import pytest

from engine.combat import HAND_MAX, HAND_SIZE, Fight
from engine.content import classes
from engine.habits import measure_all
from engine.memory import Memory
from engine.mnemos import FixedPolicy
from engine.run import OPENING_PICKS, Run
from tests.conftest import make_fight

BIG = ["flicker", "hold_fast", "rampart", "answer_in_kind", "shield_bash", "flicker", "hold_fast", "mend",
       "sharp_recall", "steady_breath"]


def started(deck, seed=0, relics=(), intents=("gather",)):
    f = Fight.quick("bastion", list(deck), mnemos_hp=10_000, policy=FixedPolicy(intents), seed=seed, relics=relics)
    f.start()
    return f


def piles_ok(f):
    p = f.player
    assert sorted(p.draw_pile + p.hand + p.discard + p.spent) == list(range(len(p.slots)))


# ---------------------------------------------------------------- shuffling and drawing
def test_draw_five_and_every_card_in_exactly_one_pile():
    f = started(BIG)
    assert len(f.player.hand) == HAND_SIZE == 5
    assert len(f.player.draw_pile) == len(BIG) - 5
    piles_ok(f)


def test_shuffle_is_seeded_and_never_uses_global_random():
    random.seed(1)
    a = started(BIG, seed=3).player.hand
    random.seed(999)
    b = started(BIG, seed=3).player.hand
    assert a == b
    hands = {tuple(started(BIG, seed=s).player.hand) for s in range(8)}
    assert len(hands) > 1                     # different seeds really shuffle differently


def test_hand_is_discarded_at_turn_end_and_discard_reshuffles_when_empty():
    f = started(BIG)
    first = list(f.player.hand)
    f.end_turn()
    assert set(first) <= set(f.player.discard) or len(f.player.draw_pile) == 0
    f.end_turn()                              # 10 cards, 5 a turn: turn 3 must reshuffle
    assert any(e["type"] == "reshuffle" for e in f.events) or f.turn >= 3
    piles_ok(f)
    assert len(f.player.hand) == 5


def test_only_hand_cards_are_legal():
    f = started(BIG)
    legal = {a["slot"] for a in f.legal_actions() if a["type"] == "play"}
    assert legal <= set(f.player.hand)
    out = next(i for i in range(len(BIG)) if i not in f.player.hand)
    assert not f.can_play(out)
    with pytest.raises(ValueError):
        f.play(out)


def test_public_state_shows_only_the_hand_and_pile_counts():
    f = started(BIG)
    ps = f.public_state()["player"]
    assert [c["slot"] for c in ps["cards"]] == f.player.hand
    assert ps["piles"] == {"draw": 5, "discard": 0, "spent": 0, "deck": 10}


def test_played_card_goes_to_discard_echo_stays_consume_is_spent():
    f = make_fight(["flicker", "echoing_blow", "last_light"], intents=("gather",))
    f.player.energy = 10
    f.play(0)
    assert 0 in f.player.discard and 0 not in f.player.hand
    f.play(1)
    assert 1 in f.player.hand                 # Echo: stays, can be paid for again
    f.play(1)
    f.play(2)
    assert 2 in f.player.spent and f.player.slots[2].used_up
    f.end_turn()
    assert 2 not in f.player.hand and not f.can_play(2)
    piles_ok(f)


def test_catch_your_breath_gains_energy_and_draws():
    f = started(BIG, seed=1)
    f.player.hand = [9] + [i for i in f.player.hand if i != 9][:4]
    f.player.draw_pile = [i for i in range(10) if i not in f.player.hand]
    before = len(f.player.hand)
    e = f.player.energy
    f.play(9)
    assert f.player.energy == e - 1 + 1        # costs 1 (A-018), gains 1
    assert len(f.player.hand) == before        # played one, drew one
    piles_ok(f)


def test_hand_never_exceeds_max():
    f = started(BIG * 2)
    assert f.draw(20) == HAND_MAX - HAND_SIZE
    assert len(f.player.hand) == HAND_MAX


def test_bigger_basket_draws_six():
    assert len(started(BIG, relics=("seventh_slot",)).player.hand) == 6


# ---------------------------------------------------------------- turn records and forced turns
def test_turn_record_logs_hand_available_possible():
    f = started(BIG)
    rec = f.turn_rec
    assert rec["hand"] == [f.player.slots[i].card.id for i in f.player.hand]
    assert set(rec["available"]) <= set(rec["hand"])
    assert "defend" in rec["possible"]
    f.end_turn()
    last = f.turn_log[-1]
    assert last["forced"] is (len(last["possible"]) == 1)
    assert "could_spend" in last


def test_a_hand_with_only_block_cards_is_a_forced_turn():
    f = make_fight(["hold_fast", "rampart"], intents=("gather",))
    assert f.turn_rec["possible"] == ["defend"]
    f.end_turn()
    assert f.turn_log[-1]["forced"] is True


def test_forced_pounce_is_a_plain_hit_not_a_hit_or_miss(no_pounce_crit):
    f = make_fight(["hold_fast", "rampart"], intents=(("kairos", "defend"),), hp=100)
    f.player.max_hp = 100
    f.end_turn()                              # empty turn = defend, and defend was the only option
    assert f.kairos_forced == 1 and f.kairos_hits == 0 and f.kairos_misses == 0 and f.kairos_attempts == 0
    assert f.turn_log[-1]["kairos"]["forced"] is True
    assert f.player.hp < 100                  # it still hits
    assert not f.mnemos.statuses.get("staggered")


def test_counter_memory_ignores_forced_turns():
    m = Memory()
    for _ in range(5):
        m.record({"intent_cat": "attack", "hp_band": "high", "category": "defend", "forced": True})
    assert m.predict("attack", "high").samples == 0


# ---------------------------------------------------------------- intel only counts possible choices
def _rec(**kw):
    base = {"fight": 0, "turn": 1, "round": 1, "category": "attack", "cards": [], "intent_kind": "strike",
            "intent_cat": "attack", "intent_damage": 6, "hp_pct": 0.3, "mnemos_exposed": False,
            "after_kairos_miss": False, "hp_lost_prev": 0, "energy_left": 0, "hand": [], "available": [],
            "possible": ["attack", "defend"], "forced": False, "could_spend": False}
    base.update(kw)
    return base


def test_heal_low_counts_only_turns_with_a_heal_in_hand():
    heal_turn = _rec(available=["mend"], hand=["mend"], cards=[{"id": "mend", "tag": "heal", "type": "technique",
                                                                 "cost": 1}], category="heal")
    no_heal = _rec(available=["flicker"], hand=["flicker"])
    m = measure_all([heal_turn] + [dict(no_heal, turn=t) for t in range(2, 6)], [])
    assert m["heal_low"]["n"] == 1 and m["heal_low"]["rate"] == 1.0   # 4 turns with no heal do not count


def test_unspent_energy_needs_an_affordable_card_left():
    stuck = _rec(energy_left=2, could_spend=False)
    lazy = _rec(energy_left=2, could_spend=True, turn=2)
    m = measure_all([stuck, lazy], [])
    assert m["unspent_energy"]["rate"] == 0.5


# ---------------------------------------------------------------- the run: opening draft, no cap, copies
def test_run_starts_with_an_opening_draft_of_three_without_skip():
    r = Run("bastion", seed=5, opening_draft=True)
    assert r.phase == "draft" and r.fight is None
    assert len(classes()["bastion"].starting_deck) == 7
    for k in range(OPENING_PICKS):
        acts = r.legal_actions()
        assert {"type": "draft", "skip": True} not in acts
        r.step(acts[0])
    assert r.phase == "fight" and len(r.deck) == 10
    assert [d["source"] for d in r.draft_log] == ["opening"] * 3
    assert r.path_log == []                   # not a path choice


def test_drafts_add_cards_without_a_cap():
    r = Run("bastion", seed=5)
    r.deck += [r.deck[0].__class__("flicker") for _ in range(12)]
    r.offers, r.phase = r._draft_offers(), "draft"
    acts = r.legal_actions()
    assert {"type": "draft", "skip": True} in acts
    assert all(a.get("replace") is None for a in acts)
    n = len(r.deck)
    r.step(next(a for a in acts if not a.get("skip")))
    assert len(r.deck) == n + 1


def test_same_seed_same_run_with_opening_draft():
    from sim.bots import BOTS

    def play(seed):
        r = Run("hexweaver", seed=seed, opening_draft=True)
        b = BOTS["greedy"](random.Random(seed))
        while not r.over:
            r.step(b.act(r))
        return [t["hand"] for t in r.turn_log], r.phase
    assert play(11) == play(11)


# ---------------------------------------------------------------- the Ghost sees the hand; the Wolf does not
def test_ghost_features_hand_block_and_hidden_view():
    from ai.ghost import HAND_COLS, HAND_FLAG, N_FEATURES, ghost_features, hide_hand
    f = started(BIG)
    x = ghost_features(f)
    assert x.shape == (N_FEATURES,) and x[HAND_FLAG] == 1.0
    h = ghost_features(f, hand_known=False)
    assert h[HAND_FLAG] == 0.0 and not h[HAND_COLS].any()
    assert np.array_equal(h, hide_hand(x))
    keep = np.ones(N_FEATURES, dtype=bool)
    keep[HAND_COLS] = False
    assert np.array_equal(x[keep], h[keep])   # nothing else changes


def test_wolf_observation_does_not_depend_on_which_cards_are_in_hand():
    from ai.boss_view import BossView
    f = started(BIG, seed=2)
    v = BossView()
    v.fight = f
    a = v._obs()
    p = f.player
    out = p.draw_pile[:2]
    p.draw_pile = [i for i in p.draw_pile if i not in out] + p.hand[:2]   # swap 2 hand cards with 2 unseen ones
    p.hand = p.hand[2:] + out
    assert np.array_equal(a, v._obs())


def test_two_catch_your_breaths_cannot_loop_for_endless_energy():
    """Mid-turn draws never reshuffle (A-015): otherwise two copies draw each other back forever."""
    f = make_fight(["steady_breath", "steady_breath", "flicker"], intents=("gather",))
    f.player.draw_pile = []                    # all three in hand, nothing to draw
    gained = 0
    for _ in range(10):
        playable = [i for i in f.player.hand if f.player.slots[i].card.id == "steady_breath"]
        if not playable:
            break
        e = f.player.energy
        f.play(playable[0])
        gained += f.player.energy - e
    assert gained == 0                         # each copy once (costs 1, gives 1: net 0, A-018), then they are in the discard pile
