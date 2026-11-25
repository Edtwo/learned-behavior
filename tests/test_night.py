"""The night timer (A-032): it rises with every stop and every 2 fight turns, has named stages, makes beasts and
elites (and since A-034 the Wolf) stronger and richer, and lifts at dawn after each act boss. Act mode only."""
import random

from engine.acts import acts_cfg
from engine.run import Run
from tests.act_helpers import make_act_run, play_until, put_on

STAGES = acts_cfg()["night"]["stages"]


def test_stages_are_named_and_ordered():
    assert [s["name"] for s in STAGES] == ["Dusk", "Dark", "Deep Night", "Witching Hour"]
    froms = [s["from"] for s in STAGES]
    assert froms[0] == 0 and froms == sorted(froms)
    for key in ("hp", "dmg", "thread"):
        vals = [s[key] for s in STAGES]
        assert vals[0] == 0 and vals == sorted(vals)


def test_night_starts_at_dusk_and_rises_with_every_stop():
    run = Run("bastion", seed=1, map=True)
    assert run.night == 0 and run.public_state()["night"]["name"] == "Dusk"
    run.step(run.legal_actions()[0])                  # row 1: a beast fight
    assert run.night == acts_cfg()["night"]["per_stop"]


def test_a_fight_adds_one_hour_per_turns_per_hour_turns():
    run, bot = make_act_run(seed=2)
    run.step(run.legal_actions()[0])
    before = run.night
    play_until(run, bot, lambda r: r.phase != "fight")
    turns = run.fight_log[-1]["turns"]
    assert run.night == before + turns // acts_cfg()["night"]["turns_per_hour"]


def test_stage_follows_the_thresholds():
    run = Run("bastion", seed=0, map=True)
    for s_i, s in enumerate(STAGES):
        run.night = s["from"]
        assert run._night_stage() == s_i
        if s["from"] > 0:
            run.night = s["from"] - 1
            assert run._night_stage() == s_i - 1


def test_a_new_stage_is_announced():
    run = Run("bastion", seed=0, map=True)
    run.pop_events()
    run.night = STAGES[1]["from"] - 1
    run._advance_night(1)
    ev = [e for e in run.pop_events() if e["type"] == "night"]
    assert ev and ev[0]["name"] == STAGES[1]["name"]


def _beast_hp(night, elite=False):
    run = Run("bastion", seed=5, map=True)
    run.act = 2
    run.night = night
    put_on(run, "elite" if elite else "fight", row=6)
    return run.fight.mnemos.max_hp, run.fight.mnemos.dmg_scale


def test_beasts_and_elites_grow_stronger_at_night():
    for elite in (False, True):
        hp0, d0 = _beast_hp(0, elite)
        hp3, d3 = _beast_hp(STAGES[3]["from"] - 1, elite)      # one hour before the witching hour (the walk adds 1)
        assert hp3 > hp0 and d3 > d0
        assert abs(hp3 / hp0 - (1 + STAGES[3]["hp"])) < 0.05
        assert abs(d3 / d0 - (1 + STAGES[3]["dmg"])) < 1e-9


def test_beast_thread_drops_grow_at_night_but_not_the_wolfs():
    a, b = Run("bastion", seed=7, map=True), Run("bastion", seed=7, map=True)
    b.night = STAGES[3]["from"]
    assert b._gain_thread("beast") >= a._gain_thread("beast") * (1 + STAGES[3]["thread"]) - 1
    a, b = Run("bastion", seed=7, map=True), Run("bastion", seed=7, map=True)
    b.night = STAGES[3]["from"]
    assert a._gain_thread("wolf") == b._gain_thread("wolf")


def test_the_wolf_grows_with_the_night_too():
    """A-034 reversed A-032's 'never the Wolf': the stalk (and the act boss) get +boss_hp at a later stage."""
    hps = []
    for night in (0, 40):
        run = Run("bastion", seed=4, map=True)
        run.act = 1
        run.night = night
        put_on(run, "wolf", row=7, boss=False, act=1, round=2)
        hps.append(run.fight.mnemos.max_hp)
    assert hps[1] == round(hps[0] * (1 + STAGES[-1]["boss_hp"])) or hps[1] > hps[0]


def test_dawn_after_the_act_boss_and_the_log():
    for seed in range(20):                            # the first seed whose Healer bot beats the act-1 Wolf
        run, bot = make_act_run(seed=seed, bot="healer")
        if play_until(run, bot, lambda r: r.act == 2):
            break
    assert run.act == 2
    assert run.night_log and run.night_log[0]["act"] == 1 and run.night_log[0]["night"] >= 13
    assert run.night <= acts_cfg()["night"]["per_stop"] * 2      # a fresh dusk (carry_over 0)
    assert run.summary()["acts"]["nights"][0]["act"] == 1


def test_path_log_and_beast_fights_carry_the_night():
    run, bot = make_act_run(seed=1, bot="greedy")
    play_until(run, bot, lambda r: len(r.fight_log) >= 3)
    assert all("night" in e for e in run.path_log)
    beasts = [f for f in run.fight_log if f["enemy"] in ("beast", "elite")]
    assert beasts and all("night" in f and "night_stage" in f for f in beasts)


def test_public_night_shape():
    n = Run("bastion", seed=0, map=True).public_state()["night"]
    assert set(n) >= {"value", "stage", "name", "text", "next_at", "hp_bonus", "dmg_bonus", "thread_bonus"}
    assert n["next_at"] == STAGES[1]["from"]


def test_old_modes_have_no_night():
    assert "night" not in Run("bastion", seed=0).public_state()
    assert "night" not in Run("bastion", seed=0, map="stretch").public_state()


def test_long_fight_heavy_routes_get_darker():
    """The point of the timer: a route with many fights reaches the act boss later in the night."""
    pairs = []
    for seed in range(30):                           # A-049: more seeds, the bigger card pool adds noise
        run, bot = make_act_run(seed=seed, bot="healer")
        play_until(run, bot, lambda r: r.act == 2 or r.over)
        if run.night_log:
            fights = sum(1 for f in run.fight_log if f.get("act") == 1 and f["enemy"] in ("beast", "elite"))
            pairs.append((fights, run.night_log[0]["night"]))
    pairs.sort()
    third = max(1, len(pairs) // 3)                  # the fight-heaviest third reach the boss later than the lightest third
    assert sum(n for _, n in pairs[-third:]) / third > sum(n for _, n in pairs[:third]) / third
    random.Random(0)
