"""Kairos: Mnemos predicts the player's turn category and commits to a counter."""
import random

from engine import statuses as st
from engine.combat import Fight
from engine.content import mnemos_cfg
from engine.memory import Memory
from engine.mnemos import ScriptedPolicy
from tests.conftest import make_fight, play


def counter(cat):
    """The Pounce counter numbers come from engine/data/mnemos.json (the GDD 6.3 table), not hardcoded."""
    return mnemos_cfg()["kairos"]["counters"][cat]


CAP = mnemos_cfg()["kairos"].get("max_damage", 10**9)   # one Pounce deals at most this
X = mnemos_cfg()["kairos"].get("hit_mult", 1)     # a landed Pounce is a critical hit (no Fury in these fights)


def test_kairos_intent_hides_its_prediction():
    f = make_fight(["flicker"], intents=[("kairos", "attack")])
    pub = f.public_state()["mnemos"]["intent"]
    assert pub["kind"] == "kairos" and pub["text"] == "?"
    assert "prediction" not in pub


def test_turnabout_reflects_damage_when_attack_predicted():
    f = make_fight(["sharp_recall", "flicker"], intents=[("kairos", "attack"), "gather"])
    play(f, "sharp_recall")     # 12
    play(f, "flicker")          # 6  -> dealt 18 -> reflect int(18 * reflect), at least min_damage
    f.end_turn()
    c = counter("attack")
    assert f.player.hp == f.player.max_hp - X * max(c["min_damage"], int(18 * c["reflect"]))
    assert f.kairos_hits == 1


def test_turnabout_minimum_damage():
    f = make_fight(["flicker"], intents=[("kairos", "attack"), "gather"])
    play(f, "flicker")
    f.end_turn()
    assert f.player.hp == f.player.max_hp - X * counter("attack")["min_damage"]   # flicker deals less than the minimum


# draw pile (A-015): the decks below hold a Flicker too: a one-card hand is "forced" and a Pounce on it is no real read
def test_shatter_breaks_block_when_defend_predicted():
    f = make_fight(["rampart", "flicker"], intents=[("kairos", "defend"), "gather"])
    play(f, "rampart")          # 12 Block, all removed first
    f.end_turn()
    assert f.player.hp == f.player.max_hp - X * counter("defend")["damage"]


def test_unmend_punishes_healing():
    f = make_fight(["mend"], intents=[("kairos", "heal"), "gather"], hp=67)
    play(f, "mend")             # +8 -> 75 (A-043: was +9 -> 76)
    f.end_turn()
    c = counter("heal")
    assert f.player.hp == 75 - min(CAP, X * (c["damage"] + c["per_heal"] * 8))   # A-043: heal 8


def test_unweave_strips_mnemos_statuses():
    f = make_fight(["weak_point"], intents=[("kairos", "setup"), "gather"])
    play(f, "weak_point")
    st.add(f.mnemos, "venom", 3)
    f.end_turn()
    assert not st.has(f.mnemos, "exposed")
    assert f.mnemos.statuses.get("venom") == 1        # halved (3 -> 1), not erased
    assert f.player.hp == f.player.max_hp - X * counter("setup")["damage"]


def test_miss_staggers_mnemos_for_one_player_turn():
    f = make_fight(["flicker"], intents=[("kairos", "defend"), "gather", "gather"])
    play(f, "flicker")          # attack turn, prediction was defend -> miss
    f.end_turn()
    assert f.player.hp == f.player.max_hp and f.kairos_misses == 1
    play(f, "flicker")
    assert f.mnemos.hp == 100 - 6 - 9   # staggered: +50%
    f.end_turn()
    play(f, "flicker")
    assert f.mnemos.hp == 100 - 6 - 9 - 6


def test_empty_turn_is_read_as_defend():
    f = make_fight(["flicker"], intents=[("kairos", "defend"), "gather"])
    f.end_turn()
    assert f.kairos_hits == 1 and f.player.hp == f.player.max_hp - X * counter("defend")["damage"]


def test_scripted_kairos_never_before_turn_three():
    mem = Memory()
    for _ in range(10):
        mem.record({"intent_cat": "kairos", "hp_band": "high", "category": "defend"})
    f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=500, policy=ScriptedPolicy(random.Random(1)), memory=mem)
    f.start()
    assert f.mnemos.intent["kind"] != "kairos"
    f.end_turn()
    assert f.mnemos.intent["kind"] != "kairos"
    f.end_turn()
    assert f.mnemos.intent["kind"] == "kairos"
    assert f.mnemos.intent["prediction"] == "defend"


def test_scripted_kairos_respects_cooldown():
    mem = Memory()
    for _ in range(10):
        mem.record({"intent_cat": "kairos", "hp_band": "high", "category": "defend"})
    f = Fight.quick("bastion", ["rampart"], mnemos_hp=500, policy=ScriptedPolicy(random.Random(1)), memory=mem)
    f.start()
    kinds = []
    for _ in range(9):
        if f.over:
            break
        kinds.append(f.mnemos.intent["kind"])
        f.end_turn()
    turns = [i + 1 for i, k in enumerate(kinds) if k == "kairos"]
    assert turns and turns[0] == 3
    assert all(b - a >= 3 for a, b in zip(turns, turns[1:]))


def test_scripted_kairos_needs_confidence():
    mem = Memory()
    for cat in ["attack", "defend", "heal", "setup"] * 3:   # 25% each -> not confident
        mem.record({"intent_cat": "kairos", "hp_band": "high", "category": cat})
    f = Fight.quick("bastion", ["flicker", "hold_fast"], mnemos_hp=500,
                    policy=ScriptedPolicy(random.Random(3)), memory=mem)
    f.start()
    for _ in range(3):
        assert f.mnemos.intent["kind"] != "kairos"
        f.play(0); f.play(1)     # attack + defend tie -> attack; keeps memory mixed
        f.end_turn()


def test_obscure_hook_halves_confidence():
    mem = Memory()
    for _ in range(10):
        mem.record({"intent_cat": "kairos", "hp_band": "high", "category": "defend"})
    f = Fight.quick("bastion", ["hold_fast"], mnemos_hp=500, policy=ScriptedPolicy(random.Random(1)), memory=mem)
    f.start()
    f.end_turn()
    mem.scale_next(0.5)          # what Obscure does
    f.end_turn()                 # turn 3: confidence ~1.0 * 0.5 < 0.55 -> no Kairos
    assert f.mnemos.intent["kind"] != "kairos"


# --- CP4: a landed Pounce is a critical hit ------------------------------------------------
def test_landed_pounce_is_a_critical_hit():
    assert X == 2
    f = make_fight(["rampart", "flicker"], intents=[("kairos", "defend"), "gather"])
    play(f, "rampart")
    f.end_turn()
    assert f.player.hp == f.player.max_hp - 2 * counter("defend")["damage"]


def test_critical_hit_doubles_after_fury():
    """Fury is added first, then the whole hit is doubled: (counter + 3) x 2."""
    f = make_fight(["rampart", "flicker"], intents=[("kairos", "defend"), "gather"])
    st.add(f.mnemos, "might", 3)
    play(f, "rampart")
    f.end_turn()
    assert f.player.hp == f.player.max_hp - 2 * (counter("defend")["damage"] + 3)


def test_missed_pounce_is_not_doubled_and_still_staggers():
    f = make_fight(["flicker"], intents=[("kairos", "defend"), "gather"])
    play(f, "flicker")          # attack turn: the defend read misses
    f.end_turn()
    assert f.player.hp == f.player.max_hp and f.kairos_misses == 1 and st.has(f.mnemos, "staggered")


def test_pounce_damage_is_capped():
    """Fury + Torn + x2 could reach 100 (a one-shot); one Pounce deals at most kairos.max_damage."""
    f = make_fight(["rampart", "flicker"], intents=[("kairos", "defend"), "gather"], hp=76)
    st.add(f.mnemos, "might", 10)
    st.add(f.player, "exposed", 2)
    play(f, "rampart")
    f.end_turn()
    assert CAP == 30 and f.player.hp == 76 - CAP
