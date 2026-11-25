"""Elites (A-019 Phase 1, A-021): three per act, about 1.6x a normal beast, one trait each; they pay a card AND a
keepsake. The Wolf's stalk node pays like an elite."""
import random

import pytest

from engine import statuses as st
from engine.beasts import BeastFighter, BeastPolicy, beast_defs, begin_beast_fight, pick_beast, pick_elite
from engine.combat import Fight
from engine.content import classes
from engine.mnemos import FixedPolicy
from engine.state import OwnedCard, PlayerFighter
from tests.act_helpers import make_act_run, play_until, put_on

TRAITS = ("frenzy", "hide", "venom_bite", "curse", "regen", "fury_on_break", "thorns", "toll")


def _elites():
    return {k: d for k, d in beast_defs().items() if d.get("elite")}


def test_three_elites_per_act_each_with_one_trait():
    el = _elites()
    for act in (1, 2, 3):
        assert len([d for d in el.values() if d["act"] == act and not d.get("act_only")]) == 3
        assert len([d for d in el.values() if d["act"] == act]) >= 5                # A-052: +2 per act
    for d in el.values():
        assert d["gimmick"]["op"] in TRAITS + ("frenzy", "hide", "regen", "thorns", "toll") and d["gimmick"]["text"]
        assert {i["cat"] for i in d["intents"]} <= {"attack", "defend", "debuff", "buff"}      # never a Pounce


def test_elites_are_about_one_and_a_half_times_a_beast():
    beasts = [d["hp"] for d in beast_defs().values() if not d.get("elite")]
    avg = sum(beasts) / len(beasts)
    act1 = [d["hp"] for d in _elites().values() if d["act"] == 1]
    assert 1.4 <= (sum(act1) / len(act1)) / avg <= 1.8
    for a in (2, 3):                               # later acts' elites are tougher still
        later = [d["hp"] for d in _elites().values() if d["act"] == a]
        assert min(later) >= min(act1)


def test_ordinary_beast_picks_never_give_an_elite_and_elite_picks_follow_the_act():
    rng = random.Random(0)
    assert all(not beast_defs()[pick_beast(rng)].get("elite") for _ in range(50))
    for act in (1, 2, 3):
        assert all(beast_defs()[pick_elite(rng, act)]["act"] == act for _ in range(20))


def _fight_vs(beast_id, deck=("flicker",) * 5, intents=None):
    d = beast_defs()[beast_id]
    fighter = BeastFighter(200, beast_id=beast_id, start_block=d["start_block"])
    pol = FixedPolicy(intents) if intents else BeastPolicy(random.Random(1), beast_id)
    player = PlayerFighter("bastion", 90, 90, [OwnedCard(c) for c in deck])
    f = Fight(player, fighter, pol, rng=random.Random(2))
    return f


def test_an_elite_is_labelled_elite_and_never_pounces():
    f = _fight_vs("grey_gander")
    f.start()
    assert f.mnemos.enemy == "elite" and f.mnemos.elite
    for _ in range(6):
        if f.over:
            break
        f.step({"type": "end_turn"})
    assert all(r["enemy"] == "elite" and r["intent_kind"] != "kairos" for r in f.turn_log)


def test_frenzy_adds_fury_each_enemy_turn_up_to_its_max():
    f = _fight_vs("grey_gander", intents=("ward",))
    f.start()
    g = f.mnemos.gimmick
    for _ in range(g["max"] + 2):
        f.step({"type": "end_turn"})
    assert st.get(f.mnemos, "might") == g["max"]


def test_thick_hide_gains_block_every_enemy_turn():
    f = _fight_vs("old_badger", intents=("strike",))
    f.start()
    f.step({"type": "end_turn"})
    assert f.mnemos.block >= beast_defs()["old_badger"]["gimmick"]["amount"]


def test_filthy_beaks_poison_only_when_a_hit_takes_hp():
    f = _fight_vs("crow_court", intents=("strike",))
    f.start()
    poisoned = lambda ev: [e for e in ev if e["type"] == "status" and e["status"] == "venom"]   # noqa: E731
    f.pop_events()
    f.player.block = 999
    f.step({"type": "end_turn"})
    assert not poisoned(f.pop_events())                       # all blocked: no Poison
    f.player.block = 0
    f.step({"type": "end_turn"})
    assert poisoned(f.pop_events())                           # (it ticks at once at her turn start, so read events)


def test_curse_starts_the_fight_with_a_debuff_on_red():
    f = _fight_vs("mire_toad")
    f.start()
    assert st.get(f.player, "sapped") == 2
    g = _fight_vs("hag_cat")
    g.start()
    assert st.get(g.player, "exposed") == 2


def test_regen_heals_the_elite_each_turn():
    f = _fight_vs("moth_queen", intents=("ward",))
    f.start()
    f.mnemos.hp = 150
    f.step({"type": "end_turn"})
    assert f.mnemos.hp == 150 + beast_defs()["moth_queen"]["gimmick"]["amount"]


def test_act_mode_scales_elites_by_act():
    hp1 = begin_beast_fight("stone_ram", 0, 4, 0, hp_scale=1.0)[0].max_hp
    hp2 = begin_beast_fight("stone_ram", 0, 4, 0, hp_scale=1.5)[0].max_hp
    assert hp2 == round(hp1 * 1.5)


@pytest.mark.parametrize("node_kind, source", [("elite", "elite"), ("wolf", "wolf")])
def test_elites_and_the_stalking_wolf_pay_a_card_then_a_keepsake(node_kind, source):
    for seed in range(40):
        run, bot = make_act_run(seed=seed, bot="healer", cls="hexweaver")
        extra = {"boss": False, "act": 1, "round": 2} if node_kind == "wolf" else {}
        put_on(run, node_kind, row=6, **extra)
        assert run.phase == "fight" and run.enemy_kind == ("elite" if node_kind == "elite" else "wolf")
        while run.phase == "fight":
            run.step(bot.act(run))
        if run.phase != "draft":
            continue                                  # lost (escape or end): try another seed
        assert run.public_state()["draft_source"] == source
        run.step(run.legal_actions()[1])              # take the first card
        assert run.phase == "relic" and len(run.offers) == 1
        assert run.public_state()["relic_source"] == source
        before = len(run.relics)
        run.step({"type": "relic", "pick": 0})
        assert len(run.relics) == before + 1 and run.phase == "path"
        log = run.fight_log[-1]
        assert log["enemy"] == ("elite" if node_kind == "elite" else "wolf") and log["result"] == "win"
        return
    pytest.fail("never won the fight")


def test_losing_an_elite_is_an_escape_not_the_end():
    run, bot = make_act_run(seed=1, bot="greedy")
    run.hp = 1
    put_on(run, "elite", row=6)
    while run.phase == "fight":
        run.step({"type": "end_turn"})
    assert run.phase == "path" and run.hp == -(-run.max_hp // 4)            # 25% of max HP, rounded up
    assert run.fight_log[-1]["result"] == "loss" and run.path_log[-1]["result"] == "loss"


def test_bastion_starting_hp_is_untouched_by_elites():
    assert classes()["bastion"].hp == 90
