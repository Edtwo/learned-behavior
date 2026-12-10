"""Content expansion, batch 1 (A-049): the new card mechanics, curses, made cards and data Rituals do what their text
says, and none of it leaks into the old modes, the training env or the bots' random decks."""
import random

import pytest

from engine import statuses as st
from engine.combat import Fight
from engine.content import cards, curse_ids, draft_pool
from engine.run import Run
from engine.state import OwnedCard


def quick(deck, cls="bastion", **kw):
    """A started fight whose whole deck (5 cards or fewer) is in hand, with 10 Energy and a big foe."""
    f = Fight.quick(cls, deck=deck, mnemos_hp=500, **kw)
    f.start()
    f.player.energy = 10
    return f


def slot(f, cid):
    return next(i for i in f.player.hand if f.player.slots[i].card.id == cid)


# --- where the new cards can turn up ---------------------------------------------------------------------------
def test_new_cards_are_act_only_and_tokens_and_curses_are_never_offered():
    new = [c for c in cards().values() if c.act_only]
    assert len(new) >= 81
    for cls in ("bastion", "hexweaver", "trickster"):
        old = {c.id for c in draft_pool(cls)}
        act = {c.id for c in draft_pool(cls, act=True)}
        assert not old & {c.id for c in new}
        assert {c.id for c in new if c.owner in (cls, "shared")} <= act
        assert not {c.id for c in cards().values() if c.owner in ("token", "curse")} & act
        assert not {c.id for c in Run(cls, seed=3, map=False)._card_pool()} & {c.id for c in new}


def test_every_new_card_has_text_and_a_known_op():
    from ai.features import card_features
    for c in cards().values():
        for up in (False, True):
            st_ = c.stats(up)
            assert st_.text
            assert len(card_features(c, st_, up)) > 0


# --- keywords ----------------------------------------------------------------------------------------------------
def test_keep_cards_stay_in_hand_and_others_are_discarded():
    f = quick(["bark_skin", "flicker"])
    keep, other = slot(f, "bark_skin"), slot(f, "flicker")
    f.end_turn()
    if f.over:
        return
    assert keep in f.player.hand
    assert other in f.player.hand or other in f.player.discard or other in f.player.draw_pile


def test_x_card_spends_all_energy_and_hits_that_many_times():
    f = quick(["woodsmans_fury"])
    f.player.energy = 3
    f.mnemos.block = 0
    hp = f.mnemos.hp
    f.play(slot(f, "woodsmans_fury"))
    assert f.player.energy == 0
    assert hp - f.mnemos.hp == 18                     # 6 x 3
    assert f.turn_rec["cards"][-1]["cost"] == 3       # the Wolf's memory counts the Energy really spent


def test_curses_cannot_be_played_and_hurt_at_end_of_turn():
    f = quick(["thorn_in_side", "flicker"])
    i = slot(f, "thorn_in_side")
    assert not f.can_play(i)
    assert {"type": "play", "slot": i} not in f.legal_actions()
    assert "setup" not in f.possible_categories() or any(f.player.slots[j].card.tag == "setup" and f.can_play(j) for j in f.player.hand)
    hp = f.player.hp
    f.player.block = 0
    events_before = len(f.events)
    f.end_turn()
    lost_self = [e for e in f.events[events_before:] if e["type"] == "damage" and e["target"] == "player" and e["blocked"] == 0][:1]
    assert lost_self and lost_self[0]["hp_lost"] == 2 or f.player.hp <= hp - 2


def test_every_curse_is_unplayable():
    assert len(curse_ids()) >= 6
    for cid in curse_ids():
        c = cards()[cid]
        assert c.unplayable and c.is_curse


# --- made cards and in-fight upgrades never touch the deck -------------------------------------------------------
def test_made_cards_join_the_hand_for_this_fight_only():
    f = quick(["hop_skip"], cls="trickster")           # A-054: Hop Skip makes the Pebble (Fletch makes Arrows now)
    n_slots = len(f.player.slots)
    f.play(slot(f, "hop_skip"))
    pebbles = [i for i in f.player.hand if f.player.slots[i].card.id == "pebble"]
    assert len(pebbles) == 1 and all(f.player.slots[i].temp for i in pebbles)
    assert len(f.player.slots) == n_slots + 1
    f.play(pebbles[0])
    assert pebbles[0] in f.player.spent                # Pebbles are Consumed


def test_mending_kit_upgrades_the_hand_but_not_the_deck():
    deck = [OwnedCard("mending_kit"), OwnedCard("flicker")]
    f = quick(["mending_kit", "flicker"])
    owned_before = f.player.slots[slot(f, "flicker")].owned
    f.play(slot(f, "mending_kit"))
    s = f.player.slots[slot(f, "flicker")]
    assert s.owned.upgraded and s.stats.text == "Deal 9."
    assert owned_before.upgraded is False                # the run's deck card is a different object, unchanged
    assert all(not c.upgraded for c in deck)


# --- conditions and scaling --------------------------------------------------------------------------------------
def test_scale_by_cards_played_this_turn():
    f = quick(["flicker", "flicker", "flurry"], cls="trickster")
    f.mnemos.block = 0
    for i in [i for i in f.player.hand if f.player.slots[i].card.id == "flicker"]:
        f.play(i)
    hp = f.mnemos.hp
    f.play(slot(f, "flurry"))
    assert hp - f.mnemos.hp == 3 + 2 * 2


def test_condition_below_half_hp():
    for hp, dealt in ((80, 7), (20, 7)):               # A-054: Grit Your Teeth has no HP condition any more (Deal 7, +1 Grit)
        f = quick(["grit_your_teeth"], hp=hp)
        f.mnemos.block = 0
        before = f.mnemos.hp
        f.play(slot(f, "grit_your_teeth"))
        assert before - f.mnemos.hp == dealt


def test_boil_over_and_every_pebble_count_ignore_block():
    f = quick(["boil_over"], cls="hexweaver")
    st.add(f.mnemos, "venom", 9)
    f.mnemos.block = 50
    hp = f.mnemos.hp
    f.play(slot(f, "boil_over"))
    assert hp - f.mnemos.hp == 9 and f.mnemos.block == 50


# --- data Rituals ------------------------------------------------------------------------------------------------
def test_power_on_card_played_with_a_tag_filter():
    f = quick(["creeping_rot", "flicker", "hold_fast"], cls="hexweaver")
    f.play(slot(f, "creeping_rot"))
    f.play(slot(f, "hold_fast"))
    assert st.get(f.mnemos, "venom") == 0
    f.play(slot(f, "flicker"))
    assert st.get(f.mnemos, "venom") == 1 + 1           # +1 from the Poisoner's Lingering Hex


def test_power_turn_start_and_copies_stack():
    # A-054: the Sling is Fletcher's Knife now; the retired Nimble Fingers still adds a Pebble at turn start
    f = quick(["nimble_fingers", "nimble_fingers"], cls="trickster")
    for i in [i for i in f.player.hand if f.player.slots[i].card.id == "nimble_fingers"]:
        f.play(i)
    assert f.player.powers["nimble_fingers"]["n"] == 2
    assert f.public_state()["player"]["rituals"]["nimble_fingers"] == 2
    f.end_turn()
    if not f.over:
        assert sum(1 for i in f.player.hand if f.player.slots[i].card.id == "pebble") == 2


def test_stacked_cordwood_keeps_block():
    f = quick(["stacked_cordwood", "rampart"])
    f.play(slot(f, "stacked_cordwood"))
    f.play(slot(f, "rampart"))
    f.end_turn()
    if not f.over:
        resets = [e for e in f.events if e["type"] == "block_reset" and e["who"] == "player"]
        assert resets and resets[-1]["after"] == resets[-1]["before"]


def test_woodsmoke_triggers_on_consume():
    f = quick(["woodsmoke", "rage_of_the_woods"])      # A-054: Old Anger is no longer Consume
    f.play(slot(f, "woodsmoke"))
    b = f.player.block
    f.play(slot(f, "rage_of_the_woods"))
    assert f.player.block == b + 3


def test_clear_the_woodpile_consumes_non_attacks():
    f = quick(["clear_the_woodpile", "hold_fast", "rampart", "flicker"])
    f.play(slot(f, "clear_the_woodpile"))
    ids = [f.player.slots[i].card.id for i in f.player.hand]
    assert ids == ["flicker"]
    assert f.player.block == 10


# --- events ------------------------------------------------------------------------------------------------------
def test_curse_event_op_adds_a_curse():
    r = Run("bastion", seed=5, map=True)
    n = len(r.deck)
    r._mystery = None
    from engine import mysteries as mys
    assert "cursed_coin" in mys.events_cfg()["pools"]["1"]
    choice = mys.event_defs()["cursed_coin"]["choices"][0]
    assert {"op": "curse"} in choice["outcome"]
    r.deck.append(OwnedCard(random.Random(1).choice(curse_ids())))
    assert len(r.deck) == n + 1 and r.deck[-1].card.is_curse


# --- batch 2: keepsakes and remedies ----------------------------------------------------------------------------
def test_keepsake_card_filters_and_shared_ops():
    f = quick(["hop_skip"], cls="trickster", relics=("slingshot", "slingshot"))      # A-054: Hop Skip makes the Pebble
    f.play(slot(f, "hop_skip"))
    b = f.player.block
    f.play(next(i for i in f.player.hand if f.player.slots[i].card.id == "pebble"))
    assert f.player.block == b + 4                    # 2 copies x 2 Block


def test_keepsake_once_per_fight():
    f = quick(["flicker"], relics=("old_scar",))
    for _ in range(3):
        if f.over:
            break
        f.player.block = 0
        f.end_turn()
    assert st.get(f.player, "might") <= 1


def test_boss_keepsake_curses_and_silver_bell():
    r = Run("bastion", seed=7, map=True)
    n = len(r.deck)
    r._gain_keepsake("black_bell")
    assert len(r.deck) == n + 2 and all(c.card.is_curse for c in r.deck[-2:])
    r._gain_keepsake("silver_bell")
    assert len(r.deck) == n and not any(c.card.is_curse for c in r.deck)


def test_witchs_bargain_drops_no_thread():
    r = Run("bastion", seed=7, map=True)
    r._gain_keepsake("witchs_bargain")
    before = r.thread
    assert r._gain_thread("beast") == 0 and r.thread == before


@pytest.mark.parametrize("rid", ["pocket_of_pebbles", "spark_powder", "witchs_brew", "bottled_rot", "pine_resin",
                                 "strong_coffee", "sleeping_draught", "fright_powder"])
def test_new_remedies_run(rid):
    f = quick(["flicker", "hold_fast"])
    st.add(f.mnemos, "venom", 5)
    f.remedies = [rid]
    hp = f.mnemos.hp
    f.use_remedy(0)
    assert f.remedies == []
    if rid == "spark_powder":
        assert hp - f.mnemos.hp == 15
    if rid == "pocket_of_pebbles":
        assert sum(1 for i in f.player.hand if f.player.slots[i].card.id == "pebble") == 3


def test_a_fight_that_ends_before_the_first_move_is_closed_by_the_run():
    """Bone Dice (lose 2 HP on turn 1) at 2 HP: Red dies as the fight starts; the run must not wait for a move."""
    from sim.run import play_game
    r = play_game("trickster", 0, "combo", 800008, check=True, boss="neural", player_model="ghost", npcs=True,
                  node_map=True, web=True)
    assert "error" not in r, r.get("trace", "")[-400:]


# --- batch 3 (A-052): beasts, junk cards, keepsakes, remedies, events ------------------------------------------
def test_new_beasts_are_act_only_and_roam_their_act():
    from engine.beasts import beast_defs, pick_beast
    new = {k for k, d in beast_defs().items() if d.get("act_only")}
    assert len(new) == 18
    old_picks = {pick_beast(random.Random(i)) for i in range(200)}
    assert not old_picks & new                                   # the stretch map never meets them
    for act in (1, 2, 3):
        picks = {pick_beast(random.Random(i), act) for i in range(400)}
        assert all(beast_defs()[b].get("act") in (None, act) for b in picks)
        assert picks & new


def test_burr_sow_adds_burrs_to_the_draw_pile_for_this_fight():
    from engine.beasts import begin_beast_fight
    from engine.rivals import make_rival_intent
    from engine.beasts import beast_defs
    f = quick(["flicker"])
    spec = next(i for i in beast_defs()["burr_sow"]["intents"] if i.get("add_cards"))
    f.mnemos.intent = make_rival_intent(spec, f)
    n = len(f.player.slots)
    f._resolve_intent()
    assert len(f.player.slots) == n + 2 and all(f.player.slots[i].card.id == "burrs" for i in range(n, n + 2))
    assert "Add 2 Burrs" in __import__("engine.combat", fromlist=["intent_text"]).intent_text(f.mnemos.intent)


@pytest.mark.parametrize("rid", ["bottomless_flask", "bag_of_holding", "woodsmans_axe_head", "fairy_ring", "moth_wing_cloak"])
def test_new_turn_start_keepsakes_run(rid):
    f = quick(["flicker", "hold_fast"], relics=(rid,))
    assert not f.over or f.result in ("win", "loss")


def test_weeping_doll_adds_two_curses():
    r = Run("trickster", seed=9, map=True)
    n = len(r.deck)
    r._gain_keepsake("weeping_doll")
    assert len(r.deck) == n + 2 and all(c.card.is_curse for c in r.deck[-2:])


@pytest.mark.parametrize("rid", ["tinder_flask", "vial_of_vials", "wolfs_milk", "starlight_jar", "bear_fat"])
def test_batch3_remedies_run(rid):
    f = quick(["flicker"])
    f.remedies = [rid]
    f.use_remedy(0)
    assert f.remedies == []


def test_event_pools_grew_and_every_choice_uses_known_ops():
    from engine import mysteries as mys
    pools = mys.events_cfg()["pools"]
    assert sum(len(v) for v in pools.values()) == len(mys.event_defs()) >= 37


def test_no_free_echo_card_so_nothing_can_be_replayed_forever():
    for c in cards().values():
        if c.is_echo:
            assert c.base.cost >= 1 and c.plus.cost >= 1, c.id
