"""The node map in a Run: legal actions, state contract, rewards, Draft stops (A-016)."""
import random

import pytest

from engine.content import cards
from engine.run import Run
from sim.bots import BOTS
from tests.map_helpers import go_to_kind, make_map_run, node_kinds, play_until


def _first_path(run, bot):
    assert play_until(run, bot, lambda r: r.phase == "path")


def test_map_state_matches_the_contract_for_trail_js():
    run, bot = make_map_run(1)
    _first_path(run, bot)
    m = run.public_state()["map"]
    assert set(m) == {"rounds", "here", "nodes", "edges"} and m["rounds"] == 8
    assert m["here"] == "w1"
    ids = {n["id"] for n in m["nodes"]}
    assert all(set(n) >= {"id", "row", "col", "kind", "state"} for n in m["nodes"])
    assert {n["state"] for n in m["nodes"]} <= {"done", "future"}
    assert [n["state"] for n in m["nodes"] if n["id"] == "w1"] == ["done"]
    assert all(a in ids and b in ids for a, b in m["edges"])
    wolf = [n for n in m["nodes"] if n["kind"] == "wolf"]
    assert [w["round"] for w in wolf] == [1, 2]
    # the map is only shown while choosing a path
    run.step(run.legal_actions()[0])
    assert "map" not in run.public_state() or run.phase == "path"


def test_legal_actions_are_exactly_the_next_nodes():
    run, bot = make_map_run(2)
    _first_path(run, bot)
    for _ in range(40):
        if run.over:
            break
        if run.phase != "path":
            run.step(bot.act(run))
            continue
        nxt = {b for a, b in run.stretch["edges"] if a == run.pos}
        assert {a["node"] for a in run.legal_actions()} == nxt
        assert all(a["type"] == "map" for a in run.legal_actions())
        with pytest.raises(ValueError):
            run.step({"type": "path", "choice": "sanctum"})
        with pytest.raises(ValueError):
            far = next(n["id"] for n in run.stretch["nodes"] if n["id"] not in nxt and n["id"] != run.pos)
            run.step({"type": "map", "node": far})
        run.step(bot.act(run))


def test_the_last_stop_leads_to_the_wolf_and_walking_there_starts_the_fight():
    run, bot = make_map_run(3)
    _first_path(run, bot)                            # round 1 stretch: exactly one stop
    run.step(run.legal_actions()[0])
    assert play_until(run, bot, lambda r: r.phase == "path")
    assert [node_kinds(run)[a["node"]] for a in run.legal_actions()] == ["wolf"]
    run.step(run.legal_actions()[0])
    assert run.phase == "fight" and run.enemy_kind == "wolf" and run.round == 2


def test_every_won_fight_pays_a_card_reward_with_a_skip_for_max_hp():
    for seed in range(6):
        run, bot = make_map_run(seed, rivals=True, npcs=True)
        wins = 0
        seen_fights = 0
        for _ in range(30000):
            if run.over:
                break
            before = len(run.fight_log)
            run.step(bot.act(run))
            if len(run.fight_log) > before and run.fight_log[-1]["result"] == "win" and run.phase != "won":
                seen_fights += 1
                assert run.phase == "draft"
                assert run.public_state()["draft_source"] in ("reward", "beast", "hunt")
                acts = run.legal_actions()
                assert {"type": "draft", "skip": True} in acts and len(run.offers) >= 3
                hp = run.max_hp
                run.step({"type": "draft", "skip": True} if wins % 2 else {"type": "draft", "pick": 0, "replace": None})
                if wins % 2:
                    assert run.max_hp == hp + 5
                wins += 1
        assert seen_fights >= 3, seed
        sources = [d.get("source") for d in run.draft_log if d.get("source") != "opening"]
        assert "reward" in sources
        # prizes are not path choices: path_log has one entry per NODE visited
        assert all("row" in p and "kind" in p and "node" in p for p in run.path_log)


def test_draft_stops_offer_uncommon_or_better_and_a_bigger_offer():
    seen = 0
    for seed in range(40):
        run, bot = make_map_run(seed)
        while not run.over and seen < 12:
            if run.phase == "path" and go_to_kind(run, bot, "draft"):
                assert run.phase == "draft" and run.public_state()["draft_source"] == "node"
                assert len(run.offers) >= 4
                assert all(cards()[c].rarity in ("uncommon", "rare") for c in run.offers)
                seen += 1
            run.step(bot.act(run))
    assert seen >= 5


def test_every_node_visited_is_one_path_log_entry_in_order():
    run, bot = make_map_run(4, rivals=True, npcs=True)
    visited = []
    last = None
    for _ in range(30000):
        if run.over:
            break
        a = bot.act(run)
        run.step(a)
        if a["type"] == "map":
            visited.append(a["node"])
    nodes = [p["node"] for p in run.path_log]
    assert nodes == [n for n in visited if not n.startswith("w")]
    assert [p["row"] for p in run.path_log] == sorted(p["row"] for p in run.path_log)
    assert {p["kind"] for p in run.path_log} <= {"draft", "forge", "sanctum", "clearing", "hunt", "keepsake", "fight"}
    assert all({"round", "choice", "hp_pct", "row", "kind", "node"} <= set(p) for p in run.path_log)


def test_hunt_node_fights_a_rival_then_pays_a_card():
    for seed in range(60):
        run, bot = make_map_run(seed, rivals=True)
        while not run.over:
            if run.phase == "path" and go_to_kind(run, bot, "hunt"):
                assert run.phase == "fight" and run.enemy_kind == "rival"
                play_until(run, bot, lambda r: r.phase != "fight")
                if run.phase == "draft":
                    assert run.public_state()["draft_source"] == "hunt"
                    return
                break
            run.step(bot.act(run))
    pytest.fail("no hunt node was ever won")


def test_forge_with_nothing_to_upgrade_does_not_get_stuck():
    run, bot = make_map_run(7)
    for _ in range(300):
        if run.phase == "path":
            for c in run.deck:
                c.upgraded = True
        if run.phase == "path" and go_to_kind(run, bot, "forge"):
            assert run.phase in ("path", "fight")
            return
        if run.over:
            break
        run.step(bot.act(run))
    pytest.skip("no forge stop met")


@pytest.mark.parametrize("bot_name", ["random", "greedy", "turtle", "healer", "combo", "adaptive", "noisy"])
def test_full_runs_finish_without_a_stall(bot_name):
    for seed in range(3):
        run = Run("hexweaver", seed=seed, npcs=True, map="stretch")
        bot = BOTS[bot_name](random.Random(seed))
        play_until(run, bot, lambda r: r.over)
        assert run.over
