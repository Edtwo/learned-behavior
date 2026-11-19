"""Mother's Parting Gift (A-041): one of four gifts before the first fight, act mode with blessing=True only."""
from engine.content import blessings_cfg
from engine.run import Run


def test_off_by_default_and_outside_act_mode():
    assert Run("bastion", seed=1, map=True).phase != "blessing"
    assert Run("bastion", seed=1, map=False, blessing=True).phase != "blessing"


def test_four_gifts_one_per_row_and_seeded():
    a = Run("bastion", seed=5, map=True, blessing=True)
    b = Run("bastion", seed=5, map=True, blessing=True)
    assert a.phase == "blessing" and a.offers == b.offers and len(a.offers) == 4
    rows = blessings_cfg()["rows"]
    for gid, row in zip(a.offers, rows):
        assert gid in {g["id"] for g in row}
    assert len(a.legal_actions()) == 4 and len(a.public_state()["gifts"]) == 4


def test_every_gift_applies_and_the_run_goes_on():
    for row in blessings_cfg()["rows"]:
        for g in row:
            r = Run("trickster", seed=3, map=True, blessing=True, opening_draft=True)
            r.offers[0] = g["id"]
            hp0, deck0, thread0 = r.max_hp, len(r.deck), r.thread
            r.step({"type": "blessing", "pick": 0})
            assert r.phase not in ("blessing", "draft") and r.blessing_log["picked"] == g["id"]   # A-044: straight to the map
            ops = {e["op"] for e in g["effects"]}
            if "max_hp_pct" in ops or any(e["op"] == "max_hp" and e["amount"] < 0 for e in g["effects"]):
                assert r.max_hp < hp0
            if "thread" in ops:
                assert r.thread > thread0
            if "remove_basic" in ops:
                assert len(r.deck) == deck0 - 1
            if "card" in ops:
                assert len(r.deck) == deck0 + 1
            if "keepsake" in ops:
                assert r.relics
            assert r.summary()["blessing"]["picked"] == g["id"]


def test_act_mode_starts_with_ten_basic_cards_and_no_draft():
    """A-044 (Slay the Spire 2 flow): no opening draft in act mode, even when asked for; a 10-card starting deck."""
    from engine.content import classes
    for cls in classes():
        r = Run(cls, seed=2, map=True, opening_draft=True)
        assert r.phase != "draft" and len(r.deck) == len(classes()[cls].starting_deck) + 3 == 10
        b = Run(cls, seed=2, map=True, blessing=True, opening_draft=True)
        b.step(b.legal_actions()[0])
        assert b.phase != "draft"
    assert Run("bastion", seed=2, map=False, opening_draft=True).phase == "draft"     # the old modes keep their draft
