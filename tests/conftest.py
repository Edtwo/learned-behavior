"""Shared test helpers."""
import pytest

from engine.combat import Fight
from engine.mnemos import FixedPolicy


def make_fight(deck, *, intents=("ward",), class_id="bastion", hp=None, mnemos_hp=100, **kw) -> Fight:
    """A started fight with a controlled Mnemos (FixedPolicy) and a chosen deck of card ids."""
    f = Fight.quick(class_id, list(deck), hp=hp, mnemos_hp=mnemos_hp, policy=FixedPolicy(intents), **kw)
    f.start()
    return f


def slot_of(fight, card_id) -> int:
    for i, s in enumerate(fight.player.slots):
        if s.card.id == card_id:
            return i
    raise KeyError(card_id)


def play(fight, card_id):
    fight.play(slot_of(fight, card_id))


def to_hand(fight, card_id) -> int:
    """Draw pile (A-015): move a card (the first copy not already in hand) into the hand, from whatever pile it is in,
    so a rule test can play it. Returns its slot. Only for tests: it bypasses the shuffle on purpose."""
    p = fight.player
    for i, s in enumerate(p.slots):
        if s.card.id == card_id and i not in p.hand and not s.used_up:
            for pile in (p.draw_pile, p.discard):
                if i in pile:
                    pile.remove(i)
            p.hand.append(i)
            return i
    for i in p.hand:
        if p.slots[i].card.id == card_id:
            return i
    raise KeyError(card_id)


@pytest.fixture(autouse=True)
def _runs_start_at_the_first_fight(monkeypatch):
    """Tests written before the draw pile (A-015) expect a Run to start in its first fight. Runs in tests skip the
    opening draft unless a test passes Run(..., opening_draft=True) (tests/test_draw_pile.py does)."""
    import engine.run
    monkeypatch.setattr(engine.run, "OPENING_DRAFT_DEFAULT", False)


@pytest.fixture
def fight_factory():
    return make_fight


@pytest.fixture
def no_pounce_crit(monkeypatch):
    """Turn off the CP4 'landed Pounce is a critical hit' multiplier, so older audits can check the BASE
    counter formulas (tier scaling, Fury, Torn, Weary, Lethe) on their own. The x2 itself is tested in
    tests/test_kairos.py."""
    from engine.content import mnemos_cfg
    monkeypatch.setitem(mnemos_cfg()["kairos"], "hit_mult", 1)


@pytest.fixture
def old_scripted_threshold(monkeypatch):
    """Run at the scripted wolf's pre-CP4 gambling bar (0.55). These tests check its sampling / miss logic
    with memories built around that bar; the new 0.80 bar is tested in tests/test_ward_repeat.py."""
    from engine.content import mnemos_cfg
    monkeypatch.setitem(mnemos_cfg()["kairos"], "confidence_threshold", 0.55)
