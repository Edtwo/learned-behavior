"""Content sanity: every card is well-formed and has an upgrade."""
from engine.content import CARD_TYPES, RARITIES, TAGS, cards, classes


def test_every_card_has_valid_fields():
    for c in cards().values():
        assert c.type in CARD_TYPES, c.id
        assert c.rarity in RARITIES, c.id
        assert c.tag in TAGS, c.id
        assert 0 <= c.base.cost <= 3, c.id
        assert 0 <= c.plus.cost <= 3, c.id
        assert c.base.effects, c.id


def test_every_card_has_a_real_upgrade():
    for c in cards().values():
        b, p = c.base, c.plus
        assert p.name == c.name + "+"
        changed = (p.cost != b.cost) or (p.effects != b.effects)   # draw pile (A-015): no cooldowns
        assert changed, f"{c.id}+ is identical to {c.id}"


def test_starting_decks_exist_and_fit():
    for cl in classes().values():
        assert len(cl.starting_deck) == 7      # draw pile (A-015): 7 cards, no deck cap
        for cid in cl.starting_deck:
            assert cid in cards(), cid
            assert cards()[cid].owner in ("shared", cl.id)


def test_shared_pool_size():
    assert sum(1 for c in cards().values() if c.owner == "shared") == 12


def test_each_class_has_eight_cards():
    for cl in classes().values():
        assert sum(1 for c in cards().values() if c.owner == cl.id) == 8, cl.id
