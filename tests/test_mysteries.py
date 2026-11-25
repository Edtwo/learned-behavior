"""The ? stops ("Mysteries", A-031): node mix, what a ? turns into, every event's data, each kind of outcome op,
requirements, logging, and full bot runs. Act mode only."""
import random
from collections import Counter

import pytest

from engine.acts import acts_cfg, generate_act
from engine.mysteries import CARD_OPS, event_defs, events_cfg
from engine.run import Run
from sim.play_cli import render_choice
from tests.act_helpers import make_act_run, play_until

KNOWN_OPS = {"curse", "heal", "lose_hp", "max_hp", "thread", "card", "card_reward", "upgrade", "upgrade_random", "remove",
             "transform", "keepsake", "debuff", "fight", "chance"}


def _ops(ops):
    for e in ops:
        yield e
        if e["op"] == "chance":
            yield from _ops(e["pass"])
            yield from _ops(e["fail"])


def at_event(ev_id, seed=0, **kw):
    """An act-mode run standing on a made-up ? node with this event showing."""
    run = Run("bastion", seed=seed, map=True, **kw)
    run._node = {"id": "test-mystery", "row": 8, "col": 0, "kind": "mystery"}
    run._mystery_as = "event"
    run._begin_event(ev_id, random.Random(seed))
    return run


def choose(run, choice_id):
    choices = event_defs()[run.mystery["id"]]["choices"]
    i = next(i for i, c in enumerate(choices) if c["id"] == choice_id)
    run.step({"type": "mystery", "choice": i})


class Fixed(random.Random):
    """A seeded generator whose random() (the gamble's roll) always returns this value."""
    def __init__(self, x):
        super().__init__(0)
        self.x = x

    def random(self):
        return self.x


# ---------------- data ----------------
def test_every_event_is_well_formed():
    defs = event_defs()
    pooled = [e for p in events_cfg()["pools"].values() for e in p]
    assert sorted(pooled) == sorted(defs) and len(set(pooled)) == len(pooled)    # every event in exactly one pool
    assert len(defs) >= 12
    for act in ("1", "2", "3"):
        assert len(events_cfg()["pools"][act]) >= 3
    for eid, d in defs.items():
        assert d["title"] and 2 <= d["text"].count(".") + d["text"].count("?") + d["text"].count("!") <= 6, eid
        assert 2 <= len(d["choices"]) <= 3, eid
        assert any(not c.get("requires") for c in d["choices"]), f"{eid}: a choice anyone can take"
        for c in d["choices"]:
            assert c["label"] and c["result"]
            ops = list(_ops(c["outcome"]))
            assert {e["op"] for e in ops} <= KNOWN_OPS, (eid, c["id"])
            fights = [i for i, e in enumerate(c["outcome"]) if e["op"] == "fight"]
            assert not fights or fights == [len(c["outcome"]) - 1], "a fight is always the last op"


def test_about_a_fifth_of_the_nodes_are_mysteries():
    c = Counter(n["kind"] for s in range(60) for a in (1, 2, 3) for n in generate_act(s, a)["nodes"]
                if n["kind"] not in ("start",) and not n.get("boss"))
    share = c["mystery"] / sum(c.values())
    assert 0.18 <= share <= 0.27, share


def test_a_mystery_turns_into_an_event_most_of_the_time():
    became = Counter()
    for s in range(150):
        run = Run("bastion", seed=s, map=True)
        run._visit_node({"id": f"a1r3c{s % 3}", "row": 3, "col": 0, "kind": "mystery"})
        became[run._mystery_as] += 1
        assert run.phase in ("mystery", "fight", "peddler", "relic", "path")
    assert became["event"] > 100 and became["fight"] > 0
    assert set(became) <= {"event", "fight", "peddler", "treasure"}


def test_events_never_repeat_and_come_from_the_act_pool():
    run = Run("bastion", seed=3, map=True)
    seen = []
    pool = events_cfg()["pools"]["1"] + events_cfg()["pools"]["shared"]
    for k in range(len(pool)):
        run._node = {"id": f"x{k}", "row": 3, "col": 0, "kind": "mystery"}
        from engine.mysteries import pick_event
        e = pick_event(random.Random(k), 1, run.events_seen)
        run.events_seen.append(e)
        seen.append(e)
    assert len(set(seen)) == len(pool)
    assert set(seen) == set(pool)
    assert pick_event(random.Random(9), 1, run.events_seen) is None      # all met: the ? becomes a beast


# ---------------- choices and outcomes ----------------
def test_choices_are_legal_actions_and_in_the_public_state():
    run = at_event("wishing_well")
    st = run.public_state()
    assert st["phase"] == "mystery" and st["mystery"]["title"] == "The Wishing Well"
    legal = run.legal_actions()
    avail = [c["index"] for c in st["mystery"]["choices"] if c["available"]]
    assert [a["choice"] for a in legal] == avail
    assert "Drop in 30 thread" in render_choice(st, legal)


def test_a_choice_you_cannot_pay_for_is_not_offered():
    run = at_event("wishing_well")
    run.thread = 29
    assert {"type": "mystery", "choice": 0} not in run.legal_actions()
    run.thread = 30
    assert {"type": "mystery", "choice": 0} in run.legal_actions()
    run.hp = 6                                       # "climb" needs more than 6 HP
    assert {"type": "mystery", "choice": 1} not in run.legal_actions()
    with pytest.raises(ValueError):
        run.step({"type": "mystery", "choice": 1})


def test_paying_thread_for_max_hp_and_the_log():
    run = at_event("wishing_well")
    t, m = run.thread, run.max_hp
    choose(run, "pay")
    assert run.thread == t - 30 and run.max_hp == m + 7 and run.thread_spent == 30
    assert run.phase == "path"
    e = run.path_log[-1]
    assert e["choice"] == "event" and e["event"] == "wishing_well" and e["option"] == "pay"
    assert e["kind"] == "mystery" and e["mystery"] == "event" and "max_hp:+7" in e["outcome"]
    assert run.summary()["acts"]["events"][-1]["option"] == "pay"


def test_lose_hp_and_a_keepsake():
    run = at_event("wishing_well")
    hp = run.hp
    choose(run, "climb")
    assert run.hp == hp - 6 and len(run.relics) == 1
    assert run.keepsake_log[-1]["source"] == "event"


def test_remove_a_card_asks_which_card():
    run = at_event("hunters_snare")
    n = len(run.deck)
    choose(run, "free")
    assert run.phase == "mystery" and run.public_state()["mystery"]["card_op"] == "remove"
    assert [a["slot"] for a in run.legal_actions()] == list(range(n))
    gone = run.deck[2].card_id
    run.step({"type": "mystery", "slot": 2})
    assert len(run.deck) == n - 1 and run.phase == "path"
    assert f"removed:{gone}" in run.path_log[-1]["outcome"]


def test_remove_is_not_offered_below_the_minimum_deck():
    run = at_event("hunters_snare")
    run.deck = run.deck[:5]
    assert {"type": "mystery", "choice": 0} not in run.legal_actions()


def test_upgrade_and_transform():
    run = at_event("gate_lantern")
    choose(run, "ask")
    run.step({"type": "mystery", "slot": 0})
    assert run.deck[0].upgraded
    run = at_event("scarecrow")
    old = run.deck[1].card_id
    choose(run, "swap")
    run.step({"type": "mystery", "slot": 1})
    assert run.deck[1].card_id != old and not run.deck[1].upgraded
    assert run.path_log[-1]["outcome"][0].startswith(f"transformed:{old}>")


def test_card_reward_from_an_event_is_not_a_second_path_entry():
    run = at_event("bakers_door")
    choose(run, "carry")
    assert run.phase == "draft" and run.public_state()["draft_source"] == "event"
    n = len(run.path_log)
    run.step({"type": "draft", "pick": 0, "replace": None})
    assert len(run.path_log) == n and run.draft_log[-1]["source"] == "event" and run.phase == "path"


def test_rare_card_reward_offers_only_rares():
    run = at_event("mirror_pond")
    choose(run, "take_hand")
    from engine.content import cards
    assert run.offers and all(cards()[c].rarity == "rare" for c in run.offers)


def test_a_gamble_uses_the_event_dice():
    run = at_event("mushroom_ring")
    run.mystery["rng"] = Fixed(0.0)                   # pass
    choose(run, "step_in")
    assert sum(c.upgraded for c in run.deck) == 2 and "chance:pass" in run.path_log[-1]["outcome"]
    run = at_event("mushroom_ring")
    run.mystery["rng"] = Fixed(0.99)                  # fail
    hp = run.hp
    choose(run, "step_in")
    assert run.hp == hp - 8 and "chance:fail" in run.path_log[-1]["outcome"]


def test_a_debuff_waits_for_the_next_fight():
    run = at_event("mushroom_ring")
    choose(run, "eat")
    assert run.public_state()["next_fight_debuffs"] == [{"status": "sapped", "amount": 2}]
    run._node = {"id": "a1r4c0", "row": 4, "col": 0, "kind": "fight"}
    run._start_beast()
    assert run.fight.player.statuses.get("sapped") == 2 and run.next_fight_debuffs == []


def test_an_event_can_start_an_elite_fight():
    run = at_event("den_of_bones")
    choose(run, "wake")
    assert run.phase == "fight" and run.enemy_kind == "elite"
    assert [e["choice"] for e in run.path_log[-2:]] == ["event", "elite"]
    assert run.path_log[-1]["mystery"] == "event"


def test_an_event_never_kills():
    run = at_event("crossroads_dice")
    run.hp = 7
    choose(run, "blood")
    assert run.hp == 1


def test_card_ops_list():
    assert set(CARD_OPS) == {"remove", "upgrade", "transform"}


# ---------------- whole runs ----------------
@pytest.mark.parametrize("bot", ["healer", "greedy", "random", "turtle"])
def test_bots_play_whole_act_runs_with_mysteries(bot):
    met = 0
    for seed in range(4):
        run, b = make_act_run(seed=seed, bot=bot)
        play_until(run, b, lambda r: False)
        met += len(run.event_log)
        for e in run.path_log:
            if e.get("kind") == "mystery":
                assert e["mystery"] in ("event", "fight", "peddler", "treasure")
    assert met > 0


def test_mystery_weights_are_in_the_data():
    assert acts_cfg()["node_weights"]["mystery"] > 0
    assert sum(acts_cfg()["mystery"]["turns_into"].values()) == 100


def test_the_web_session_plays_a_mystery():
    """webgame/session.py needs nothing special: the event is a phase with legal actions like any other."""
    from webgame.session import GameSession
    for seed in range(40):
        s = GameSession("bastion", seed=seed)
        bot = __import__("sim.bots", fromlist=["BOTS"]).BOTS["healer"](random.Random(seed))
        for _ in range(4000):
            v = s.view()
            if v["done"]:
                break
            if v["phase"] == "mystery":
                assert v["state"]["mystery"]["choices"] and v["legal_actions"]
                v = s.act(0)
                assert "error" not in v
                return
            s.act(bot.act(s.run))
    raise AssertionError("no seed reached a mystery")
