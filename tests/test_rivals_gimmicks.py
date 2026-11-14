"""The three rival archetypes: each one's gimmick, and the rules that make them rivals (no Pounce, no phase 2)."""
import random

from engine import statuses as st
from engine.rivals import RivalPolicy, archetypes, rival_max_hp
from rivals_helpers import rival_fight


# --- the Bridge Toll-Keeper: steals 3 Block per hit ------------------------------------------------------------
def test_toll_steals_three_block_per_hit_and_keeps_it():
    f = rival_fight("toll_keeper", ["twin"])           # Twin Snares: 2 hits
    d = f.intent_hit_damage()
    f.player.block = 30
    f.end_turn()
    # each hit: steal 3 (he keeps it), then the hit is absorbed by what is left
    dmg = [e for e in f.events if e["type"] == "damage"]
    assert [e["blocked"] for e in dmg] == [d, d] and f.player.hp == 90      # (Block then resets for the new turn)
    assert f.mnemos.block == 6
    assert f.player.hp == 90
    assert [e["amount"] for e in f.events if e["type"] == "toll"] == [3, 3]


def test_toll_cannot_steal_more_block_than_you_have():
    f = rival_fight("toll_keeper", ["snap"])
    d = f.intent_hit_damage()
    f.player.block = 2
    f.end_turn()
    assert f.mnemos.block == 2 and f.player.block == 0
    assert f.player.hp == 90 - d                        # nothing left to absorb the hit


def test_toll_does_nothing_without_block():
    f = rival_fight("toll_keeper", ["snap"])
    f.player.block = 0
    f.end_turn()
    assert f.mnemos.block == 0 and not [e for e in f.events if e["type"] == "toll"]


# --- the Hedge-Witch: Poison, and an Antidote when she is Torn ------------------------------------------------------
def test_witch_chooses_antidote_when_torn_and_cleanses_poison_and_torn():
    def setup(r):
        st.add(r, "exposed", 2)
        st.add(r, "venom", 3)
    f = rival_fight("hedge_witch", setup=setup, policy=RivalPolicy(random.Random(1), "hedge_witch"))
    assert f.mnemos.intent["kind"] == "antidote"
    f.end_turn()
    assert not st.has(f.mnemos, "venom") and not st.has(f.mnemos, "exposed")
    assert any(e["type"] == "cleanse" for e in f.events)


def test_witch_never_chooses_antidote_when_not_torn():
    for seed in range(300):
        f = rival_fight("hedge_witch", policy=RivalPolicy(random.Random(seed), "hedge_witch"))
        assert f.mnemos.intent["kind"] != "antidote"


def test_witch_does_not_cleanse_twice_in_a_row():
    def setup(r):
        st.add(r, "exposed", 2)
    f = rival_fight("hedge_witch", setup=setup, policy=RivalPolicy(random.Random(1), "hedge_witch"))
    assert f.mnemos.intent["kind"] == "antidote"
    f.mnemos.intent_history = ["antidote"]
    st.add(f.mnemos, "exposed", 2)
    for seed in range(50):
        pick = RivalPolicy(random.Random(seed), "hedge_witch").choose_intent(f)
        assert pick["kind"] != "antidote"


def test_witch_poisons_the_player():
    f = rival_fight("hedge_witch", ["brew"])
    amount = next(s for s in archetypes()["hedge_witch"]["intents"] if s["kind"] == "brew")["apply"]["venom"]
    f.end_turn()
    assert [e["amount"] for e in f.events if e["type"] == "status"] == [amount]   # (it has ticked once since)
    assert f.player.hp == 90 - amount


# --- the Gamekeeper: starts with Block, grows Fury when it breaks -----------------------------------------------------
def test_gamekeeper_starts_with_block():
    f = rival_fight("gamekeeper", ["brace"])
    assert f.mnemos.block == archetypes()["gamekeeper"]["start_block"] > 0


def test_gamekeeper_gains_fury_when_his_block_breaks():
    f = rival_fight("gamekeeper", ["axe"])
    slot = f.player.slots[0]
    f._player_attack(f.mnemos.block + 2, slot)          # breaks all his Block
    assert f.mnemos.block == 0 and st.get(f.mnemos, "might") == 1
    assert any(e["type"] == "rival_fury" for e in f.events)
    f._player_attack(12, slot)                          # Block was already gone: nothing new breaks
    assert st.get(f.mnemos, "might") == 1


def test_gamekeeper_no_fury_when_block_holds():
    f = rival_fight("gamekeeper", ["axe"])
    start = f.mnemos.block
    f._player_attack(5, f.player.slots[0])
    assert f.mnemos.block == start - 5 and st.get(f.mnemos, "might") == 0


def test_gamekeeper_fury_is_capped():
    f = rival_fight("gamekeeper", ["axe"])
    for _ in range(6):
        f.mnemos.block = 4
        f._player_attack(8, f.player.slots[0])
    assert st.get(f.mnemos, "might") == archetypes()["gamekeeper"]["gimmick"]["max"] == 3


def test_fury_makes_his_attacks_hit_harder():
    f = rival_fight("gamekeeper", ["axe"])
    base = f.intent_hit_damage()
    f._player_attack(12, f.player.slots[0])
    assert f.intent_hit_damage() == base + 1


# --- what every rival shares ------------------------------------------------------------------------------------------
def test_rivals_never_pounce_and_have_no_second_phase():
    for arch in archetypes():
        for seed in range(100):
            f = rival_fight(arch, policy=RivalPolicy(random.Random(seed), arch))
            assert f.mnemos.intent["kind"] != "kairos" and f.mnemos.intent["cat"] != "kairos"
        f = rival_fight(arch)
        f.mnemos.hp = 1                                  # far below any phase threshold
        f._after_mnemos_hp_loss()
        assert f.mnemos.phase == 1 and not st.has(f.mnemos, "might") and f.kairos_attempts == 0


def test_rival_turns_are_labelled_and_never_predicted():
    f = rival_fight("toll_keeper", ["snap"])
    f.end_turn()
    rec = f.turn_log[0]
    assert rec["enemy"] == "rival" and rec["prediction"] is None and f.eye_confidence == 0.0


def test_hp_scales_with_round_and_tier_like_the_wolf():
    base = rival_max_hp("toll_keeper", 1, 0)
    assert rival_max_hp("toll_keeper", 5, 0) > base
    assert rival_max_hp("toll_keeper", 1, 1) > base
    assert rival_max_hp("toll_keeper", 1, 0, ascendant=True) == round(base * 1.1)


def test_attack_damage_scales_with_round_and_tier():
    low = rival_fight("toll_keeper", ["snap"], round_no=1, tier=0).intent_hit_damage()
    high = rival_fight("toll_keeper", ["snap"], round_no=7, tier=1).intent_hit_damage()
    assert high > low


def test_every_intent_has_the_fields_the_engine_reads():
    for arch, a in archetypes().items():
        for s in a["intents"]:
            f = rival_fight(arch, [s["kind"]])
            it = f.mnemos.intent
            assert it["kind"] == s["kind"] and it["cat"] == s["cat"]
            assert f.public_intent()["text"]
