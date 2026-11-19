"""The Peddler (A-027): a map stop that sells cards, keepsakes and card removal for thread (Slay the Spire's shop)."""
import json
import random
from collections import Counter

import pytest

from engine.acts import acts_cfg, generate_act
from engine.content import cards, relics
from engine.run import Run
from sim.bots import BOTS
from sim.play_cli import describe, render_choice
from tests.act_helpers import make_act_run, put_on

CFG = acts_cfg()["peddler"]


def _shop(seed=1, cls="bastion", thread=None):
    run = Run(cls, seed=seed, map=True)
    if thread is not None:
        run.thread = thread
    put_on(run, "peddler", row=8)
    return run


# --- the map ------------------------------------------------------------------------------------------------
def test_every_act_has_a_peddler_in_rows_7_to_11():
    for seed in range(60):
        for act in (1, 2, 3):
            for folk in (False, True):
                m = generate_act(seed, act, folk_on=folk, rivals_on=folk)
                assert any(n["kind"] == "peddler" and 7 <= n["row"] <= 11 for n in m["nodes"]), (seed, act)


def test_peddlers_are_about_5_percent_of_nodes_and_never_two_in_a_row():
    n_ped = n_all = 0
    for seed in range(150):
        for act in (1, 2, 3):
            m = generate_act(seed, act, folk_on=True)
            kind = {n["id"]: n["kind"] for n in m["nodes"]}
            n_ped += sum(k == "peddler" for k in kind.values())
            n_all += len(kind) - 2
            for a, b in m["edges"]:
                assert not (kind[a] == "peddler" and kind[b] == "peddler")
    assert 0.03 <= n_ped / n_all <= 0.08


def test_peddler_never_sits_on_a_fixed_row():
    fixed = {int(r) for r in acts_cfg()["fixed_rows"]}
    for seed in range(60):
        for act in (1, 2, 3):
            for n in generate_act(seed, act)["nodes"]:
                if n["kind"] == "peddler":
                    assert n["row"] not in fixed


# --- the stock ----------------------------------------------------------------------------------------------
def test_stock_is_5_cards_and_3_keepsakes_with_prices_by_rarity_and_tier():
    sales = 0
    for seed in range(40):
        run = _shop(seed=seed, cls=("bastion", "hexweaver", "trickster")[seed % 3])
        p = run.peddler
        assert run.phase == "peddler" and len(p["cards"]) == 5 and len(p["keepsakes"]) == 3
        assert len({c["id"] for c in p["cards"]}) == 5 and len({k["id"] for k in p["keepsakes"]}) == 3
        for c in p["cards"]:
            card = cards()[c["id"]]
            assert card.owner in ("shared", run.class_id) and not card.starter
            lo, hi = CFG["card_price"][card.rarity]
            if c["sale"]:
                sales += 1
                assert int(lo * CFG["sale_mult"]) <= c["price"] <= int(hi * CFG["sale_mult"])
            else:
                assert lo <= c["price"] <= hi
        assert sum(c["sale"] for c in p["cards"]) == 1
        for k in p["keepsakes"]:
            assert relics()[k["id"]].tier in ("common", "uncommon", "rare")
            lo, hi = CFG["keepsake_price"][relics()[k["id"]].tier]
            assert lo <= k["price"] <= hi
    assert sales == 40


def test_stock_is_seeded_by_node_and_does_not_move_other_dice():
    a, b = _shop(seed=9), _shop(seed=9)
    assert a.peddler["cards"] == b.peddler["cards"] and a.peddler["keepsakes"] == b.peddler["keepsakes"]
    plain = Run("bastion", seed=9, map=True)
    assert a.rng_draft.getstate() == plain.rng_draft.getstate()
    assert a.rng_keepsake.getstate() == plain.rng_keepsake.getstate()


def test_owned_single_keepsakes_are_not_sold_again():
    run = Run("bastion", seed=2, map=True)
    for rid, d in relics().items():
        if not d.stacks and d.tier in ("common", "uncommon", "rare"):
            run.relics.append(rid)
    put_on(run, "peddler", row=8)
    for k in run.peddler["keepsakes"]:
        assert relics()[k["id"]].stacks


# --- buying, removing, leaving --------------------------------------------------------------------------------
def test_leave_is_always_legal_and_only_affordable_items_are_offered():
    run = _shop(seed=3, thread=0)
    assert run.legal_actions() == [{"type": "leave"}]
    run = _shop(seed=3, thread=10_000)
    acts = run.legal_actions()
    assert sum(a["type"] == "buy" and a["item"] == "card" for a in acts) == 5
    assert sum(a["type"] == "buy" and a["item"] == "keepsake" for a in acts) == 3
    assert sum(a["type"] == "remove" for a in acts) == len(run.deck)


def test_buying_a_card_adds_it_and_takes_the_thread():
    run = _shop(seed=4, thread=500)
    item = run.peddler["cards"][2]
    deck = len(run.deck)
    run.step({"type": "buy", "item": "card", "index": 2})
    assert run.thread == 500 - item["price"] and len(run.deck) == deck + 1 and run.deck[-1].card_id == item["id"]
    assert run.phase == "peddler" and {"type": "buy", "item": "card", "index": 2} not in run.legal_actions()
    assert run.public_state()["peddler"]["cards"][2]["sold"] is True


def test_buying_a_keepsake_gives_it_with_its_pickup_effect():
    run = _shop(seed=5, thread=1000)
    item = run.peddler["keepsakes"][0]
    run.step({"type": "buy", "item": "keepsake", "index": 0})
    assert item["id"] in run.relics and run.thread <= 1000 - item["price"] + 60     # +60 if it was a Spool
    assert run.keepsake_log[-1]["source"] == "peddler"


def test_card_removal_costs_75_then_25_more_each_time_once_per_visit():
    run = _shop(seed=6, thread=1000)
    assert run.public_state()["peddler"]["remove"]["price"] == 75
    first = run.deck[0].card_id
    n = len(run.deck)
    run.step({"type": "remove", "slot": 0})
    assert len(run.deck) == n - 1 and run.thread == 925 and run.removals == 1
    assert not any(a["type"] == "remove" for a in run.legal_actions())          # once per visit
    assert run.peddler["removed"] == first
    run.step({"type": "leave"})
    put_on(run, "peddler", row=9)
    assert run.public_state()["peddler"]["remove"]["price"] == 100
    run.step({"type": "remove", "slot": 0})
    assert run.thread == 825


def test_removal_never_shrinks_the_deck_below_the_minimum():
    run = Run("bastion", seed=7, map=True, opening_draft=False)
    run.thread = 1000
    del run.deck[CFG["remove"]["min_deck"]:]
    put_on(run, "peddler", row=8)
    assert not any(a["type"] == "remove" for a in run.legal_actions())
    assert run.public_state()["peddler"]["remove"]["can_remove"] is False


def test_leaving_logs_the_visit_and_returns_to_the_map():
    run = _shop(seed=8, thread=300)
    run.step({"type": "buy", "item": "card", "index": 0})
    run.step({"type": "remove", "slot": 0})
    run.step({"type": "leave"})
    assert run.phase == "path" and run.peddler is None
    e = run.path_log[-1]
    assert e["choice"] == "peddler" and e["kind"] == "peddler" and e["thread_in"] == 300
    assert e["spent"] == 300 - run.thread and e["thread"] == run.thread
    assert len(e["bought"]) == 1 and e["removed"] is not None
    assert len(e["stock"]["cards"]) == 5 and len(e["stock"]["keepsakes"]) == 3
    assert run.summary()["acts"]["shop_log"][-1]["act"] == run.act


def test_leaving_without_buying_is_fine():
    run = _shop(seed=9)
    run.step({"type": "leave"})
    assert run.phase == "path" and run.thread == 99 and run.path_log[-1]["bought"] == []


def test_public_state_shows_the_stall():
    p = _shop(seed=10, thread=60).public_state()["peddler"]
    assert p["thread"] == 60 and len(p["cards"]) == 5 and len(p["keepsakes"]) == 3
    for c in p["cards"]:
        assert {"name", "rarity", "text", "cost", "price", "sale", "sold", "can_buy"} <= set(c)
        assert c["can_buy"] == (c["price"] <= 60)
    assert {"price", "used", "can_remove", "min_deck"} <= set(p["remove"])
    json.dumps(p)


def test_the_discount_applies_to_the_shown_and_charged_price():
    run = _shop(seed=11, thread=1000)
    run._gain_keepsake("peddlers_favour")
    base = run.peddler["cards"][0]["price"]
    shown = run.public_state()["peddler"]["cards"][0]["price"]
    assert shown == round(base * 0.75)
    run.step({"type": "buy", "item": "card", "index": 0})
    assert run.thread == 1000 - shown


def test_playtest_schema_accepts_peddler_entries():
    from analysis.schema import NODE_KINDS, PATH_CHOICES, PATH_KEYS
    run = _shop(seed=12, thread=300)
    run.step({"type": "remove", "slot": 0})
    run.step({"type": "leave"})
    e = run.path_log[-1]
    assert "peddler" in NODE_KINDS and "peddler" in PATH_CHOICES and set(e) <= PATH_KEYS


# --- bots, CLI, web session ----------------------------------------------------------------------------------
def test_bots_remove_a_basic_card_first():
    run = _shop(seed=13, thread=200)
    bot = BOTS["greedy"](random.Random(0))
    a = bot.act(run)
    assert a["type"] == "remove"
    c = cards()[run.deck[a["slot"]].card_id]
    assert c.starter and c.owner == "shared"


def test_bots_leave_when_nothing_is_affordable():
    run = _shop(seed=13, thread=0)
    assert BOTS["healer"](random.Random(0)).act(run) == {"type": "leave"}


def test_bot_runs_use_the_peddler():
    used = Counter()
    for seed in range(12):
        run, bot = make_act_run(seed=seed, bot=("greedy", "healer", "turtle")[seed % 3])
        while not run.over:
            run.step(bot.act(run))
        for e in run.summary()["acts"]["shop_log"]:
            used["visits"] += 1
            used["bought"] += len(e["bought"])
            used["removed"] += e["removed"] is not None
    assert used["visits"] >= 4 and used["removed"] >= 2


def test_cli_renders_the_peddler():
    run = _shop(seed=14, thread=400)
    state, legal = run.public_state(), run.legal_actions()
    out = render_choice(state, legal)
    assert "Peddler" in out and "Thread: 400" in out and "Remove a card" in out
    assert all(describe(a, state) for a in legal)


@pytest.mark.parametrize("seed", [21])
def test_web_session_can_shop(seed):
    pytest.importorskip("numpy")
    from webgame.session import GameSession
    s = GameSession("bastion", seed=seed)
    r = s.run
    if r.phase == "blessing":             # A-041: Mother's gift comes first in the web game
        s.act(0)
    r.thread = 300
    put_on(r, "peddler", row=8)
    v = s.view()
    assert v["phase"] == "peddler" and "peddler" in v["state"] and {"type": "leave"} in v["legal_actions"]
    buy = next(a for a in v["legal_actions"] if a["type"] == "buy")
    v = json.loads(s.act_json(json.dumps(buy)))
    assert "error" not in v and v["state"]["thread"] < 300
    v = s.act({"type": "leave"})
    assert v["phase"] == "path"
