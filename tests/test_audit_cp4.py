"""CP4 audit: landed-Pounce x2, multi-fight gym episodes, NumPy policy inference."""
import random

import numpy as np
import pytest

from ai.gym_env import ACTIONS, MnemosEnv
from ai.mnemos_policy import NeuralPolicy, masked_probs, policy_logits
from engine import statuses as st
from engine.combat import tier_cfg
from engine.content import cards, mnemos_cfg
from tests.conftest import make_fight, play

K = mnemos_cfg()["kairos"]
C = K["counters"]
CAP = mnemos_cfg()["kairos"].get("max_damage", 10**9)   # CP4: one Pounce deals at most this
X = K["hit_mult"]


def pounce(deck, pred, **kw):
    # draw pile (A-015): a hand that allows only one kind of turn is "forced" and a Pounce on it is no real read.
    # A deck of only defend cards gets a Flicker (never played) so attacking was also possible.
    if all(cards()[c].tag == "defend" for c in deck):
        deck = list(deck) + ["flicker"]
    return make_fight(deck, intents=[("kairos", pred), "gather"], **kw)


# ---------------------------------------------------------------- Pounce x2
def test_hit_mult_is_two():
    assert X == 2


def test_multiplier_applied_once_defend():
    f = pounce(["rampart"], "defend")
    play(f, "rampart")
    f.end_turn()
    assert f.player.hp == f.player.max_hp - 2 * C["defend"]["damage"]


def test_normal_attack_not_doubled():
    f = make_fight(["rampart"], intents=["crush", "gather"])
    f.end_turn()
    assert f.player.hp == f.player.max_hp - 11


def test_miss_deals_no_damage_and_staggers():
    f = pounce(["flicker"], "defend")
    play(f, "flicker")
    f.end_turn()
    assert f.player.hp == f.player.max_hp and st.has(f.mnemos, "staggered")


@pytest.mark.parametrize("tier", [0, 1, 2, 3])
def test_tier_dmg_mult_then_double(tier):
    f = pounce(["rampart"], "defend", tier=tier)
    play(f, "rampart")
    f.end_turn()
    base = int(C["defend"]["damage"] * tier_cfg(tier)["dmg_mult"])
    assert f.player.hp == f.player.max_hp - 2 * base


def test_might_added_before_doubling():
    f = pounce(["rampart"], "defend")
    st.add(f.mnemos, "might", 2)
    play(f, "rampart")
    f.end_turn()
    assert f.player.hp == f.player.max_hp - 2 * (C["defend"]["damage"] + 2)


def test_player_exposed_before_doubling():
    f = pounce(["rampart"], "defend")
    st.add(f.player, "exposed", 2)
    play(f, "rampart")
    f.end_turn()
    assert f.player.hp == f.player.max_hp - min(CAP, 2 * int(C["defend"]["damage"] * 1.5))


def test_sapped_boss_before_doubling():
    f = pounce(["rampart"], "defend")
    st.add(f.mnemos, "sapped", 2)
    play(f, "rampart")
    f.end_turn()
    assert f.player.hp == f.player.max_hp - 2 * int(C["defend"]["damage"] * 0.75)


def test_setup_unweave_strips_sapped_so_no_sap_penalty():
    f = pounce(["weak_point"], "setup")
    st.add(f.mnemos, "sapped", 2)
    play(f, "weak_point")
    f.end_turn()
    assert f.player.hp == f.player.max_hp - 2 * C["setup"]["damage"]


def test_shatter_removes_block_first_then_full_double_damage():
    f = pounce(["rampart"], "defend")
    play(f, "rampart")
    f.player.block += 100          # huge block: Tear the Cloak still breaks it all
    f.end_turn()
    assert f.player.hp == f.player.max_hp - 2 * C["defend"]["damage"]


def test_block_absorbs_doubled_attack_pounce():
    f = pounce(["flicker"], "attack")
    play(f, "flicker")
    f.player.block = 5
    f.end_turn()
    assert f.player.hp == f.player.max_hp - (2 * C["attack"]["min_damage"] - 5)


def test_turnabout_zero_damage_dealt_uses_minimum_doubled():
    f = pounce(["rampart"], "attack")   # player predicted attack but actually played nothing attacking
    # an attack read needs category attack; play flicker into a fully blocking Mnemos so dealt counts blocked
    f = pounce(["flicker"], "attack")
    f.mnemos.block = 50
    play(f, "flicker")
    f.end_turn()
    dealt = 6
    exp = 2 * max(C["attack"]["min_damage"], int(dealt * C["attack"]["reflect"]))
    assert f.player.hp == f.player.max_hp - exp


def test_turnabout_reflect_big_damage_doubled():
    f = pounce(["sharp_recall", "flicker"], "attack")
    play(f, "sharp_recall")
    play(f, "flicker")
    f.end_turn()
    assert f.player.hp == f.player.max_hp - 2 * max(C["attack"]["min_damage"], int(18 * C["attack"]["reflect"]))


def test_unmend_doubles_whole_amount():
    f = pounce(["mend"], "heal", hp=67)
    play(f, "mend")
    f.end_turn()
    # A-043: Honey Cake heals 8 (was 9), so 75 and 8 healed
    assert f.player.hp == 75 - min(CAP, 2 * (C["heal"]["damage"] + C["heal"]["per_heal"] * 8))


def test_unweave_halves_venom_once():
    f = pounce(["weak_point"], "setup")
    st.add(f.mnemos, "venom", 5)
    play(f, "weak_point")
    f.end_turn()
    # 5//2 = 2, then at most one venom tick at the next turn start
    assert f.mnemos.statuses.get("venom", 0) <= 2


def test_lethe_auto_miss_no_damage():
    f = make_fight(["rampart"], intents=[("kairos", "defend"), "gather"], relics=("glass_of_lethe",))
    play(f, "rampart")
    f.end_turn()
    assert f.player.hp == f.player.max_hp and st.has(f.mnemos, "staggered")


def test_thornwall_triggers_once_per_pounce():
    f = pounce(["rampart"], "defend", mnemos_hp=100)
    f.player.rituals["thornwall"] = 3
    play(f, "rampart")
    f.end_turn()
    assert f.mnemos.hp == 100 - 3


def test_lethal_pounce_ends_fight_as_loss_no_thorns():
    f = pounce(["rampart"], "defend", hp=10)
    f.player.rituals["thornwall"] = 3
    play(f, "rampart")
    f.end_turn()
    assert f.over and f.result == "loss" and f.player.hp == 0
    assert f.mnemos.hp == 100


# ---------------------------------------------------------------- gym
def run_episode(env, seed, n=2000, pick=None):
    env.reset(seed=seed)
    rng = random.Random(seed)
    log, done, steps = [], False, 0
    while not done and steps < n:
        legal = np.flatnonzero(env.action_masks())
        a = int(rng.choice(legal.tolist()))
        obs, r, term, trunc, info = env.step(a)
        log.append((a, round(r, 6), info.get("fight_done", {}).get("result")))
        done = term or trunc
        steps += 1
    return log, info


def test_default_env_single_fight():
    env = MnemosEnv(tier=0)
    log, info = run_episode(env, 3)
    assert sum(1 for *_, res in log if res) == 1
    assert env.fights_per_episode == 1


def test_multi_fight_rewards_and_termination():
    env = MnemosEnv(tier=0, fights_per_episode=3, classes=["bastion"])
    log, info = run_episode(env, 5)
    results = [res for *_, res in log if res]
    assert 1 <= len(results) <= 3
    # one +-1 reward per finished fight (no shaping, no illegal actions)
    nonzero = [r for _, r, _ in log if r != 0]
    assert len(nonzero) == len(results) and all(abs(r) == 1 for r in nonzero)
    # all but the last finished fight were Mnemos losses (player wins) and episode ended on loss or after 3
    assert all(r == "win" for r in results[:-1])
    assert results[-1] == "loss" or len(results) == 3


def test_memory_persists_round_increases_and_heal():
    env = MnemosEnv(tier=0, fights_per_episode=3, classes=["bastion"])
    for seed in range(30):
        env.reset(seed=seed)
        mem = env.memory
        r0 = env.fight.round_no
        rng = random.Random(seed)
        while True:
            hp_before = None
            legal = np.flatnonzero(env.action_masks())
            _, _, term, trunc, info = env.step(int(rng.choice(legal.tolist())))
            if term or trunc:
                break
            if "fight_done" in info:
                f = env.fight
                assert env.memory is mem and f.memory is mem
                assert f.round_no == r0 + env.fight_index
                assert f.player.hp <= f.player.max_hp
                assert len(mem.records) > 0
        return
    pytest.skip()


def test_player_heals_30pct_between_fights():
    env = MnemosEnv(tier=0, fights_per_episode=2, classes=["bastion"])
    for seed in range(60):
        env.reset(seed=seed)
        rng = random.Random(seed)
        while True:
            prev_f = env.fight
            legal = np.flatnonzero(env.action_masks())
            _, _, term, trunc, info = env.step(int(rng.choice(legal.tolist())))
            if term or trunc:
                break
            if "fight_done" in info:
                exp = min(prev_f.player.max_hp, prev_f.player.hp + int(prev_f.player.max_hp * 0.3))
                assert env.fight.player.hp == exp
                return
    pytest.skip("no player win in 60 seeds")


def test_multi_fight_deterministic():
    a = run_episode(MnemosEnv(tier=1, fights_per_episode=3), 11)[0]
    b = run_episode(MnemosEnv(tier=1, fights_per_episode=3), 11)[0]
    assert a == b


def test_fights_per_episode_clamped():
    assert MnemosEnv(fights_per_episode=0).fights_per_episode == 1


def test_unknown_player_model_raises():
    with pytest.raises(ValueError):
        MnemosEnv(player_model="nope").reset(seed=0)


# ---------------------------------------------------------------- policy
@pytest.fixture
def npz_policy(tmp_path):
    env = MnemosEnv()
    n = env.obs_size
    rng = np.random.default_rng(0)
    p = tmp_path / "p.npz"
    np.savez(p, W0=rng.normal(size=(n, 16)).astype(np.float32), b0=np.zeros(16, np.float32),
             W_out=rng.normal(size=(16, len(ACTIONS))).astype(np.float32),
             b_out=np.zeros(len(ACTIONS), np.float32))
    return str(p)


def test_masked_probs_illegal_zero_and_normalized():
    mask = np.array([True, False] * 5 + [True])
    pr = masked_probs(np.random.default_rng(1).normal(size=11) * 50, mask)
    assert np.all(pr[~mask] == 0) and abs(pr.sum() - 1) < 1e-6


def test_masked_probs_single_legal():
    mask = np.zeros(11, bool)
    mask[4] = True
    assert masked_probs(np.arange(11.0), mask)[4] == 1.0


def _drive(pol, seed, steps=40):
    f = make_fight(["flicker"], intents=["strike"])
    f2 = None
    from engine.combat import Fight
    f2 = Fight.quick("bastion", ["flicker", "rampart"], mnemos_hp=400, policy=pol)
    f2.start()
    acts = []
    for _ in range(steps):
        if f2.over:
            break
        acts.append(pol.last_action)
        f2.end_turn()
    return acts


def test_sampling_reproducible_and_legal(npz_policy):
    a = _drive(NeuralPolicy(random.Random(4), numpy_path=npz_policy, deterministic=False), 4)
    b = _drive(NeuralPolicy(random.Random(4), numpy_path=npz_policy, deterministic=False), 4)
    assert a == b and a


def test_never_illegal_and_deterministic_is_argmax(npz_policy):
    pol = NeuralPolicy(random.Random(1), numpy_path=npz_policy, deterministic=True)
    from engine.combat import Fight
    f = Fight.quick("bastion", ["flicker", "rampart"], mnemos_hp=400, policy=pol)
    f.start()
    for _ in range(30):
        if f.over:
            break
        v = pol._view
        mask = v.action_masks()
        probs = pol.last_probs
        assert probs[pol.last_action] > 0
        assert pol.last_action == int(np.argmax(probs))
        assert np.all(probs[~mask] == 0)
        f.end_turn()


def test_sampling_never_picks_masked_many_seeds(npz_policy):
    from engine.combat import Fight
    for s in range(15):
        pol = NeuralPolicy(random.Random(s), numpy_path=npz_policy, deterministic=False, temperature=2.0)
        f = Fight.quick("hexweaver", ["flicker"], mnemos_hp=400, policy=pol)
        f.start()
        for _ in range(25):
            if f.over:
                break
            assert pol.last_probs[pol.last_action] > 0   # mask applied at decision time
            f.end_turn()
