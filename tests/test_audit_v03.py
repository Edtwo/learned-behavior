"""Audit v0.3: Rivals (A-007, A-011), friendly folk numbers (A-009, NPCS.md section 9), webgame session defaults."""
import copy
import json
import math

import pytest

from engine.combat import tier_cfg
from engine.rivals import hunt_rounds, rivals_cfg
from engine.run import Run
from tests.rivals_helpers import advance_to_hunt, force_end, make_run, start_hunt


def _hunt_run(tier=0, seed=0, cls="bastion"):
    for s in range(seed, seed + 80):
        run = make_run(s, cls=cls, tier=tier)
        if advance_to_hunt(run, seed=s):
            return run
    raise AssertionError("no hunt found")


# ---------------------------------------------------------------- rivals
def test_rival_config_numbers():
    assert hunt_rounds() == (2, 4, 5, 7)
    assert rivals_cfg()["escape_hp_pct"] == 0.25


@pytest.mark.parametrize("tier", [0, 1, 2, 3])
def test_won_hunt_heals_tier_rest_then_drafts_then_wolf(tier):
    run = _hunt_run(tier=tier)
    start_hunt(run)
    rnd = run.round
    force_end(run, won=True, player_hp=10)
    expect = min(run.max_hp, 10 + int(run.max_hp * tier_cfg(tier)["rest_heal"]))
    assert run.hp == expect and run.phase == "draft"
    run.step({"type": "draft", "skip": True})
    assert run.phase == "fight" and run.enemy_kind == "wolf" and run.round == rnd + 1


def test_won_hunt_rest_heal_capped_at_max_hp():
    run = _hunt_run()
    start_hunt(run)
    force_end(run, won=True, player_hp=run.max_hp)
    assert run.hp == run.max_hp


@pytest.mark.parametrize("cls", ["bastion", "hexweaver", "trickster"])
def test_lost_hunt_floor_is_25pct_ceil_ascendant_and_run_continues(cls):
    run = _hunt_run(cls=cls)
    start_hunt(run)
    rv, rnd = run.rival_now, run.round
    deck = [c.card_id for c in run.deck]
    force_end(run, won=False)
    assert run.hp == math.ceil(0.25 * run.max_hp)
    assert "ascendant" in rv["traits"] and not run.over
    assert run.phase == "fight" and run.enemy_kind == "wolf" and run.round == rnd + 1
    assert [c.card_id for c in run.deck] == deck           # no prize, nothing lost
    assert run.path_log[-1]["result"] == "loss"


def test_lost_hunt_gives_no_rest_heal():
    run = _hunt_run(tier=0)
    start_hunt(run)
    force_end(run, won=False)
    assert run.hp == math.ceil(0.25 * run.max_hp)          # not floor + rest_heal


def test_hunt_not_offered_after_other_rounds_and_final_round():
    run = make_run(3)
    from sim.bots import BOTS
    import random
    bot = BOTS["greedy"](random.Random(3))
    seen = set()
    for _ in range(5000):
        if run.over:
            break
        if run.phase == "path":
            if run.hunt is not None:
                seen.add(run.round)
            run.step({"type": "path", "choice": "sanctum"})
        else:
            run.step(bot.act(run))
    assert seen <= {2, 4, 5, 7}


def test_hunt_win_keeps_wolf_log_free_of_rival_turns_in_summary_counts():
    run = _hunt_run()
    wolf_fights_before = len([f for f in run.fight_log if f.get("enemy") != "rival"])
    mem_before = len(run.memory.records)
    start_hunt(run)
    force_end(run, won=True)
    assert len(run.memory.records) == mem_before
    assert len([f for f in run.fight_log if f.get("enemy") != "rival"]) == wolf_fights_before
    assert run.fight_log[-1]["enemy"] == "rival"
    assert all(t.get("enemy") == "rival" for t in run.turn_log[-1:]) or not run.turn_log


def test_hunt_not_in_legal_actions_after_taking_other_path():
    run = _hunt_run()
    run.step({"type": "path", "choice": "sanctum"})
    assert run.phase == "fight" and "hunt" not in run.public_state()  # run.hunt itself stays stale until fight end (harmless)
    assert all(a.get("choice") != "hunt" for a in run.legal_actions())


# ---------------------------------------------------------------- friendly folk (A-009)
def _folk_run(seed=5):
    run = Run("bastion", tier=0, seed=seed, npcs=True)
    run.round = 1
    run.phase = "path"
    return run


def _visit(run, npc, gift):
    run.folk.present = [npc]
    run.clearing = [npc]
    return run.folk.visit(npc, gift, run)


@pytest.mark.parametrize("npc,amount", [("lamplighter", 4), ("apprentice", 5)])
def test_hp_gift_amounts(npc, amount):
    run = _folk_run()
    run.hp = 60
    _visit(run, npc, True)
    assert run.hp == 60 - amount


def test_crow_gift_costs_2_max_hp():
    run = _folk_run()
    mh = run.max_hp
    _visit(run, "crow", True)
    assert run.max_hp == mh - 2


def test_beekeeper_visit_heals_12_capped():
    run = _folk_run()
    run.hp = run.max_hp - 5
    out = _visit(run, "beekeeper", False)
    assert run.hp == run.max_hp and out["healed"] == 5
    run2 = _folk_run()
    run2.hp = 30
    _visit(run2, "beekeeper", False)
    assert run2.hp == 42


def test_beekeeper_jar_is_12_extra_sanctum_hp():
    run = _folk_run()
    _visit(run, "beekeeper", False)
    assert run.folk.sanctum_bonus() == 12


def test_apprentice_ally_strike_is_15():
    from engine.npcs import npc_defs
    assert npc_defs()["apprentice"]["help"]["amount"] == 15


@pytest.mark.parametrize("npc", ["lamplighter", "beekeeper", "crow", "apprentice"])
def test_every_npc_can_appear_in_first_clearing(npc):
    run = _folk_run()
    assert run.folk._can_appear(npc, run)


# ---------------------------------------------------------------- webgame session
def test_session_defaults_npcs_on_rivals_off():
    from webgame.session import GameSession, new_session_json
    s = GameSession("bastion", seed=1)
    assert s.run.folk is not None and s.run.rivals is None and s.log()["npcs"] is True
    assert new_session_json("bastion", 1).run.folk is not None
    assert new_session_json("bastion", 1).run.rivals is None
    assert GameSession("bastion", seed=1, rival_profile="{}").run.rivals is not None


def test_compact_rounds_ghost_x_without_mutating_input():
    from webgame.session import _compact
    turns = [{"ghost_x": [0.123456789, 1 / 3, 0.0], "a": 1}, {"a": 2}]
    orig = copy.deepcopy(turns)
    out = _compact(turns)
    assert out[0]["ghost_x"] == [0.1235, 0.3333, 0.0] and out[0]["a"] == 1 and out[1] == {"a": 2}
    assert turns == orig


def test_session_log_ghost_x_is_four_decimals_and_json():
    from webgame.session import GameSession
    s = GameSession("bastion", seed=2)
    v = s.view()
    for _ in range(40):
        if v["done"]:
            break
        v = s.act(0)
    log = s.log()
    json.dumps(log)
    for t in log["turn_log"]:
        for x in t.get("ghost_x", []):
            assert round(x, 4) == x
