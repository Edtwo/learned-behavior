"""Lesser beasts: the `fight` stops. Scripted forest creatures, isolated from the Wolf's learning (A-016)."""
import math
import random

import pytest

from engine.beasts import beast_defs, begin_beast_fight, beast_max_hp
from engine.run import Run
from tests.map_helpers import go_to_kind, make_map_run, play_until


class _SpyGhost:
    """A player model (the frequency counter) that records every call made while a beast is the enemy."""
    def __init__(self):
        self.calls = 0

    def predict(self, fight, intent_cat):
        from engine.memory import hp_band
        self.calls += fight.mnemos.enemy != "wolf"
        return fight.memory.predict(intent_cat, hp_band(fight.player.hp_pct))

    def on_turn_open(self, fight, rec):
        self.calls += fight.mnemos.enemy != "wolf"

    def adapt(self, records):
        self.calls += any(r.get("enemy") != "wolf" for r in records)
        return {}


def _run_to_a_beast(seed_range=range(80), **kw):
    for seed in seed_range:
        run, bot = make_map_run(seed, **kw)
        while not run.over:
            if run.phase == "path" and go_to_kind(run, bot, "fight"):
                return run, bot
            run.step(bot.act(run))
    pytest.fail("no fight node reached")


def test_three_original_beasts_with_data_driven_numbers():
    d = {k: v for k, v in beast_defs().items() if not v.get("elite") and not v.get("act_only")}   # A-052 ones: below
    assert len(d) == 3
    for bid, b in d.items():
        assert b["hp"] > 0 and b["gimmick"]["op"] in ("toll", "fury_on_break", "thorns")
        assert {i["cat"] for i in b["intents"]} <= {"attack", "defend", "debuff"}      # never Kairos
        assert beast_max_hp(bid, 5, 0) > beast_max_hp(bid, 1, 0)                        # scales with the round
        assert beast_max_hp(bid, 3, 2) > beast_max_hp(bid, 3, 0)                        # and the tier


def test_a_beast_fight_is_labelled_and_never_pounces():
    run, bot = _run_to_a_beast()
    assert run.phase == "fight" and run.enemy_kind == "beast"
    st = run.public_state()
    assert st["enemy"] == "beast" and st["beast"]["name"] and st["fight"]["mnemos"]["certainty"] == 0
    play_until(run, bot, lambda r: r.phase != "fight")
    beast_turns = [t for t in run.turn_log if t["enemy"] == "beast"]
    assert beast_turns and all(t["intent_kind"] != "kairos" and t["prediction"] is None for t in beast_turns)
    fl = [f for f in run.fight_log if f.get("enemy") == "beast"]
    assert len(fl) == 1 and fl[0]["beast"] in beast_defs()
    assert run.path_log[-1]["choice"] == "fight" and run.path_log[-1]["result"] in ("win", "loss")


def test_beasts_never_reach_the_wolfs_memory_ghost_or_intel():
    ghost = _SpyGhost()
    run = Run("bastion", seed=3, map="stretch", predictor=ghost)
    bot = __import__("sim.bots", fromlist=["BOTS"]).BOTS["greedy"](random.Random(3))
    # play until we stand on a path with a beast stop in reach
    for _ in range(30000):
        if run.phase == "path" and any(n["kind"] == "fight" for n in run.stretch["nodes"]
                                       if n["id"] in {a["node"] for a in run.legal_actions()}):
            break
        run.step(bot.act(run))
    ghost.calls = 0
    memory_before = list(run.memory.records)
    accuracies_before = list(run.fight_accuracies)
    intel_before = run.last_intel
    assert go_to_kind(run, bot, "fight")
    assert run.fight.memory is not run.memory and run.fight.predictor is None
    play_until(run, bot, lambda r: r.phase != "fight")
    assert ghost.calls == 0
    assert run.memory.records == memory_before
    assert run.fight_accuracies == accuracies_before and run.last_intel is intel_before
    assert run.enemy_kind == "wolf"


def test_summary_and_experiment_views_leave_beasts_out():
    run, bot = _run_to_a_beast()
    play_until(run, bot, lambda r: r.over)
    s = run.summary()
    assert all(f.get("enemy") not in ("beast", "rival") for f in s["fights"])
    assert s["rounds_cleared"] == sum(1 for f in run.fight_log if f["enemy"] == "wolf" and f["result"] == "win")
    assert all(t.get("round") for t in s["turns"])


def test_winning_a_beast_pays_a_card_and_losing_is_an_escape():
    won = lost = False
    for seed in range(80):
        run, bot = make_map_run(seed)
        while not run.over:
            if run.phase == "path" and go_to_kind(run, bot, "fight"):
                play_until(run, bot, lambda r: r.phase != "fight")
                if run.fight_log[-1]["result"] == "loss":
                    lost = True
                else:
                    assert run.phase == "draft" and run.public_state()["draft_source"] == "beast"
                    won = True
                break
            run.step(bot.act(run))
        if won and lost:
            break
    assert won
    # a forced loss: a beast kills a 1-HP player
    run, bot = _run_to_a_beast()
    run.fight.player.hp = 1
    for _ in range(200):
        if run.phase != "fight":
            break
        run.step({"type": "end_turn"})
    from engine.rivals import rivals_cfg
    assert run.fight_log[-1]["result"] == "loss"
    # A-018: a lost beast fight is an escape, not game over
    assert not run.over and run.phase != "lost"
    assert run.hp >= math.ceil(rivals_cfg()["escape_hp_pct"] * run.max_hp)
    assert any(e["type"] == "beast_escape" for e in run.events)
    assert run.phase != "draft"   # no reward


def test_thorns_hurt_the_attacker():
    from engine.combat import Fight
    from engine.beasts import BeastFighter, BeastPolicy
    from engine.state import OwnedCard, PlayerFighter
    from engine.content import classes
    cdef = classes()["bastion"]
    pl = PlayerFighter("bastion", cdef.hp, cdef.hp, [OwnedCard(c) for c in cdef.starting_deck], ())
    f = Fight(pl, BeastFighter(60, beast_id="thistle_stag"), BeastPolicy(random.Random(1), "thistle_stag"))
    f.start()
    hp = f.player.hp
    attacks = [a for a in f.legal_actions() if a["type"] == "play" and f.preview(a["slot"])["damage"] > 0]
    if not attacks:
        pytest.skip("no attack in the opening hand")
    f.step(attacks[0])
    assert f.player.hp in (hp - 2, hp - 4) or f.player.block > 0     # A-054: a Grit spender can hit twice


def test_beast_fights_are_seeded():
    a = begin_beast_fight("briar_boar", 5, 3, 0)
    b = begin_beast_fight("briar_boar", 5, 3, 0)
    assert a[0].max_hp == b[0].max_hp and a[2] == b[2]
