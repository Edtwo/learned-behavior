"""Shared helpers for the act-mode tests (tests/test_acts_*.py, test_campfire.py, test_elites.py, ...)."""
import random

from engine.run import Run
from sim.bots import BOTS


def make_act_run(seed=0, cls="bastion", bot="healer", tier=0, **kw):
    """An act-mode run (Run(map=True), A-019) and a bot to drive it. Healer gets furthest, so it is the default."""
    return Run(cls, tier=tier, seed=seed, map=True, **kw), BOTS[bot](random.Random(f"{seed}-bot"))


def play_until(run, bot, stop, limit=40000):
    """Step the bot until stop(run) is true or the run is over. Returns True if stop() fired."""
    for _ in range(limit):
        if stop(run):
            return True
        if run.over:
            return False
        run.step(bot.act(run))
    raise AssertionError("did not finish")


def node(run, node_id):
    return next(n for n in run.stretch["nodes"] if n["id"] == node_id)


def reachable_kinds(run):
    return {node(run, a["node"])["kind"]: a for a in run.legal_actions() if a["type"] == "map"}


def walk_to(run, bot, kind, limit=40000):
    """Play on until a node of this kind can be walked to, then walk there. Returns False if the run ended first."""
    if not play_until(run, bot, lambda r: r.phase == "path" and kind in reachable_kinds(r), limit):
        return False
    run.step(reachable_kinds(run)[kind])
    return True


def put_on(run, kind, row=8, **extra):
    """Test shortcut: resolve a made-up node of this kind as if Red had walked onto it (path phase)."""
    q = {"id": f"test-{kind}-{row}", "row": row, "col": 0, "kind": kind, **extra}
    run._visit_node(q)
    return q
