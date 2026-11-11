"""Friendly folk and rapport (design/NPCS.md): the Clearing, visits, gifts, perks and signature helps."""
import random

import pytest

from engine import statuses as st
from engine.combat import Fight
from engine.mnemos import FixedPolicy
from engine.npcs import Folk, npc_defs, npcs_cfg
from engine.run import Run
from sim.bots import BOTS

NPCS = sorted(npc_defs())
N = npc_defs()        # numbers come from engine/data/npcs.json (decision A-009 tuned them)


# ---------------------------------------------------------------- helpers
def run_to_path(seed_from=0, npcs=True, cls="bastion", want=None):
    """A run (greedy bot at tier 0) advanced to its first path choice. `want`: an NPC that must be present."""
    for seed in range(seed_from, seed_from + 300):
        run = Run(cls, tier=0, seed=seed, npcs=npcs)
        bot = BOTS["greedy"](random.Random(seed))
        while run.phase == "fight":
            run.step(bot.act(run))
        if run.phase == "path" and (want is None or want in run.clearing):
            run.pop_events()
            return run
    raise AssertionError("no suitable seed found")


def fight_to_next_choice(run, seed=0):
    bot = BOTS["greedy"](random.Random(seed))
    while run.phase == "fight":
        run.step(bot.act(run))
    return run


def visit(run, npc, gift=False):
    run.step({"type": "path", "choice": "clearing"})
    run.step({"type": "visit", "npc": npc, "gift": gift})


def quick_fight(helps, intents=("gather",), cls="bastion", **kw):
    f = Fight.quick(cls, policy=FixedPolicy(list(intents)), mnemos_hp=kw.pop("mnemos_hp", 500), **kw)
    f.helps = dict(helps)
    f.start()
    return f


def help_action(npc):
    return {"type": "help", "npc": npc}


# ---------------------------------------------------------------- data
def test_data_is_complete():
    cfg = npcs_cfg()
    assert len(NPCS) == 4
    for nid, d in npc_defs().items():
        assert len(d["lines"]["rapport"]) == cfg["max_rapport"]
        assert d["gift"]["op"] in ("hp", "max_hp", "next_draft")
        assert d["help"]["op"] in ("lantern", "salve", "caw", "ally_strike")
        for key in ("name", "title", "notice"):
            assert d[key]
        for part in ("gift", "perk", "help"):
            assert d[part]["text"]


# ---------------------------------------------------------------- off by default
def test_npcs_off_changes_nothing():
    run = run_to_path(npcs=False)
    assert run.folk is None and run.clearing == []
    assert all(a["choice"] != "clearing" for a in run.legal_actions())
    assert "folk" not in run.summary() and "folk" not in run.public_state()


def test_ignoring_the_clearing_leaves_the_run_identical():
    """The folk have their own random stream: a run that never visits plays out exactly like one without them."""
    class Loner(BOTS["greedy"]):
        clearing_rate = 0            # never visits, and never rolls the dice for it

    logs = []
    for npcs in (False, True):
        run = Run("hexweaver", tier=0, seed=11, npcs=npcs)
        bot = Loner(random.Random(5))
        while not run.over:
            run.step(bot.act(run))
        fights = [{k: v for k, v in f.items() if k != "helps_used"} for f in run.fight_log]
        logs.append((fights, [p["choice"] for p in run.path_log], run.draft_log))
    assert logs[0] == logs[1]


# ---------------------------------------------------------------- the Clearing
def test_clearing_is_seeded_and_small():
    a, b = run_to_path(seed_from=3), run_to_path(seed_from=3)
    assert a.clearing == b.clearing and 1 <= len(a.clearing) <= npcs_cfg()["clearing_size"]
    assert {"type": "path", "choice": "clearing"} in a.legal_actions()
    shown = a.public_state()["clearing"]["folk"]
    assert [n["id"] for n in shown] == a.clearing and all(n["rapport"] == 0 for n in shown)


def test_everyone_can_appear_from_the_first_clearing():
    """A-009: the apprentice no longer waits for a Forge visit (bots met him in only 2% of runs)."""
    seen = set()
    for seed in range(40):
        class R:               # the smallest "run" the draw needs
            path_log = []
        seen |= set(Folk(seed).draw_clearing(R))
    assert seen == set(NPCS)


def test_friends_come_back_first():
    run = run_to_path()
    friend = run.clearing[0]
    visit(run, friend)
    fight_to_next_choice(run)
    if run.phase == "path":
        assert run.clearing[0] == friend


# ---------------------------------------------------------------- visits and gifts
def test_visit_costs_the_path_choice_and_gives_rapport():
    run = run_to_path()
    npc = run.clearing[0]
    round_before, deck_before = run.round, [c.card_id for c in run.deck]
    visit(run, npc)
    assert run.folk.level(npc) == 1
    assert run.phase == "fight" and run.round == round_before + 1        # straight to the next fight
    assert [c.card_id for c in run.deck] == deck_before                  # no Draft happened
    entry = run.path_log[-1]
    assert entry["choice"] == "clearing" and entry["npc"] == npc and entry["rapport"] == 1
    assert run.folk.log[-1]["event"] == "visit"
    assert run.summary()["folk"]["rapport"] == {npc: 1}


@pytest.mark.parametrize("npc", ["lamplighter", "apprentice"])
def test_hp_gift_costs_hp_and_gives_two_rapport(npc):
    run = run_to_path()
    run.folk.present = run.clearing = [npc]
    run.hp = 50
    cost = npc_defs()[npc]["gift"]["amount"]
    visit(run, npc, gift=True)
    assert run.folk.level(npc) == 2
    assert run.fight.player.hp == 50 - cost


def test_hp_gift_can_never_kill():
    run = run_to_path()
    run.folk.present = run.clearing = ["lamplighter"]
    run.hp = npc_defs()["lamplighter"]["gift"]["amount"]
    run.step({"type": "path", "choice": "clearing"})
    assert run.legal_actions() == [{"type": "visit", "npc": "lamplighter", "gift": False}]


def test_crow_gift_costs_max_hp():
    run = run_to_path()
    run.folk.present = run.clearing = ["crow"]
    before = run.max_hp
    visit(run, "crow", gift=True)
    assert run.max_hp == before - N['crow']['gift']['amount'] and run.hp <= run.max_hp and run.folk.level("crow") == 2


def test_beekeeper_feeds_you_and_her_gift_shrinks_the_next_draft():
    run = run_to_path()
    run.folk.present = run.clearing = ["beekeeper"]
    run.hp = 30
    visit(run, "beekeeper", gift=True)
    assert run.fight.player.hp == 30 + N['beekeeper']['visit_heal'] and run.next_draft_size == 2
    assert run.folk.sanctum_bonus() == N['beekeeper']['perk']['amount']


def test_beekeeper_jar_adds_to_the_sanctum():
    run = run_to_path()
    run.folk.rapport["beekeeper"] = 1
    run.hp = 10
    run.step({"type": "path", "choice": "sanctum"})
    assert run.path_log[-1]["healed"] == int(run.max_hp * 0.30) + N["beekeeper"]["perk"]["amount"]


def test_rapport_caps_at_three_and_no_wasted_gift():
    run = run_to_path()
    run.folk.rapport["lamplighter"] = 2
    run.folk.present = run.clearing = ["lamplighter"]
    assert not run.folk.can_gift("lamplighter", run)        # the visit alone reaches 3
    visit(run, "lamplighter")
    assert run.folk.level("lamplighter") == 3


def test_apprentice_sharpens_one_card_on_first_rapport():
    run = run_to_path()
    run.folk.present = run.clearing = ["apprentice"]
    assert not any(c.upgraded for c in run.deck)
    visit(run, "apprentice")
    assert sum(c.upgraded for c in run.deck) == 1
    assert run.folk.log[-1]["sharpened"] in [c.card_id for c in run.deck if c.upgraded]


def test_illegal_visits_are_rejected():
    run = run_to_path()
    absent = next(n for n in NPCS if n not in run.clearing)
    run.step({"type": "path", "choice": "clearing"})
    with pytest.raises(ValueError):
        run.step({"type": "visit", "npc": absent, "gift": False})


# ---------------------------------------------------------------- the ladder: once per run, then once per fight
def test_help_ladder():
    folk = Folk(0)
    folk.rapport = {"crow": 1}
    assert folk.fight_helps() == {}
    folk.rapport = {"crow": 2}
    assert folk.fight_helps() == {"crow": 1}
    folk.record_help("crow", round_no=2, turn=3)
    assert folk.fight_helps() == {}                          # rapport 2: once per RUN
    folk.rapport = {"crow": 3}
    assert folk.fight_helps() == {"crow": 1}                 # rapport 3: once per FIGHT, every fight


def test_help_used_in_a_run_is_logged_and_spent():
    run = run_to_path()
    run.folk.present = run.clearing = ["apprentice"]
    run.hp = run.max_hp
    visit(run, "apprentice", gift=True)                      # rapport 2
    assert run.fight.helps == {"apprentice": 1}
    hp = run.fight.mnemos.hp
    run.step(help_action("apprentice"))
    assert run.fight.mnemos.hp == hp - N['apprentice']['help']['amount'] and help_action("apprentice") not in run.legal_actions()
    fight_to_next_choice(run)
    assert run.fight_log[-1]["helps_used"] == ["apprentice"]
    assert run.folk.log[-1]["event"] == "help" and run.folk.fight_helps() == {}


# ---------------------------------------------------------------- signature helps
def test_help_is_free_and_never_changes_the_turn_category():
    f = quick_fight({"apprentice": 1})
    energy = f.player.energy
    f.step(help_action("apprentice"))
    assert f.player.energy == energy
    f.step({"type": "end_turn"})
    rec = f.turn_log[-1]
    assert rec["category"] == "defend" and rec["cards"] == [] and rec["helps"] == ["apprentice"]
    assert rec["damage_dealt"] == 0                          # the apprentice's hit is not Red's damage


def test_ally_strike_is_absorbed_by_block_and_can_win():
    f = quick_fight({"apprentice": 1}, intents=("ward",))
    f.step({"type": "end_turn"})                             # the Wolf Bristles: 14 Block
    hp = f.mnemos.hp
    f.helps["apprentice"] = 1
    f.step(help_action("apprentice"))
    strike = N['apprentice']['help']['amount']
    assert f.mnemos.block == max(0, 14 - strike) and f.mnemos.hp == hp - max(0, strike - 14)
    g = quick_fight({"apprentice": 1}, mnemos_hp=5)
    g.step(help_action("apprentice"))
    assert g.over and g.result == "win"


def test_salve_only_with_poison_and_removes_all_of_it():
    f = quick_fight({"beekeeper": 1}, intents=("blight",))
    assert help_action("beekeeper") not in f.legal_actions()
    f.step({"type": "end_turn"})                             # Foul Bite lands: Poison
    assert st.has(f.player, "venom")
    f.step(help_action("beekeeper"))
    assert not st.has(f.player, "venom")
    assert f.helps["beekeeper"] == 0 and not f.can_help("beekeeper")


def test_lantern_uses_the_obscure_hook_once():
    f = quick_fight({"lamplighter": 2})
    f.step(help_action("lamplighter"))
    assert f.memory.peek_scale() == 0.5
    assert not f.can_help("lamplighter")                     # already dazzled: no stacking
    f.step({"type": "end_turn"})
    assert f.memory.peek_scale() == 1.0                      # used up by the Wolf's next choice


def test_lantern_masks_the_neural_pounce():
    from ai.gym_env import A_KAIROS, MnemosEnv
    env = MnemosEnv(tier=0, opponents=["greedy"], classes=["bastion"])
    for seed in range(50):
        env.reset(seed=seed)
        for _ in range(5):
            if env.action_masks()[A_KAIROS]:
                break
            env.step(0)
        if not env.fight.over and env.action_masks()[A_KAIROS]:
            break
    f = env.fight
    f.awaiting_intent = False                                # (pretend it is Red's turn to use the help)
    f.helps = {"lamplighter": 1}
    f.use_help("lamplighter")
    f.awaiting_intent = True
    assert not env.action_masks()[A_KAIROS]


def test_caw_only_on_a_pounce_and_reveals_the_prediction():
    f = quick_fight({"crow": 1}, intents=("strike", ("kairos", "defend")))
    assert not f.can_help("crow")                            # the Wolf is not crouched
    f.step({"type": "end_turn"})
    assert f.mnemos.intent["kind"] == "kairos" and "prediction" not in f.public_intent()
    f.step(help_action("crow"))
    assert f.public_intent()["prediction"] == "defend"
    assert not f.can_help("crow")


def test_public_state_lists_helps():
    f = quick_fight({"beekeeper": 1, "apprentice": 1})
    helps = {h["npc"]: h for h in f.public_state()["helps"]}
    assert helps["apprentice"]["usable"] and not helps["beekeeper"]["usable"]
    assert helps["beekeeper"]["name"] == "Honey Salve"


# ---------------------------------------------------------------- measured lines
def test_wolf_notices_only_after_two_different_fights():
    folk = Folk(0)
    folk.record_help("beekeeper", 2, 3)
    folk.record_help("beekeeper", 2, 5)
    assert folk.notices() == []
    folk.record_help("beekeeper", 4, 1)
    assert folk.notices() == [{"id": "npc_beekeeper", "text": npc_defs()["beekeeper"]["notice"], "n": 2}]


def test_tells_come_from_the_run_log():
    run = run_to_path()
    run.folk.rapport = {"lamplighter": 1, "crow": 1}
    run.step({"type": "path", "choice": "sanctum"})          # next fight starts: intel is measured
    tells = {t["npc"]: t for t in run.last_intel["tells"]}
    last = run.fight_log[-1]
    if last["prediction_accuracy"] is not None and "accuracy" in tells["lamplighter"]:
        assert tells["lamplighter"]["accuracy"] == round(last["prediction_accuracy"], 3)
        assert str(round(100 * last["prediction_accuracy"])) in tells["lamplighter"]["text"]
    crow = tells["crow"]
    if "habit" in crow:
        m = run.intel.last_measured[crow["habit"]]
        assert crow["n"] == m["n"] and crow["rate"] == round(m["rate"], 3)
        assert crow["habit"] not in run.intel.unlocked
    assert run.last_intel["notices"] == []
