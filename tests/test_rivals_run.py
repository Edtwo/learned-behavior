"""Rivals inside a run: where the Hunt is offered, experiment isolation, persistence, determinism, the harness."""
import json
import random

import pytest

from engine.memory import Memory, hp_band
from engine.rivals import RivalBook, hunt_rounds, new_profile
from engine.run import Run
from rivals_helpers import advance_to_hunt, force_end, make_run, start_hunt
from sim.bots import BOTS
from sim.invariants import check_fight, check_run


def _play(run, bot_name="greedy", seed=0, hunt=True, checks=False):
    """Drive a whole run with a bot; `hunt` = take every Hunt that is offered."""
    bot = BOTS[bot_name](random.Random(f"{seed}-bot"))
    steps = 0
    while not run.over:
        steps += 1
        assert steps < 20000
        if hunt and run.phase == "path" and "hunt" in {a.get("choice") for a in run.legal_actions()}:
            run.step({"type": "path", "choice": "hunt"})
        else:
            run.step(bot.act(run))
        run.pop_events()
        if checks:
            if run.phase == "fight":
                check_fight(run.fight, [])
            check_run(run)
    return run


# --- where the Hunt appears --------------------------------------------------------------------------------------------
def test_hunt_rounds_are_2_4_5_7():
    assert hunt_rounds() == (2, 4, 5, 7)


def test_hunt_is_offered_only_after_rounds_2_4_5_and_7():
    offered_at, path_rounds = set(), set()
    for seed in range(14):
        run = make_run(seed, cls=("bastion", "hexweaver", "trickster")[seed % 3])
        bot = BOTS["greedy"](random.Random(seed))
        while not run.over:
            if run.phase == "path":
                path_rounds.add(run.round)
                if "hunt" in {a.get("choice") for a in run.legal_actions()}:
                    offered_at.add(run.round)
                run.step({"type": "path", "choice": "sanctum"})        # always decline
            else:
                run.step(bot.act(run))
    assert offered_at == {2, 4, 5, 7}
    assert path_rounds >= {1, 2, 4, 5, 7}                              # (rounds 3 and 6 are keepsake rounds)


def test_at_most_one_rival_fight_per_round_and_the_run_goes_on():
    for seed in range(8):
        run = _play(make_run(seed, cls="hexweaver"), "greedy", seed, hunt=True, checks=True)
        hunts = [p for p in run.path_log if p["choice"] == "hunt"]
        assert len({p["round"] for p in hunts}) == len(hunts)
        assert all(p["round"] in hunt_rounds() for p in hunts)
        wolf = [f for f in run.fight_log if f["enemy"] == "wolf"]
        assert [f["round"] for f in wolf] == sorted({f["round"] for f in wolf})   # one wolf fight per round


def test_hunt_option_state_and_text():
    run = make_run(0)
    assert advance_to_hunt(run) or advance_to_hunt(make_run(1))
    for seed in range(60):
        run = make_run(seed)
        if advance_to_hunt(run, seed=seed):
            break
    s = run.public_state()
    assert s["enemy"] == "wolf" and s["hunt"]["rival_id"] and s["hunt"]["gimmick"] and s["hunt"]["new"] is True
    assert {"type": "path", "choice": "hunt"} in run.legal_actions()


# --- the experiment stays clean ----------------------------------------------------------------------------------------
class SpyPredictor:
    """A stand-in for the Ghost that records everything the engine shows it."""

    def __init__(self):
        self.adapted, self.opened, self.predicted = [], [], []

    def adapt(self, records):
        self.adapted.append(list(records))
        return {"turns_studied": len(records)}

    def on_turn_open(self, fight, rec):
        self.opened.append(fight.mnemos.enemy)

    def predict(self, fight, intent_cat):
        self.predicted.append(fight.mnemos.enemy)
        return fight.memory.predict(intent_cat, hp_band(fight.player.hp_pct))


@pytest.mark.parametrize("seed", range(6))
def test_rival_fights_never_reach_the_wolfs_memory_ghost_or_intel(seed):
    spy = SpyPredictor()
    run = _play(Run("bastion", seed=seed, rivals={}, predictor=spy), "greedy", seed, hunt=True)
    rival_turns = [r for r in run.turn_log if r["enemy"] == "rival"]
    wolf_turns = [r for r in run.turn_log if r["enemy"] == "wolf"]
    assert rival_turns, "this seed never hunted; pick another"
    # Memory (what the Wolf predicts from) holds wolf turns only
    assert len(run.memory.records) == len(wolf_turns) and all(r["enemy"] == "wolf" for r in run.memory.records)
    # the Ghost never studied, opened a turn on, or predicted for a rival
    assert all(r["enemy"] == "wolf" for study in spy.adapted for r in study)
    assert set(spy.opened) == {"wolf"} and set(spy.predicted) == {"wolf"}
    # the accuracy history (round-to-round "You have changed" intel) is wolf-only
    assert len(run.fight_accuracies) <= len([f for f in run.fight_log if f["enemy"] == "wolf"])


def test_a_rival_fight_runs_on_its_own_memory_and_no_ghost():
    for seed in range(60):
        run = make_run(seed, predictor=SpyPredictor())
        if advance_to_hunt(run, seed=seed):
            break
    before = len(run.memory.records)
    start_hunt(run)
    assert run.fight.memory is not run.memory and run.fight.predictor is None and run.fight.habits == ()
    f = run.fight
    while not f.over and f.turn < 4:
        f.end_turn()
    assert len(run.memory.records) == before
    assert f.kairos_attempts == 0 and run.fight_log[-1]["enemy"] == "wolf"


def test_rival_turns_are_logged_with_enemy_rival_and_wolf_turns_with_wolf():
    run = _play(make_run(2), "greedy", 2, hunt=True)
    kinds = {r["enemy"] for r in run.turn_log}
    assert kinds <= {"wolf", "rival"} and "wolf" in kinds
    assert {f["enemy"] for f in run.fight_log} <= {"wolf", "rival"}
    rival_fights = [f for f in run.fight_log if f["enemy"] == "rival"]
    for f in rival_fights:
        assert f["archetype"] and f["finisher"] is not None or f["result"] != "win"


def test_summary_counts_wolf_fights_only_and_adds_a_rivals_block():
    run = _play(make_run(4, cls="hexweaver"), "greedy", 4, hunt=True)
    s = run.summary()
    assert all(f.get("enemy") != "rival" for f in s["fights"])
    assert s["rounds_cleared"] == sum(1 for f in s["fights"] if f["result"] == "win")
    assert s["rivals"]["hunts_taken"] == len(s["rivals"]["fights"])
    assert all(t["round"] for t in s["turns"])
    json.dumps(s)                                                        # plain data, can be saved


def test_a_hunt_never_ends_the_run_and_is_never_the_cause_of_a_loss_phase():
    for seed in range(10):
        run = make_run(seed)
        if not advance_to_hunt(run, seed=seed):
            continue
        start_hunt(run)
        force_end(run, won=False)
        assert run.phase == "fight" and not run.over


# --- persistence across runs -----------------------------------------------------------------------------------------
def test_profile_round_trip_across_two_runs_keeps_the_ledger_and_epithet():
    # Run 1: lose to a rival.
    for seed in range(60):
        run1 = make_run(seed)
        if advance_to_hunt(run1, seed=seed):
            break
    start_hunt(run1)
    rid = run1.rival_now["rival_id"]
    force_end(run1, won=False, finisher="snap")
    saved = json.loads(json.dumps(run1.rival_profile()))               # through JSON, like a file on disk
    assert saved["runs_played"] == 1
    rv = next(r for r in saved["rivals"] if r["rival_id"] == rid)
    assert rv["epithet"] == "Who Turned Red Back" and "ascendant" in rv["traits"]

    # Run 2: find a seed where the same rival comes back (a seeded draw), and check what it remembers.
    comeback = None
    for seed in range(400):
        b = RivalBook(seed, saved)
        r = b.draw_hunt(2)
        if r["rival_id"] == rid:
            comeback = (seed, b, r)
            break
    assert comeback, "the rival should be able to return"
    seed, b, r = comeback
    assert b.run_index == 1 and b.describe(r)["epithet"] == "Who Turned Red Back"
    assert b.describe(r)["encounters"] == 1 and b.describe(r)["new"] is False
    f, _, intro = b.begin_fight(r, 2, 0, "bastion")
    assert intro["taunt_id"] == "ascendant_brag" and "Who Turned Red Back" in intro["display"]
    assert f.max_hp > round(rival_hp_plain(r["archetype"], 2))

    # ...and in a real second run the profile grows
    for s2 in range(seed, seed + 400):
        run2 = Run("bastion", seed=s2, rivals=saved)
        if advance_to_hunt(run2, seed=s2) and run2.hunt["rival_id"] == rid:
            start_hunt(run2)
            force_end(run2, won=True, finisher="venom", player_hp=60)
            p2 = run2.rival_profile()
            assert p2["runs_played"] == 2
            led = next(x for x in p2["rivals"] if x["rival_id"] == rid)["ledger"]
            assert len(led["encounters"]) == 2 and led["rival_wins"] == 1 and led["player_wins"] == 1
            assert led["encounters"][1]["run_id"] == 1
            break
    else:
        pytest.fail("no second-run seed brought the rival back to a hunt")


def rival_hp_plain(arch, rnd):
    from engine.rivals import rival_max_hp
    return rival_max_hp(arch, rnd, 0)


def test_the_callers_profile_dict_is_not_mutated_and_export_is_idempotent():
    prof = new_profile("p")
    before = json.dumps(prof)
    run = make_run(3, profile=prof)
    _play(run, "greedy", 3, hunt=True)
    assert json.dumps(prof) == before
    assert json.dumps(run.rival_profile()) == json.dumps(run.rival_profile())
    assert run.rival_profile()["runs_played"] == 1 and run.rival_profile()["profile_id"] == "p"


def test_empty_dict_means_a_fresh_profile_and_none_means_off():
    assert Run("bastion", seed=1, rivals={}).rivals is not None
    assert Run("bastion", seed=1, rivals=None).rivals is None


# --- determinism ---------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", [1, 7, 13])
def test_same_seed_same_profile_same_run(seed):
    a = _play(make_run(seed, cls="trickster"), "combo", seed, hunt=True)
    b = _play(make_run(seed, cls="trickster"), "combo", seed, hunt=True)
    assert json.dumps(a.summary(), sort_keys=True) == json.dumps(b.summary(), sort_keys=True)
    assert a.rival_profile() == b.rival_profile()
    assert a.rivals.log == b.rivals.log


def test_rivals_never_touch_the_global_random_state():
    random.seed(12345)
    state = random.getstate()
    _play(make_run(5), "greedy", 5, hunt=True)
    assert random.getstate() == state


def test_rivals_do_not_change_the_wolfs_dice_before_the_first_hunt():
    """The Wolf's first fight is identical with rivals on or off (own random streams)."""
    on, off = Run("bastion", seed=9, rivals={}), Run("bastion", seed=9)
    bot_on, bot_off = (BOTS["greedy"](random.Random(1)) for _ in range(2))
    while on.phase == "fight" and off.phase == "fight":
        a, b = bot_on.act(on), bot_off.act(off)
        assert a == b
        on.step(a)
        off.step(b)
    assert on.hp == off.hp and on.phase == off.phase


# --- bots, the harness, the session -----------------------------------------------------------------------------------
def test_bots_only_hunt_when_healthy():
    for name in ("greedy", "turtle", "healer", "combo"):
        for seed in range(60):
            run = make_run(seed)
            if advance_to_hunt(run, seed=seed):
                break
        bot = BOTS[name](random.Random(0))
        run.hp = int(0.5 * run.max_hp)
        assert all(bot.path_action(run).get("choice") != "hunt" for _ in range(80))


def test_greedy_hunts_more_than_turtle():
    def rate(name):
        taken = offered = 0
        for seed in range(150):
            run = make_run(seed)
            if not advance_to_hunt(run, seed=seed):
                continue
            offered += 1
            run.hp = run.max_hp
            taken += BOTS[name](random.Random(seed)).path_action(run).get("choice") == "hunt"
        return taken / offered
    assert rate("greedy") > rate("turtle") + 0.2


def test_sim_play_game_with_rivals_runs_clean_and_checks_invariants():
    from sim.run import play_game
    for seed in range(12):
        r = play_game("hexweaver", seed % 2, ("greedy", "random", "combo")[seed % 3], seed, rivals=True)
        assert "summary" in r, r.get("trace")
        assert "rivals" in r["summary"]


def test_aggregate_reports_rival_metrics():
    from sim.metrics import aggregate
    from sim.run import play_game
    sums = [play_game("bastion", 0, "greedy", s, rivals=True)["summary"] for s in range(20)]
    m = aggregate(sums)
    assert m["rivals"]["hunts_offered"] > 0 and "by_archetype" in m["rivals"]
    assert "rivals" not in aggregate([play_game("bastion", 0, "greedy", 0)["summary"]])


def test_sim_run_cli_flag(tmp_path):
    from sim.run import main
    rep = main(["--class", "bastion", "--boss-tier", "0", "--opponent", "greedy", "--games", "4", "--workers", "1",
                "--rivals", "--out", str(tmp_path)])
    assert rep["config"]["rivals"] is True and rep["rivals"]["hunts_offered"] > 0


def test_game_session_rivals_are_off_by_default_and_round_trip():
    from webgame.session import GameSession, new_session_json
    off = GameSession("bastion", seed=2)
    assert off.run.rivals is None and off.rival_profile_json() is None
    on = GameSession("bastion", seed=2, rival_profile="{}")
    assert on.run.rivals is not None
    saved = on.rival_profile_json()
    assert json.loads(saved)["runs_played"] == 1
    again = new_session_json("bastion", 3, rival_profile=saved)
    assert again.run.rivals.run_index == 1


def test_cli_renders_the_hunt_and_the_rival_fight():
    from sim.play_cli import describe, render_choice, render_event, render_fight
    for seed in range(60):
        run = make_run(seed)
        if advance_to_hunt(run, seed=seed):
            break
    state, legal = run.public_state(), run.legal_actions()
    screen = render_choice(state, legal)
    assert "Someone waits by the path" in screen and "Hunt - fight" in screen
    run.pop_events()
    run.step({"type": "path", "choice": "hunt"})
    text = "\n".join(filter(None, (render_event(e) for e in run.pop_events())))
    assert "A HUNTER BARS THE PATH" in text and run.rival_now["name"] in text
    fight_screen = render_fight(run.public_state())
    assert "HUNT:" in fight_screen and "Pounce" not in fight_screen
    force_end(run, won=True, finisher="venom", player_hp=50)
    after = "\n".join(filter(None, (render_event(e) for e in run.pop_events())))
    assert "The Wolf limps back" not in after
