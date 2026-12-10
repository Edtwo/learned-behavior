"""Independent audit of the CP4 final rules (autonomous run, 2026-11-11):
A-005 rest after a won fight, A-003 class HP, A-002 Fog in the Hollow vs the neural wolf, A-004 friendly folk.
Written by the rules auditor; engine untouched.
"""
import json
import random
import re
from pathlib import Path

import pytest

from ai.gym_env import A_KAIROS, MnemosEnv
from engine import statuses as st
from engine.combat import tier_cfg
from engine.content import classes, mnemos_cfg
from engine.memory import Memory
from engine.mnemos import ScriptedPolicy
from engine.run import Run
from sim.bots import BOTS
from engine.combat import Fight
from engine.mnemos import FixedPolicy
from tests.conftest import make_fight, play


def helped_fight(helps, cls="bastion", mnemos_hp=100):
    f = Fight.quick(cls, policy=FixedPolicy(["gather"]), mnemos_hp=mnemos_hp)
    f.helps = dict(helps)
    f.start()
    return f

ROOT = Path(__file__).resolve().parent.parent


def win_fight(run, hp_before=None):
    """Win the current fight in one hit; return Red's HP at the instant the fight ended (before any rest)."""
    if hp_before is not None:
        run.fight.player.hp = hp_before
    f = run.fight
    f.mnemos.hp = 1
    bot = BOTS["greedy"](random.Random(0))
    while run.phase == "fight":
        run.step(bot.act(run))
    return f.player.hp


def go_to_round(run, n, choice="sanctum"):
    """Win fights (and take `choice` on path phases) until the fight of round n is running."""
    while run.round < n:
        win_fight(run)
        if run.phase == "relic":
            run.step({"type": "relic", "skip": True})
        else:
            run.step({"type": "path", "choice": choice})
    assert run.phase == "fight" and run.round == n


# ---------------------------------------------------------------- A-005 rest
def test_rest_is_not_given_after_the_last_fight():
    r = Run("hexweaver", seed=11)
    go_to_round(r, r.rounds)
    r.pop_events()
    win_fight(r, hp_before=5)
    assert r.phase == "won"
    assert r.hp == 5
    assert not any(e["type"] == "rest" for e in r.pop_events())


def test_rest_comes_before_the_path_choice_and_event_order():
    r = Run("trickster", seed=11)
    hp_end = win_fight(r, hp_before=5)
    assert r.phase == "path"
    assert r.hp == min(r.max_hp, hp_end + int(r.max_hp * tier_cfg(0)["rest_heal"]))
    kinds = [e["type"] for e in r.pop_events()]
    assert kinds.index("rest") < kinds.index("phase")
    # path_log hp_pct for the next choice reflects the rested HP
    hp_now = r.hp
    r.step({"type": "path", "choice": "sanctum"})
    assert r.path_log[-1]["hp_pct"] == round(hp_now / r.max_hp, 4)


def test_fight_log_keeps_the_pre_rest_hp_for_close_game_metrics():
    r = Run("bastion", seed=2)
    win_fight(r, hp_before=5)
    assert r.fight_log[-1]["player_hp_pct"] < 0.2          # not the rested value
    assert r.hp > 0.4 * r.max_hp


def test_rest_then_sanctum_stack_and_clamp():
    r = Run("bastion", seed=2)
    end = win_fight(r, hp_before=5)
    mx = classes()["bastion"].hp
    rest = int(mx * tier_cfg(0)["rest_heal"])
    assert r.hp == end + rest
    r.step({"type": "path", "choice": "sanctum"})
    assert r.hp == min(mx, end + rest + int(mx * tier_cfg(0)["sanctum_heal"]))   # sanctum, clamped at max


def test_rest_then_relic_round_heal_stack():
    r = Run("hexweaver", seed=5)
    go_to_round(r, 3)
    end = win_fight(r, hp_before=5)
    assert r.phase == "relic"
    rested = min(72, end + int(72 * tier_cfg(0)["rest_heal"]))      # A-054: Hedge Witch HP 80 -> 72
    assert r.hp == rested
    r.step({"type": "relic", "skip": True})
    assert r.hp == min(72, rested + 10)                     # int(72 * 0.15)


def test_rest_uses_max_hp_after_skip_reward():
    r = Run("bastion", seed=2)
    win_fight(r)
    r.step({"type": "path", "choice": "draft"})
    r.step({"type": "draft", "skip": True})                 # +5 max HP and +5 HP
    assert r.max_hp == 95
    end = win_fight(r, hp_before=5)
    assert r.hp == min(95, end + int(95 * tier_cfg(0)["rest_heal"]))   # uses 95, not 90


@pytest.mark.parametrize("cls,tier", [("trickster", 2), ("trickster", 3),
                                      ("hexweaver", 3), ("bastion", 1), ("bastion", 3)])
def test_rest_amounts_are_floored(cls, tier):
    r = Run(cls, tier=tier, seed=4)
    end = win_fight(r, hp_before=3)
    heal = int(classes()[cls].hp * tier_cfg(tier)["rest_heal"])      # int() floors
    assert r.hp == end + heal


def test_no_rest_on_a_timeout():
    r = Run("bastion", seed=2)
    r.fight.mnemos.hp = 10 ** 6
    r.fight.player.hp = 5
    r.fight.turn_limit = 1
    for _ in range(5):
        if r.phase != "fight":
            break
        r.step({"type": "end_turn"})
    if r.fight.result == "timeout":
        assert r.phase == "lost"
        assert not any(e["type"] == "rest" for e in r.pop_events())


def test_rest_heal_is_decreasing_and_positive_in_data():
    vals = [tier_cfg(t)["rest_heal"] for t in range(4)]
    assert vals == [0.5, 0.5, 0.4, 0.3]
    assert all(v > 0 for v in vals) and vals == sorted(vals, reverse=True)


# ---------------------------------------------------------------- A-003 class HP
def test_class_hp_values_and_fresh_runs():
    assert {k: v.hp for k, v in classes().items()} == {"bastion": 90, "hexweaver": 72, "trickster": 80}   # A-054
    for cid, hp in (("bastion", 90), ("hexweaver", 72), ("trickster", 80)):
        r = Run(cid, seed=1)
        assert r.hp == r.max_hp == hp
        assert r.fight.player.max_hp == hp


def test_gdd_class_hp_matches_data():
    text = (ROOT / "design" / "GDD.md").read_text(encoding="utf-8")
    hps = re.findall(r"^- \*\*HP:\*\* (\d+)", text, flags=re.M)
    assert [int(x) for x in hps] == [90, 80, 90]   # A-036: Stray HP 84 -> 90


def test_gdd_documents_tier_rest_and_it_matches_data():
    text = (ROOT / "design" / "GDD.md").read_text(encoding="utf-8")
    assert "50% at tiers 0 and 1, 40% at tier 2, 30% at tier 3" in text
    assert [mnemos_cfg()["tiers"][str(t)]["rest_heal"] for t in range(4)] == [0.5, 0.5, 0.4, 0.3]


def test_ambiguity_pin_tier3_sanctum_is_25_percent_in_data():
    # GDD tier table lists "Sanctum heals 25%" only on tier 2; the data also has 25% at tier 3.
    assert tier_cfg(3)["sanctum_heal"] == 0.25 and tier_cfg(2)["sanctum_heal"] == 0.25


# ---------------------------------------------------------------- A-002 Fog in the Hollow
def _trickster_fight_vs_scripted(extra_deck=("obscure",)):
    mem = Memory()
    for _ in range(40):
        mem.record({"intent_cat": "kairos", "hp_band": "high", "category": "defend"})
    f = make_fight(list(extra_deck), class_id="trickster", hp=900, mnemos_hp=5000, memory=mem)
    f.policy = ScriptedPolicy(random.Random(1))
    return f, mem


def test_obscure_card_sets_exactly_a_half_scale():
    f = make_fight(["obscure"], class_id="trickster", hp=900, mnemos_hp=500)
    play(f, "obscure")
    assert f.memory.peek_scale() == 0.5
    assert f.player.block == 5


def test_fog_covers_exactly_the_next_scripted_decision():
    f, mem = _trickster_fight_vs_scripted()
    f.end_turn()                                    # turn 2 now
    play(f, "obscure")
    f.end_turn()                                    # turn 3 intent: fogged
    assert f.turn == 3 and f.mnemos.intent["kind"] != "kairos"
    assert mem.peek_scale() == 1.0                  # used up
    f.end_turn()                                    # turn 4: sure again, the Pounce returns
    assert f.mnemos.intent["kind"] == "kairos"


def test_fog_played_before_the_pounce_is_even_allowed_is_still_used_up():
    f, mem = _trickster_fight_vs_scripted()
    play(f, "obscure")                              # turn 1
    f.end_turn()                                    # turn 2 decision eats the fog (Pounce not legal yet)
    assert mem.peek_scale() == 1.0
    f.end_turn()                                    # turn 3: no fog left, Pounce allowed
    assert f.mnemos.intent["kind"] == "kairos"


def _env_with_pounce_allowed():
    env = MnemosEnv(tier=0, opponents=["greedy"], classes=["trickster"])
    for seed in range(60):
        env.reset(seed=seed)
        for _ in range(6):
            if env.action_masks()[A_KAIROS]:
                return env
            _, _, term, trunc, _ = env.step(0)
            if term or trunc:
                break
    raise AssertionError("no decision with a legal Pounce")


def test_neural_fog_lifts_on_the_decision_after_and_stacks_do_not_last_longer():
    env = _env_with_pounce_allowed()
    env.fight.memory.scale_next(0.5)
    env.fight.memory.scale_next(0.5)                # Fog + Lantern in the same turn
    assert not env.action_masks()[A_KAIROS]
    _, _, term, trunc, _ = env.step(0)
    if not (term or trunc) and env.fight.awaiting_intent and env.fight.over is False:
        assert env.fight.memory.peek_scale() == 1.0
        k = mnemos_cfg()["kairos"]
        f = env.fight
        ready = f.turn >= k["min_turn"] and f.turn - f.mnemos.last_kairos_turn >= k["cooldown"]
        if ready and f.predict_next("kairos").samples > 0:
            assert env.action_masks()[A_KAIROS]


def test_neural_fogged_pounce_keeps_the_dimmed_label_out_of_play():
    # a fogged decision can never be a Pounce, so no Pounce with dimmed confidence ever exists
    env = _env_with_pounce_allowed()
    env.fight.memory.scale_next(0.5)
    _, _, _, _, info = env.step(A_KAIROS)
    assert info["illegal_action"] is True
    assert env.fight.mnemos.intent["kind"] != "kairos"


# ---------------------------------------------------------------- A-004 friendly folk
def test_default_run_has_no_folk_anywhere():
    r = Run("hexweaver", seed=9)
    assert r.folk is None and r.clearing == []
    assert r.fight.helps == {}
    assert not any(a["type"] == "help" for a in r.legal_actions())
    win_fight(r)
    assert not any(a.get("choice") == "clearing" for a in r.legal_actions())
    assert "folk" not in r.public_state() and "clearing" not in r.public_state()
    r.step({"type": "path", "choice": "sanctum"})
    assert "notices" not in r.last_intel and "tells" not in r.last_intel
    assert "folk" not in r.summary()


def test_npcs_on_never_touches_global_random_state():
    random.seed(1234)
    state = random.getstate()
    r = Run("trickster", seed=3, npcs=True)
    win_fight(r)
    if r.clearing:
        r.step({"type": "path", "choice": "clearing"})
        r.step(r.legal_actions()[0])
    assert random.getstate() == state


def _drive_with_clearing(seed, cls="bastion"):
    r = Run(cls, seed=seed, npcs=True)
    seen = {}
    while r.round < r.rounds:
        win_fight(r)
        if r.phase == "relic":
            assert r.clearing == []
            seen[r.round] = []
            r.step({"type": "relic", "skip": True})
            continue
        seen[r.round] = list(r.clearing)
        if r.clearing:
            r.step({"type": "path", "choice": "clearing"})
            acts = r.legal_actions()
            gifts = [a for a in acts if a["gift"]]
            r.step(gifts[0] if gifts else acts[0])
        else:
            r.step({"type": "path", "choice": "sanctum"})
    return r, seen


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_clearing_appears_only_on_path_rounds_and_rapport_stays_in_0_3(seed):
    r, seen = _drive_with_clearing(seed)
    assert set(seen) == {1, 2, 3, 4, 5, 6, 7}
    assert seen[3] == [] and seen[6] == []
    assert seen[1]                                          # (A-009: the apprentice may appear from round 1)
    assert all(0 <= v <= 3 for v in r.folk.rapport.values())
    # a friend at rapport 3 never comes back into a later Clearing
    maxed_at = {}
    for e in r.folk.log:
        if e["event"] == "visit" and e["rapport"] == 3:
            maxed_at.setdefault(e["npc"], e["round"])
    for npc, rnd in maxed_at.items():
        assert all(npc not in who for k, who in seen.items() if k > rnd)


def test_apprentice_help_is_a_plain_hit_and_ignores_exposed_and_might():
    # Ambiguity pin: "a normal attack" in NPCS.md, but the engine skips Exposed/Might for the apprentice.
    from engine.npcs import npc_defs
    f = helped_fight({"apprentice": 1}, "bastion", 100)
    st.add(f.mnemos, "exposed", 2)
    f.use_help("apprentice")
    assert f.mnemos.hp == 100 - npc_defs()["apprentice"]["help"]["amount"]


def test_apprentice_strike_can_open_the_third_eye():
    f = helped_fight({"apprentice": 1}, "bastion", 100)
    f.mnemos.hp = 55
    f.use_help("apprentice")
    assert f.mnemos.phase == 2


def test_salve_leaves_other_statuses_alone():
    f = helped_fight({"beekeeper": 1}, "bastion")
    st.add(f.player, "venom", 4)
    st.add(f.player, "exposed", 2)
    f.use_help("beekeeper")
    assert not st.has(f.player, "venom") and st.has(f.player, "exposed")


def test_help_is_spent_after_use_and_cannot_be_reused_in_the_same_fight():
    f = helped_fight({"apprentice": 1}, "bastion")
    f.use_help("apprentice")
    assert not f.can_help("apprentice")
    with pytest.raises(ValueError):
        f.use_help("apprentice")


def test_rapport_two_help_is_once_per_run_and_three_is_once_per_fight():
    from engine.npcs import Folk
    fk = Folk(1)
    fk.rapport["crow"] = 2
    assert fk.fight_helps() == {"crow": 1}
    fk.record_help("crow", 2, 3)
    assert fk.fight_helps() == {}
    fk.rapport["crow"] = 3
    assert fk.fight_helps() == {"crow": 1}
    fk.rapport["lamplighter"] = 1
    assert "lamplighter" not in fk.fight_helps()


def test_beekeeper_gift_then_skip_keeps_draft_size_consistent():
    r = Run("bastion", seed=2, npcs=True)
    win_fight(r)
    r.folk.present = ["beekeeper"]
    r.clearing = ["beekeeper"]
    r.step({"type": "path", "choice": "clearing"})
    r.step({"type": "visit", "npc": "beekeeper", "gift": True})
    assert r.folk.rapport["beekeeper"] == 2
    assert r.next_draft_size == 2
    win_fight(r)
    r.step({"type": "path", "choice": "draft"})
    assert len(r.offers) == 2


def test_gift_never_leaves_run_hp_below_one_or_max_hp_below_20():
    from engine.npcs import Folk
    r = Run("trickster", seed=2, npcs=True)
    fk = r.folk
    from engine.npcs import npc_defs
    lamp, crow = npc_defs()["lamplighter"]["gift"]["amount"], npc_defs()["crow"]["gift"]["amount"]
    r.hp = lamp
    assert not fk.can_gift("lamplighter", r)          # paying would leave 0 HP
    r.hp = lamp + 1
    assert fk.can_gift("lamplighter", r)
    r.max_hp = 20 + crow - 1
    assert not fk.can_gift("crow", r)                 # max HP would drop below 20
    r.max_hp = 20 + crow
    assert fk.can_gift("crow", r)
