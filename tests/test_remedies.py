"""Remedies (A-042, Slay the Spire's potions): one-use pocket items. Act mode with remedies=True only."""
import random

from engine.content import remedies_cfg, remedy_defs
from engine.run import Run


def _to_fight(r: Run) -> Run:
    for _ in range(200):
        if r.phase == "fight":
            return r
        r.step(r.legal_actions()[0])
    raise AssertionError("never reached a fight")


def test_off_by_default_and_outside_act_mode():
    assert not Run("bastion", seed=1, map=True).remedies_on
    assert not Run("bastion", seed=1, map=False, remedies=True).remedies_on
    assert "remedies" not in Run("bastion", seed=1, map=True).summary()


def test_using_a_remedy_is_free_and_not_a_card():
    for rid in remedy_defs():
        r = _to_fight(Run("hexweaver", seed=4, map=True, remedies=True))
        r.remedies[:] = [rid]
        f = r.fight
        energy, cards_played, turn = f.player.energy, len(f.turn_rec.get("cards", [])), f.turn
        acts = [a for a in r.legal_actions() if a["type"] == "remedy"]
        assert acts == [{"type": "remedy", "index": 0}], rid
        r.step(acts[0])
        assert r.remedies == []                                   # gone for the run
        if not any(e["op"] == "energy" for e in remedy_defs()[rid]["effects"]):   # Nettle Tea, Acorn Cap give Energy
            assert f.player.energy == energy                      # costs nothing
        assert len(f.turn_rec.get("cards", [])) == cards_played and f.turn == turn    # not a card: the turn's category is untouched
        assert r.remedy_log[-1]["event"] == "used" and r.remedy_log[-1]["id"] == rid


def test_each_effect_does_what_it_says():
    r = _to_fight(Run("bastion", seed=7, map=True, remedies=True))
    f, p, m = r.fight, r.fight.player, r.fight.mnemos
    hp0, block0 = m.hp + m.block, p.block
    r.remedies[:] = ["bramble_oil", "bark_poultice"]
    r.step({"type": "remedy", "index": 0})
    assert m.hp + m.block < hp0
    r.step({"type": "remedy", "index": 0})
    assert p.block == block0 + 14


def test_drops_follow_the_spire_rule_and_respect_the_pocket():
    r = Run("trickster", seed=2, map=True, remedies=True)
    cfg = remedies_cfg()
    found = 0
    r.rng_remedy = random.Random(0)
    for _ in range(40):
        before = r.remedy_chance
        n = len(r.remedy_log)
        r._roll_remedy("beast")
        got = len(r.remedy_log) > n                                  # a drop is logged as "found" or "full"
        step = cfg["drop_step"]
        assert abs(r.remedy_chance - (before - step if got else before + step)) < 1e-9 or r.remedy_chance in (0.0, 1.0)
        found += got
        assert len(r.remedies) <= cfg["slots"]
    assert found > 0


def test_moon_water_uses_the_fog_hook_and_is_refused_when_already_dazzled():
    r = _to_fight(Run("trickster", seed=9, map=True, remedies=True))
    r.remedies[:] = ["moon_water", "moon_water"]
    r.step({"type": "remedy", "index": 0})
    assert r.fight.memory.peek_scale() < 1.0
    assert not any(a["type"] == "remedy" for a in r.legal_actions())      # a second one would do nothing


def test_the_peddler_sells_remedies_until_the_pocket_is_full():
    r = Run("bastion", seed=21, map=True, remedies=True)
    r._node = {"id": "x", "row": 3}
    r.thread = 999
    r._open_peddler()
    stock = r.peddler["remedys"]
    assert len(stock) == remedies_cfg()["peddler"]
    r.remedies[:] = ["nettle_tea"]
    buy = next(a for a in r.legal_actions() if a.get("item") == "remedy")
    r.step(buy)
    assert len(r.remedies) == 2 and r.remedy_log[-1]["event"] == "bought"
    assert not any(a.get("item") == "remedy" for a in r.legal_actions())  # full
