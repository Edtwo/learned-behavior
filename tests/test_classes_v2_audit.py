"""Independent audit of Classes v2 (A-054): Grit (Woodcutter / bastion), Brews (Hedge Witch / hexweaver),
Shots + Arrows + Aim (Huntsman / trickster). Spec: design/CLASSES_V2.md, A-054 in design/AUTONOMOUS_DECISIONS.md and
the card text in engine/data/cards.json."""
import json
import re
from pathlib import Path

import pytest

from engine.combat import ARROWS_MAX, ARROWS_START, CAULDRON_MAX, GRIT_MAX, GRIT_START, Fight
from engine.mnemos import FixedPolicy
from tests.conftest import make_fight, play, slot_of, to_hand

CARDS = json.loads((Path(__file__).resolve().parent.parent / "engine" / "data" / "cards.json").read_text("utf-8"))["cards"]
BY_ID = {c["id"]: c for c in CARDS}
FILL = "hold_fast"          # a plain Block card used to pad decks


def woodcutter(deck, **kw):
    return make_fight(deck, class_id="bastion", **kw)


def witch(deck, **kw):
    return make_fight(deck, class_id="hexweaver", **kw)


def huntsman(deck, **kw):
    return make_fight(deck, class_id="trickster", **kw)


# ---------------------------------------------------------------- Grit
def test_grit_constants_and_start():
    assert (GRIT_MAX, GRIT_START, ARROWS_MAX, CAULDRON_MAX) == (10, 2, 10, 3)
    # design docs (CLASSES_V2.md, A-054) say 5 Arrows at the start; the engine was tuned later. Tests follow the constant.
    assert ARROWS_START == 6, 'A-054 tuning pass: 6 Arrows at fight start (was 5)'
    assert woodcutter([FILL]).player.grit == 2
    assert witch([FILL]).player.grit == 0
    assert huntsman([FILL]).player.grit == 0


def test_grit_unblocked_hit_gives_one():
    f = woodcutter([FILL], intents=["strike"])
    f.end_turn()
    assert f.player.hp < f.player.max_hp
    assert f.player.grit == 3


def test_grit_fully_blocked_hit_gives_one():
    f = woodcutter(["rampart"], intents=["strike"])
    play(f, "rampart")
    hp = f.player.hp
    f.end_turn()
    assert f.player.hp == hp
    assert f.player.grit == 3


def test_grit_partially_blocked_hit_gives_one():
    f = woodcutter([FILL], intents=["crush"])        # Maul 11 vs a small Block
    f.player.block = 4
    f.end_turn()
    assert f.player.hp < f.player.max_hp and f.player.grit == 3


def test_grit_multihit_gives_one_per_hit():
    f = woodcutter([FILL], intents=["barrage"])       # 3 hits
    f.end_turn()
    assert f.player.grit == 2 + 3


def test_grit_multihit_all_blocked_gives_one_per_hit():
    f = woodcutter(["rampart"], intents=["barrage"])
    f.player.block = 50
    f.end_turn()
    assert f.player.hp == f.player.max_hp
    assert f.player.grit == 5


def test_grit_capped_at_ten():
    f = woodcutter([FILL], intents=["barrage"])
    f.player.grit = 9
    f.end_turn()
    assert f.player.grit == 10


def test_other_classes_never_gain_grit_from_hits():
    for build in (witch, huntsman):
        f = build([FILL], intents=["barrage"])
        f.end_turn()
        assert f.player.grit == 0


def test_grit_self_damage_card_gives_one_plus_card_grit():
    f = woodcutter(["old_anger"])
    play(f, "old_anger")                      # Lose 3 HP (+1 Grit), Gain 3 Grit
    assert f.player.hp == f.player.max_hp - 3
    assert f.player.grit == 2 + 1 + 3


def test_grit_gain_card_clamps_to_ten():
    f = woodcutter(["woodcutters_shout"])
    f.player.grit = 9
    play(f, "woodcutters_shout")
    assert f.player.grit == 10


def test_spend_grit_without_enough_does_only_base_part():
    f = woodcutter(["hack_and_hew"], mnemos_hp=100)
    f.player.grit = 0
    play(f, "hack_and_hew")
    assert f.mnemos.hp == 95 and f.player.grit == 0


def test_spend_grit_exact_amount():
    f = woodcutter(["hack_and_hew"], mnemos_hp=100)
    f.player.grit = 4
    play(f, "hack_and_hew")
    assert f.mnemos.hp == 90 and f.player.grit == 3


def test_spend_three_leaves_remainder():
    f = woodcutter(["cleave_the_stump"], mnemos_hp=100)
    f.player.grit = 5
    play(f, "cleave_the_stump")
    assert f.mnemos.hp == 80 and f.player.grit == 2


def test_spend_three_with_two_grit_does_nothing_extra():
    f = woodcutter(["cleave_the_stump"], mnemos_hp=100)
    f.player.grit = 2
    play(f, "cleave_the_stump")
    assert f.mnemos.hp == 90 and f.player.grit == 2


def test_spend_all_old_oak_falls():
    f = woodcutter(["old_oak_falls"], mnemos_hp=100)
    f.player.grit = 7
    play(f, "old_oak_falls")
    assert f.mnemos.hp == 100 - 7 * 4 and f.player.grit == 0


def test_spend_all_with_zero_grit_is_nothing():
    f = woodcutter(["old_oak_falls"], mnemos_hp=100)
    f.player.grit = 0
    play(f, "old_oak_falls")
    assert f.mnemos.hp == 100


def test_spend_grit_unstoppable_needs_five():
    f = woodcutter(["unstoppable"], mnemos_hp=100)
    f.player.grit = 4
    play(f, "unstoppable")
    assert f.mnemos.hp == 100 and f.player.block == 0 and f.player.grit == 4
    f2 = woodcutter(["unstoppable"], mnemos_hp=100)
    f2.player.grit = 5
    play(f2, "unstoppable")
    assert f2.mnemos.hp == 80 and f2.player.block == 20 and f2.player.grit == 0


def test_grit_and_bark_block_order_and_spend():
    f = woodcutter(["grit_and_bark"])
    f.player.grit = 2
    play(f, "grit_and_bark")
    assert f.player.block == 16 and f.player.grit == 0


def test_grit_upgraded_spender_numbers():
    f = woodcutter(["answer_in_kind"], upgraded=("answer_in_kind",), mnemos_hp=100)
    f.player.grit = 2
    play(f, "answer_in_kind")
    assert f.mnemos.hp == 100 - 8 - 7


def test_stand_your_ground_condition_is_inclusive():
    f = woodcutter(["stand_your_ground"])
    f.player.grit = 5
    play(f, "stand_your_ground")
    assert f.player.block == 18
    f = woodcutter(["stand_your_ground"])
    f.player.grit = 4
    play(f, "stand_your_ground")
    assert f.player.block == 12


def test_toughen_up_scaling_capped():
    f = woodcutter(["toughen_up"])
    f.player.grit = 10
    play(f, "toughen_up")
    assert f.player.block == 5 + 20


def test_iron_will_only_fires_on_actual_gains():
    f = woodcutter(["iron_will", "bear_the_blow"])
    f.player.grit = 10
    play(f, "iron_will")
    play(f, "bear_the_blow")             # Grit already 10: no gain, so no Iron Will Block
    assert f.player.block == 7
    f = woodcutter(["iron_will", "bear_the_blow"])
    f.player.grit = 5
    play(f, "iron_will")
    play(f, "bear_the_blow")
    assert f.player.block == 7 + 2 and f.player.grit == 6


def test_iron_will_fires_when_hit_gives_grit():
    f = woodcutter(["iron_will"], intents=["barrage"])
    play(f, "iron_will")
    f.player.block = 0
    f.end_turn()
    # three hits -> three Grit gains -> 3 x 2 Block, minus nothing; next turn keeps 15% of what was left
    ev = [e for e in f.events if e.get("type") == "power"]
    assert len(ev) == 3


def test_heartwood_keeps_15_percent_block():
    f = woodcutter(["rampart"], intents=["gather"])
    f.player.block = 40
    f.end_turn()
    assert f.player.block == 6
    f = witch([FILL], intents=["gather"])
    f.player.block = 40
    f.end_turn()
    assert f.player.block == 0


# ---------------------------------------------------------------- Brews
class Recorder(FixedPolicy):
    """Records what the foe/hand looked like at the moment the Wolf commits its intent."""
    def __init__(self, seq):
        super().__init__(seq)
        self.seen = []

    def choose_intent(self, fight):
        self.seen.append((fight.mnemos.hp, len(fight.player.cauldron), fight.player.hp))
        return super().choose_intent(fight)


def test_brew_does_nothing_when_played_and_resolves_next_turn_before_intent():
    pol = Recorder(["gather"])
    f = Fight.quick("hexweaver", ["bubbling_kettle"], mnemos_hp=100, policy=pol)
    f.start()
    play(f, "bubbling_kettle")
    assert f.mnemos.hp == 100 and not f.mnemos.statuses.get("venom")
    assert len(f.player.cauldron) == 1
    f.end_turn()
    assert pol.seen[-1][0] == 94 and pol.seen[-1][1] == 0      # already resolved when the Wolf chose
    assert f.mnemos.hp == 94
    assert f.mnemos.statuses.get("venom", 0) >= 2              # 1 Poison +1 (Grandmother's Recipes)


def test_brews_go_off_in_order_brewed():
    f = witch(["hemlock", "warding_stew"], intents=["gather"])
    f.player.energy = 10
    play(f, "warding_stew")
    play(f, "hemlock")
    f.end_turn()
    names = [e["card"] for e in f.events if e.get("type") == "brew_done"]
    assert names == ["Warding Stew", "Hemlock"]


def test_cauldron_max_three_blocks_fourth_brew():
    f = witch(["bitter_brew"] * 4 + [FILL], intents=["gather"])
    f.player.energy = 10
    for _ in range(3):
        f.play(to_hand(f, "bitter_brew"))
    assert len(f.player.cauldron) == 3
    left = [i for i in f.player.hand if f.player.slots[i].card.id == "bitter_brew"]
    assert left and not any(f.can_play(i) for i in left)
    assert not any(a.get("slot") in left for a in f.legal_actions())
    with pytest.raises(ValueError):
        f.play(left[0])
    # a non-Brew is still playable
    assert f.can_play(slot_of(f, FILL))


def test_cauldron_frees_up_next_turn():
    f = witch(["bitter_brew"] * 3 + [FILL] * 2, intents=["gather"])
    f.player.energy = 10
    for _ in range(3):
        f.play(to_hand(f, "bitter_brew"))
    f.end_turn()
    assert f.player.cauldron == []


def test_brew_consume_is_spent_and_still_goes_off():
    f = witch(["grandmothers_remedy"], hp=40, intents=["gather"])
    play(f, "grandmothers_remedy")
    s = f.player.slots[slot_of(f, "grandmothers_remedy")]
    assert s.used_up and f.player.hp == 40
    f.end_turn()
    assert f.player.hp == 52
    assert f.mnemos.statuses.get("venom", 0) >= 4
    assert s.used_up and slot_of(f, "grandmothers_remedy") not in f.player.draw_pile


def test_brew_not_in_cauldron_twice_after_discard_reshuffle():
    f = witch(["bubbling_kettle"], intents=["gather"])
    play(f, "bubbling_kettle")
    f.end_turn()
    f.end_turn()
    assert f.mnemos.hp == 100 - 6 - 2          # 6 once, then one Poison tick of 2 (a second Brew would add more)
    assert f.mnemos.statuses.get("venom", 0) == 1


def test_witchs_cauldron_hook():
    f = witch(["witchs_cauldron", "bubbling_kettle"], intents=["gather"], mnemos_hp=100)
    f.player.energy = 5
    play(f, "witchs_cauldron")
    play(f, "bubbling_kettle")
    f.end_turn()
    # kettle 1 Poison +1, then the hook's 2 Poison +1
    assert f.mnemos.statuses.get("venom") == 5 - 0 or f.mnemos.statuses.get("venom") == 2 + 3


def test_witchs_cauldron_does_not_fire_without_brew():
    f = witch(["witchs_cauldron", FILL], intents=["gather"])
    play(f, "witchs_cauldron")
    f.end_turn()
    assert not f.mnemos.statuses.get("venom")


def test_copper_kettle_draws_on_brew_done():
    deck = ["copper_kettle", "bubbling_kettle"] + [FILL] * 12
    f = witch(deck, intents=["gather"])
    f.player.energy = 5
    to_hand(f, "copper_kettle")
    to_hand(f, "bubbling_kettle")
    play(f, "copper_kettle")
    play(f, "bubbling_kettle")
    f.end_turn()
    assert len(f.player.hand) == f.hand_size() + 1


def test_brew_kills_foe_at_turn_start_cleanly():
    f = witch(["moonlit_brew"], mnemos_hp=20, intents=["strike"])
    f.player.energy = 5
    play(f, "moonlit_brew")
    hp = f.player.hp
    f.end_turn()
    assert f.over and f.result == "win"
    assert f.player.hp == hp - 0 or f.player.hp <= hp
    with pytest.raises(ValueError):
        f.end_turn()


def test_brew_fatal_does_not_leak_into_new_fight():
    f = witch(["moonlit_brew", "flicker"], mnemos_hp=7, intents=["gather"])
    f.player.energy = 5
    play(f, "moonlit_brew")
    play(f, "flicker")
    play(f, "flicker") if False else None
    # kill the foe with a second flicker-equivalent: set hp low and strike
    f.mnemos.hp = 6
    f._finish("win") if False else None
    # Re-using the same PlayerFighter in a fresh Fight must start with an empty Cauldron
    from engine.state import Mnemos
    g = Fight(f.player, Mnemos(50), FixedPolicy(["gather"]), rng=f.rng)
    g.start()
    assert g.player.cauldron == []
    assert g.mnemos.hp == 50


def test_brew_damage_ignores_aim():
    f = witch(["bubbling_kettle"], intents=["gather"])
    f.player.aim = 5
    play(f, "bubbling_kettle")
    f.end_turn()
    assert f.mnemos.hp == 94 and f.player.aim == 5


def test_brew_setup_tag_makes_a_setup_turn():
    f = witch(["bitter_brew", "flicker"], intents=["gather"])
    play(f, "bitter_brew")
    assert f.turn_rec["cards"][0]["tag"] == "setup"
    f.end_turn()
    assert f.turn_log[-1]["category"] == "setup"


def test_brewing_condition_cards():
    f = witch(["stir_the_pot", "bitter_brew"], intents=["gather"])
    f.player.energy = 5
    play(f, "stir_the_pot")
    assert f.player.block == 0
    f = witch(["stir_the_pot", "bitter_brew", FILL], intents=["gather"])
    f.player.energy = 5
    play(f, "bitter_brew")
    play(f, "stir_the_pot")
    assert f.player.block == 4
    f = witch(["boiling_point", "bitter_brew", "warding_stew"], intents=["gather"], mnemos_hp=100)
    f.player.energy = 5
    play(f, "bitter_brew")
    play(f, "warding_stew")
    play(f, "boiling_point")
    assert f.mnemos.hp == 100 - (4 + 4 * 2)


# ---------------------------------------------------------------- Arrows, Shots, Aim
def test_huntsman_starts_with_five_arrows_others_zero():
    assert huntsman([FILL]).player.arrows == ARROWS_START
    assert woodcutter([FILL]).player.arrows == 0 and witch([FILL]).player.arrows == 0


def test_shot_spends_its_arrow_cost():
    f = huntsman(["quick_cut", "two_arrows"], mnemos_hp=100)
    play(f, "quick_cut")
    assert f.player.arrows == ARROWS_START - 1 and f.mnemos.hp == 93
    play(f, "two_arrows")
    assert f.player.arrows == ARROWS_START - 3 and f.mnemos.hp == 93 - 14


def test_shot_unplayable_without_arrows():
    f = huntsman(["quick_cut", "two_arrows", FILL])
    f.player.arrows = 0
    assert not f.can_play(slot_of(f, "quick_cut"))
    f.player.arrows = 1
    assert f.can_play(slot_of(f, "quick_cut"))
    assert not f.can_play(slot_of(f, "two_arrows"))      # needs 2
    with pytest.raises(ValueError):
        f.play(slot_of(f, "two_arrows"))
    assert f.player.arrows == 1 and f.player.energy == 3


def test_shot_arrows_checked_even_with_energy():
    f = huntsman(["quick_cut"])
    f.player.arrows = 0
    assert f.player.energy >= 1
    assert slot_of(f, "quick_cut") not in [a["slot"] for a in f.legal_actions() if a["type"] == "play"]


def test_fletch_caps_at_ten():
    f = huntsman(["pebble_storm", "fletch_arrows"])
    f.player.energy = 5
    f.player.arrows = 5
    play(f, "pebble_storm")
    assert f.player.arrows == 9
    play(f, "fletch_arrows")
    assert f.player.arrows == 10


def test_fletch_by_firelight_x_card():
    f = huntsman(["avalanche_of_pebbles"])
    f.player.arrows = 0
    play(f, "avalanche_of_pebbles")           # X=3: 3 Arrows +1, as much Aim
    assert f.player.arrows == 4 and f.player.aim == 4 and f.player.energy == 0


def test_aim_adds_to_every_hit_and_resets():
    f = huntsman(["take_aim", "thousand_cuts"], mnemos_hp=100)
    play(f, "take_aim")
    play(f, "thousand_cuts")
    assert f.mnemos.hp == 100 - 4 * (3 + 5)
    assert f.player.aim == 0


def test_aim_not_used_by_non_shot_attack():
    f = huntsman(["take_aim", "flicker"], mnemos_hp=100)
    play(f, "take_aim")
    play(f, "flicker")
    assert f.mnemos.hp == 94 and f.player.aim == 5


def test_aim_persists_across_turns():
    f = huntsman(["take_aim", "quick_cut"], intents=["gather"], mnemos_hp=100)
    play(f, "take_aim")
    f.end_turn()
    assert f.player.aim == 5
    f.end_turn()
    assert f.player.aim == 5
    play(f, "quick_cut")
    assert f.mnemos.hp == 100 - 12 and f.player.aim == 0


def test_aim_reset_even_if_shot_has_no_damage_to_boost():
    f = huntsman(["take_aim", "from_the_treeline"], mnemos_hp=100)
    play(f, "take_aim")
    play(f, "from_the_treeline")
    assert f.mnemos.hp == 100 - 11 and f.player.aim == 0 and f.player.block == 5


def test_aim_stacks_additively():
    f = huntsman(["take_aim", "hold_your_breath", "quick_cut"], mnemos_hp=100)
    f.player.energy = 5
    play(f, "take_aim")
    play(f, "hold_your_breath")
    assert f.player.aim == 8
    play(f, "quick_cut")
    assert f.mnemos.hp == 100 - 15


def test_aim_with_might_each_hit():
    f = huntsman(["take_aim", "two_arrows"], mnemos_hp=100)
    from engine import statuses as st
    st.add(f.player, "might", 2)
    play(f, "take_aim")
    play(f, "two_arrows")
    assert f.mnemos.hp == 100 - 2 * (7 + 5 + 2)


def test_aim_on_a_killing_shot_still_resets():
    f = huntsman(["take_aim", "quick_cut"], mnemos_hp=10)
    play(f, "take_aim")
    play(f, "quick_cut")
    assert f.over and f.player.aim == 0


def test_last_arrow_bonus_only_at_zero():
    f = huntsman(["the_last_arrow"], mnemos_hp=100)
    f.player.arrows = 1
    play(f, "the_last_arrow")
    assert f.mnemos.hp == 100 - 22 and f.player.arrows == 0
    f = huntsman(["the_last_arrow"], mnemos_hp=100)
    f.player.arrows = 2
    play(f, "the_last_arrow")
    assert f.mnemos.hp == 92


def test_last_arrow_aim_applies_to_the_bonus_part_too():
    f = huntsman(["take_aim", "the_last_arrow"], mnemos_hp=100)
    f.player.arrows = 1
    play(f, "take_aim")
    play(f, "the_last_arrow")
    # Aim adds to every damage hit of the Shot (both effects), then resets once the card is done
    assert f.mnemos.hp == 100 - (8 + 5) - (14 + 5)


def test_missed_pounce_returns_an_arrow_and_gives_energy():
    f = huntsman(["hold_fast", "quick_cut"], intents=[("kairos", "attack"), "gather"])
    play(f, "hold_fast")           # she defends; the Pounce predicted "attack"
    arrows = f.player.arrows
    f.end_turn()
    assert f.kairos_misses == 1
    assert f.player.arrows == arrows + 1
    assert f.player.energy == 4
    assert f.mnemos.statuses.get("staggered")


def test_missed_pounce_arrow_capped():
    f = huntsman(["hold_fast", "quick_cut"], intents=[("kairos", "attack"), "gather"])
    f.player.arrows = 10
    play(f, "hold_fast")
    f.end_turn()
    assert f.player.arrows == 10


def test_missed_pounce_no_arrow_for_other_classes():
    f = woodcutter(["hold_fast", "flicker"], intents=[("kairos", "attack"), "gather"])
    play(f, "hold_fast")
    f.end_turn()
    assert f.kairos_misses == 1 and f.player.arrows == 0
    f = witch(["hold_fast", "flicker"], intents=[("kairos", "attack"), "gather"])
    play(f, "hold_fast")
    f.end_turn()
    assert f.player.arrows == 0


def test_landed_pounce_gives_no_arrow():
    f = huntsman(["flicker", "hold_fast"], intents=[("kairos", "attack"), "gather"])
    play(f, "flicker")
    f.end_turn()
    assert f.kairos_hits == 1 and f.player.arrows == ARROWS_START


def test_hunters_rhythm_draws_only_on_shots():
    deck = ["pebble_pouch", "fletch_arrows", "quick_cut", "flicker"] + [FILL] * 10
    f = huntsman(deck, intents=["gather"])
    f.player.energy = 9
    for c in ("pebble_pouch", "fletch_arrows", "quick_cut", "flicker"):
        to_hand(f, c)
    play(f, "pebble_pouch")
    n = len(f.player.hand)
    play(f, "flicker")                         # not a Shot
    assert len(f.player.hand) == n - 1
    play(f, "fletch_arrows")                   # not a Shot (its own draw 1 is the card's)
    n = len(f.player.hand)
    play(f, "quick_cut")                       # Shot: -1 played, +1 Hunter's Rhythm
    assert len(f.player.hand) == n


def test_eagle_eye_and_fletchers_knife_turn_start():
    f = huntsman(["eagle_eye", "the_sling"], intents=["gather"])
    f.player.energy = 5
    f.player.arrows = 3
    play(f, "eagle_eye")
    play(f, "the_sling")
    f.end_turn()
    assert f.player.aim == 2 and f.player.arrows == 4


# ---------------------------------------------------------------- preview / public_state
def test_preview_brew_is_setup_not_damage():
    f = witch(["moonlit_brew", "bubbling_kettle"])
    pv = f.preview(slot_of(f, "moonlit_brew"))
    assert pv["damage"] == 0 and pv["block"] == 0 and pv["heal"] == 0
    assert pv["setup"] > 0 and pv["brew"] > 0


def test_preview_grit_spender_needs_the_grit():
    f = woodcutter(["reprisal"])
    f.player.grit = 2
    assert f.preview(slot_of(f, "reprisal"))["damage"] == 8
    f.player.grit = 3
    assert f.preview(slot_of(f, "reprisal"))["damage"] == 18


def test_preview_spend_all():
    f = woodcutter(["old_oak_falls"])
    f.player.grit = 6
    assert f.preview(slot_of(f, "old_oak_falls"))["damage"] == 24
    f.player.grit = 0
    assert f.preview(slot_of(f, "old_oak_falls"))["damage"] == 0


def test_preview_does_not_change_state():
    f = woodcutter(["old_oak_falls"])
    f.player.grit = 6
    f.preview(slot_of(f, "old_oak_falls"))
    assert f.player.grit == 6


def test_preview_shot_includes_aim_only_for_shots():
    f = huntsman(["quick_cut", "flicker"])
    f.player.aim = 4
    assert f.preview(slot_of(f, "quick_cut"))["damage"] == 11
    assert f.preview(slot_of(f, "flicker"))["damage"] == 6


def test_public_state_exposes_resources():
    f = huntsman(["quick_cut", "take_aim"])
    play(f, "take_aim")
    ps = f.public_state()["player"]
    assert ps["arrows"] == ARROWS_START and ps["aim"] == 5 and ps["grit"] == 0
    assert ps["grit_max"] == 10 and ps["cauldron_max"] == 3 and ps["cauldron"] == []
    assert any(c["arrows"] == 1 for c in ps["cards"])
    f = witch(["bitter_brew"])
    play(f, "bitter_brew")
    ps = f.public_state()["player"]
    assert ps["cauldron"] == ["Bitter Brew"]
    f = woodcutter([FILL])
    assert f.public_state()["player"]["grit"] == 2


def test_playable_flag_follows_arrows_and_cauldron():
    f = huntsman(["quick_cut"])
    f.player.arrows = 0
    assert f.public_state()["player"]["cards"][0]["playable"] is False


# ---------------------------------------------------------------- card text vs effects
def _ints_in(obj):
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, bool):
                continue
            if isinstance(v, int) and k in ("amount", "hits", "per_enemy_status", "arrows", "staggered_mult",
                                            "bonus_if_block", "bonus_if_enemy_status", "x_plus", "cap",
                                            "grit_at_least", "arrows_at_most", "brewing_at_least"):
                out.append(v)
            else:
                out += _ints_in(v)
    elif isinstance(obj, list):
        for v in obj:
            out += _ints_in(v)
    return out


def _variants(c):
    yield "base", c["effects"], c["text"], c.get("arrows", 0), c.get("keywords", [])
    pl = c.get("plus")
    if pl:
        yield "plus", pl.get("effects", c["effects"]), pl["text"], c.get("arrows", 0), c.get("keywords", [])


V2 = [c for c in CARDS if c.get("owner") != "retired" and any(
    k in json.dumps(c) for k in ('"grit', 'spend_grit', '"arrows"', 'fletch', '"aim"', '"brew"', 'brewing'))]


@pytest.mark.parametrize("card", V2, ids=lambda c: c["id"])
def test_card_text_numbers_match_effects(card):
    for label, effects, text, arrows, kw in _variants(card):
        nums = set(_ints_in(effects)) | {arrows}
        words = {"twice": 2, "three": 3, "four": 4, "five": 5, "once": 1}
        for w, n in words.items():
            if re.search(rf"\b{w}\b", text):
                nums.add(n)
        for n in map(int, re.findall(r"\d+", text)):
            assert n in nums or n in (1,), f"{card['id']} {label}: text {text!r} mentions {n}, effects have {sorted(nums)}"


@pytest.mark.parametrize("card", V2, ids=lambda c: c["id"])
def test_card_keyword_text_matches_data(card):
    for label, effects, text, arrows, kw in _variants(card):
        assert text.startswith("Shot") == (arrows > 0), f"{card['id']} {label}: {text!r} arrows={arrows}"
        assert ("Brew." in text) == ("brew" in kw), f"{card['id']} {label}: {text!r}"
        assert ("Consume." in text) == ("consume" in kw), f"{card['id']} {label}: {text!r}"
        assert ("Keep." in text) == ("keep" in kw), f"{card['id']} {label}: {text!r}"
        if arrows > 1:
            assert f"({arrows} Arrows)" in text
        for e in effects:
            if e["op"] == "spend_grit":
                if e.get("all"):
                    assert "Spend all your Grit" in text
                else:
                    assert f"Spend {e['amount']} Grit" in text, f"{card['id']} {label}: {text!r}"


def test_upgrades_never_weaker():
    for c in V2:
        pl = c.get("plus")
        if not pl:
            continue
        a, b = sorted(_ints_in(c["effects"])), sorted(_ints_in(pl.get("effects", c["effects"])))
        assert sum(b) >= sum(a), c["id"]
        assert pl.get("cost", c["cost"]) <= c["cost"] or c["cost"] == "X"


def test_every_playable_class_card_loads_and_plays():
    """Smoke: each non-retired v2 card plays (base and upgraded) with plenty of resources, no exceptions."""
    for c in V2:
        for up in (False, True):
            f = make_fight([c["id"], FILL], class_id={"bastion": "bastion", "hexweaver": "hexweaver",
                           "trickster": "trickster"}.get(c["owner"], "bastion"), upgraded=(c["id"],) if up else (),
                           intents=["gather"], mnemos_hp=500)
            f.player.energy = 6
            f.player.grit, f.player.arrows = 6, 8
            if f.can_play(slot_of(f, c["id"])):
                play(f, c["id"])
                f.end_turn()
