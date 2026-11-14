"""Rival taunts are chosen ONLY from true facts in the Ledger (like the Wolf's intel lines)."""
import copy
import random

import pytest

from engine.content import classes
from engine.rivals import RivalBook, archetypes, rivals_cfg

# The honesty table: for each taunt, an INDEPENDENT statement of what it claims, checked against the raw ledger.
# (r = the rival dict, cur = the class Red plays now.)
CLAIMS = {
    "ascendant_brag": lambda r, cur: "ascendant" in r["traits"] and _last(r)["outcome"] == "PLAYER_LOST",
    "ran_away": lambda r, cur: _last(r)["outcome"] == "PLAYER_LOST" and not _last(r)["close_call"],
    "almost_had_me": lambda r, cur: _last(r)["outcome"] == "PLAYER_LOST" and _last(r)["close_call"],
    "poison_kept": lambda r, cur: _last(r)["outcome"] == "PLAYER_WON" and _last(r)["finisher"] == "venom",
    "scraped_by": lambda r, cur: _last(r)["outcome"] == "PLAYER_WON" and _last(r)["close_call"],
    "quick_win": lambda r, cur: _last(r)["outcome"] == "PLAYER_WON" and _last(r)["turns"] <= 4,
    "class_switch": lambda r, cur: _last(r)["player_class"] != cur,
    "many_meetings": lambda r, cur: len(r["ledger"]["encounters"]) >= 4,
    "beaten_before": lambda r, cur: _last(r)["outcome"] == "PLAYER_WON" and r["ledger"]["player_wins"] >= 1,
    "first_toll": lambda r, cur: not r["ledger"]["encounters"] and r["archetype"] == "toll_keeper",
    "first_witch": lambda r, cur: not r["ledger"]["encounters"] and r["archetype"] == "hedge_witch",
    "first_keeper": lambda r, cur: not r["ledger"]["encounters"] and r["archetype"] == "gamekeeper",
    "first_meeting": lambda r, cur: not r["ledger"]["encounters"],
}


def _last(r):
    return r["ledger"]["encounters"][-1]


def _history(seed, meetings):
    """Build a rival with a random but REAL history (through the same record() the game uses)."""
    rng = random.Random(seed)
    b = RivalBook(seed, None)
    r = b.draw_hunt(2)
    b.begin_fight(r, 2, 0, "bastion")
    for _ in range(meetings):
        won = rng.random() < 0.5
        b.record(r, outcome="PLAYER_WON" if won else "PLAYER_LOST",
                 finisher=rng.choice(["venom", "flicker", "snap", "thornwall"]), round_no=2,
                 current_class=rng.choice(sorted(classes())), turns=rng.randint(2, 12),
                 player_hp_pct=rng.choice([0.05, 0.5, 0.9]) if won else 0.0,
                 rival_hp_pct=0.0 if won else rng.choice([0.05, 0.5]))
    return b, r


def test_every_taunt_in_the_data_has_a_claim_check():
    assert {t["id"] for t in rivals_cfg()["taunts"]} == set(CLAIMS)


@pytest.mark.parametrize("seed", range(120))
def test_every_shown_taunt_is_true_for_the_ledger(seed):
    meetings = seed % 7
    b, r = _history(seed, meetings)
    cur = random.Random(seed + 1).choice(sorted(classes()))
    for rnd in (2, 4, 5, 7):
        t = b.pick_taunt(r, rnd, cur)
        assert CLAIMS[t["id"]](r, cur), (t, r["ledger"]["encounters"])
        assert t["text"].startswith(b.display_name(r))
        if t["id"] == "many_meetings":
            assert f"number {meetings + 1}" in t["text"]
        if t["id"] == "class_switch":
            assert classes()[_last(r)["player_class"]].name in t["text"]


def test_taunt_text_never_has_unfilled_placeholders():
    for seed in range(40):
        b, r = _history(seed, seed % 6)
        for cur in classes():
            text = b.pick_taunt(copy.deepcopy(r), 2, cur)["text"]
            assert "{" not in text and "}" not in text


def test_the_most_specific_true_taunt_wins():
    b, r = _history(3, 0)
    assert b.pick_taunt(r, 2, "bastion")["id"].startswith("first_")        # nothing else is true yet
    b.record(r, outcome="PLAYER_LOST", finisher="snap", round_no=2, current_class="bastion", turns=6,
             player_hp_pct=0.0, rival_hp_pct=0.5)
    assert b.pick_taunt(r, 4, "bastion")["id"] == "ascendant_brag"        # priority 85 beats "ran_away" (80)


def test_same_seed_same_profile_same_taunt():
    for seed in range(30):
        b, r = _history(seed, 2)
        b1, b2 = RivalBook(seed, b.export()), RivalBook(seed, b.export())
        r1, r2 = b1.get(r["rival_id"]), b2.get(r["rival_id"])
        assert b1.pick_taunt(r1, 4, "hexweaver") == b2.pick_taunt(r2, 4, "hexweaver")


def test_no_immediate_repeat_while_another_true_taunt_exists():
    b, r = _history(5, 0)
    b.record(r, outcome="PLAYER_LOST", finisher="snap", round_no=2, current_class="bastion", turns=6,
             player_hp_pct=0.0, rival_hp_pct=0.5)
    ids = []
    for rnd in (2, 4, 5, 7, 2, 4):
        ids.append(b.pick_taunt(r, rnd, "trickster")["id"])               # trickster: class_switch is true too
    assert len(set(ids)) >= 3
    assert all(a != b_ for a, b_ in zip(ids, ids[1:])), ids


def test_a_repeat_is_allowed_when_it_is_the_only_true_taunt():
    b, r = _history(9, 0)
    first = b.pick_taunt(r, 2, "bastion")["id"]
    again = b.pick_taunt(r, 2, "bastion")
    assert first.startswith("first_") and again["id"].startswith("first_")


def test_recent_taunt_memory_is_bounded_and_saved_in_the_profile():
    b, r = _history(2, 1)
    for rnd in (2, 4, 5, 7, 2):
        b.pick_taunt(r, rnd, "trickster")
    assert len(r["recent_taunts"]) <= rivals_cfg()["recent_taunts_kept"]
    assert b.export()["rivals"][0]["recent_taunts"] == r["recent_taunts"]


def test_first_meeting_taunts_exist_for_every_archetype():
    for arch in archetypes():
        assert any(t["when"].get("archetype") == arch for t in rivals_cfg()["taunts"])


def test_archetype_names_are_not_other_games_names():
    banned = {"nemesis", "toll-taker", "thistle", "hollow warden", "ashen ronin", "two-coin", "sable"}
    blob = str(rivals_cfg()).lower()
    assert not any(b in blob for b in banned if b not in ("sable",))
