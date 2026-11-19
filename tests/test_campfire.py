"""Campfires and healing in act mode (A-019 Phase 1, A-020): rest 30% OR forge; no heal after ordinary fights;
the act boss heals fully at tiers 0-1 and 75% of missing HP at tiers 2-3."""
import math

import pytest

from engine.acts import acts_cfg
from engine.run import Run
from tests.act_helpers import make_act_run, play_until, put_on


def test_campfire_offers_rest_or_forge():
    run = Run("bastion", seed=2, map=True)
    run.hp = 40
    put_on(run, "campfire", row=12)
    assert run.phase == "campfire"
    assert run.legal_actions() == [{"type": "campfire", "choice": "rest"}, {"type": "campfire", "choice": "forge"}]
    st = run.public_state()
    assert st["campfire"] == {"rest_heal": int(run.max_hp * 0.30), "can_rest": True, "can_forge": True,
                              "rest_share": 0.30, "night_name": "Dusk"}     # dusk: the fire burns full (A-034)


def test_resting_heals_30_percent_of_max_hp_and_logs_the_stop():
    run = Run("bastion", seed=2, map=True)
    run.hp = 40
    put_on(run, "campfire", row=12)
    run.step({"type": "campfire", "choice": "rest"})
    assert run.hp == 40 + int(run.max_hp * acts_cfg()["campfire"]["rest"])
    assert run.phase == "path"
    e = run.path_log[-1]
    assert e["choice"] == "rest" and e["kind"] == "campfire" and e["healed"] == int(run.max_hp * 0.3) and e["act"] == 1


def test_resting_never_overheals():
    run = Run("bastion", seed=2, map=True)
    run.hp = run.max_hp - 3
    put_on(run, "campfire", row=12)
    run.step({"type": "campfire", "choice": "rest"})
    assert run.hp == run.max_hp


def test_forging_at_the_campfire_upgrades_one_card_and_does_not_heal():
    run = Run("hexweaver", seed=2, map=True)
    run.hp = 40
    put_on(run, "campfire", row=12)
    run.step({"type": "campfire", "choice": "forge"})
    assert run.phase == "forge"
    a = run.legal_actions()[0]
    run.step(a)
    assert run.deck[a["slot"]].upgraded and run.hp == 40 and run.phase == "path"
    assert run.path_log[-1]["choice"] == "forge" and run.path_log[-1]["kind"] == "campfire"


def test_moonlit_lantern_blocks_rest_and_an_empty_campfire_is_skipped():
    run = Run("bastion", seed=2, map=True)
    run.relics.append("moonlit_lantern")
    put_on(run, "campfire", row=12)
    assert run.legal_actions() == [{"type": "campfire", "choice": "forge"}]
    run.step({"type": "campfire", "choice": "forge"})
    run.step(run.legal_actions()[0])
    for c in run.deck:
        c.upgraded = True
    put_on(run, "campfire", row=12)                     # no rest allowed and nothing left to forge: walk on
    assert run.phase == "path" and run.path_log[-1]["healed"] == 0


def test_no_catch_your_breath_heal_after_fights_in_act_mode():
    run, bot = make_act_run(seed=3, bot="healer")
    assert play_until(run, bot, lambda r: r.phase == "fight")
    while run.phase == "fight":
        run.step(bot.act(run))
    events = run.pop_events()
    assert not [e for e in events if e["type"] == "rest"], "no per-fight heal in act mode (rest_heal is per act now)"
    assert run.hp == run.fight.player.hp or run.hp == math.ceil(0.25 * run.max_hp)


@pytest.mark.parametrize("tier, share", [(0, 1.0), (1, 1.0), (2, 0.75), (3, 0.75)])
def test_the_act_boss_heals_by_tier(tier, share):
    assert acts_cfg()["boss_heal"][str(tier)] == share
    for seed in range(80):
        run, bot = make_act_run(seed=seed, bot="healer", cls="hexweaver", tier=tier)
        if not play_until(run, bot, lambda r: r.phase == "fight" and r.wolf_node is not None and r.wolf_node.get("boss")):
            continue
        while run.phase == "fight":
            run.step(bot.act(run))
        if run.over:
            continue
        hp_after_fight = run.fight.player.hp
        healed = sum(e["healed"] for e in run.pop_events() if e["type"] == "rest")
        missing = run.max_hp - hp_after_fight
        # Heel of Bread / Rowan Berries may add their own heal, so check the boss part only
        assert healed >= math.ceil(missing * share) - 0 or run.hp == run.max_hp
        if share == 1.0:
            assert run.hp == run.max_hp
        else:
            assert run.hp >= hp_after_fight + math.ceil(missing * share) - 1
        assert run.phase == "draft" and run.public_state()["draft_source"] == "boss"
        return
    pytest.fail("no run reached an act boss and won it")
