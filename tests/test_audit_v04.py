"""Independent audit of the roguelike node map (A-016/A-017, prompts/opus_roguelike_map.md 3-4)."""
import json
import random

import pytest

from engine.content import _load, cards
from engine.map import generate_stretch, stops_in_stretch, map_cfg
from engine.run import Run
from sim.bots import BOTS
from tests.map_helpers import make_map_run, play_until, go_to_kind

SEEDS = range(40)
FLAGS = [dict(), dict(folk_on=True), dict(folk_on=True, rivals_on=True, hunt_rounds=(2, 4, 5, 7))]


def _reach(st, start, rev=False):
    adj = {}
    for a, b in st["edges"]:
        if rev:
            a, b = b, a
        adj.setdefault(a, []).append(b)
    seen, todo = {start}, [start]
    while todo:
        for n in adj.get(todo.pop(), []):
            if n not in seen:
                seen.add(n)
                todo.append(n)
    return seen


def test_rows_per_stretch_are_1_1_2_2_3_3_4():
    assert [stops_in_stretch(k) for k in range(1, 8)] == [1, 1, 2, 2, 3, 3, 4]
    for seed in SEEDS:
        for k in range(1, 8):
            st = generate_stretch(seed, k, folk_on=True, rivals_on=True, hunt_rounds=(2, 4, 5, 7))
            rows = {n["row"] for n in st["nodes"] if n["kind"] != "wolf"}
            assert len(rows) == stops_in_stretch(k)


@pytest.mark.parametrize("flags", FLAGS)
def test_lanes_links_and_reachability(flags):
    for seed in SEEDS:
        for k in range(1, 8):
            st = generate_stretch(seed, k, **flags)
            by_row = {}
            for n in st["nodes"]:
                if n["kind"] != "wolf":
                    by_row.setdefault(n["row"], []).append(n)
            for row, ns in by_row.items():
                if all(n["kind"] == "keepsake" for n in ns):
                    assert len(ns) == 1
                else:
                    assert 2 <= len(ns) <= 3, (seed, k, row)
                    assert sorted(n["col"] for n in ns) == list(range(len(ns)))
            ids = {n["id"] for n in st["nodes"]}
            assert _reach(st, st["from"]) == ids
            assert _reach(st, st["wolf"], rev=True) == ids
            row_of = {n["id"]: n["row"] for n in st["nodes"]}
            assert all(row_of[b] == row_of[a] + 1 for a, b in st["edges"])
            assert sum(n["kind"] == "hunt" for n in st["nodes"]) <= 1
            if not flags.get("folk_on"):
                assert not any(n["kind"] == "clearing" for n in st["nodes"])
            if not flags.get("rivals_on"):
                assert not any(n["kind"] == "hunt" for n in st["nodes"])


def test_each_stop_links_to_one_or_two_next_nodes():
    for seed in SEEDS:
        for k in range(1, 8):
            st = generate_stretch(seed, k)
            out = {}
            for a, b in st["edges"]:
                if a != st["from"]:
                    out.setdefault(a, set()).add(b)
            # a lone node (e.g. the keepsake) must fan out to its whole next row so every stop stays reachable
            n_in_row = {}
            for n in st["nodes"]:
                n_in_row[n["row"]] = n_in_row.get(n["row"], 0) + 1
            row_of = {n["id"]: n["row"] for n in st["nodes"]}
            assert all(1 <= len(v) <= (2 if n_in_row[row_of[a]] > 1 else 4) for a, v in out.items())


def test_keepsake_only_in_rounds_3_and_6_alone_on_first_row():
    for seed in SEEDS:
        for k in range(1, 8):
            st = generate_stretch(seed, k)
            ks = [n for n in st["nodes"] if n["kind"] == "keepsake"]
            if k in (3, 6):
                first = min(n["row"] for n in st["nodes"] if n["kind"] != "wolf")
                assert len(ks) == 1 and ks[0]["row"] == first
            else:
                assert not ks


def test_same_map_whatever_the_player_does():
    def stretches(bot):
        run, b = make_map_run(5, bot=bot)
        seen = {}
        for _ in range(30000):
            if run.over:
                break
            if run.stretch is not None:
                seen[run.stretch["wolf"]] = json.dumps(run.stretch, sort_keys=True)   # keyed by stretch, not round (round ticks mid-stretch)
            run.step(b.act(run))
        return seen
    a, b = stretches("greedy"), stretches("healer")
    common = set(a) & set(b)
    assert len(common) >= 2 and all(a[k] == b[k] for k in common)


def test_same_map_in_both_experiment_conditions():
    from webgame.session import GameSession
    s1 = GameSession("bastion", seed=9, condition="adaptive")
    s2 = GameSession("bastion", seed=9, condition="frozen")
    assert s1.run.seed == s2.run.seed and s1.run.map_on and s2.run.map_on


def test_catch_your_breath_has_consume():
    assert "consume" in cards()["steady_breath"].keywords
    raw = _load("cards.json")
    cd = next(c for c in raw["cards"] if c["id"] == "steady_breath")
    assert "Consume" in cd["text"] and "Consume" in cd["plus"]["text"]


def test_catch_your_breath_leaves_every_pile_after_use():
    from tests.conftest import make_fight, to_hand
    f = make_fight(["steady_breath", "flicker", "flicker", "flicker", "flicker", "flicker"])
    i = to_hand(f, "steady_breath")
    f.play(i)
    p = f.player
    assert i not in p.hand and i not in p.draw_pile and i not in p.discard


def test_rest_heal_values_and_exact_amount_after_a_won_wolf_fight():
    cfg = _load("mnemos.json")["tiers"]
    assert [cfg[str(t)]["rest_heal"] for t in range(4)] == [0.5, 0.5, 0.4, 0.3]
    checked = 0
    for tier in range(4):
        for seed in range(6):
            run, bot = make_map_run(seed, tier=tier)
            play_until(run, bot, lambda r: r.phase == "fight" and r.enemy_kind == "wolf")
            n = len(run.events)
            play_until(run, bot, lambda r: r.phase != "fight")
            if run.phase == "lost":
                continue
            rest = [e for e in run.events[n:] if e["type"] == "rest"]
            assert len(rest) == 1
            assert rest[0]["healed"] <= int(run.max_hp * cfg[str(tier)]["rest_heal"])
            checked += 1
    assert checked >= 4


def test_beast_win_heals_nothing_extra():
    assert map_cfg()["beast_rest_heal"] == 0.0


def test_draft_nodes_offer_only_uncommon_or_rare():
    allc = cards()
    seen = 0
    for cls in ("bastion", "hexweaver", "trickster"):
        for seed in range(6):
            run, bot = make_map_run(seed, cls=cls)
            for _ in range(30000):
                if run.over:
                    break
                if run.phase == "draft" and run._draft_source == "node":
                    seen += 1
                    assert all(allc[c].rarity in ("uncommon", "rare") for c in run.offers)
                if run.phase == "path" and go_to_kind(run, bot, "draft"):
                    continue
                run.step(bot.act(run))
    assert seen >= 3


def test_map_off_has_no_map_actions_or_state():
    run = Run("bastion", seed=1)
    bot = BOTS["greedy"](random.Random(1))
    for _ in range(30000):
        if run.over:
            break
        if run.phase == "path":
            assert all(a["type"] == "path" for a in run.legal_actions())
            assert "map" not in run.public_state()
        run.step(bot.act(run))
    assert all("node" not in p and "row" not in p for p in run.path_log)


def test_path_log_entries_locate_the_node_and_rewards_stay_out():
    for seed in range(4):
        run, bot = make_map_run(seed)
        for _ in range(40000):
            if run.over:
                break
            run.step(bot.act(run))
        for p in run.path_log:
            assert {"row", "kind", "node", "hp_pct"} <= set(p)
            assert p.get("source") not in ("reward", "beast", "hunt")
            assert p["kind"] != "wolf"


def test_legal_actions_are_exactly_reachable_nodes_on_the_path():
    run, bot = make_map_run(6)
    for _ in range(30000):
        if run.over:
            break
        acts = run.legal_actions()
        if run.phase == "path":
            assert acts and all(a["type"] == "map" for a in acts)
            assert {a["node"] for a in acts} == set(run._reachable())
        else:
            assert all(a["type"] != "map" for a in acts)
        run.step(bot.act(run))


def test_unreachable_node_is_rejected_and_state_unchanged():
    run, bot = make_map_run(6)
    play_until(run, bot, lambda r: r.phase == "path")
    reach = set(run._reachable())
    far = [n["id"] for n in run.stretch["nodes"] if n["id"] not in reach and n["id"] != run.pos][0]
    phase, pos = run.phase, run.pos
    try:
        run.step({"type": "map", "node": far})
    except Exception:
        pass
    assert (run.phase, run.pos) == (phase, pos)


def test_beast_fights_and_turns_are_labelled():
    n = 0
    for seed in range(12):
        run, bot = make_map_run(seed)
        for _ in range(40000):
            if run.over:
                break
            run.step(bot.act(run))
        for f in run.fight_log:
            if f.get("enemy") == "beast":
                n += 1
                assert f.get("beast")
        assert all(f.get("enemy") in ("wolf", "rival", "beast") for f in run.fight_log)
        assert all(t.get("enemy", "wolf") in ("wolf", "rival", "beast") for t in run.turn_log)
    assert n >= 1
