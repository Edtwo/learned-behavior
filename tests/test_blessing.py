"""Mother's Parting Gift (A-041, reworked A-053): four gifts rolled fresh each run (two small, a trade, a gamble),
each rolled down to the named card / keepsake / curse and exact numbers. Act mode with blessing=True only."""
from engine.content import blessings_cfg, cards, relics
from engine.run import Run


def _run(seed=5, cls="bastion", **kw):
    return Run(cls, seed=seed, map=True, blessing=True, remedies=True, **kw)


def test_off_by_default_and_outside_act_mode():
    assert Run("bastion", seed=1, map=True).phase != "blessing"
    assert Run("bastion", seed=1, map=False, blessing=True).phase != "blessing"


def test_four_gifts_in_slot_order_and_seeded():
    a, b = _run(5), _run(5)
    assert a.phase == "blessing" and a.offers == b.offers and len(a.offers) == 4
    assert [g["kind"] for g in a.gifts] == [s["kind"] for s in blessings_cfg()["slots"]]
    assert a.gifts[0]["id"] != a.gifts[1]["id"]                       # two different small gifts
    assert not a.gifts[0]["cost"] and not a.gifts[1]["cost"]           # small gifts are free
    assert a.gifts[2]["cost"] and a.gifts[3]["cost"]                   # trades and gambles have a price
    assert len(a.legal_actions()) == 4 and len(a.public_state()["gifts"]) == 4


def test_gifts_change_between_runs():
    """The point of the rework: not the same few static options every run."""
    seen = {tuple(_run(s).offers) for s in range(30)}
    assert len(seen) >= 25
    every = {g["id"].split("/")[0] for s in range(200) for g in _run(s, cls=("bastion", "hexweaver", "trickster")[s % 3]).gifts}
    all_boons = {b["id"] for kind in blessings_cfg()["boons"].values() for b in kind}
    assert every == all_boons                                          # every gift shows up somewhere


def test_gifts_are_concrete_and_described():
    for s in range(40):
        r = _run(s)
        for g, pub in zip(r.gifts, r.public_state()["gifts"]):
            for e in g["gain"] + g["cost"]:
                assert not any(isinstance(v, list) for k, v in e.items() if k != "ids")   # ranges are rolled
                if e["op"] == "card":
                    assert e["id"] in cards() and e["id"] in pub["cards"]
                if e["op"] == "keepsake":
                    assert e["id"] in relics() and e["id"] not in r.relics
            assert pub["gain"] and pub["name"] and pub["say"] and pub["text"].endswith(".")
            assert len(pub["cost"]) == len(g["cost"])


def test_no_remedy_gift_without_remedies():
    for s in range(60):
        r = Run("bastion", seed=s, map=True, blessing=True, remedies=False)
        assert all(e["op"] != "remedy" for g in r.gifts for e in g["gain"])


def test_every_gift_applies_and_the_run_goes_on():
    checked = set()
    for s in range(120):
        r0 = _run(s, cls=("bastion", "hexweaver", "trickster")[s % 3])
        for i, g in enumerate(r0.gifts):
            if g["id"] in checked:
                continue
            checked.add(g["id"])
            r = _run(s, cls=r0.class_id)
            hp0, max0, deck0, thread0 = r.hp, r.max_hp, len(r.deck), r.thread
            r.step({"type": "blessing", "pick": i})
            ops = {e["op"]: e for e in g["gain"] + g["cost"]}
            if "choose_card" in ops:                                   # a 1-of-3 pick comes next, no Skip
                assert r.phase == "draft" and r.public_state()["gift_pick"] and len(r.offers) == 3
                assert all(cards()[c].rarity == ops["choose_card"]["rarity"] for c in r.offers)
                assert {"type": "draft", "skip": True} not in r.legal_actions()
                before = len(r.deck)
                r.step(r.legal_actions()[0])
                assert len(r.deck) == before + 1 and r.draft_log[-1]["source"] == "gift"
            assert r.phase not in ("blessing", "draft") and r.summary()["blessing"]["picked"] == g["id"]
            assert 1 <= r.hp <= r.max_hp
            gain_hp = sum(e["amount"] for e in g["gain"] + g["cost"] if e["op"] == "max_hp")
            if "keepsake" not in ops:                                   # some keepsakes change max HP themselves
                assert r.max_hp == max0 + gain_hp
            if "hurt" in ops and "keepsake" not in ops:
                assert r.hp == max(1, min(hp0 + max(0, gain_hp), r.max_hp) - ops["hurt"]["amount"])
            if "thread" in ops:
                assert r.thread == thread0 + ops["thread"]["amount"]
            if "keepsake" in ops:
                assert ops["keepsake"]["id"] in r.relics
            if "remedy" in ops:
                assert r.remedies
            if "weary" in ops:
                assert r.next_fight_debuffs == [["sapped", ops["weary"]["amount"]]]
            if "remove_basic" in ops:
                assert len(r.deck) == deck0 - ops["remove_basic"]["n"] + sum(1 for e in g["cost"] if e["op"] == "curse")
            if "curse" in ops:
                n = sum(e.get("count", 1) for e in g["cost"] if e["op"] == "curse")
                assert sum(1 for c in r.deck if c.card.is_curse) >= n          # a boss keepsake can add its own
    all_boons = {b["id"] for kind in blessings_cfg()["boons"].values() for b in kind}
    assert {c.split("/")[0] for c in checked} == all_boons


def test_act_mode_starts_with_ten_basic_cards_and_no_draft():
    """A-044 (Slay the Spire 2 flow): no opening draft in act mode, even when asked for; a 10-card starting deck."""
    from engine.content import classes
    for cls in classes():
        r = Run(cls, seed=2, map=True, opening_draft=True)
        assert r.phase != "draft" and len(r.deck) == len(classes()[cls].starting_deck) + 3 == 10
        b = Run(cls, seed=2, map=True, blessing=True, opening_draft=True)
        b.step(b.legal_actions()[0])
        assert b.phase != "draft" or b.public_state()["gift_pick"]
    assert Run("bastion", seed=2, map=False, opening_draft=True).phase == "draft"     # the old modes keep their draft
