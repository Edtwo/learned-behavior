"""The roguelike node map (decision A-016, prompts/opus_roguelike_map.md, numbers in engine/data/map.json).

Between two Wolf fights there is a STRETCH: a few rows of stops. In every row the player picks ONE node (a lane);
each node links to 1-2 nodes of the next row, and the last row leads to the next Wolf. So every lane reaches the Wolf
and there are no dead ends. Stops before each Wolf fight (rounds 1-7): 1, 1, 2, 2, 3, 3, 4.

Seeding: a stretch is built from its own generator, random.Random(f"{seed}-map-{k}"). It never touches the Wolf's
dice, the draft's or the deck shuffle, and it does not depend on what the player chose, so the same seed gives the
same map in the adaptive and the frozen experiment condition.

Node kinds: draft, forge, sanctum, clearing (friendly folk on), hunt (rivals on, in the rivals' hunt rounds),
fight (a lesser beast, engine/beasts.py), keepsake (a relic; one single node on the first row of the stretches after
rounds 3 and 6, so nobody walks past it). The Wolf node closes every stretch.
"""
from __future__ import annotations

import random
from functools import lru_cache

from engine.content import _load


@lru_cache(maxsize=1)
def map_cfg() -> dict:
    return _load("map.json")


def stops_in_stretch(k: int) -> int:
    """How many stops lie between the Wolf fight of round k and round k+1 (k = 1..rounds-1)."""
    s = map_cfg()["stops_per_stretch"]
    return s[min(k, len(s)) - 1]


def wolf_row(j: int) -> int:
    """Row of the Wolf node of round j (row 0 is the village). Rows are global, counting up the whole run."""
    return 1 + sum(stops_in_stretch(i) + 1 for i in range(1, j))


def wolf_id(j: int) -> str:
    return f"w{j}"


def _weights_for(k: int, folk_on: bool, rivals_on: bool, hunt_rounds: tuple) -> dict:
    w = dict(map_cfg()["node_weights"])
    if not folk_on:
        w.pop("clearing", None)
    if not rivals_on or k not in hunt_rounds:
        w.pop("hunt", None)
    return {kind: wt for kind, wt in w.items() if wt > 0}


def generate_stretch(seed, k: int, *, folk_on: bool = False, rivals_on: bool = False,
                     hunt_rounds: tuple = ()) -> dict:
    """The stops between the Wolf fight of round k and round k+1.

    Returns {"nodes": [...], "edges": [[a, b], ...], "from": id, "wolf": id}. Nodes have id, row, col, kind
    (and round for the Wolf). "from" is the Wolf node you just beat; it is included so edges can start there.
    """
    cfg = map_cfg()
    rng = random.Random(f"{seed}-map-{k}")
    n_rows = stops_in_stretch(k)
    base = wolf_row(k)
    keep_row = 1 if k in cfg["keepsake_rounds"] else 0
    weights = _weights_for(k, folk_on, rivals_on, hunt_rounds)

    rows: list[list[dict]] = []
    hunts = 0
    for r in range(1, n_rows + 1):
        width = 1 if r == keep_row else rng.randint(cfg["lanes"]["min"], cfg["lanes"]["max"])
        row: list[dict] = []
        for c in range(width):
            if r == keep_row:
                kind = "keepsake"
            else:
                kind = _pick_kind(rng, weights, {n["kind"] for n in row}, hunts)
                hunts += kind == "hunt"
            row.append({"id": f"r{base + r}c{c}", "row": base + r, "col": c, "kind": kind})
        rows.append(row)

    src = {"id": wolf_id(k), "row": base, "col": 0, "kind": "wolf", "round": k}
    dst = {"id": wolf_id(k + 1), "row": base + n_rows + 1, "col": 0, "kind": "wolf", "round": k + 1}
    layers = [[src]] + rows + [[dst]]
    edges: list[list[str]] = [[src["id"], n["id"]] for n in rows[0]]       # the Wolf you beat opens every lane
    for a, b in zip(rows, rows[1:]):
        edges += _link_rows(rng, a, b, cfg["max_links"])
    edges += [[n["id"], dst["id"]] for n in rows[-1]]
    return {"nodes": [n for layer in layers for n in layer], "edges": edges, "from": src["id"], "wolf": dst["id"]}


def _pick_kind(rng: random.Random, weights: dict, taken: set, hunts: int) -> str:
    """A weighted kind; the choices in one row should differ, and a stretch has at most one hunt."""
    kinds = sorted(weights)
    for _ in range(12):
        kind = rng.choices(kinds, weights=[weights[x] for x in kinds])[0]
        if kind in taken or (kind == "hunt" and hunts):
            continue
        return kind
    return kind if not (kind == "hunt" and hunts) else "fight"


def _link_rows(rng: random.Random, a: list[dict], b: list[dict], max_links: int) -> list[list[str]]:
    """Each node of row a links to 1-2 nodes of row b (neighbours, left to right so lanes mostly don't cross), and
    every node of row b gets at least one link in."""
    links: dict[int, set] = {i: set() for i in range(len(a))}
    for i in range(len(a)):
        j = round(i * (len(b) - 1) / (len(a) - 1)) if len(a) > 1 else rng.randrange(len(b))
        links[i].add(j)
        if max_links > 1 and rng.random() < 0.5:
            alt = [x for x in (j - 1, j + 1) if 0 <= x < len(b)]
            if alt:
                links[i].add(rng.choice(alt))
    for j in range(len(b)):
        if not any(j in s for s in links.values()):
            i = min(range(len(a)), key=lambda i: (len(links[i]) >= max_links, abs(i * (len(b) - 1) / max(1, len(a) - 1) - j)))
            links[i].add(j)
    return [[a[i]["id"], b[j]["id"]] for i in sorted(links) for j in sorted(links[i])]
