"""A-034, the student's answers to the night timer: (1) the night reaches the Wolf (the act boss and the stalk get
+boss_hp / +boss_dmg by the stage Red reaches them, logged for the experiment) and (2) campfires burn low at night
(a rest heals less as the night deepens). Act mode only; the numbers live in acts.json "night"."""
from engine.acts import acts_cfg
from engine.mnemos import make_intent, mnemos_max_hp
from engine.run import Run
from tests.act_helpers import make_act_run, play_until, put_on

STAGES = acts_cfg()["night"]["stages"]


def _wolf(night, boss=True, act=1, rnd=3):
    run = Run("bastion", seed=4, map=True)
    run.act = act
    run.night = night
    put_on(run, "wolf", row=13, boss=boss, act=act, round=rnd)
    return run


def test_stage_data_is_ordered():
    """Darker = stronger Wolf and weaker fire; dusk changes nothing."""
    for key in ("boss_hp", "boss_dmg"):
        vals = [s[key] for s in STAGES]
        assert vals[0] == 0 and vals == sorted(vals)
    rests = [s["rest"] for s in STAGES]
    assert rests[0] == acts_cfg()["campfire"]["rest"] and rests == sorted(rests, reverse=True)


def test_act_boss_hp_follows_the_night_stage():
    base = mnemos_max_hp(3, 0) * acts_cfg()["wolf"]["boss_hp_mult"][0]
    for s in STAGES:
        run = _wolf(s["from"])
        assert run.fight.mnemos.max_hp == int(round(base * (1 + s["boss_hp"])))


def test_the_stalk_grows_too():
    early, late = _wolf(0, boss=False, rnd=2), _wolf(STAGES[-1]["from"], boss=False, rnd=2)
    assert late.fight.mnemos.max_hp > early.fight.mnemos.max_hp


def test_wolf_attacks_hit_harder_late_in_the_night():
    early, late = _wolf(0), _wolf(STAGES[-1]["from"])
    assert early.fight.mnemos.night_dmg_mult == 1.0
    assert late.fight.mnemos.night_dmg_mult == 1 + STAGES[-1]["boss_dmg"]
    for kind, cfg in _intents().items():          # every single-hit attack: never weaker, the big ones stronger
        if "damage" in cfg and cfg.get("hits", 1) == 1:
            assert make_intent(kind, late.fight)["damage"] >= make_intent(kind, early.fight)["damage"]


def _intents():
    from engine.mnemos import mnemos_cfg
    return mnemos_cfg()["intents"]


def test_old_modes_keep_the_plain_wolf():
    """The old path never sets night_dmg_mult: 1.0, so its seeds and golden hashes are unchanged."""
    run = Run("bastion", seed=0, opening_draft=False)
    assert run.fight.mnemos.night_dmg_mult == 1.0


def test_wolf_fight_log_records_the_night():
    """The experiment can control for how late each player met the Wolf (a new variable between players)."""
    run = _wolf(STAGES[2]["from"])
    st = run.public_state()["wolf"]
    assert st["night_stage"] == 2 and st["night_name"] == STAGES[2]["name"]
    assert st["night_hp_bonus"] == STAGES[2]["boss_hp"]
    run2, bot = make_act_run(seed=3, bot="healer")
    play_until(run2, bot, lambda r: any(f["enemy"] == "wolf" for f in r.fight_log) or r.over)
    wolf = [f for f in run2.fight_log if f["enemy"] == "wolf"]
    assert wolf and all({"night", "night_stage", "night_hp_bonus", "night_dmg_bonus"} <= set(f) for f in wolf)
    assert all(set(f) >= {"night_stage"} for f in run2.summary()["fights"])


def test_campfire_rest_heals_less_at_night():
    heals = []
    for s in STAGES:
        run = Run("bastion", seed=1, map=True)
        run.act = 1
        run.hp = 1
        run.night = s["from"]
        put_on(run, "campfire", row=12)
        c = run.public_state()["campfire"]
        assert c["rest_share"] == s["rest"] and c["night_name"] == s["name"]
        assert c["rest_heal"] == int(run.max_hp * s["rest"])
        run.step({"type": "campfire", "choice": "rest"})
        heals.append(run.hp - 1)
        assert heals[-1] == c["rest_heal"]          # the screen shows exactly what Red gets
    assert heals == sorted(heals, reverse=True) and heals[0] > heals[-1]


def test_public_night_names_the_wolf_and_fire_numbers():
    n = Run("bastion", seed=0, map=True).public_state()["night"]
    assert n["boss_hp_bonus"] == 0 and n["rest_share"] == STAGES[0]["rest"]
