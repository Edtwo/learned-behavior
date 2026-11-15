"""The run loop: rounds, path choices, drafting, forging, Sanctum, relics, tiers, determinism."""
import pytest

from engine.mnemos import FixedPolicy
from engine.run import Run
from engine.combat import tier_cfg
from engine.content import cards, classes
from tests.conftest import to_hand


def win_fight(run):
    """Force a quick win: drop Mnemos to 1 HP and Flicker it (slot 0 in every starting deck)."""
    assert run.phase == "fight"
    run.fight.mnemos.hp = 1
    run.fight.mnemos.block = 0
    # draw pile (A-015): deck card 0 (flicker) may not be in her hand, so put it there first
    run.step({"type": "play", "slot": to_hand(run.fight, run.fight.player.slots[0].card.id)})


def lose_fight(run):
    run.fight.player.hp = 1
    run.fight.mnemos.intent = {"kind": "crush", "name": "Crush", "cat": "attack", "damage": 50, "hits": 1}
    run.step({"type": "end_turn"})


def test_run_starts_in_first_fight_with_starting_deck():
    r = Run("bastion", seed=1)
    assert r.phase == "fight" and r.round == 1
    assert [c.card_id for c in r.deck] == ["flicker", "hold_fast", "rampart", "answer_in_kind", "shield_bash",
                                           "flicker", "hold_fast"]   # A-015: 7 cards
    assert r.fight.mnemos.max_hp == 60


def test_winning_fight_leads_to_path_choice():
    r = Run("bastion", seed=1)
    win_fight(r)
    assert r.phase == "path"
    choices = {a["choice"] for a in r.legal_actions()}
    assert choices == {"draft", "forge", "sanctum"}


def _rest(run, tier=0):
    """HP restored after a won fight ("catch your breath", decision A-005), read from the tier's data."""
    return int(run.max_hp * tier_cfg(tier)["rest_heal"])


def test_losing_ends_the_run():
    r = Run("bastion", seed=1)
    lose_fight(r)
    assert r.phase == "lost" and r.over
    assert r.legal_actions() == []


def test_hp_carries_over_between_fights():
    r = Run("bastion", seed=1)
    r.fight.player.hp = 5          # low, so the rest after a won fight (A-005) cannot reach the max-HP cap
    win_fight(r)
    r.step({"type": "path", "choice": "forge"})
    r.step({"type": "forge", "slot": 0})
    assert r.fight.player.hp == 5 + _rest(r)     # carried over, plus the rest; never reset to full


def test_draft_shows_three_cards_and_adds_pick():
    r = Run("bastion", seed=2)
    win_fight(r)
    r.step({"type": "path", "choice": "draft"})
    assert r.phase == "draft" and len(r.offers) == 3
    assert len(set(r.offers)) == 3
    picked = r.offers[0]
    r.step({"type": "draft", "pick": 0, "replace": None})
    assert r.deck[-1].card_id == picked and len(r.deck) == 8   # 7 + 1
    assert r.round == 2 and r.phase == "fight"


def test_draft_offers_real_cards_and_copies_of_owned_cards_are_allowed():
    # draw pile (A-015): replaces "never offers owned cards". Copies of owned cards may be offered and drafted now.
    r = Run("bastion", seed=3)
    win_fight(r)
    r.step({"type": "path", "choice": "draft"})
    assert len(r.offers) == 3 and all(c in cards() for c in r.offers)


def test_no_deck_cap_so_draft_never_asks_to_replace():
    # draw pile (A-015): replaces "full deck requires replacing". The deck just keeps growing.
    r = Run("bastion", seed=4)
    win_fight(r)
    r.step({"type": "path", "choice": "draft"})
    r.step({"type": "draft", "pick": 0, "replace": None})
    assert len(r.deck) == 8 and r.max_slots is None
    win_fight(r)
    r.step({"type": "path", "choice": "sanctum"})
    win_fight(r)                              # round 3 -> relic
    r.step({"type": "relic", "skip": True})
    win_fight(r)
    r.step({"type": "path", "choice": "draft"})
    acts = r.legal_actions()
    assert all(a.get("replace") is None for a in acts if not a.get("skip"))
    new = r.offers[1]
    r.step({"type": "draft", "pick": 1, "replace": None})
    assert len(r.deck) == 9 and r.deck[-1].card_id == new


def test_skip_gives_max_hp_and_bigger_next_draft():
    r = Run("bastion", seed=5)
    win_fight(r)
    r.step({"type": "path", "choice": "draft"})
    r.step({"type": "draft", "skip": True})
    base = classes()["bastion"].hp
    assert r.max_hp == base + 5 and r.hp == base + 5
    win_fight(r)
    r.step({"type": "path", "choice": "draft"})
    assert len(r.offers) == 4


def test_forge_upgrades_card():
    r = Run("bastion", seed=6)
    win_fight(r)
    r.step({"type": "path", "choice": "forge"})
    r.step({"type": "forge", "slot": 0})
    assert r.deck[0].upgraded
    assert {"type": "forge", "slot": 0} not in (r.legal_actions() if r.phase == "forge" else [])


def test_sanctum_heals_thirty_percent():
    r = Run("bastion", seed=7)
    r.fight.player.hp = 5          # low, so rest + Sanctum stay under the max-HP cap and both are measured
    win_fight(r)
    r.step({"type": "path", "choice": "sanctum"})
    assert r.hp == 5 + _rest(r) + int(r.max_hp * 0.30)


def test_tier2_sanctum_heals_less():
    r = Run("bastion", tier=2, seed=7)
    r.fight.player.hp = 5
    win_fight(r)
    r.step({"type": "path", "choice": "sanctum"})
    assert r.hp == 5 + _rest(r, 2) + int(r.max_hp * 0.25)


def test_relic_offered_after_round_three_and_six():
    r = Run("bastion", seed=8)
    phases = []
    for _ in range(7):
        win_fight(r)
        phases.append(r.phase)
        if r.phase == "relic":
            r.step({"type": "relic", "pick": 0})
        else:
            r.step({"type": "path", "choice": "sanctum"})
    assert phases[2] == "relic" and phases[5] == "relic"
    assert all(p == "path" for i, p in enumerate(phases) if i not in (2, 5))
    assert len(r.relics) == 2


def test_winning_round_eight_wins_the_run():
    r = Run("bastion", seed=9)
    for _ in range(8):
        win_fight(r)
        if r.phase == "relic":
            r.step({"type": "relic", "skip": True})
        elif r.phase == "path":
            r.step({"type": "path", "choice": "sanctum"})
    assert r.phase == "won"
    assert r.summary()["won"] and r.summary()["rounds_cleared"] == 8


def test_mnemos_hp_grows_each_round_and_with_tier():
    r = Run("bastion", tier=1, seed=10)
    hps = []
    for _ in range(3):
        hps.append(r.fight.mnemos.max_hp)
        win_fight(r)
        if r.phase == "path":
            r.step({"type": "path", "choice": "sanctum"})
    assert hps == [round(60 * 1.15), round(64 * 1.15), round(68 * 1.15)]


def test_illegal_run_action_rejected():
    r = Run("bastion", seed=1)
    with pytest.raises(ValueError):
        r.step({"type": "path", "choice": "draft"})


def test_intel_generated_from_round_two():
    r = Run("bastion", seed=11)
    assert r.last_intel is None
    win_fight(r)
    r.step({"type": "path", "choice": "sanctum"})
    assert r.last_intel is not None and "lines" in r.last_intel


def test_memory_persists_across_fights():
    r = Run("bastion", seed=12)
    r.step({"type": "end_turn"})
    win_fight(r)
    n = len(r.memory.records)
    r.step({"type": "path", "choice": "sanctum"})
    assert len(r.memory.records) == n and n >= 2


def test_killing_blow_turn_is_recorded():
    r = Run("bastion", seed=14)
    win_fight(r)
    assert len(r.turn_log) == 1 and r.turn_log[0]["category"] == "attack"


def test_path_choices_are_logged():
    r = Run("bastion", seed=13)
    win_fight(r)
    r.step({"type": "path", "choice": "draft"})
    r.step({"type": "draft", "skip": True})
    assert r.path_log[-1]["choice"] == "draft" and r.path_log[-1]["skipped"] is True


def _play_scripted(seed):
    """Play a run with a fixed simple strategy; return the summary."""
    r = Run("bastion", seed=seed)
    while not r.over:
        acts = r.legal_actions()
        plays = [a for a in acts if a["type"] == "play"]
        r.step(plays[0] if plays else acts[-1] if r.phase != "fight" else {"type": "end_turn"})
    return r.summary()


def test_same_seed_same_run():
    assert _play_scripted(21) == _play_scripted(21)


def test_different_seed_different_run():
    assert _play_scripted(21) != _play_scripted(22)


# ---------------- relic effects ----------------
from tests.conftest import make_fight, play   # noqa: E402


def test_cracked_hourglass_extra_energy_turn_one_only():
    f = make_fight(["flicker"], relics=("cracked_hourglass",))
    assert f.player.energy == 4
    f.end_turn()
    assert f.player.energy == 3


def test_mourning_veil_blocks_once_below_thirty_percent():
    f = make_fight(["flicker"], intents=["crush", "crush"], hp=30, relics=("mourning_veil",))
    f.end_turn()                              # 30 -> 14 (17.5%)
    assert any(e["type"] == "relic" for e in f.events)
    assert f.player.veil_used


def test_glass_of_lethe_first_kairos_misses():
    # draw pile (A-015): flicker (never played) makes defend a real choice; a one-card hand would be "forced"
    f = make_fight(["hold_fast", "flicker"], intents=[("kairos", "defend"), ("kairos", "defend"), "gather"],
                   relics=("glass_of_lethe",))
    play(f, "hold_fast")
    f.end_turn()
    assert f.kairos_misses == 1 and f.player.hp == f.player.max_hp
    play(f, "hold_fast")
    f.end_turn()
    assert f.kairos_hits == 1


def test_seventh_slot_draws_an_extra_card():
    # draw pile (A-015): A Bigger Basket = draw 1 extra card each turn (hand 6 instead of 5); no deck cap any more
    r = Run("bastion", seed=4)
    assert r.max_slots is None and len(r.fight.player.hand) == 5
    r.relics.append("seventh_slot")
    r._start_next_fight()
    assert len(r.fight.player.hand) == 6
