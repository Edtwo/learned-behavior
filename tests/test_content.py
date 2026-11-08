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
        changed = (p.cost != b.cost) or (p.cooldown != b.cooldown) or (p.effects != b.effects)
        assert changed, f"{c.id}+ is identical to {c.id}"


def test_echo_cards_have_no_cooldown():
    for c in cards().values():
        if c.is_echo:
            assert c.base.cooldown == 0 and c.plus.cooldown == 0, c.id


def test_starting_decks_exist_and_fit():
    for cl in classes().values():
        assert 1 <= len(cl.starting_deck) <= 6
        for cid in cl.starting_deck:
            assert cid in cards(), cid
            assert cards()[cid].owner in ("shared", cl.id)


def test_shared_pool_size():
    assert sum(1 for c in cards().values() if c.owner == "shared") == 12


def test_each_class_has_eight_cards():
    for cl in classes().values():
        assert sum(1 for c in cards().values() if c.owner == cl.id) == 8, cl.id
