"""CP4 anti-stall rule: Ward (Bristle) gives less Block for each Ward in a row right before it (14 -> 7 -> 3)."""
from engine.content import mnemos_cfg
from engine.mnemos import make_intent
from tests.conftest import make_fight

BASE = mnemos_cfg()["intents"]["ward"]["block"]
MULT = mnemos_cfg()["intents"]["ward"]["repeat_mult"]


def test_first_ward_is_full_block():
    f = make_fight(["flicker"], intents=["ward", "gather"])
    assert f.mnemos.intent["block"] == BASE == 14


def test_repeated_wards_shrink_and_the_intent_shows_it():
    f = make_fight(["flicker"], intents=["ward", "ward", "ward", "gather"])
    seen = []
    for _ in range(3):
        seen.append(f.mnemos.intent["block"])
        f.end_turn()
    assert seen == [14, int(14 * MULT), int(14 * MULT ** 2)] == [14, 7, 3]


def test_block_actually_gained_matches_the_shown_intent():
    f = make_fight(["flicker"], intents=["ward", "ward", "gather"])
    f.end_turn()                     # first Ward resolves: +14
    f.end_turn()                     # second Ward resolves: +7 (block resets at Mnemos's turn start)
    assert f.mnemos.block == int(14 * MULT)


def test_any_other_intent_resets_the_penalty():
    f = make_fight(["flicker"], intents=["ward", "gather", "ward", "gather"])
    seen = []
    for _ in range(3):
        seen.append(f.mnemos.intent.get("block"))
        f.end_turn()
    assert seen[0] == 14 and seen[2] == 14


def test_only_ward_has_the_penalty():
    f = make_fight(["flicker"], intents=["guarded", "guarded", "gather"])
    first = f.mnemos.intent["block"]
    f.end_turn()
    assert f.mnemos.intent["block"] == first


def test_foul_bite_poison_fades_on_repeat():
    f = make_fight(["flicker"], intents=["blight", "blight", "blight", "gather"], mnemos_hp=500)
    seen = []
    for _ in range(3):
        seen.append(f.mnemos.intent["apply"]["venom"])
        f.end_turn()
    assert seen == [4, 2, 1]


def test_scripted_wolf_gambles_only_when_80_percent_sure():
    import random
    from engine.combat import Fight
    from engine.memory import Memory
    from engine.mnemos import ScriptedPolicy
    assert mnemos_cfg()["kairos"]["confidence_threshold"] == 0.80
    for share, expect in ((7, False), (9, True)):          # 70% sure: no Pounce; 90% sure: Pounce
        mem = Memory()
        for i in range(10):
            mem.record({"intent_cat": "kairos", "hp_band": "high", "category": "defend" if i < share else "attack"})
        f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=500, policy=ScriptedPolicy(random.Random(1)), memory=mem)
        f.start(); f.end_turn(); f.end_turn()               # turn 3: Pounce allowed
        assert (f.mnemos.intent["kind"] == "kairos") is expect, share
