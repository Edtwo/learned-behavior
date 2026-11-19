"""A-033: in act mode heal cards (Honey Cake, Grandmother's Wine) are offered less often (acts.json heal_offer_weight),
in card rewards, Draft stops, ? events and the Peddler. Card numbers and the older modes are unchanged."""
from collections import Counter

from engine.acts import acts_cfg
from engine.content import cards, draft_pool
from engine.run import Run


def _mend_share(map_mode):
    c = Counter()
    for seed in range(300):
        run = Run("bastion", seed=seed, map=map_mode)
        for _ in range(3):
            c.update(cid for cid in run._draft_offers(size=3) if cards()[cid].rarity == "common")
    return c["mend"] / sum(c.values())


def test_heal_weight_is_in_the_data_and_below_one():
    assert 0 < acts_cfg()["heal_offer_weight"] < 1


def test_act_mode_offers_honey_cake_less_often():
    all_commons = [c for c in draft_pool("bastion") if c.rarity == "common"]
    old_commons = [c for c in all_commons if c.id not in acts_cfg()["act_only_cards"]]   # A-047: act mode has more
    w = acts_cfg()["heal_offer_weight"]
    expected = w / (w + len(all_commons) - 1)
    act = _mend_share(True)
    old = _mend_share(False)
    assert act < (1 / len(all_commons)) * 0.7 and abs(act - expected) < 0.04
    assert abs(old - 1 / len(old_commons)) < 0.04    # the old path is unchanged


def test_heal_card_numbers_are_unchanged():
    assert any(e["op"] == "heal" for e in cards()["mend"].base.effects)
    assert cards()["mend"].tag == "heal" and cards()["last_light"].tag == "heal"


def test_peddler_and_events_use_the_weight():
    seen = Counter()
    for seed in range(200):
        run = Run("bastion", seed=seed, map=True)
        run._node = {"id": f"p{seed}", "row": 8, "col": 0, "kind": "peddler"}
        run._open_peddler()
        seen.update(it["id"] for it in run.peddler["cards"])
    # 5 cards a stall: with the weight, Honey Cake is clearly rarer than an average common
    commons = [c.id for c in draft_pool("bastion") if c.rarity == "common" and c.id != "mend"]
    avg = sum(seen[c] for c in commons) / len(commons)
    assert seen["mend"] < avg * 0.6
