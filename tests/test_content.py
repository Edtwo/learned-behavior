"""Content sanity: every card is well-formed and has an upgrade."""
from engine.content import CARD_TYPES, RARITIES, TAGS, cards, classes


def test_every_card_has_valid_fields():
    for c in cards().values():
        assert c.type in CARD_TYPES + ("curse",), c.id
        assert c.rarity in RARITIES, c.id
        assert c.tag in TAGS, c.id
        assert -1 <= c.base.cost <= 3, c.id            # -1 = X (A-049)
        assert -1 <= c.plus.cost <= 3, c.id
        if c.is_curse:                                  # A-049: curses do nothing when played (they can't be)
            assert c.unplayable and c.owner in ("curse", "token"), c.id     # A-052: Mud is a fight-only junk card
        else:
            assert c.base.effects, c.id


def test_every_card_has_a_real_upgrade():
    for c in cards().values():
        if c.is_curse:
            continue                                    # A-049: a curse has no upgrade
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
    from engine.acts import acts_cfg
    new = set(acts_cfg()["act_only_cards"])                                   # A-047: +3 shared, +3 per class
    assert sum(1 for c in cards().values() if c.owner == "shared" and c.id not in new and not c.act_only) == 12
    assert sum(1 for c in cards().values() if c.owner == "shared" and not c.act_only) == 15


def test_each_class_has_eight_cards():
    # A-047: 8 + 3; A-054: +1 each for the Hedge Witch (Bubbling Kettle) and the Huntsman (Fletch Arrows)
    want = {"bastion": 11, "hexweaver": 12, "trickster": 12}
    for cl in classes().values():
        assert sum(1 for c in cards().values() if c.owner == cl.id and not c.act_only) == want[cl.id], cl.id
