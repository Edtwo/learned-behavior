"""The three acts (A-019 Phase 1): the map shape, the rules of the node mix, determinism, and the act-to-act flow."""
import pytest

from engine.acts import act_level, acts_cfg, boss_id, generate_act, start_id
from engine.run import Run
from tests.act_helpers import make_act_run, node, play_until

SEEDS = range(12)


def _rows(m):
    rows = {}
    for n in m["nodes"]:
        rows.setdefault(n["row"], []).append(n)
    return rows


def _children(m):
    out = {}
    for a, b in m["edges"]:
        out.setdefault(a, []).append(b)
    return out


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("act", [1, 2, 3])
def test_twelve_rows_then_the_boss_and_the_fixed_rows(seed, act):
    cfg = acts_cfg()
    m = generate_act(seed, act, folk_on=True, rivals_on=True)
    rows = _rows(m)
    assert sorted(rows) == list(range(cfg["rows"] + 2))                    # start, 12 rows, boss
    assert [n["id"] for n in rows[0]] == [start_id(act)] and m["from"] == start_id(act)
    boss = rows[cfg["rows"] + 1]
    assert len(boss) == 1 and boss[0]["id"] == boss_id(act) == m["boss"]
    assert boss[0]["kind"] == "wolf" and boss[0]["boss"] is True and boss[0]["round"] == cfg["wolf"]["boss_round"][act - 1]
    for r in range(1, cfg["rows"] + 1):
        assert cfg["lanes"]["min"] <= len(rows[r]) <= cfg["lanes"]["max"]
    assert {n["kind"] for n in rows[1]} == {"fight"}                      # row 1: beasts
    assert {n["kind"] for n in rows[6]} == {"treasure"}                   # row 6: a chest
    assert {n["kind"] for n in rows[cfg["rows"]]} == {"campfire"}         # the row before the boss: a campfire


@pytest.mark.parametrize("seed", SEEDS)
def test_elites_only_from_row_5_and_never_twice_in_a_row(seed):
    for act in (1, 2, 3):
        m = generate_act(seed, act, folk_on=True, rivals_on=True)
        kind = {n["id"]: n["kind"] for n in m["nodes"]}
        row = {n["id"]: n["row"] for n in m["nodes"]}
        assert all(row[i] >= acts_cfg()["elite_from_row"] for i, k in kind.items() if k == "elite")
        for a, b in m["edges"]:
            for k in acts_cfg()["no_repeat"]:
                assert not (kind[a] == k and kind[b] == k), (seed, act, a, b, k)


@pytest.mark.parametrize("seed", SEEDS)
def test_one_optional_wolf_stalk_per_act_in_rows_5_to_10(seed):
    for act in (1, 2, 3):
        m = generate_act(seed, act)
        stalks = [n for n in m["nodes"] if n["kind"] == "wolf" and not n["boss"]]
        assert len(stalks) == 1
        s = stalks[0]
        lo, hi = acts_cfg()["wolf"]["stalk_rows"]
        assert lo <= s["row"] <= hi and s["round"] == acts_cfg()["wolf"]["stalk_round"][act - 1]
        assert len([n for n in m["nodes"] if n["row"] == s["row"]]) > 1     # optional: its row has other nodes


@pytest.mark.parametrize("seed", SEEDS)
def test_every_node_is_reachable_and_leads_to_the_boss(seed):
    m = generate_act(seed, 2, folk_on=True, rivals_on=True)
    kids = _children(m)
    seen, todo = set(), [m["from"]]
    while todo:
        x = todo.pop()
        if x not in seen:
            seen.add(x)
            todo += kids.get(x, [])
    assert seen == {n["id"] for n in m["nodes"]}                            # all reachable from the start
    for n in m["nodes"]:
        if n["id"] != m["boss"]:
            assert kids.get(n["id"]), f"dead end at {n['id']}"
            assert 1 <= len(kids[n["id"]]) <= max(acts_cfg()["max_links"], 4)


def test_node_kinds_follow_what_is_switched_on():
    kinds = {n["kind"] for s in SEEDS for a in (1, 2, 3) for n in generate_act(s, a)["nodes"]}
    assert "clearing" not in kinds and "hunt" not in kinds
    on = {n["kind"] for s in SEEDS for a in (1, 2, 3) for n in generate_act(s, a, folk_on=True, rivals_on=True)["nodes"]}
    assert {"fight", "elite", "campfire", "treasure", "clearing", "hunt", "draft", "wolf", "start", "peddler",
            "mystery"} == on        # mystery: the ? stops (A-031)
    hunts = [sum(n["kind"] == "hunt" for n in generate_act(s, a, rivals_on=True)["nodes"]) for s in SEEDS for a in (1, 2, 3)]
    assert max(hunts) <= acts_cfg()["max_hunts_per_act"]


def test_the_maps_are_seeded_and_independent_of_the_player():
    assert generate_act(5, 1) == generate_act(5, 1)
    assert generate_act(5, 1) != generate_act(6, 1) and generate_act(5, 1) != generate_act(5, 2)
    # two very different players on the same seed walk the same three maps (the experiment needs this)
    maps = []
    for bot in ("greedy", "healer"):
        run, b = make_act_run(seed=31, bot=bot, cls="hexweaver")
        seen = {}
        while not run.over and len(seen) < 3:
            seen.setdefault(run.act, run.stretch)
            run.step(b.act(run))
        maps.append(seen)
    common = set(maps[0]) & set(maps[1])
    assert common and all(maps[0][a] == maps[1][a] for a in common)


def test_levels_grow_with_act_and_row():
    assert act_level(1, 1) == 1
    assert act_level(1, 12) > act_level(1, 1)
    assert act_level(2, 1) > act_level(1, 12) - 1 and act_level(3, 1) > act_level(2, 1)


def test_map_true_is_act_mode_and_the_run_starts_on_the_act_map():
    run = Run("bastion", seed=1, map=True)
    assert run.acts_on and run.act == 1 and run.phase == "path"
    st = run.public_state()
    assert st["act"] == 1 and st["acts"] == 3 and st["act_name"] == acts_cfg()["act_names"][0]
    assert st["wolf_age"] == "young" and st["wolf_age_index"] == 0
    m = st["map"]
    assert m["here"] == start_id(1) and m["boss"] == boss_id(1) and m["act"] == 1
    kinds = {q["kind"] for q in m["nodes"]}
    assert {"start", "fight", "treasure", "campfire", "wolf"} <= kinds
    assert all({"id", "row", "col", "kind", "state"} <= set(q) for q in m["nodes"])
    assert [a["type"] for a in run.legal_actions()] == ["map"] * len(run.legal_actions())
    assert {node(run, a["node"])["row"] for a in run.legal_actions()} == {1}
    assert Run("bastion", seed=1, map="stretch").acts_on is False             # the older map is still there


def test_beating_the_act_boss_opens_the_next_act_with_a_fresh_map():
    # the first seed where the healer clears act 1 (balance changes move which seed that is; the rules checked
    # below do not depend on it)
    for seed in range(40):
        run, bot = make_act_run(seed=seed, bot="healer", cls="hexweaver")
        if play_until(run, bot, lambda r: r.act == 2 or r.over) and run.act == 2:
            break
    assert run.act == 2, "the healer should clear act 1 on some seed"
    assert run.acts_cleared == 1 and run.phase == "path" and run.stretch["act"] == 2
    assert run.pos == start_id(2) and run.public_state()["wolf_age"] == "grown"
    boss = [f for f in run.fight_log if f.get("boss")]
    assert len(boss) == 1 and boss[0]["act"] == 1 and boss[0]["result"] == "win"


def test_a_won_run_beats_three_act_bosses():
    for seed in range(40):
        run, bot = make_act_run(seed=seed, bot="healer", cls="hexweaver")
        play_until(run, bot, lambda r: False)
        if run.phase == "won":
            assert run.acts_cleared == 3 and run.act == 3
            assert [f["act"] for f in run.fight_log if f.get("boss")] == [1, 2, 3]
            s = run.summary()
            assert s["won"] and s["acts"]["acts_cleared"] == 3
            return
    pytest.fail("no healer run won in 40 seeds")


def test_same_seed_same_run():
    def play(seed):
        run, bot = make_act_run(seed=seed, bot="combo", cls="trickster")
        play_until(run, bot, lambda r: False)
        return run.summary()
    assert play(17) == play(17)
