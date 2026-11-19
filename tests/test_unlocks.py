"""Unlocks between runs (A-035, engine/unlocks.py)."""
import json

from engine import unlocks as unl
from engine.content import cards, relics
from engine.run import Run


def _all_items():
    cs, ks = set(), set()
    for m in unl.cfg()["milestones"]:
        cs.update(m["cards"]); ks.update(m["keepsakes"])
    return cs, ks


def test_data_names_real_items():
    cs, ks = _all_items()
    assert cs <= set(cards()) and ks <= set(relics())
    assert len({m["id"] for m in unl.cfg()["milestones"]}) == len(unl.cfg()["milestones"])


def test_none_profile_locks_nothing_and_opens_every_tier():
    assert unl.locked(None) == (frozenset(), frozenset())
    assert unl.tiers_open(None) == [0, 1, 2, 3]


def test_new_profile_locks_every_milestone_item():
    cs, ks = _all_items()
    assert unl.locked(unl.new_profile()) == (frozenset(cs), frozenset(ks))
    assert unl.tiers_open({}) == [0]


def test_record_run_counts_and_reaches_milestones_once():
    s = {"won": False, "tier": 0, "acts": {"act_reached": 2, "fights": {"elite": {"n": 1, "won": 1}}}}
    p, new = unl.record_run({}, s)
    assert p["runs"] == 1 and p["best_act"] == 2 and p["elites"] == 1
    assert [m["id"] for m in new] == ["first_night", "past_the_stream"]
    p2, new2 = unl.record_run(p, s)
    assert [m["id"] for m in new2] == []            # nothing reached twice
    assert p2["elites"] == 2 and p["elites"] == 1   # the input profile is not changed


def test_winning_a_tier_opens_the_next():
    p, _ = unl.record_run({}, {"won": True, "tier": 0, "acts": {"act_reached": 3}})
    assert unl.tiers_open(p) == [0, 1]
    p, _ = unl.record_run(p, {"won": True, "tier": 2})   # a skipped tier does not count
    assert unl.tiers_open(p) == [0, 1]


def test_clean_drops_junk():
    p = unl.clean({"runs": 2, "unlocked": ["first_night", "made_up"], "evil": 1})
    assert p["unlocked"] == ["first_night"] and "evil" not in p


def test_locked_items_never_offered():
    cs, ks = _all_items()
    seen_c, seen_k = set(), set()
    for seed in range(12):
        r = Run("hexweaver", seed=seed, map=True, unlocks={}, opening_draft=True)
        rng_steps = 0
        while not r.over and rng_steps < 3000:
            st = r.public_state()
            seen_c.update(o["id"] if isinstance(o, dict) else o for o in (r.offers or []))
            r.step(r.legal_actions()[0]); rng_steps += 1
        seen_k.update(r.relics)
        assert not (set(r.relics) & ks)
        assert not ({c.card_id for c in r.deck} & cs)
        assert r.summary()["unlocks"]["locked_cards"] == sorted(cs)
    assert not (seen_c & (cs | ks))


def test_no_profile_keeps_summary_unchanged():
    r = Run("bastion", seed=1, map=True)
    assert "unlocks" not in r.summary()
