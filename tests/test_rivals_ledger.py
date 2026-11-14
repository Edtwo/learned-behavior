"""The Grudge Ledger: records, traits, epithets, the grudge formula, and what losing a rival fight does."""
import math

import pytest

from engine.rivals import RivalBook, grudge_score, new_profile, rival_max_hp, rivals_cfg
from engine import statuses as st
from rivals_helpers import advance_to_hunt, force_end, make_run, start_hunt


def _book(seed=0, profile=None):
    return RivalBook(seed, profile)


def _new_rival(book, round_no=2):
    r = book.draw_hunt(round_no)
    book.begin_fight(r, round_no, 0, "bastion")
    return r


def _rec(book, r, won=True, finisher="flicker", turns=5, php=0.6, rhp=0.0, cls="bastion", round_no=2):
    return book.record(r, outcome="PLAYER_WON" if won else "PLAYER_LOST", finisher=finisher, round_no=round_no,
                       current_class=cls, turns=turns, player_hp_pct=php, rival_hp_pct=rhp)


# --- grudge formula (RIVALS.md section 7, without flee terms) ---------------------------------------------------------
def _enc(close=False):
    return {"close_call": close}


def test_grudge_formula_matches_the_design():
    led = {"encounters": [_enc(True), _enc(), _enc()], "player_wins": 1, "rival_wins": 2, "last_seen_run": 0}
    # 10*2 + 6*1 + 5*1 + 3*3 - 4*(run 2 - last seen 0)
    assert grudge_score(led, run_index=2) == 20 + 6 + 5 + 9 - 8 == 32
    assert grudge_score(led, run_index=0) == 40          # just met: no absence penalty


def test_grudge_is_clamped_to_0_100():
    big = {"encounters": [_enc(True)] * 12, "player_wins": 4, "rival_wins": 8, "last_seen_run": 5}
    assert grudge_score(big, 5) == 100
    small = {"encounters": [_enc()], "player_wins": 1, "rival_wins": 0, "last_seen_run": 0}
    assert grudge_score(small, 50) == 0
    assert grudge_score({"encounters": [], "player_wins": 0, "rival_wins": 0, "last_seen_run": -1}, 3) == 0


def test_grudge_is_stored_in_the_ledger_after_every_meeting():
    b = _book()
    r = _new_rival(b)
    _rec(b, r, won=False, rhp=0.5)
    assert r["ledger"]["grudge"] == 10 + 3                # one rival win, one meeting
    _rec(b, r, won=True)
    assert r["ledger"]["grudge"] == 10 + 6 + 6


# --- records ----------------------------------------------------------------------------------------------------------
def test_ledger_records_the_meeting():
    b = _book()
    r = _new_rival(b)
    rec = _rec(b, r, won=True, finisher="venom", turns=7, php=0.1, rhp=0.0, cls="trickster", round_no=4)
    assert rec == r["ledger"]["encounters"][0]
    assert rec["outcome"] == "PLAYER_WON" and rec["finisher"] == "venom" and rec["turns"] == 7
    assert rec["player_class"] == "trickster" and rec["round_no"] == 4 and rec["run_id"] == 0
    assert rec["close_call"] is True                       # the winner (Red) ended below 15% HP
    led = r["ledger"]
    assert led["player_wins"] == 1 and led["rival_wins"] == 0 and led["last_seen_run"] == 0


def test_close_call_means_the_winner_ended_below_15_percent():
    b = _book()
    r = _new_rival(b)
    assert not _rec(b, r, won=True, php=0.5)["close_call"]
    assert _rec(b, r, won=False, php=0.0, rhp=0.10)["close_call"]       # the rival barely won
    assert not _rec(b, r, won=False, php=0.0, rhp=0.50)["close_call"]


def test_losing_makes_the_rival_ascendant_and_it_stays():
    b = _book()
    r = _new_rival(b)
    assert "ascendant" not in r["traits"]
    _rec(b, r, won=False)
    assert "ascendant" in r["traits"] and r["ledger"]["rival_wins"] == 1
    _rec(b, r, won=True)
    assert r["traits"].count("ascendant") == 1


def test_ascendant_rivals_have_ten_percent_more_hp():
    b = _book()
    r = _new_rival(b)
    plain = rival_max_hp(r["archetype"], 4, 0)
    _rec(b, r, won=False)
    f, _, _ = b.begin_fight(r, 4, 0, "bastion")
    assert f.max_hp == round(plain * 1.1) > plain


def test_obsessed_after_four_meetings_starts_with_one_fury():
    b = _book()
    r = _new_rival(b)
    for _ in range(3):
        _rec(b, r)
    assert "obsessed" not in r["traits"]
    _rec(b, r)
    assert "obsessed" in r["traits"]
    f, _, _ = b.begin_fight(r, 5, 0, "bastion")
    assert st.get(f, "might") == rivals_cfg()["obsessed"]["might"] == 1


def test_epithets_are_earned_from_the_ledger():
    b = _book()
    r = _new_rival(b)
    assert r["epithet"] is None and ", " in b.display_name(r)            # "Name, the <archetype title>"
    _rec(b, r, won=True, finisher="flicker")
    assert r["epithet"] == "the Bested"
    _rec(b, r, won=True, finisher="venom")
    assert r["epithet"] == "the Poison-Struck"                           # a Poison finish outranks the rest
    assert b.display_name(r) == f"{r['name']} the Poison-Struck"
    r2 = _new_rival(_book(1))
    _rec(_book(1), r2, won=False)
    assert r2["epithet"] == "Who Turned Red Back"


def test_epithet_never_claims_something_untrue():
    b = _book()
    r = _new_rival(b)
    _rec(b, r, won=False)
    assert r["epithet"] != "the Bested"                                   # Red never won
    led = r["ledger"]
    assert led["player_wins"] == 0


# --- losing a rival fight in a real run -------------------------------------------------------------------------------
def _run_at_hunt(seed_start=0):
    for seed in range(seed_start, seed_start + 80):
        run = make_run(seed)
        if advance_to_hunt(run, seed=seed):
            return run
    raise AssertionError("no seed reached a hunt")


def test_losing_a_rival_fight_leaves_red_alive_with_25_percent_and_no_reward():
    run = _run_at_hunt()
    rnd, deck_before = run.round, len(run.deck)
    start_hunt(run)
    rid = run.rival_now["rival_id"]
    force_end(run, won=False, finisher="snap")
    assert not run.over and run.phase == "fight" and run.enemy_kind == "wolf"
    assert run.round == rnd + 1                                            # straight on to the next wolf fight
    assert run.hp == math.ceil(0.25 * run.max_hp)
    assert len(run.deck) == deck_before and not run.draft_log or all(d.get("source") != "hunt" for d in run.draft_log)
    rv = run.rivals.get(rid)
    assert "ascendant" in rv["traits"] and rv["ledger"]["rival_wins"] == 1
    enc = rv["ledger"]["encounters"][0]
    assert enc["outcome"] == "PLAYER_LOST" and enc["finisher"] == "snap"


def test_losing_keeps_current_hp_if_higher_than_25_percent():
    run = _run_at_hunt()
    start_hunt(run)
    f = run.fight
    f.player.hp = 40
    f.result, f.over = "timeout", True                                     # a drawn-out fight counts as a loss
    run._drain_fight_events()
    run._end_fight()
    assert run.hp == max(math.ceil(0.25 * run.max_hp), 40) == 40 and not run.over


def test_winning_pays_a_draft_and_records_the_finisher():
    run = _run_at_hunt()
    start_hunt(run)
    rid = run.rival_now["rival_id"]
    force_end(run, won=True, finisher="venom", player_hp=50)
    assert run.phase == "draft" and run.offers
    from engine.combat import tier_cfg                                     # A-011: catch your breath after a won hunt
    assert run.hp == min(run.max_hp, 50 + int(run.max_hp * tier_cfg(run.tier)['rest_heal']))
    enc = run.rivals.get(rid)["ledger"]["encounters"][0]
    assert enc["outcome"] == "PLAYER_WON" and enc["finisher"] == "venom"
    run.step({"type": "draft", "skip": True})
    assert run.phase == "fight" and run.enemy_kind == "wolf"
    assert run.draft_log[-1]["source"] == "hunt"
    assert all(p["choice"] != "draft" for p in run.path_log)               # the prize is not a path choice
    hunts = [p for p in run.path_log if p["choice"] == "hunt"]
    assert len(hunts) == 1 and hunts[0]["result"] == "win"


def test_a_new_rival_only_joins_the_profile_when_hunted():
    run = _run_at_hunt()
    assert run.rivals.profile["rivals"] == []                              # offered, not yet fought
    start_hunt(run)
    assert [r["rival_id"] for r in run.rivals.profile["rivals"]] == [run.rival_now["rival_id"]]


def test_roster_is_capped_at_the_three_archetypes():
    b = _book()
    seen = set()
    for rnd in (2, 4, 5, 7, 2, 4):
        r = b.draw_hunt(rnd)
        b.begin_fight(r, rnd, 0, "bastion")
        _rec(b, r, round_no=rnd)
        seen.add(r["rival_id"])
        assert len(b.profile["rivals"]) <= 3
    assert len(b.profile["rivals"]) == 3 and len({r["archetype"] for r in b.profile["rivals"]}) == 3
