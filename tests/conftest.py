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


@pytest.fixture
def fight_factory():
    return make_fight
