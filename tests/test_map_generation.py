"""The node map: how a stretch of stops is generated (engine/map.py, engine/data/map.json)."""
from collections import defaultdict

import pytest

from engine.map import generate_stretch, map_cfg, stops_in_stretch, wolf_row
from tests.map_helpers import all_stretches


def _succ(st):
    d = defaultdict(list)
    for a, b in st["edges"]:
        d[a].append(b)
    return d


def test_same_seed_same_map_and_other_seed_differs():
    a = all_stretches(5, folk_on=True, rivals_on=True, hunt_rounds=(2, 4))
    assert a == all_stretches(5, folk_on=True, rivals_on=True, hunt_rounds=(2, 4))
    assert a != all_stretches(6, folk_on=True, rivals_on=True, hunt_rounds=(2, 4))


def test_stops_per_stretch_follow_the_data_file():
    assert map_cfg()["stops_per_stretch"] == [1, 1, 2, 2, 3, 3, 4]
    for k, want in enumerate([1, 1, 2, 2, 3, 3, 4], start=1):
        st = generate_stretch(3, k)
        stops = [n for n in st["nodes"] if n["kind"] != "wolf"]
        assert sorted({n["row"] for n in stops}) == [wolf_row(k) + i for i in range(1, want + 1)]
        assert stops_in_stretch(k) == want
        wolf = [n for n in st["nodes"] if n["kind"] == "wolf"]
        assert [w["round"] for w in wolf] == [k, k + 1] and wolf[1]["row"] == wolf_row(k) + want + 1


@pytest.mark.parametrize("seed", range(12))
def test_shape_lanes_links_no_dead_ends(seed):
    for k, st in enumerate(all_stretches(seed, folk_on=True, rivals_on=True, hunt_rounds=(2, 4, 5, 7)), start=1):
        by_id = {n["id"]: n for n in st["nodes"]}
        rows = defaultdict(list)
        for n in st["nodes"]:
            rows[n["row"]].append(n)
        succ = _succ(st)
        for row, nodes in rows.items():
            if any(n["kind"] == "wolf" for n in nodes):
                continue
            lanes = len(nodes)
            keep = all(n["kind"] == "keepsake" for n in nodes)
            assert (lanes == 1) if keep else (2 <= lanes <= 3)
            assert sorted(n["col"] for n in nodes) == list(range(lanes))
        for n in st["nodes"]:
            if n["id"] == st["wolf"]:
                continue
            assert 1 <= len(succ[n["id"]]) <= 3             # 1-2 links (a stray fix-up link may make 3 from the Wolf)
            if n["id"] != st["from"] and len(rows[n["row"]]) > 1:      # a lone Keepsake opens every lane after it
                assert len(succ[n["id"]]) <= 2
            for m in succ[n["id"]]:
                assert by_id[m]["row"] == n["row"] + 1      # links only go to the next row
        # every node is reachable from the Wolf you beat, and reaches the next Wolf
        seen, todo = {st["from"]}, [st["from"]]
        while todo:
            for m in succ[todo.pop()]:
                if m not in seen:
                    seen.add(m)
                    todo.append(m)
        assert seen == set(by_id)
        pred = defaultdict(list)
        for a, b in st["edges"]:
            pred[b].append(a)
        back, todo = {st["wolf"]}, [st["wolf"]]
        while todo:
            for m in pred[todo.pop()]:
                if m not in back:
                    back.add(m)
                    todo.append(m)
        assert back == set(by_id)


def test_node_kinds_depend_on_what_is_switched_on():
    plain = {n["kind"] for s in (generate_stretch(i, k) for i in range(30) for k in range(1, 8)) for n in s["nodes"]}
    assert plain <= {"wolf", "draft", "forge", "sanctum", "fight", "keepsake"}
    folk = {n["kind"] for s in (generate_stretch(i, k, folk_on=True) for i in range(30) for k in range(1, 8))
            for n in s["nodes"]}
    assert "clearing" in folk and "hunt" not in folk
    riv = [generate_stretch(i, k, rivals_on=True, hunt_rounds=(2, 4)) for i in range(30) for k in range(1, 8)]
    hunts = [(s, n) for s in riv for n in s["nodes"] if n["kind"] == "hunt"]
    assert hunts
    for s in riv:
        assert sum(n["kind"] == "hunt" for n in s["nodes"]) <= 1          # at most one hunt per stretch
    only_hunt_rounds = {k for k in range(1, 8) for i in range(30)
                        if any(n["kind"] == "hunt" for n in generate_stretch(i, k, rivals_on=True, hunt_rounds=(2, 4))["nodes"])}
    assert only_hunt_rounds == {2, 4}


def test_keepsake_waits_on_the_path_after_rounds_3_and_6_only():
    for seed in range(5):
        for k in range(1, 8):
            keeps = [n for n in generate_stretch(seed, k)["nodes"] if n["kind"] == "keepsake"]
            assert len(keeps) == (1 if k in (3, 6) else 0)


def test_the_map_does_not_use_the_runs_other_random_streams():
    # The stretch is built only from (seed, k): nothing about the player or the other generators can change it.
    from engine.run import Run
    a, b = Run("bastion", seed=9, map="stretch"), Run("hexweaver", seed=9, map="stretch", tier=2)
    a.round = b.round = 1
    a._begin_stretch()
    b._begin_stretch()
    assert a.stretch == b.stretch
