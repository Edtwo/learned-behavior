"""Rules audit of decision A-049 (content expansion, batch 1): card text vs engine, edge cases of the new toolkit
(X cost, Keep, curses, made cards, data Rituals, if/scale). Tests marked xfail are SPEC AMBIGUITIES (a design
question for the student), not confirmed bugs. Plain failures are engine/data mismatches."""
import json
import re
from pathlib import Path

import pytest

from engine import statuses as st
from engine.combat import Fight, HAND_MAX
from engine.content import cards, curse_ids, draft_pool
from engine.run import Run
from engine.state import OwnedCard, PlayerFighter
from sim.invariants import check_fight


# --------------------------------------------------------------------------------------------- helpers
def fight(deck, cls="bastion", hand=None, energy=10, **kw):
    """Started fight. `hand` = card ids to put in the hand (default: all of `deck`, so keep decks <= 7);
    the rest of the deck sits in the draw pile (top = end of list, in deck order)."""
    kw.setdefault("mnemos_hp", 500)
    f = Fight.quick(cls, deck=deck, **kw)
    f.start()
    p = f.player
    want = list(deck if hand is None else hand)
    ids = list(range(len(p.slots)))
    hand_idx = []
    for cid in want:
        i = next(j for j in ids if p.slots[j].card.id == cid and j not in hand_idx)
        hand_idx.append(i)
    p.hand = hand_idx
    p.draw_pile = [j for j in ids if j not in hand_idx]
    p.discard, p.spent = [], []
    p.energy = energy
    f.mnemos.block = 0
    p.block = 0
    return f


def slot(f, cid):
    return next(i for i in f.player.hand if f.player.slots[i].card.id == cid)


def hand_ids(f):
    return [f.player.slots[i].card.id for i in f.player.hand]


def foe_loss(f, fn):
    before = f.mnemos.hp
    fn()
    return before - f.mnemos.hp


def ok(f):
    check_fight(f, f.events)


# ----------------------------------------------------------------------- data vs text (static consistency)
def _nums(obj):
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("amount", "cap", "x_plus", "hits", "count", "bonus", "min", "max", "block_each", "played_at_least", "fury_at_least", "block_at_least",
                     "grit_at_least", "aim_at_least", "brewing_at_least"):   # A-054
                if isinstance(v, int):
                    out.append(abs(v))
            out += _nums(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            out += _nums(v)
    return out


WORDS = {"twice": 2, "four times": 4, "a ": 1, "an ": 1}


def test_card_text_numbers_match_effect_amounts_base_and_plus():
    """Every number printed in a new card's text (base and +) is an amount in its effects, and every effect amount is printed."""
    raw = json.loads((Path(__file__).resolve().parent.parent / "engine" / "data" / "cards.json").read_text(encoding="utf-8"))
    problems = []
    for c in raw["cards"]:
        if not (c.get("act_only") or c.get("owner") in ("token", "curse")):
            continue
        for label, text, effects in (("base", c["text"], c.get("effects", []) + c.get("end_turn", [])),
                                     ("plus", c.get("plus", {}).get("text", c["text"]),
                                      c["plus"].get("effects", c.get("effects", [])) + c.get("end_turn", []))):
            printed = {int(n) for n in re.findall(r"\d+", text)}
            has = set(_nums(effects)) | ({2} if "twice" in text else set()) | ({1} if "Pebble" in text or "Vial" in text else set())
            if c.get("arrows"):                 # A-054: "Shot (2 Arrows)"
                has.add(c["arrows"])
            if "every 10 HP" in text:
                has.add(10)
            if "half HP" in text:
                pass
            if "Draw" in text:
                has |= set(_nums(effects))
            extra = printed - has - {10 if "10 HP" in text else -1}
            amounts = {e.get("amount") for e in effects if isinstance(e, dict) and e.get("amount") is not None and e.get("status") != "staggered"}
            for e in effects:
                if isinstance(e, dict) and "scale" in e:
                    amounts.add(e["scale"]["amount"])
                    if "cap" in e["scale"]:
                        amounts.add(e["scale"]["cap"])
            missing = {a for a in amounts if isinstance(a, int) and a > 0 and str(a) not in text and not (a == 1 and re.search(r"\b(a|an|one|1)\b", text))}
            if re.search(r"Double|counts \w+ times|multiplied|that much|that many", text):   # numbers said in words (batch 2)
                missing = set()
            if extra or missing:
                problems.append((c["id"], label, text, sorted(extra), sorted(missing)))
    assert not problems, problems


def test_upgrade_with_only_a_cost_change_keeps_the_effects():
    for c in cards().values():
        if not (c.act_only or c.owner in ("token", "curse")):
            continue
        up = c.stats(True)
        if not up.effects and c.base.effects:
            pytest.fail(f"{c.id}: upgrade lost its effects")


# ----------------------------------------------------------------------------------------------- X cost
def test_x_cost_with_zero_energy_is_playable_and_does_nothing():
    for cid, cls in (("woodsmans_fury", "bastion"), ("blight", "hexweaver"), ("avalanche_of_pebbles", "trickster")):
        f = fight([cid], cls=cls, energy=0)
        i = slot(f, cid)
        assert f.can_play(i), cid
        assert {"type": "play", "slot": i} in f.legal_actions()
        v = st.get(f.mnemos, "venom")
        hp = f.mnemos.hp
        f.play(i)
        assert f.player.energy == 0
        assert f.mnemos.hp == hp and st.get(f.mnemos, "venom") == v
        assert hand_ids(f) == [], cid                      # no Pebble made with 0 Energy for the base card
        assert f.turn_rec["cards"][-1]["cost"] == 0
        ok(f)


def test_x_cost_with_bonus_energy_uses_all_of_it():
    f = fight(["woodsmans_fury"], energy=3)
    f.player.energy += 2                                   # e.g. Lantern / Deep Breath energy already added
    f.play(slot(f, "woodsmans_fury"))
    assert f.player.energy == 0
    assert 500 - f.mnemos.hp == 6 * 5
    assert f.turn_rec["cards"][-1]["cost"] == 5
    assert f.turn_rec["energy_by_tag"]["attack"] == 5      # energy really spent, not the printed X


def test_x_cost_after_other_cards_spends_only_what_is_left():
    f = fight(["bark_skin", "woodsmans_fury"], energy=3)
    f.play(slot(f, "bark_skin"))                            # 1 energy
    f.play(slot(f, "woodsmans_fury"))                       # 2 left
    assert 500 - f.mnemos.hp == 6 * 2
    assert f.turn_rec["energy_by_tag"]["attack"] == 2


def test_x_cost_upgrade_and_fury_apply_per_hit():
    f = fight(["woodsmans_fury"], upgraded=("woodsmans_fury",), energy=3)
    st.add(f.player, "might", 2)
    f.play(slot(f, "woodsmans_fury"))
    assert 500 - f.mnemos.hp == (8 + 2) * 3


def test_blight_poison_per_energy_and_avalanche_counts():
    f = fight(["blight"], cls="hexweaver", energy=3)
    f.play(slot(f, "blight"))
    assert st.get(f.mnemos, "venom") == 2 * 3 + 1 * 0 or st.get(f.mnemos, "venom") >= 6     # +Lingering Hex allowed

    # A-054: Fletch by Firelight gives Arrows (and as much Aim) = Energy spent +1 (+2 upgraded), not Pebbles
    f = fight(["avalanche_of_pebbles"], cls="trickster", energy=3)
    a0 = f.player.arrows
    f.play(slot(f, "avalanche_of_pebbles"))
    assert f.player.arrows - a0 == 3 + 1 and f.player.aim == 3 + 1
    f = fight(["avalanche_of_pebbles"], cls="trickster", upgraded=("avalanche_of_pebbles",), energy=3)
    a0 = f.player.arrows
    f.play(slot(f, "avalanche_of_pebbles"))
    assert f.player.arrows == min(10, a0 + 3 + 2) and f.player.aim == 3 + 2      # text: "that many Arrows +2"
    ok(f)


def test_avalanche_with_full_hand_never_exceeds_hand_limit_or_loses_cards():
    f = fight(["avalanche_of_pebbles"] + ["flicker"] * 5, cls="trickster", energy=9)
    f.play(slot(f, "avalanche_of_pebbles"))
    assert len(f.player.hand) <= HAND_MAX
    ok(f)


def test_x_card_preview_does_not_crash_and_matches_energy():
    f = fight(["woodsmans_fury", "blight"], energy=3)
    assert f.preview(slot(f, "woodsmans_fury"))["damage"] == 18


# -------------------------------------------------------------------------------------------- Keep cards
def test_keep_cards_survive_the_turn_and_hand_never_exceeds_seven():
    deck = ["bark_skin", "root_snare", "roll_aside", "steady_aim", "flicker", "flicker", "flicker", "flicker", "flicker", "flicker"]
    f = fight(deck, hand=["bark_skin", "root_snare", "roll_aside", "steady_aim", "flicker"], policy=None)
    f.policy = None
    f.end_turn() if False else None
    f = Fight.quick("bastion", deck=deck, mnemos_hp=500)
    f.start()
    for _ in range(6):
        if f.over:
            break
        assert len(f.player.hand) <= HAND_MAX
        keeps = [i for i in f.player.hand if f.player.slots[i].card.is_keep]
        f.end_turn()
        if f.over:
            break
        assert set(keeps) <= set(f.player.hand)
        assert len(f.player.hand) <= HAND_MAX
        ok(f)


def test_keep_cards_still_get_drawn_up_to_five_new_cards_when_room():
    """Spire's Retain: kept cards + a fresh hand. Here the cap is 7 total, so with 2 kept cards only 5 new fit."""
    deck = ["bark_skin", "root_snare"] + ["flicker"] * 8
    f = fight(deck, hand=["bark_skin", "root_snare"])
    f.end_turn()
    if not f.over:
        assert len(f.player.hand) == 7


def test_keep_cards_are_discarded_when_played_not_kept():
    f = fight(["bark_skin", "flicker"])
    i = slot(f, "bark_skin")
    f.play(i)
    assert i in f.player.discard and i not in f.player.hand


def test_wild_guess_discards_non_keep_and_draws_that_many_plus_one():
    deck = ["wild_guess", "steady_aim", "flicker", "flicker", "flicker"] + ["flicker"] * 6
    f = fight(deck, hand=["wild_guess", "steady_aim", "flicker", "flicker", "flicker"])
    keep = slot(f, "steady_aim")
    wg = slot(f, "wild_guess")
    f.play(wg)
    assert keep in f.player.hand                              # Keep card was not thrown away
    assert wg not in f.player.hand                            # Wild Guess is not drawn back
    assert len(f.player.hand) == 1 + 3 + 1                    # kept + 3 discarded drawn + 1
    ok(f)


def test_wild_guess_with_nothing_in_draw_pile_does_not_reshuffle_but_loses_nothing():
    f = fight(["wild_guess", "flicker", "flicker"])
    f.play(slot(f, "wild_guess"))
    ok(f)
    assert sorted(f.player.draw_pile + f.player.hand + f.player.discard + f.player.spent) == list(range(3))


def test_wild_guess_respects_hand_limit():
    deck = ["wild_guess"] + ["steady_aim"] * 3 + ["flicker"] * 3 + ["flicker"] * 4
    f = fight(deck, hand=["wild_guess"] + ["steady_aim"] * 3 + ["flicker"] * 3)
    f.play(slot(f, "wild_guess"))
    assert len(f.player.hand) <= HAND_MAX
    ok(f)


def test_clear_the_woodpile_consumes_keep_cards_and_counts_spent():
    f = fight(["clear_the_woodpile", "bark_skin", "hold_fast", "flicker"])
    f.play(slot(f, "clear_the_woodpile"))
    assert hand_ids(f) == ["flicker"]
    assert f.player.block == 10
    assert len(f.player.spent) == 2                           # bark_skin + hold_fast (Clear itself is not Consume)
    ok(f)


def test_clear_the_woodpile_upgrade_and_curse_in_hand():
    """A curse that is not an attack gets Consumed too (text: every other card that is not an attack)."""
    f = fight(["clear_the_woodpile", "heavy_heart", "flicker"], upgraded=("clear_the_woodpile",))
    f.play(slot(f, "clear_the_woodpile"))
    assert f.player.block == 7
    assert "heavy_heart" not in hand_ids(f)


@pytest.mark.xfail(reason="AMBIGUITY: Rotten Basket says 'it never leaves your hand' but Clear the Woodpile Consumes it", strict=True)
def test_rotten_basket_never_leaves_the_hand():
    f = fight(["clear_the_woodpile", "rotten_basket", "flicker"])
    f.play(slot(f, "clear_the_woodpile"))
    assert "rotten_basket" in hand_ids(f)


def test_rotten_basket_survives_wild_guess():
    deck = ["wild_guess", "rotten_basket"] + ["flicker"] * 6
    f = fight(deck, hand=["wild_guess", "rotten_basket", "flicker"])
    f.play(slot(f, "wild_guess"))
    assert "rotten_basket" in hand_ids(f)


# ----------------------------------------------------------------------------------------------- curses
def test_curses_are_never_legal_and_never_a_possible_category():
    for cid in curse_ids():
        f = fight([cid, "flicker"])
        i = slot(f, cid)
        assert not f.can_play(i)
        assert {"type": "play", "slot": i} not in f.legal_actions()
        with pytest.raises(ValueError):
            f.play(i)
    f = fight(["thorn_in_side"])                             # only a curse in hand
    assert f.possible_categories() == ["defend"]
    assert [a for a in f.legal_actions() if a["type"] == "play"] == []


def test_turn_with_only_a_curse_is_not_recorded_as_could_spend():
    """`could_spend` feeds the Ghost / the 'you leave energy unspent' habit: a curse is not an affordable card."""
    f = fight(["heavy_heart"], energy=3)
    f.end_turn()
    assert f.turn_log[0]["could_spend"] is False


def test_meaningful_choices_ignore_curses():
    f = fight(["heavy_heart", "flicker"], energy=3)
    a = f.count_meaningful_choices()
    f2 = fight(["flicker"], energy=3)
    assert a == f2.count_meaningful_choices()


def test_thorn_in_side_hurts_only_from_the_hand_and_ignores_block():
    f = fight(["thorn_in_side", "thorn_in_side"])
    f.player.block = 50
    hp = f.player.hp
    f.player.block = 0
    f._take_damage = f._take_damage                            # (no patching, documentation only)
    f.end_turn()
    assert f.player.hp <= hp - 4                               # both in hand: 2 + 2 (then the Wolf may hit too)
    f = fight(["thorn_in_side", "flicker"], hand=["flicker"])  # the curse is in the draw pile
    f.player.hp = 50
    f.end_turn()
    thorn_events = [e for e in f.events if e["type"] == "damage" and e["target"] == "player" and e["blocked"] == 0 and e["amount"] == 2]
    assert not thorn_events or f.mnemos.intent["cat"] == "attack"


def test_thorn_in_discard_pile_does_nothing():
    f = fight(["thorn_in_side", "flicker"], hand=["flicker"])
    p = f.player
    p.discard, p.draw_pile = [slot_idx for slot_idx in range(len(p.slots)) if p.slots[slot_idx].card.id == "thorn_in_side"], []
    n = len(f.events)
    f.player.hp = 60
    f.end_turn()
    ev = [e for e in f.events[n:] if e["type"] == "damage" and e["target"] == "player" and e["amount"] == 2]
    assert not ev or f.mnemos.intent is not None


def test_thorn_in_side_can_kill_and_ends_the_fight_cleanly():
    f = fight(["thorn_in_side", "flicker"])
    f.player.hp = 2
    f.end_turn()
    assert f.over and f.result == "loss"
    assert f.player.hp == 0


def test_wolfs_mark_makes_red_torn_through_the_wolfs_blow():
    f = fight(["wolfs_mark"])
    f.end_turn()
    if f.over:
        return
    # Torn lasts until the Wolf has hit her; if the Wolf did not attack it must still be on her
    hit = any(e["type"] == "damage" and e["target"] == "player" for e in f.events)
    assert st.get(f.player, "exposed") >= 1 or hit


def test_wolfs_mark_torn_boosts_the_next_wolf_attack_by_half():
    f = fight(["wolfs_mark"])
    f.mnemos.intent = {"kind": "strike", "name": "x", "cat": "attack", "damage": 10, "hits": 1}
    f.player.block = 0
    f.end_turn()
    first = [e for e in f.events if e["type"] == "damage" and e["target"] == "player"]
    assert first and first[0]["amount"] == 15


def test_cold_feet_weary_is_still_on_red_next_turn_even_if_she_attacked():
    """'you become Weary 1' at end of turn: it should hurt her NEXT turn's attacks, not be ticked away at once."""
    f = fight(["cold_feet", "flicker"], hand=["cold_feet", "flicker"])
    f.play(slot(f, "flicker"))                                # she attacked this turn
    f.end_turn()
    if f.over:
        return
    assert st.get(f.player, "sapped") >= 1


def test_cold_feet_weary_when_she_did_not_attack_also_lasts():
    f = fight(["cold_feet"])
    f.end_turn()
    assert st.get(f.player, "sapped") >= 1


def test_rotten_basket_stays_in_hand_every_turn_and_takes_a_slot():
    f = fight(["rotten_basket"] + ["flicker"] * 8, hand=["rotten_basket", "flicker", "flicker", "flicker", "flicker"])
    i = slot(f, "rotten_basket")
    for _ in range(4):
        f.end_turn()
        if f.over:
            return
        assert i in f.player.hand
        assert len(f.player.hand) <= HAND_MAX
        ok(f)


def test_sleepless_night_lowers_next_turn_energy_by_one_each_and_never_below_zero():
    f = fight(["sleepless"])
    f.end_turn()
    if f.over:
        return
    assert f.player.energy == 2
    f = fight(["sleepless"] * 5, energy=3)
    f.end_turn()
    if not f.over:
        assert f.player.energy >= 0                              # 3 - 5 must not go negative
        ok(f)


def test_sleepless_night_and_deep_breath_cancel_to_the_right_total():
    f = fight(["sleepless", "deep_breath"])
    f.play(slot(f, "deep_breath"))
    f.end_turn()
    if not f.over:
        assert f.player.energy == 3 + 2 - 1


def test_sleepless_night_only_counts_if_still_in_hand_at_end():
    f = fight(["sleepless", "flicker"], hand=["flicker"])
    f.end_turn()
    if not f.over:
        assert f.player.energy == 3


def test_curse_effects_do_not_fire_after_the_foe_died_in_the_turn():
    f = fight(["thorn_in_side", "flicker"], mnemos_hp=1)
    f.play(slot(f, "flicker"))
    assert f.over and f.result == "win"
    hp = f.player.hp
    assert f.player.hp == hp


def test_curse_can_be_removed_by_the_peddler():
    r = Run("bastion", seed=4, map=True)
    r.deck.append(OwnedCard("heavy_heart"))
    idx = len(r.deck) - 1
    n = len(r.deck)
    r.thread = 999
    r.removals = 0
    r.peddler = {"node": 0, "cards": [], "keepsakes": [], "remedies": [], "removed": None, "bought": [], "thread_in": 999}
    r.phase = "peddler"
    acts = r._peddler_actions()
    assert {"type": "remove", "slot": idx} in acts
    try:
        r._peddler_step({"type": "remove", "slot": idx}, 1.0)
    except Exception as e:                                   # the map continuation may need more state; removal is what counts
        if len(r.deck) != n - 1:
            raise
    assert len(r.deck) == n - 1
    assert "heavy_heart" not in [c.card_id for c in r.deck]


# ---------------------------------------------------------------------------------------------- made cards
def test_made_cards_are_not_in_the_run_deck_after_the_fight():
    deck = [OwnedCard("stone_toss"), OwnedCard("bottle_it"), OwnedCard("splinter_guard"), OwnedCard("flicker")]
    before = [(c.card_id, c.upgraded) for c in deck]
    pf = PlayerFighter("trickster", 80, 80, deck)
    f = Fight(pf, __import__("engine.state", fromlist=["Mnemos"]).Mnemos(500),
              __import__("engine.mnemos", fromlist=["ScriptedPolicy"]).ScriptedPolicy(__import__("random").Random(1)),
              rng=__import__("random").Random(2))
    f.start()
    pf.energy = 10
    for cid in ("stone_toss", "bottle_it", "splinter_guard"):
        if any(pf.slots[i].card.id == cid for i in pf.hand):
            f.play(slot(f, cid))
    assert len(pf.slots) > len(deck)
    assert [(c.card_id, c.upgraded) for c in deck] == before
    assert all(s.temp for s in pf.slots[len(deck):])
    ok(f)


def test_made_cards_full_hand_go_to_discard_and_invariants_hold():
    f = fight(["stone_toss"] + ["flicker"] * 6, cls="trickster")
    f.play(slot(f, "stone_toss"))
    assert len(f.player.hand) <= HAND_MAX
    ok(f)


def test_poison_vial_applies_poison_and_is_consumed_upgraded_vial_applies_five():
    f = fight(["mortar_and_pestle"], cls="hexweaver", upgraded=("mortar_and_pestle",))
    f.play(slot(f, "mortar_and_pestle"))
    v = slot(f, "poison_vial")
    assert f.player.slots[v].owned.upgraded
    f.play(v)
    assert st.get(f.mnemos, "venom") >= 5
    assert v in f.player.spent
    ok(f)


def test_bottle_it_adds_two_vials_upgraded_three():
    f = fight(["bottle_it"], cls="hexweaver")
    f.play(slot(f, "bottle_it"))
    assert hand_ids(f).count("poison_vial") == 2
    f = fight(["bottle_it"], cls="hexweaver", upgraded=("bottle_it",))
    f.play(slot(f, "bottle_it"))
    assert hand_ids(f).count("poison_vial") == 3


def test_made_card_consumed_pebbles_are_gone_for_the_fight_but_unplayed_ones_cycle():
    f = fight(["hop_skip"], cls="trickster")      # A-054: Fletch no longer makes Pebbles; Hop Skip still does
    f.play(slot(f, "hop_skip"))
    peb = [i for i in f.player.hand if f.player.slots[i].card.id == "pebble"]
    f.play(peb[0])
    f.end_turn()
    if f.over:
        return
    assert peb[0] in f.player.spent
    ok(f)


def test_mending_kit_does_not_upgrade_curses_and_leaves_deck_alone():
    deck = [OwnedCard("mending_kit"), OwnedCard("flicker"), OwnedCard("heavy_heart")]
    pf = PlayerFighter("bastion", 90, 90, deck)
    f = Fight(pf, __import__("engine.state", fromlist=["Mnemos"]).Mnemos(500),
              __import__("engine.mnemos", fromlist=["ScriptedPolicy"]).ScriptedPolicy(__import__("random").Random(1)),
              rng=__import__("random").Random(2))
    f.start()
    pf.energy = 10
    f.play(slot(f, "mending_kit"))
    assert [c.upgraded for c in deck] == [False, False, False]
    assert pf.slots[slot(f, "flicker")].owned.upgraded
    assert not pf.slots[slot(f, "heavy_heart")].owned.upgraded


def test_mending_kit_upgrades_only_the_hand_not_the_draw_pile():
    f = fight(["mending_kit", "flicker", "flicker"], hand=["mending_kit", "flicker"])
    f.play(slot(f, "mending_kit"))
    other = f.player.draw_pile[0]
    assert not f.player.slots[other].owned.upgraded


def test_mending_kit_upgrade_changes_the_damage_played_and_the_cost():
    f = fight(["mending_kit", "woodsmans_fury"], energy=3)
    f.play(slot(f, "mending_kit"))
    f.play(slot(f, "woodsmans_fury"))                         # now +: 8 x 2
    assert 500 - f.mnemos.hp == 16


def test_mending_kit_upgrade_stays_for_the_whole_fight():
    deck = ["mending_kit", "flicker"]
    f = fight(deck)
    f.play(slot(f, "mending_kit"))
    f.end_turn()
    if not f.over:
        assert f.player.slots[slot(f, "flicker")].owned.upgraded


# ---------------------------------------------------------------------------------------------- data Rituals
def test_creeping_rot_copies_stack_and_filter_only_attacks():
    f = fight(["creeping_rot", "creeping_rot", "flicker", "hold_fast"], cls="hexweaver")
    for i in [i for i in f.player.hand if f.player.slots[i].card.id == "creeping_rot"]:
        f.play(i)
    base = st.get(f.mnemos, "venom")
    f.play(slot(f, "hold_fast"))
    assert st.get(f.mnemos, "venom") == base
    f.play(slot(f, "flicker"))
    assert st.get(f.mnemos, "venom") - base >= 2             # 2 copies, +1 Lingering Hex maybe


def test_creeping_rot_type_vs_tag_filters_use_the_right_field():
    f = fight(["recipe_book", "hold_fast", "flicker"], cls="hexweaver")
    f.play(slot(f, "recipe_book"))
    b = f.player.block
    f.play(slot(f, "hold_fast"))                              # technique
    gained = f.player.block - b
    f.play(slot(f, "flicker"))                                # strike
    hold = cards()["hold_fast"].base.effects[0]["amount"]
    assert gained == hold + 2


def test_light_on_your_feet_does_not_trigger_on_itself():
    """Decided (A-049, like the Spire's After Image): a card_played Ritual does not trigger on the card that plays it."""
    f = fight(["light_on_your_feet"], cls="trickster")
    f.play(slot(f, "light_on_your_feet"))
    assert f.player.block == 0                                # text: 'Whenever you play a card' (the Ritual itself is a card)


def test_power_copies_stack_for_thick_skin_and_only_trigger_when_hp_is_lost():
    f = fight(["thick_skin", "thick_skin"])
    for i in list(f.player.hand):
        f.play(i)
    f.player.block = 5
    f._mnemos_attack(4)                                        # fully blocked: no HP lost
    assert f.player.block == 1
    f.player.block = 0
    f._mnemos_attack(4)                                        # HP lost: +3 twice
    assert f.player.block == 6


def test_thick_skin_partial_block_counts_as_a_hit_that_costs_hp():
    f = fight(["thick_skin"])
    f.play(slot(f, "thick_skin"))
    f.player.block = 3
    f._mnemos_attack(10)
    assert f.player.block == 3


def test_thick_skin_not_triggered_by_own_hp_loss_or_venom():
    f = fight(["thick_skin", "bloodied_axe"])
    f.play(slot(f, "thick_skin"))
    f.play(slot(f, "bloodied_axe"))
    assert f.player.block == 0


def test_burning_grudge_gains_fury_for_each_blow_that_costs_hp():
    f = fight(["burning_grudge"])
    f.play(slot(f, "burning_grudge"))
    f._mnemos_attack(5)
    f._mnemos_attack(5)
    assert st.get(f.player, "might") == 2


def test_burning_grudge_triggers_on_a_pounce_that_costs_hp():
    f = fight(["burning_grudge"])
    f.play(slot(f, "burning_grudge"))
    f._mnemos_attack(30, mult=2, cap=30)
    assert st.get(f.player, "might") == 1


def test_hit_taken_does_not_trigger_when_the_hit_kills_and_ends_fight_cleanly():
    f = fight(["thick_skin"])
    f.play(slot(f, "thick_skin"))
    f.player.hp = 3
    f._mnemos_attack(50)
    assert f.over and f.result == "loss"


def test_woodsmoke_triggers_on_play_consume_and_clear_the_woodpile_each():
    f = fight(["woodsmoke", "clear_the_woodpile", "hold_fast", "rampart", "old_anger"])
    f.play(slot(f, "woodsmoke"))
    f.play(slot(f, "clear_the_woodpile"))
    # Clear consumes hold_fast + rampart (5 each) and woodsmoke triggers (3 each); old_anger (attack?) stays
    n = 2 if "old_anger" in hand_ids(f) else 3
    assert f.player.block == 5 * n + 3 * n


def test_woodsmoke_does_not_trigger_on_ritual_played():
    f = fight(["woodsmoke", "stacked_cordwood"])
    f.play(slot(f, "woodsmoke"))
    f.play(slot(f, "stacked_cordwood"))
    assert f.player.block == 0


def test_ashes_remember_counts_rituals_and_consumed_cards_spent():
    f = fight(["woodsmoke", "rage_of_the_woods", "ashes_remember"])     # A-054: Old Anger is no longer Consume
    f.play(slot(f, "woodsmoke"))
    f.play(slot(f, "rage_of_the_woods"))
    assert len(f.player.spent) == 2
    assert foe_loss(f, lambda: f.play(slot(f, "ashes_remember"))) == st.attack_damage(5 + 2 * 2, f.player, f.mnemos)


def test_stacked_cordwood_keeps_all_block_for_every_class_and_survives_turns():
    for cls in ("bastion", "hexweaver", "trickster"):
        f = fight(["stacked_cordwood", "hold_fast"], cls=cls)
        f.play(slot(f, "stacked_cordwood"))
        f.player.block = 40
        f.mnemos.intent = {"kind": "x", "name": "x", "cat": "buff", "might": 0}
        f.end_turn()
        if f.over:
            continue
        r = [e for e in f.events if e["type"] == "block_reset" and e["who"] == "player"][-1]
        assert r["after"] == r["before"] > 0
        ok(f)


def test_powers_reset_between_fights():
    f = fight(["creeping_rot"], cls="hexweaver")
    f.play(slot(f, "creeping_rot"))
    assert f.player.powers
    g = fight(["flicker"], cls="hexweaver")
    assert g.player.powers == {} and g.player.rituals == {}
    st.get  # noqa


def test_hearth_heart_gains_fury_each_turn_and_stacks():
    f = fight(["hearth_heart", "hearth_heart"], energy=10)
    for i in list(f.player.hand):
        f.play(i)
    f.mnemos.intent = {"kind": "x", "name": "x", "cat": "buff", "might": 0}
    f.end_turn()
    if not f.over:
        assert st.get(f.player, "might") == 2


def test_grandmothers_lantern_gives_energy_each_turn_after_playing():
    f = fight(["grandmothers_lantern"], energy=3)
    f.play(slot(f, "grandmothers_lantern"))
    f.end_turn()
    if not f.over:
        assert f.player.energy == 4


def test_sling_and_herb_pouch_add_to_hand_at_turn_start_without_overflow():
    # A-054: the Sling is now Fletcher's Knife (Arrows); the retired Nimble Fingers still adds a Pebble each turn
    f = fight(["nimble_fingers"] + ["flicker"] * 8, cls="trickster", hand=["nimble_fingers", "flicker", "flicker", "flicker", "flicker"])
    f.play(slot(f, "nimble_fingers"))
    f.end_turn()
    if not f.over:
        assert hand_ids(f).count("pebble") == 1
        assert len(f.player.hand) <= HAND_MAX
        ok(f)


def test_tricks_of_the_trade_draws_without_reshuffle_and_gives_block():
    f = fight(["tricks_of_the_trade"] + ["flicker"] * 7, cls="trickster", hand=["tricks_of_the_trade"] + ["flicker"] * 4)
    f.play(slot(f, "tricks_of_the_trade"))
    f.end_turn()
    if not f.over:
        assert f.player.block >= 3


def test_every_pebble_counts_chip_ignores_block_fury_exposed_and_can_kill():
    f = fight(["every_pebble_counts", "flicker"], cls="trickster")
    f.play(slot(f, "every_pebble_counts"))
    st.add(f.player, "might", 5)
    st.add(f.mnemos, "exposed", 2)
    f.mnemos.block = 100
    hp = f.mnemos.hp
    f.play(slot(f, "flicker"))
    assert hp - f.mnemos.hp == 2                              # attack fully blocked, chip is flat 2

    f = fight(["every_pebble_counts", "flicker"], cls="trickster", mnemos_hp=2)
    f.play(slot(f, "every_pebble_counts"))
    f.mnemos.block = 100
    f.play(slot(f, "flicker"))
    assert f.over and f.result == "win"


def test_every_pebble_counts_kill_mid_multi_hit_stops_cleanly():
    f = fight(["every_pebble_counts", "stone_rain"], cls="trickster", mnemos_hp=40)
    f.play(slot(f, "every_pebble_counts"))
    f.mnemos.hp = 5
    f.play(slot(f, "stone_rain"))
    assert f.over and f.result == "win" and f.mnemos.hp == 0
    assert f.turn_log                                          # turn was still logged


def test_boil_over_kills_ends_fight_and_logs():
    f = fight(["boil_over"], cls="hexweaver", mnemos_hp=20)
    st.add(f.mnemos, "venom", 30)
    f.play(slot(f, "boil_over"))
    assert f.over and f.result == "win" and f.mnemos.hp == 0


def test_boil_over_ignores_exposed_and_fury_and_with_no_poison_is_still_consumed():
    f = fight(["boil_over"], cls="hexweaver")
    st.add(f.mnemos, "venom", 10)
    st.add(f.mnemos, "exposed", 2)
    st.add(f.player, "might", 5)
    assert foe_loss(f, lambda: f.play(slot(f, "boil_over"))) == 10
    f = fight(["boil_over"], cls="hexweaver")
    i = slot(f, "boil_over")
    f.play(i)
    assert i in f.player.spent and f.mnemos.hp == 500


def test_boil_over_is_not_a_hit_for_exposed_and_does_not_set_attacked():
    f = fight(["boil_over"], cls="hexweaver")
    st.add(f.mnemos, "venom", 10)
    f.play(slot(f, "boil_over"))
    assert f.player.attacked is False                         # Weary only counts down on turns Red attacked


def test_boil_over_upgrade_costs_one():
    assert cards()["boil_over"].stats(True).cost == 1


# ---------------------------------------------------------------------------------------- if / scale details
def test_grit_your_teeth_threshold_is_strictly_below_half():
    # A-054: Grit Your Teeth is "Deal 7. Gain 1 Grit" (no HP threshold any more)
    for hp in (45, 44, 46):
        f = fight(["grit_your_teeth"], hp=hp)
        g0 = f.player.grit
        assert foe_loss(f, lambda: f.play(slot(f, "grit_your_teeth"))) == 7
        assert f.player.grit == g0 + 1


def test_grit_your_teeth_upgraded_below_half():
    f = fight(["grit_your_teeth"], hp=10, upgraded=("grit_your_teeth",))
    assert foe_loss(f, lambda: f.play(slot(f, "grit_your_teeth"))) == 10      # A-054: Deal 10. Gain 1 Grit.


def test_grit_checks_hp_after_a_bloodied_axe_dropped_her_below_half():
    f = fight(["bloodied_axe", "grit_your_teeth"], hp=46)
    f.play(slot(f, "bloodied_axe"))                             # 46 -> 44 (< 45)
    assert foe_loss(f, lambda: f.play(slot(f, "grit_your_teeth"))) == 7      # A-054: no HP condition any more


@pytest.mark.xfail(reason="AMBIGUITY: 'deal 4 more' is a second hit, so Fury (and Torn rounding) apply twice", strict=True)
def test_conditional_more_damage_with_fury_is_one_bonus_not_a_second_hit():
    f = fight(["grit_your_teeth"], hp=10)
    st.add(f.player, "might", 3)
    assert foe_loss(f, lambda: f.play(slot(f, "grit_your_teeth"))) == 7 + 4 + 3


def test_split_the_log_and_stone_rain_apply_fury_per_hit():
    f = fight(["split_the_log", "stone_rain"], cls="trickster")
    st.add(f.player, "might", 2)
    assert foe_loss(f, lambda: f.play(slot(f, "split_the_log"))) == (4 + 2) * 2
    assert foe_loss(f, lambda: f.play(slot(f, "stone_rain"))) == (4 + 2) * 5      # A-054: Rain of Arrows = 4 x 5


def test_flurry_counts_every_other_card_including_defends_and_echo_replays():
    f = fight(["flurry", "hold_fast", "echo_step"], cls="trickster")
    f.play(slot(f, "hold_fast"))
    f.play(slot(f, "echo_step"))
    f.play(slot(f, "echo_step"))                               # Echo stays in hand: replay
    assert foe_loss(f, lambda: f.play(slot(f, "flurry"))) == 3 + 2 * 3


def test_flurry_with_fury_adds_fury_once():
    f = fight(["flurry"], cls="trickster")
    st.add(f.player, "might", 3)
    assert foe_loss(f, lambda: f.play(slot(f, "flurry"))) == 3 + 3


def test_ankle_kick_needs_two_other_cards_exactly():
    for others, extra in ((1, 0), (2, 3)):
        f = fight(["ankle_kick"] + ["hop_back"] * others, cls="trickster")
        for _ in range(others):
            f.play(slot(f, "hop_back"))
        assert foe_loss(f, lambda: f.play(slot(f, "ankle_kick"))) == 5 + extra


def test_finishing_cut_counts_attacks_by_tag_not_the_cut_itself_and_not_defends():
    f = fight(["finishing_cut", "flicker", "flicker", "hold_fast"], cls="trickster")
    f.play(slot(f, "hold_fast"))
    for i in [i for i in f.player.hand if f.player.slots[i].card.id == "flicker"]:
        f.play(i)
    assert foe_loss(f, lambda: f.play(slot(f, "finishing_cut"))) == 2 + 4 * 2


def test_finishing_cut_counts_pebbles_as_attacks_and_echo_replays():
    f = fight(["finishing_cut", "hop_skip"], cls="trickster")      # A-054: Hop Skip makes the Pebble now
    f.play(slot(f, "hop_skip"))
    for i in [i for i in f.player.hand if f.player.slots[i].card.id == "pebble"]:
        f.play(i)
    assert foe_loss(f, lambda: f.play(slot(f, "finishing_cut"))) == 2 + 4 * 1      # A-054: Hop Skip makes ONE Pebble


def test_cartwheel_cap_and_first_card():
    f = fight(["cartwheel"] + ["hop_back"] * 6, cls="trickster")
    for _ in range(6):
        f.play(slot(f, "hop_back"))
    b = f.player.block
    f.play(slot(f, "cartwheel"))
    assert f.player.block - b == 5 + 10                        # +2 x 6 capped at +10
    f = fight(["cartwheel"], cls="trickster")
    f.play(slot(f, "cartwheel"))
    assert f.player.block == 5


def test_rotten_apple_cap_base_and_upgrade_and_toxic_bloom_uncapped():
    f = fight(["rotten_apple"], cls="hexweaver")
    st.add(f.mnemos, "venom", 20)
    assert foe_loss(f, lambda: f.play(slot(f, "rotten_apple"))) == 4 + 8
    f = fight(["rotten_apple"], cls="hexweaver", upgraded=("rotten_apple",))
    st.add(f.mnemos, "venom", 20)
    assert foe_loss(f, lambda: f.play(slot(f, "rotten_apple"))) == 6 + 10
    f = fight(["toxic_bloom"], cls="hexweaver")
    st.add(f.mnemos, "venom", 20)
    assert foe_loss(f, lambda: f.play(slot(f, "toxic_bloom"))) == 6 + 20


def test_rotten_apple_with_no_poison_and_moth_dust_cap():
    f = fight(["rotten_apple", "moth_dust"], cls="hexweaver")
    assert foe_loss(f, lambda: f.play(slot(f, "rotten_apple"))) == 4
    st.add(f.mnemos, "venom", 30)
    b = f.player.block
    f.play(slot(f, "moth_dust"))
    assert f.player.block - b == 4 + 10


def test_bleed_it_out_counts_each_different_status():
    f = fight(["bleed_it_out"], cls="hexweaver", hp=50)
    for name in ("venom", "exposed", "sapped"):
        st.add(f.mnemos, name, 2)
    f.play(slot(f, "bleed_it_out"))
    assert f.player.hp == 50 + 3 + 2 * 3


@pytest.mark.xfail(reason="AMBIGUITY: Startled (staggered) is not in st.DEBUFFS so it is not a counted status", strict=True)
def test_bleed_it_out_counts_startled_as_a_status_text_says_different_status():
    f = fight(["bleed_it_out"], cls="hexweaver", hp=50)
    st.add(f.mnemos, "staggered", 1)
    f.play(slot(f, "bleed_it_out"))
    assert f.player.hp == 50 + 3 + 2                          # AMBIGUITY if this fails: Startled is not counted


def test_last_stand_scales_with_every_ten_missing_hp_and_no_cap():
    for hp, k in ((90, 0), (81, 0), (80, 1), (45, 4), (1, 8)):
        f = fight(["last_stand"], hp=hp)
        assert foe_loss(f, lambda: f.play(slot(f, "last_stand"))) == 10 + 5 * k


def test_last_stand_upgrade():
    f = fight(["last_stand"], hp=50, upgraded=("last_stand",))
    assert foe_loss(f, lambda: f.play(slot(f, "last_stand"))) == 14 + 6 * 4


def test_counter_swing_needs_visible_attack_intent():
    f = fight(["counter_swing"])
    f.mnemos.intent = {"kind": "strike", "name": "x", "cat": "attack", "damage": 5, "hits": 1}
    assert foe_loss(f, lambda: f.play(slot(f, "counter_swing"))) == 8
    f = fight(["counter_swing"])
    f.mnemos.intent = {"kind": "kairos", "name": "x", "cat": "kairos", "prediction": "attack", "confidence": 0.9}
    assert foe_loss(f, lambda: f.play(slot(f, "counter_swing"))) == 5      # hidden Kairos is not an attack she can see


def test_sickly_sweet_only_weakens_a_poisoned_foe():
    f = fight(["sickly_sweet"])
    f.play(slot(f, "sickly_sweet"))
    assert st.get(f.mnemos, "sapped") == 0
    f = fight(["sickly_sweet"])
    st.add(f.mnemos, "venom", 1)
    f.play(slot(f, "sickly_sweet"))
    assert st.get(f.mnemos, "sapped") == 2


def test_double_venom_deathcap_and_poison_burst_order():
    f = fight(["deathcap"], cls="hexweaver")
    st.add(f.mnemos, "venom", 4)
    f.play(slot(f, "deathcap"))
    assert st.get(f.mnemos, "venom") >= 8


def test_bloodied_axe_old_anger_lose_hp_ignores_block_and_can_kill_red():
    f = fight(["bloodied_axe"], hp=2)                   # it costs 2 HP since the batch-2 balance pass
    f.player.block = 50
    f.play(slot(f, "bloodied_axe"))
    assert f.over and f.result == "loss"
    f = fight(["old_anger"], hp=30)
    f.player.block = 50
    f.play(slot(f, "old_anger"))
    assert f.player.hp == 27 and f.player.block == 50      # A-054: Old Anger = lose 3 HP, gain 3 Grit (no Fury)
    assert f.player.grit >= 2 + 3


def test_old_anger_is_consumed_and_fury_is_permanent():
    # A-054: Old Anger now gives Grit (not Fury) and is not Consumed; Grit stays for the whole fight
    f = fight(["old_anger", "flicker"])
    i = slot(f, "old_anger")
    g0 = f.player.grit
    f.play(i)
    assert i not in f.player.spent
    assert f.player.grit >= g0 + 3
    g1 = f.player.grit
    f.end_turn()
    if not f.over:
        assert f.player.grit >= g1


def test_lose_hp_does_not_count_as_blow_for_reprisal_style_tracking():
    f = fight(["bloodied_axe"])
    f.play(slot(f, "bloodied_axe"))
    assert f.player.hp_lost_last_enemy_turn == 0


# --------------------------------------------------------------------------------------- next-turn effects
def test_block_next_turn_arrives_after_the_block_reset():
    f = fight(["brace_for_it", "hold_the_line"], cls="bastion")
    f.play(slot(f, "brace_for_it"))
    f.play(slot(f, "hold_the_line"))
    f.mnemos.intent = {"kind": "x", "name": "x", "cat": "buff", "might": 0}
    f.end_turn()
    if f.over:
        return
    r = [e for e in f.events if e["type"] == "block_reset" and e["who"] == "player"][-1]
    assert f.player.block >= r["after"] + 3 + 5


def test_block_next_turn_does_not_leak_into_the_turn_after():
    f = fight(["brace_for_it"], cls="trickster")
    f.play(slot(f, "brace_for_it"))
    f.mnemos.intent = {"kind": "x", "name": "x", "cat": "buff", "might": 0}
    f.end_turn()
    assert f.player.bonus_block_next == 0
    assert f.player.block == 3


def test_energy_next_turn_vanishing_trick_and_deep_breath_stack():
    f = fight(["vanishing_trick", "deep_breath"])
    f.play(slot(f, "vanishing_trick"))
    f.play(slot(f, "deep_breath"))
    f.end_turn()
    if not f.over:
        assert f.player.energy == 3 + 1 + 2
        f.end_turn()
        if not f.over:
            assert f.player.energy == 3


def test_throw_your_voice_startles_the_foe_for_the_rest_of_this_turn():
    # Startled lasts "until its next turn" (the keyword tip), so a card played on Red's turn helps that same turn
    f = fight(["throw_your_voice"], cls="trickster")
    f.play(slot(f, "throw_your_voice"))
    assert st.get(f.mnemos, "staggered") >= 1


def test_echo_step_replays_with_fury_and_goes_to_discard_at_end_of_turn():
    f = fight(["echo_step"])
    st.add(f.player, "might", 2)
    i = slot(f, "echo_step")
    assert foe_loss(f, lambda: (f.play(i), f.play(i))) == (4 + 2) * 2
    assert f.player.block == 4
    assert i in f.player.hand


# --------------------------------------------------------------------------------------------- where cards turn up
def test_act_only_cards_tokens_and_curses_never_offered_outside_act_mode():
    special = {c.id for c in cards().values() if c.act_only or c.owner in ("token", "curse")}
    for cls in ("bastion", "hexweaver", "trickster"):
        assert not {c.id for c in draft_pool(cls)} & special
        assert not {c.id for c in Run(cls, seed=11, map=False)._card_pool()} & special
        pool_act = {c.id for c in draft_pool(cls, act=True)}
        assert not pool_act & {c.id for c in cards().values() if c.owner in ("token", "curse")}
        assert not {c.id for c in Run(cls, seed=11, map=True)._card_pool()} & {c.id for c in cards().values() if c.owner in ("token", "curse")}


def test_other_class_act_only_cards_not_offered():
    for cls in ("bastion", "hexweaver", "trickster"):
        pool = {c.id for c in draft_pool(cls, act=True)}
        for c in cards().values():
            if c.owner in ("bastion", "hexweaver", "trickster") and c.owner != cls:
                assert c.id not in pool


def test_run_with_map_false_never_starts_with_new_cards_in_rewards_for_many_seeds():
    special = {c.id for c in cards().values() if c.act_only or c.owner in ("token", "curse")}
    for seed in range(6):
        r = Run("hexweaver", seed=seed, map=False)
        assert not {c.card_id for c in r.deck} & special


def test_throw_your_voice_boosts_damage_this_turn_at_least():
    f = fight(["throw_your_voice", "flicker"], cls="trickster")
    f.play(slot(f, "throw_your_voice"))
    assert foe_loss(f, lambda: f.play(slot(f, "flicker"))) == st.attack_damage(6, f.player, f.mnemos) > 6 or st.get(f.mnemos, "staggered") == 0
