"""The terminal player shows the Clearing, visits and friends' helps (text comes from engine/data/npcs.json)."""
import random

from engine.npcs import npc_defs
from engine.run import Run
from sim.bots import BOTS
from sim.play_cli import describe, parse_action, render_choice, render_event, render_fight


def _run_at_path(npc):
    for seed in range(300):
        run = Run("bastion", tier=0, seed=seed, npcs=True)
        bot = BOTS["greedy"](random.Random(seed))
        while run.phase == "fight":
            run.step(bot.act(run))
        if run.phase == "path" and npc in run.clearing:
            run.pop_events()
            return run
    raise AssertionError("no seed")


def test_clearing_screens_and_visit_text():
    run = _run_at_path("beekeeper")
    state, legal = run.public_state(), run.legal_actions()
    assert "A Clearing" in render_choice(state, legal)
    run.step({"type": "path", "choice": "clearing"})
    state, legal = run.public_state(), run.legal_actions()
    screen = render_choice(state, legal)
    d = npc_defs()["beekeeper"]
    assert d["lines"]["meet"] in screen and d["perk"]["name"] in screen and d["help"]["name"] in screen
    assert any("give" in describe(a, state) for a in legal if a.get("gift"))
    run.step({"type": "visit", "npc": "beekeeper", "gift": True})
    text = "\n".join(filter(None, (render_event(e) for e in run.pop_events())))
    assert "the Beekeeper" in text and "Rapport with the Beekeeper: 2/3" in text


def test_fight_screen_lists_helps_and_h0_uses_one():
    run = _run_at_path("beekeeper")
    run.folk.present = run.clearing = ["apprentice"]
    run.step({"type": "path", "choice": "clearing"})
    run.step({"type": "visit", "npc": "apprentice", "gift": run.folk.can_gift("apprentice", run)})
    run.folk.rapport["apprentice"] = 3
    run.fight.helps = {"apprentice": 1}
    screen = render_fight(run.public_state())
    assert "[h0] Timber!" in screen and "'h0' for a friend's help" in screen
    action = parse_action("h0", run, run.legal_actions())
    assert action == {"type": "help", "npc": "apprentice"}
    run.step(action)
    assert any("Timber!" in (render_event(e) or "") for e in run.pop_events())
    assert parse_action("h0", run, run.legal_actions()) is None      # used up
