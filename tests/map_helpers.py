"""Shared helpers for the node-map tests (tests/test_map_*.py)."""
import random

from engine.map import generate_stretch
from engine.run import Run
from engine.rivals import new_profile
from sim.bots import BOTS


def make_map_run(seed=0, cls="bastion", bot="greedy", npcs=False, rivals=False, tier=0, **kw):
    r = Run(cls, tier=tier, seed=seed, npcs=npcs, rivals=new_profile() if rivals else None, map="stretch", **kw)
    return r, BOTS[bot](random.Random(f"{seed}-bot"))


def play_until(run, bot, stop, limit=20000):
    """Step the bot until stop(run) is true or the run is over. Returns True if stop() fired."""
    for _ in range(limit):
        if stop(run):
            return True
        if run.over:
            return False
        run.step(bot.act(run))
    raise AssertionError("did not finish")


def node_kinds(run) -> dict:
    return {n["id"]: n["kind"] for n in run.stretch["nodes"]}


def go_to_kind(run, bot, kind):
    """In a path phase: take the map action whose node has this kind. Returns False if none is reachable."""
    kinds = node_kinds(run)
    for a in run.legal_actions():
        if kinds[a["node"]] == kind:
            run.step(a)
            return True
    return False


def all_stretches(seed=0, **kw):
    return [generate_stretch(seed, k, **kw) for k in range(1, 8)]
