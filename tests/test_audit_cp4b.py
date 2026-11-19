"""Independent audit of A-002 (Fog masks the Pounce), A-005 (rest after a won fight), A-003 (class HP, training
heal) and "npcs=False changes nothing" (design/AUTONOMOUS_DECISIONS.md, 2026-11-11)."""
import random

import numpy as np
import pytest

from ai.gym_env import A_KAIROS, ACTIONS, MnemosEnv
from ai.mnemos_policy import NeuralPolicy
from engine.combat import Fight, tier_cfg
from engine.content import classes, mnemos_cfg
from engine.memory import Memory
from engine.run import Run
from sim.bots import BOTS


# ----------------------------------------------------------------------------- helpers
class Recorder:
    """Stand-in model that always wants the Pounce and records the mask it was shown."""

    def __init__(self):
        self.masks, self.obs = [], []

    def predict(self, obs, action_masks=None, deterministic=True):
        self.masks.append(np.array(action_masks))
        self.obs.append(np.array(obs))
        if action_masks[A_KAIROS]:
            return np.int64(A_KAIROS), None
        return np.int64(ACTIONS.index("strike")), None


class CountingMemory(Memory):
    takes = 0

    def take_scale(self):
        type(self).takes += 1
        return super().take_scale()


def seeded(mem_cls=Memory, n=10):
    m = mem_cls()
    for _ in range(n):
        m.record({"intent_cat": "attack", "hp_band": "high", "category": "attack"})
    return m


def trickster_fight(deck=("obscure", "forget", "hold_fast"), mem=None):
    rec = Recorder()
    pol = NeuralPolicy(random.Random(0), model=rec)
    f = Fight.quick("trickster", list(deck), policy=pol, memory=mem or seeded(), mnemos_hp=100_000, hp=10_000)
    f.start()
    return f, rec


def slot(f, cid):
    return next(i for i, s in enumerate(f.player.slots) if s.card.id == cid)


def end_turns(f, n):
    for _ in range(n):
        f.step({"type": "end_turn"})


# ----------------------------------------------------------------------------- A-002
def test_control_without_fog_the_pounce_is_offered_on_turn_3():
    f, rec = trickster_fight()
    end_turns(f, 2)                                       # decision for turn 3 happens at the end of turn 2
    assert f.turn == 3 and rec.masks[-1][A_KAIROS]
    assert f.mnemos.intent["kind"] == "kairos"


def test_real_obscure_card_masks_the_pounce_for_exactly_one_decision():
    f, rec = trickster_fight()
    end_turns(f, 1)                                       # turn 2
    f.play(slot(f, "obscure"))
    assert f.memory.peek_scale() == 0.5
    end_turns(f, 1)                                       # decision for turn 3, fogged
    assert not rec.masks[-1][A_KAIROS]
    assert rec.masks[-1].sum() >= 9
    assert f.mnemos.intent["kind"] != "kairos"
    assert f.memory.peek_scale() == 1.0                   # consumed
    end_turns(f, 1)                                       # decision for turn 4: fog is over
    assert rec.masks[-1][A_KAIROS] and f.mnemos.intent["kind"] == "kairos"


def test_the_model_is_shown_the_dimmed_confidence_in_its_observation():
    f, rec = trickster_fight()
    end_turns(f, 1)
    view = NeuralPolicy(random.Random(0), model=Recorder())._view
    view.fight = f
    clear = view._obs()
    f.memory.scale_next(0.5)
    fogged = view._obs()
    diff = np.flatnonzero(clear != fogged)
    assert len(diff) == 1 and fogged[diff[0]] == np.float32(clear[diff[0]] * 0.5)
    assert f.memory.peek_scale() == 0.5                   # reading the observation does not consume


def test_stacked_fog_still_masks_and_is_consumed_once():
    f, rec = trickster_fight(mem=seeded(CountingMemory))
    CountingMemory.takes = 0
    end_turns(f, 1)
    f.memory.scale_next(0.5)
    f.memory.scale_next(0.5)
    before = CountingMemory.takes
    end_turns(f, 1)
    assert not rec.masks[-1][A_KAIROS]
    assert CountingMemory.takes - before == 1             # one decision, one consumption
    assert f.memory.peek_scale() == 1.0


def test_obscure_on_consecutive_turns_fogs_each_following_decision():
    f, rec = trickster_fight()
    end_turns(f, 1)                                       # turn 2
    for expected_turn in (3, 4, 5):
        f.player.slots[slot(f, "obscure")].cooldown_left = 0   # allow back-to-back plays
        f.play(slot(f, "obscure"))
        end_turns(f, 1)
        assert f.turn == expected_turn
        assert not rec.masks[-1][A_KAIROS], expected_turn
        assert f.mnemos.intent["kind"] != "kairos"
        assert f.memory.peek_scale() == 1.0
    end_turns(f, 1)                                       # no Fog played this turn -> Pounce is back
    assert f.mnemos.intent["kind"] == "kairos"


def test_scale_is_taken_once_per_decision_across_a_fogged_fight():
    mem = seeded(CountingMemory)
    CountingMemory.takes = 0
    f, rec = trickster_fight(mem=mem)
    decisions = 1                                         # the decision made at start()
    for t in range(5):
        if t in (1, 2):
            f.player.slots[slot(f, "obscure")].cooldown_left = 0
            f.play(slot(f, "obscure"))
        end_turns(f, 1)
        decisions += 1
    assert CountingMemory.takes == decisions


def test_obscure_plus_forget_same_turn_no_pounce_next_two_decisions_and_scale_used_up():
    f, rec = trickster_fight()
    end_turns(f, 1)                                       # turn 2
    n_before = len(f.memory.records)
    f.play(slot(f, "obscure"))
    f.play(slot(f, "forget"))
    assert len(f.memory.records) < n_before               # Forget really erased turns
    end_turns(f, 1)                                       # decision for turn 3
    assert f.mnemos.intent["kind"] != "kairos" and not rec.masks[-1][A_KAIROS]
    assert f.memory.peek_scale() == 1.0
    end_turns(f, 1)                                       # decision for turn 4: Forget's own 2-turn lockout
    assert f.mnemos.intent["kind"] != "kairos"


def test_obscure_plus_forget_can_empty_memory_and_fog_does_not_crash():
    f, rec = trickster_fight(mem=seeded(n=3))
    f.play(slot(f, "obscure"))                            # turn 1: fog; memory is tiny
    f.play(slot(f, "forget"))
    end_turns(f, 6)
    assert f.memory.peek_scale() == 1.0 and not f.over


# ----------------------------------------------------------------------------- A-005 rest
def win_fight(run, bot="greedy"):
    run.fight.mnemos.hp = 1
    b = BOTS[bot](random.Random(0))
    while run.phase == "fight":
        run.step(b.act(run))


def events_of(run, kind):
    return [e for e in run.events if e["type"] == kind]


@pytest.mark.parametrize("tier", range(4))
@pytest.mark.parametrize("cls", ["bastion", "hexweaver", "trickster"])
def test_rest_emitted_before_phase_event_and_matches_formula(tier, cls):
    r = Run(cls, tier=tier, seed=1)
    r.fight.player.hp = 3
    win_fight(r)
    exp = int(r.max_hp * tier_cfg(tier)["rest_heal"])
    kinds = [e["type"] for e in r.events]
    assert kinds.index("rest") < max(i for i, k in enumerate(kinds) if k == "phase")
    assert events_of(r, "rest")[-1]["healed"] == exp
    assert r.phase in ("path", "relic") and r.hp == 3 + exp
    assert r.fight_log[-1]["player_hp_pct"] == round(3 / r.max_hp, 4)   # the fight log is the pre-rest HP


def test_rest_rounds_down_not_up():
    r = Run("trickster", tier=2, seed=1)                  # A-036: Stray HP is 90 now (90 * 0.4 is whole), so use max_hp 91: not a whole number, floor
    r.max_hp = 91
    exact = 91 * tier_cfg(2)["rest_heal"]
    assert exact != int(exact)
    r.fight.player.hp = 1
    win_fight(r)
    assert r.hp == 1 + int(exact)


def test_final_round_win_gives_no_rest():
    r = Run("bastion", seed=1)
    r.rounds = 1
    r.fight.player.hp = 5
    win_fight(r)
    assert r.phase == "won" and r.hp == 5
    assert not events_of(r, "rest")


def test_full_winning_run_rests_exactly_rounds_minus_one_times():
    r = Run("bastion", seed=2)
    while not r.over:
        if r.phase == "fight":
            win_fight(r)
        elif r.phase == "relic":
            r.step({"type": "relic", "skip": True})
        else:
            r.step({"type": "path", "choice": "sanctum"})
    assert r.phase == "won"
    assert len(events_of(r, "rest")) == r.rounds - 1


def test_timeout_gives_no_rest():
    r = Run("bastion", seed=1)
    r.fight.turn_limit = 1
    r.fight.player.hp = 5
    r.fight.mnemos.hp = 10_000
    while r.phase == "fight":
        r.step({"type": "end_turn"})
    assert r.fight.result in ("timeout", "loss")
    if r.fight.result == "timeout":
        assert r.phase == "lost"
    assert not events_of(r, "rest") and r.hp == r.fight.player.hp


def test_rest_uses_max_hp_raised_by_a_skipped_draft():
    r = Run("hexweaver", seed=1)
    r.fight.player.hp = 5
    win_fight(r)
    r.step({"type": "path", "choice": "draft"})
    r.step({"type": "draft", "skip": True})
    assert r.max_hp == classes()["hexweaver"].hp + 5
    r.fight.player.hp = 5
    r.events.clear()
    win_fight(r)
    assert events_of(r, "rest")[-1]["healed"] == int(r.max_hp * tier_cfg(0)["rest_heal"])
    assert r.hp == 5 + int(r.max_hp * tier_cfg(0)["rest_heal"])


def test_rest_then_sanctum_is_capped_at_max_hp():
    r = Run("bastion", seed=1)
    r.fight.player.hp = r.max_hp - 10
    win_fight(r)
    assert r.hp == r.max_hp                                # the rest overflows, capped
    r.step({"type": "path", "choice": "sanctum"})
    assert events_of(r, "sanctum")[-1]["healed"] == 0
    assert r.fight.player.hp == r.max_hp


def test_rest_then_sanctum_stacks_when_hurt():
    r = Run("bastion", seed=1)
    r.fight.player.hp = 1
    win_fight(r)
    rest = int(r.max_hp * tier_cfg(0)["rest_heal"])
    r.step({"type": "path", "choice": "sanctum"})
    assert r.fight.player.hp == 1 + rest + int(r.max_hp * tier_cfg(0)["sanctum_heal"])


def test_rest_then_relic_round_heal_stacks_and_is_capped():
    r = Run("bastion", seed=1)
    r.round = 2                                            # next won fight is round 3 (a relic round)
    r.rounds = 8
    r._start_next_fight()
    assert r.round == 3
    r.fight.player.hp = 1
    win_fight(r)
    assert r.phase == "relic"
    rest = int(r.max_hp * tier_cfg(0)["rest_heal"])
    assert r.hp == 1 + rest
    r.step({"type": "relic", "skip": True})
    heal = int(r.max_hp * mnemos_cfg()["relic_round_heal"])
    assert r.fight.player.hp == min(r.max_hp, 1 + rest + heal)


def test_lost_fight_has_zero_hp_and_no_rest():
    r = Run("trickster", tier=3, seed=1)
    r.fight.player.hp = 1
    r.fight.player.block = 0
    while r.phase == "fight":
        r.step({"type": "end_turn"})
    assert r.phase == "lost" and r.hp == 0 and not events_of(r, "rest")


# ----------------------------------------------------------------------------- A-003
def test_class_hp_values():
    assert (classes()["bastion"].hp, classes()["hexweaver"].hp, classes()["trickster"].hp) == (90, 80, 90)   # A-036


@pytest.mark.parametrize("cls,hp", [("bastion", 90), ("hexweaver", 80), ("trickster", 90)])   # A-036
def test_runs_and_fights_start_at_the_class_hp(cls, hp):
    r = Run(cls, seed=0)
    assert r.max_hp == r.hp == hp == r.fight.player.max_hp == r.fight.player.hp


@pytest.mark.parametrize("tier", range(4))
@pytest.mark.parametrize("cls", ["bastion", "hexweaver", "trickster"])
def test_training_between_fight_heal(tier, cls):
    env = MnemosEnv(tier=tier, opponents=["greedy"], classes=[cls], fights_per_episode=3)
    env.reset(seed=4)
    mx = env.fight.player.max_hp
    rest = mnemos_cfg()["tiers"][str(tier)]["rest_heal"]
    for start in (1, mx // 2, mx - 1, mx):
        env.fight.player.hp = start
        env._next_fight()
        assert env.fight.player.hp == min(mx, start + int(mx * max(0.30, rest + 0.10))), (tier, start)
        assert env.fight.player.max_hp == mx


def test_training_heal_is_never_below_30_percent_and_follows_rest_plus_10():
    # rest 0.5/0.5/0.4/0.3 + 0.10, floored at 0.30: 0.6, 0.6, 0.5, 0.4
    got = [max(0.30, mnemos_cfg()["tiers"][str(t)]["rest_heal"] + 0.10) for t in range(4)]
    assert got == pytest.approx([0.6, 0.6, 0.5, 0.4])


# ----------------------------------------------------------------------------- npcs=False
def test_npcs_off_by_default_changes_nothing():
    r = Run("hexweaver", seed=5)
    assert r.folk is None and r.clearing == []
    assert r.fight.helps == {} and r.fight.helps_used == []
    assert not any(a["type"] == "help" for a in r.legal_actions())
    assert r.fight.public_state()["helps"] == [] if hasattr(r.fight, "public_state") else True
    win_fight(r)
    assert r.phase == "path" and r.clearing == []
    assert {"type": "path", "choice": "clearing"} not in r.legal_actions()
    assert all(a["type"] == "path" and a["choice"] in ("draft", "forge", "sanctum") for a in r.legal_actions())
    with pytest.raises(ValueError):
        r.step({"type": "path", "choice": "clearing"})
    assert not any(e["type"] == "visit" for e in r.events)


def test_npcs_off_runs_have_no_folk_in_intel_or_later_fights():
    r = Run("bastion", seed=7)
    for _ in range(3):
        win_fight(r)
        if r.phase == "relic":
            r.step({"type": "relic", "skip": True})
        else:
            r.step({"type": "path", "choice": "sanctum"})
        assert r.fight.helps == {}
        assert not any(a["type"] == "help" for a in r.fight.legal_actions())
        assert r.last_intel is None or ("notices" not in r.last_intel and "tells" not in r.last_intel)
