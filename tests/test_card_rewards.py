"""Slay the Spire card rewards in act mode (A-046): rare pity, elite odds, upgraded rewards in later acts."""
from engine.acts import acts_cfg
from engine.run import Run


def test_rare_pity_rises_with_commons_and_resets_on_a_rare():
    r = Run("bastion", seed=3, map=True)
    ro = acts_cfg()["card_rewards"]["rare_offset"]
    assert r.rare_offset == ro["start"]
    seen_reset = False
    for _ in range(60):
        before = r.rare_offset
        offers = r._draft_offers(size=3, odds="normal")
        rar = [__import__("engine.content", fromlist=["cards"]).cards()[c].rarity for c in offers]
        if "rare" in rar:
            seen_reset = True
            assert r.rare_offset <= ro["start"] + 2 * ro["step"]      # reset by the rare (later commons may add a little)
        else:
            assert r.rare_offset == min(ro["max"], before + ro["step"] * rar.count("common"))
    assert seen_reset


def test_upgraded_rewards_follow_the_act_and_are_upgraded_when_taken():
    r = Run("hexweaver", seed=5, map=True)
    r.act = 1
    r._offer_reward("beast")
    assert not any(r.offer_upgraded)                                 # act 1: never upgraded
    acts_cfg()["card_rewards"]["upgrade_chance"]["3"], old = 1.0, acts_cfg()["card_rewards"]["upgrade_chance"]["3"]
    try:
        r.act = 3
        r._offer_reward("beast")
        assert r.offer_upgraded and all(r.offer_upgraded)
        offers = r.public_state()["offers"]
        assert all(o["upgraded"] and o["name"].endswith("+") for o in offers)
        r.step({"type": "draft", "pick": 0, "replace": None})
        assert r.deck[-1].upgraded and r.draft_log[-1].get("upgraded")
    finally:
        acts_cfg()["card_rewards"]["upgrade_chance"]["3"] = old


def test_live_text_shows_the_real_damage():
    from engine import statuses as st
    r = Run("bastion", seed=1, map=True)
    while r.phase != "fight":
        r.step(r.legal_actions()[0])
    f = r.fight
    st.add(f.player, "might", 3)
    i = next(i for i in f.player.hand if f.player.slots[i].card.id == "flicker")
    assert f.live_text(i).startswith("Deal «9»")                   # 6 + 3 Fury
    st.add(f.player, "sapped", 2)
    assert "Deal" in f.live_text(i)
