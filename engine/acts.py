"""The three acts (decision A-019; numbers in engine/data/acts.json).

A run in act mode (Run(map=True)) is 3 acts. Each act is ONE map, all of it visible at once (like Slay the Spire):
`rows` rows of stops between a start node (row 0) and the act boss (the Wolf, last row). In every row Red takes one
node; each node links to 1-2 nodes of the next row, so lanes branch and merge but never dead-end.

Fixed rows (data file): row 1 is always beast fights, row 6 always a treasure (a keepsake chest), the row before
the boss always a campfire. Elites only from row 5. The other rows are drawn from the node weights, with one rule
from Slay the Spire: no two campfires and no two elites one after the other on any path. Once per act the Wolf
STALKS Red: one node in rows 5-10 becomes a Wolf fight (optional, it sits on some lanes only). Every act also has
at least one Peddler (a shop, A-027) in rows 7-11.

Seeding: an act's map comes from its own generator, random.Random(f"{seed}-act-{act}"). It never touches the Wolf's
dice, the draft's or the deck shuffle, and it does not depend on what the player chose, so the same seed gives the
same three maps in the adaptive and the frozen experiment condition.
"""
from __future__ import annotations

import random
from functools import lru_cache

from engine.content import _load
from engine.map import _link_rows


@lru_cache(maxsize=1)
def acts_cfg() -> dict:
    return _load("acts.json")


def act_level(act: int, row: int) -> int:
    """The round number a beast, elite or rival at this spot is built for (HP and damage scale with it)."""
    lv = acts_cfg()["level"]
    return 1 + lv["per_act"] * (act - 1) + max(0, row - 1) // lv["rows_per_step"]


def start_id(act: int) -> str:
    return f"a{act}s"


def boss_id(act: int) -> str:
    return f"a{act}b"


def _weights(row: int, folk_on: bool, rivals_on: bool) -> dict:
    cfg = acts_cfg()
    w = dict(cfg["node_weights"])
    if row < cfg["elite_from_row"]:
        w.pop("elite", None)
    if not folk_on:
        w.pop("clearing", None)
    if not rivals_on:
        w.pop("hunt", None)
    return {k: v for k, v in w.items() if v > 0}


def generate_act(seed, act: int, *, folk_on: bool = False, rivals_on: bool = False) -> dict:
    """One act's map: {"act", "nodes", "edges", "from" (the start node id), "boss" (the boss node id)}.

    Nodes have id, row, col, kind. Wolf nodes also have "round" (what the Wolf is built for), "boss" (True for the act
    boss, False for the stalk) and "act". Kinds: fight, elite, treasure, campfire, clearing, hunt, draft, wolf."""
    cfg = acts_cfg()
    rng = random.Random(f"{seed}-act-{act}")
    n_rows = cfg["rows"]
    fixed = {int(r): k for r, k in cfg["fixed_rows"].items()}

    # 1. The shape: rows of 3-4 nodes, linked row to row (the same linking as the old stretches)
    rows: list[list[dict]] = []
    for r in range(1, n_rows + 1):
        width = rng.randint(cfg["lanes"]["min"], cfg["lanes"]["max"])
        rows.append([{"id": f"a{act}r{r}c{c}", "row": r, "col": c, "kind": None} for c in range(width)])
    start = {"id": start_id(act), "row": 0, "col": 0, "kind": "start", "act": act}
    wolf = cfg["wolf"]
    boss = {"id": boss_id(act), "row": n_rows + 1, "col": 0, "kind": "wolf", "boss": True, "act": act,
            "round": wolf["boss_round"][act - 1]}
    edges: list[list[str]] = [[start["id"], n["id"]] for n in rows[0]]
    for a, b in zip(rows, rows[1:]):
        edges += _link_rows(rng, a, b, cfg["max_links"])
    edges += [[n["id"], boss["id"]] for n in rows[-1]]
    parents: dict[str, list[str]] = {}
    for a, b in edges:
        parents.setdefault(b, []).append(a)

    # 2. The kinds, row by row (a node can look at its parents, so "no two in a row" is easy to keep)
    kind_of = {start["id"]: "start"}
    no_repeat = set(cfg["no_repeat"])
    hunts = 0
    for r, row in enumerate(rows, start=1):
        for node in row:
            if r in fixed:
                node["kind"] = fixed[r]
            else:
                w = _weights(r, folk_on, rivals_on)
                banned = {kind_of[p] for p in parents.get(node["id"], [])} & no_repeat
                if fixed.get(r + 1) in no_repeat:        # the row after is all campfires: no campfire just before
                    banned.add(fixed[r + 1])
                if hunts >= cfg["max_hunts_per_act"]:
                    banned.add("hunt")
                w = {k: v for k, v in w.items() if k not in banned} or {"fight": 1}
                kinds = sorted(w)
                node["kind"] = rng.choices(kinds, weights=[w[k] for k in kinds])[0]
                hunts += node["kind"] == "hunt"
            kind_of[node["id"]] = node["kind"]

    # 3. The Wolf stalks: one node in rows 5-10 (never a fixed row) becomes a Wolf fight
    lo, hi = wolf["stalk_rows"]
    options = [n for row in rows for n in row if lo <= n["row"] <= hi and n["row"] not in fixed]
    if options:
        stalk = rng.choice(options)
        stalk.update(kind="wolf", boss=False, act=act, round=wolf["stalk_round"][act - 1])

    # 4. The Peddler (A-027): every act has at least one, somewhere in rows 7-11 (like Slay the Spire's shop, it may
    # sit on some lanes only). If the dice gave none there, one ordinary beast fight in those rows becomes the Peddler.
    # Only a "fight" node is swapped, so the campfire/elite rules above still hold; never next to another Peddler.
    lo, hi = cfg["peddler"]["guarantee_rows"]
    if not any(n["kind"] == "peddler" for row in rows for n in row if lo <= n["row"] <= hi):
        children: dict[str, list[str]] = {}
        for a, b in edges:
            children.setdefault(a, []).append(b)
        kind_now = {n["id"]: n["kind"] for row in rows for n in row}
        options = [n for row in rows for n in row
                   if lo <= n["row"] <= hi and n["kind"] == "fight" and n["row"] not in fixed
                   and all(kind_now.get(x) != "peddler" for x in parents.get(n["id"], []) + children.get(n["id"], []))]
        if options:
            rng.choice(options)["kind"] = "peddler"

    nodes = [start] + [n for row in rows for n in row] + [boss]
    return {"act": act, "nodes": nodes, "edges": edges, "from": start["id"], "boss": boss["id"]}
