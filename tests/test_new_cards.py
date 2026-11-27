"""The 12 build-variety cards (A-047): each new mechanic does what its text says, and they are act-mode only."""
import pytest

from engine import statuses as st
from engine.acts import acts_cfg
from engine.content import cards
from engine.run import Run
from engine.state import OwnedCard

NEW = acts_cfg()["act_only_cards"]


def fight_with(cls, card_id, seed=1):
    """An act-mode fight with `card_id` in hand and plenty of energy."""
    r = Run(cls, seed=seed, map=True)
    r.deck.append(OwnedCard(card_id))
    while r.phase != "fight":
        r.step(r.legal_actions()[0])
    f = r.fight
    p = f.player
    i = next(k for k in range(len(p.slots)) if p.slots[k].card.id == card_id)
    if i not in p.hand:
        p.hand.append(i)
        for pile in (p.draw_pile, p.discard):
            if i in pile:
                pile.remove(i)
    p.energy = 10
    return r, f, i


def test_all_twelve_exist_and_only_in_act_mode():
    assert len(NEW) == 12 and all(c in cards() for c in NEW)
    old = Run("hexweaver", seed=2, map=False)._card_pool()
    act = Run("hexweaver", seed=2, map=True)._card_pool()
    assert not {c.id for c in old} & set(NEW)
    assert {c.id for c in act} & set(NEW)


def test_splitting_maul_hits_twice_with_ten_block():
    for block, hits in ((7, 1), (8, 2)):
        r, f, i = fight_with("bastion", "splitting_maul")
        m = f.mnemos
        m.block = 0
        f.player.block = block
        hp = m.hp
        f.play(i)
        assert hp - m.hp == st.attack_damage(10, f.player, m) * hits


def test_old_oak_falls_bonus_needs_ten_block():
    # A-054: The Old Oak Falls = "Spend all your Grit: deal 4 for each" (no Block condition any more)
    r, f, i = fight_with("bastion", "old_oak_falls")
    f.mnemos.block = 0
    f.mnemos.hp = f.mnemos.max_hp = 500
    f.player.grit = 5
    f.play(i)
    assert 500 - f.mnemos.hp == 4 * 5 and f.player.grit == 0


def test_woodsmans_rhythm_draws_one_more_next_turn():
    r, f, i = fight_with("bastion", "woodsmans_rhythm")
    f.play(i)
    assert f.player.bonus_draw_next == 1


def test_sap_and_salve_heals_by_poison_capped():
    r, f, i = fight_with("hexweaver", "sap_and_salve")
    f.player.hp = 10
    st.add(f.mnemos, "venom", 9)
    f.play(i)
    assert f.player.hp == 16


def test_witchs_garden_is_a_ritual_that_applies_each_turn():
    r, f, i = fight_with("hexweaver", "witchs_garden")
    f.play(i)
    assert f.player.rituals["witchs_garden"] == 2                 # 2 Poison a turn


def test_thousand_cuts_hits_four_times():
    r, f, i = fight_with("trickster", "thousand_cuts")
    m = f.mnemos
    m.block = 0
    hp = m.hp
    f.play(i)
    assert hp - m.hp == st.attack_damage(3, f.player, m) * 4      # A-054: Volley, a Shot: 3 x 4


def test_second_wind_counts_cards_played_before_it():
    r, f, i = fight_with("bastion", "second_wind")
    f.turn_rec["cards"].extend([{"id": "x"}, {"id": "y"}])
    b = f.player.block
    f.play(i)
    assert f.player.block - b == 8


def test_reds_courage_and_sharpen_the_stick():
    r, f, i = fight_with("bastion", "reds_courage")
    f.play(i)
    assert f.player.rituals["red_courage"] == 1
    r, f, i = fight_with("bastion", "sharpen_the_stick")
    f.play(i)
    assert st.get(f.player, "might") == 1


@pytest.mark.parametrize("cid", NEW)
def test_every_new_card_has_a_tag_and_an_upgrade(cid):
    c = cards()[cid]
    assert c.tag in ("attack", "defend", "heal", "setup") and c.plus.text != c.base.text or c.plus.cost != c.base.cost
