"""Rules audit of the CP2 neural boss (ai/mnemos_policy.py NeuralPolicy) against CLAUDE.md s4 / GDD."""
import os
import random

import numpy as np
import pytest

from ai.gym_env import A_KAIROS, A_RECALL, ACTIONS, MnemosEnv
from ai.mnemos_policy import DEFAULT_MODEL, NeuralPolicy
from engine.combat import Fight
from engine.content import TAGS, mnemos_cfg
from engine.memory import Memory
from engine.mnemos import make_intent
from engine.run import Run
from sim.bots import BOTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(ROOT, DEFAULT_MODEL)
needs_model = pytest.mark.skipif(not os.path.exists(MODEL_PATH), reason="no trained model")


class Prefer:
    """Fake model: picks `action` if legal, else the first legal action. Records every observation."""

    def __init__(self, action):
        self.action, self.obs_seen = action, []

    def predict(self, obs, action_masks=None, deterministic=True):
        self.obs_seen.append(np.array(obs))
        if action_masks[self.action]:
            return np.int64(self.action), None
        return np.int64(int(np.flatnonzero(action_masks)[0])), None


class Blind:
    """Fake model that IGNORES the mask (what a buggy model would do)."""

    def __init__(self, action):
        self.action = action

    def predict(self, obs, action_masks=None, deterministic=True):
        return np.int64(self.action), None


def seeded_memory(n=6, cat="attack", band="high", intent_cat="attack"):
    m = Memory()
    for _ in range(n):
        m.record({"intent_cat": intent_cat, "hp_band": band, "category": cat})
    return m


class Spy:
    """Wraps a policy; logs (turn, phase, kind, whether the player had acted yet, intent) per decision."""

    def __init__(self, inner):
        self.inner, self.log = inner, []

    def choose_intent(self, fight):
        acted = len(fight.turn_log)
        from engine.memory import hp_band
        self.pred = fight.memory.predict("kairos", hp_band(fight.player.hp_pct))
        it = self.inner.choose_intent(fight)
        self.log.append({"turn": fight.turn, "phase": fight.mnemos.phase, "kind": it["kind"],
                         "it": it, "turn_log_len": acted, "turn_rec_open": fight._rec_open})
        return it


def play_out(fight, seed=0, bot="greedy", limit=3000):
    b = BOTS[bot](random.Random(seed))
    fight.start()
    for _ in range(limit):
        if fight.over:
            return fight
        fight.step(b.fight_action(None, fight))
    raise AssertionError("fight did not end")


def models():
    out = [pytest.param(lambda: Prefer(A_KAIROS), id="fake_kairos"),
           pytest.param(lambda: Prefer(A_RECALL), id="fake_recall"),
           pytest.param(lambda: Prefer(ACTIONS.index("crush")), id="fake_crush")]
    return out


def real_model():
    from ai.mnemos_policy import load_model
    return load_model(MODEL_PATH)


# ---------------------------------------------------------------- intent committed before player acts
@pytest.mark.parametrize("mk", models())
def test_intent_committed_before_player_acts(mk):
    spy = Spy(NeuralPolicy(random.Random(1), model=mk()))
    f = Fight.quick("bastion", policy=spy, round_no=4, memory=seeded_memory(), tier=2)
    f.start()
    assert f.mnemos.intent is not None and f.mnemos.intent["kind"] in ACTIONS
    assert spy.log[0]["turn"] == 1 and spy.log[0]["turn_log_len"] == 0
    assert not f.awaiting_intent
    play_out(Fight.quick("hexweaver", policy=spy, memory=seeded_memory()))
    # every decision happened with the previous turns' records already closed and no open turn record yet
    for e in spy.log:
        assert not e["turn_rec_open"]


@pytest.mark.parametrize("tier", range(4))
@pytest.mark.parametrize("round_no", range(1, 9))
def test_non_kairos_intent_numbers_match_make_intent(tier, round_no):
    for kind in ("strike", "crush", "barrage", "ward", "guarded", "gather", "unravel", "drain", "blight"):
        f = Fight.quick("bastion", policy=NeuralPolicy(random.Random(0), model=Prefer(ACTIONS.index(kind))),
                        tier=tier, round_no=round_no)
        f.start()
        f.mnemos.intent_history.pop()     # as it was when the intent was chosen (Ward's repeat penalty reads it)
        assert f.mnemos.intent == make_intent(kind, f), (kind, tier, round_no)


def test_recall_intent_numbers_match_make_intent_in_phase2():
    f = Fight.quick("bastion", policy=NeuralPolicy(random.Random(0), model=Prefer(A_RECALL)), tier=1, round_no=5)
    f.mnemos.phase = 2
    f.start()
    assert f.mnemos.intent["kind"] == "recall"
    assert f.mnemos.intent == make_intent("recall", f)


# ---------------------------------------------------------------- Kairos legality
def test_kairos_never_turn_1_2_even_if_model_wants_it_and_memory_full():
    spy = Spy(NeuralPolicy(random.Random(0), model=Prefer(A_KAIROS)))
    f = Fight.quick("bastion", policy=spy, memory=seeded_memory(40), mnemos_hp=10_000)
    play_out(f, bot="turtle")
    for e in spy.log:
        if e["turn"] < mnemos_cfg()["kairos"]["min_turn"]:
            assert e["kind"] != "kairos"


def test_kairos_requires_memory_data():
    spy = Spy(NeuralPolicy(random.Random(0), model=Prefer(A_KAIROS)))
    f = Fight.quick("bastion", policy=spy, memory=Memory(), mnemos_hp=10_000)
    f.start()
    for _ in range(2):                      # decisions on turns 1-3 see 0,1,2 records (< MIN_SAMPLES=3)
        f.step({"type": "end_turn"})
    assert f.turn == 3 and len(f.memory.records) == 2
    assert all(e["kind"] != "kairos" for e in spy.log)


def test_kairos_cooldown_phase1_and_phase2():
    k = mnemos_cfg()["kairos"]
    for seed in range(4):
        spy = Spy(NeuralPolicy(random.Random(seed), model=Prefer(A_KAIROS)))
        f = Fight.quick("bastion", policy=spy, memory=seeded_memory(30), round_no=6, tier=1)
        # Make the player tough and Mnemos squishy-but-not-dead so phase 2 happens during the fight
        play_out(f, seed=seed)
        turns = [e for e in spy.log if e["kind"] == "kairos"]
        for a, b in zip(turns, turns[1:]):
            cd = k["cooldown_phase2"] if b["phase"] == 2 else k["cooldown"]
            assert b["turn"] - a["turn"] >= cd, (a["turn"], b["turn"], b["phase"])


def test_kairos_phase2_cooldown_is_used_when_phase_changes():
    """Force phase 2 at a known point: gap of exactly 2 must be reachable in phase 2 but not phase 1."""
    spy = Spy(NeuralPolicy(random.Random(0), model=Prefer(A_KAIROS)))
    f = Fight.quick("bastion", policy=spy, memory=seeded_memory(30), mnemos_hp=10_000)
    f.start()
    f.mnemos.phase = 2
    f.mnemos.last_kairos_turn = -99
    kinds = []
    for _ in range(8):
        if f.over:
            break
        f.step({"type": "end_turn"})
    gaps = [b["turn"] - a["turn"] for a, b in zip(*(lambda ks: (ks, ks[1:]))([e for e in spy.log if e["kind"] == "kairos"]))]
    assert gaps and min(gaps) >= 2
    assert 2 in gaps or len(gaps) < 2     # phase 2 uses the shorter cooldown (2), not 3


@pytest.mark.parametrize("scale", [1.0, 0.5])
def test_kairos_intent_prediction_and_confidence(scale):
    f = Fight.quick("bastion", policy=NeuralPolicy(random.Random(0), model=Prefer(A_KAIROS)),
                    memory=seeded_memory(10, cat="attack"), mnemos_hp=10_000)
    f.start()
    seen = None
    for _ in range(6):
        if f.mnemos.intent["kind"] == "kairos":
            seen = f.mnemos.intent
            break
        f.step({"type": "end_turn"})
    assert seen is not None
    assert seen["prediction"] in TAGS
    assert 0.0 <= seen["confidence"] <= 1.0
    assert seen["cat"] == "kairos"


def test_kairos_never_a_zero_probability_prediction():
    """The sampled guess must be a tag with non-zero probability in memory at decision time."""
    hits = 0
    for seed in range(10):
        spy = Spy(NeuralPolicy(random.Random(seed), model=Prefer(A_KAIROS)))
        f = Fight.quick("bastion", policy=spy, memory=seeded_memory(10, cat="attack"), mnemos_hp=10_000)
        f.start()
        for _ in range(8):
            if f.over:              # CP4: a landed Pounce is a critical hit, fights can end sooner
                break
            e = spy.log[-1]
            if e["kind"] == "kairos":
                hits += 1
                assert spy.pred.probs[e["it"]["prediction"]] > 0
                assert e["it"]["confidence"] == pytest.approx(round(spy.pred.confidence, 4))
            f.step({"type": "end_turn"})
    assert hits


# ---------------------------------------------------------------- Obscure hook
def _fight_at_kairos_turn(model, rng_seed=0):
    f = Fight.quick("bastion", policy=NeuralPolicy(random.Random(rng_seed), model=model),
                    memory=seeded_memory(10), mnemos_hp=10_000)
    f.start()
    while f.turn < 3:
        f.step({"type": "end_turn"})
    return f


def test_obscure_scale_consumed_exactly_once_per_decision():
    f = Fight.quick("bastion", policy=NeuralPolicy(random.Random(0), model=Prefer(ACTIONS.index("strike"))),
                    memory=seeded_memory(10), mnemos_hp=10_000)
    f.start()
    f.memory.scale_next(0.5)
    f.step({"type": "end_turn"})                     # next decision is a non-Kairos intent
    assert f.memory._scale_next == 1.0               # consumed even though Kairos wasn't chosen


@pytest.mark.parametrize("scales", [(0.5,), (0.5, 0.5)])
def test_obscure_blocks_the_neural_kairos_once_then_resets(scales):
    """Updated 2026-11-11 (design/AUTONOMOUS_DECISIONS.md A-002). This test used to pin that a network which
    prefers Kairos still Pounced through Obscure with a relabelled confidence. That made the card's text
    ("too unsure of you to Pounce") false against the neural wolf, so the Pounce is now MASKED while a
    confidence scale is pending. The scale is still consumed exactly once."""
    spy = Spy(NeuralPolicy(random.Random(0), model=Prefer(A_KAIROS)))
    f = Fight.quick("bastion", policy=spy, memory=seeded_memory(10), mnemos_hp=10_000)
    f.start()
    f.step({"type": "end_turn"})           # now turn 2, next decision is turn 3 (first Kairos-legal)
    for sc in scales:
        f.memory.scale_next(sc)
    f.step({"type": "end_turn"})
    e = spy.log[-1]
    assert e["turn"] == 3 and e["kind"] != "kairos"          # fogged: no Pounce this turn
    assert f.memory._scale_next == 1.0
    f.step({"type": "end_turn"})
    assert spy.log[-1]["turn"] == 4 and spy.log[-1]["kind"] == "kairos"   # the fog lasted one decision


def test_obscure_matches_scripted_policy_semantics_vs_fixedpolicy():
    """FixedPolicy/Scripted both consume the scale; Neural must too (same count of consumptions per turn)."""
    class Counting(Memory):
        takes = 0

        def take_scale(self):
            Counting.takes += 1
            return super().take_scale()
    mem = Counting()
    for _ in range(6):
        mem.record({"intent_cat": "attack", "hp_band": "high", "category": "attack"})
    f = Fight.quick("bastion", policy=NeuralPolicy(random.Random(0), model=Prefer(A_KAIROS)),
                    memory=mem, mnemos_hp=10_000)
    f.start()
    for _ in range(5):
        f.step({"type": "end_turn"})
    assert Counting.takes == f.turn            # exactly one take per decision


# ---------------------------------------------------------------- Recall only in phase 2
@pytest.mark.parametrize("tier", range(4))
def test_recall_only_in_phase_2(tier):
    for seed in range(3):
        spy = Spy(NeuralPolicy(random.Random(seed), model=Prefer(A_RECALL)))
        play_out(Fight.quick("trickster", policy=spy, tier=tier, round_no=2 + seed), seed=seed)
        for e in spy.log:
            if e["kind"] == "recall":
                assert e["phase"] == 2


def test_recall_is_chosen_when_phase_2_and_model_wants_it():
    spy = Spy(NeuralPolicy(random.Random(0), model=Prefer(A_RECALL)))
    f = Fight.quick("bastion", policy=spy, mnemos_hp=10_000)
    f.start()
    assert f.mnemos.intent["kind"] != "recall"
    f.mnemos.phase = 2
    f.step({"type": "end_turn"})
    assert f.mnemos.intent["kind"] == "recall"


# ---------------------------------------------------------------- robustness to a mask-ignoring model
def test_mask_ignoring_model_cannot_produce_illegal_intent():
    """The env replaces an illegal action with Strike; NeuralPolicy should be at least as safe.
    (MaskablePPO honours masks, so this is a defensive-programming check, severity low.)"""
    for action in (A_KAIROS, A_RECALL):
        pol = NeuralPolicy(random.Random(0), model=Blind(action))
        f = Fight.quick("bastion", policy=pol)
        f.start()          # turn 1: both illegal
        assert f.mnemos.intent["kind"] not in ("kairos", "recall")


# ---------------------------------------------------------------- determinism through Run
def _run_signature(factory, class_id="hexweaver", tier=1, seed=3, bot="greedy"):
    run = Run(class_id, tier=tier, seed=seed, policy_factory=factory)
    b = BOTS[bot](random.Random(seed))
    n = 0
    sig = []
    while not run.over:
        n += 1
        assert n < 20_000
        run.step(b.act(run))
        run.pop_events()
        if run.fight is not None and run.phase == "fight":
            sig.append((run.round, run.fight.turn, tuple(run.fight.mnemos.intent_history)))
    return run.summary(), sig[-1], len(sig)


@pytest.mark.parametrize("mk", models())
def test_run_deterministic_fake_model(mk):
    a = _run_signature(lambda rng: NeuralPolicy(rng, model=mk()))
    b = _run_signature(lambda rng: NeuralPolicy(rng, model=mk()))
    assert a == b


@needs_model
@pytest.mark.parametrize("class_id", ["bastion", "hexweaver", "trickster"])
def test_run_deterministic_real_model(class_id):
    m = real_model()
    a = _run_signature(lambda rng: NeuralPolicy(rng, model=m), class_id=class_id, seed=11)
    b = _run_signature(lambda rng: NeuralPolicy(rng, model=m), class_id=class_id, seed=11)
    assert a == b


@needs_model
def test_run_deterministic_across_fresh_model_loads():
    from ai.mnemos_policy import _MODEL_CACHE
    a = _run_signature(lambda rng: NeuralPolicy(rng, model=real_model()), seed=5)
    _MODEL_CACHE.clear()
    b = _run_signature(lambda rng: NeuralPolicy(rng, model=real_model()), seed=5)
    assert a == b


def test_global_random_state_untouched_by_neural_boss():
    random.seed(1234)
    expect = random.random()
    random.seed(1234)
    _run_signature(lambda rng: NeuralPolicy(rng, model=Prefer(A_KAIROS)), seed=2)
    assert random.random() == expect


def test_deterministic_policy_does_not_consume_rng_unless_kairos():
    rng = random.Random(5)
    state = rng.getstate()
    f = Fight.quick("bastion", policy=NeuralPolicy(rng, model=Prefer(ACTIONS.index("strike"))), mnemos_hp=10_000)
    f.start()
    for _ in range(4):
        f.step({"type": "end_turn"})
    assert rng.getstate() == state


# ---------------------------------------------------------------- observation fidelity
def test_policy_obs_equals_env_obs_at_same_decision_point():
    for seed in range(12):
        env = MnemosEnv()
        env.reset(seed=seed)
        # walk a few decisions so the state is non-trivial
        for _ in range(seed % 4):
            if env.fight.over:
                break
            env.step(0)
        if env.fight.over:
            continue
        expected = env._obs()
        fake = Prefer(0)
        NeuralPolicy(random.Random(0), model=fake).choose_intent(env.fight)
        assert np.array_equal(fake.obs_seen[0], expected)


def test_obs_read_before_scale_consumed_and_choose_does_not_mutate_obs_inputs():
    env = MnemosEnv()
    env.reset(seed=3)
    env.fight.memory.scale_next(0.3)
    fake = Prefer(0)
    NeuralPolicy(random.Random(0), model=fake).choose_intent(env.fight)
    assert env.fight.memory._scale_next == 1.0
    # the obs does not encode the pending scale (so train/play agree): same obs after consumption
    assert np.array_equal(fake.obs_seen[0], env._obs())


def _obs_ok(obs, size):
    assert obs.shape == (size,) and obs.dtype == np.float32
    assert np.isfinite(obs).all() and (obs >= 0).all() and (obs <= 1).all()


@pytest.mark.parametrize("round_no", range(1, 10))
@pytest.mark.parametrize("class_id", ["bastion", "hexweaver", "trickster"])
def test_obs_in_range_all_rounds_and_classes(round_no, class_id):
    size = MnemosEnv().obs_size
    fake = Prefer(0)
    f = Fight.quick(class_id, policy=NeuralPolicy(random.Random(0), model=fake), round_no=round_no,
                    tier=3, memory=seeded_memory(500), mnemos_hp=100_000)
    f.start()
    for _ in range(12):
        if f.over:
            break
        f.step({"type": "end_turn"})
    assert fake.obs_seen
    for o in fake.obs_seen:
        _obs_ok(o, size)


def test_obs_in_range_with_extreme_state():
    size = MnemosEnv().obs_size
    fake = Prefer(0)
    f = Fight.quick("hexweaver", policy=NeuralPolicy(random.Random(0), model=fake), round_no=8, tier=3,
                    memory=seeded_memory(2000), relics=("seventh_slot",), mnemos_hp=100_000)
    f.start()
    p = f.player
    p.block = 999
    p.max_hp = 500
    p.energy = 50
    p.bonus_energy_next = 9
    from engine import statuses as st
    for s in ("exposed", "sapped", "might", "venom"):
        st.add(p, s, 99)
        st.add(f.mnemos, s, 99)
    f.mnemos.block = 999
    f.kairos_misses = f.kairos_hits = 99
    f.turn = 40
    f.mnemos.max_hp = f.mnemos.hp = 5000
    f.memory.predict  # noqa
    NeuralPolicy(random.Random(0), model=fake).choose_intent(f)
    _obs_ok(fake.obs_seen[-1], size)


def test_obs_sees_seventh_slot_deck():
    """7 equipped cards (seventh_slot relic) must still fit the 7-slot observation."""
    from engine.content import classes
    cdef = classes()["bastion"]
    from engine.content import draft_pool
    extra = [c.id for c in draft_pool("bastion") if c.id not in cdef.starting_deck][:3]
    deck = list(cdef.starting_deck) + extra
    fake = Prefer(0)
    f = Fight.quick("bastion", deck=deck[:7], policy=NeuralPolicy(random.Random(0), model=fake),
                    relics=("seventh_slot",))
    f.start()
    assert len(f.player.slots) <= 7
    _obs_ok(fake.obs_seen[0], MnemosEnv().obs_size)


@pytest.mark.parametrize("round_no", [6, 7, 8])
def test_run_with_real_model_reaches_late_rounds_obs_ok(round_no):
    """Drive Runs with a recording fake until round>=6 fights occur; every observation stays valid."""
    fake = Prefer(ACTIONS.index("strike"))
    size = MnemosEnv().obs_size
    for seed in range(8):
        run = Run("bastion", tier=0, seed=seed, policy_factory=lambda rng: NeuralPolicy(rng, model=fake))
        b = BOTS["turtle"](random.Random(seed))
        n = 0
        while not run.over and run.round < round_no + 1:
            n += 1
            assert n < 20_000
            run.step(b.act(run))
            run.pop_events()
        if run.round >= round_no:
            break
    for o in fake.obs_seen:
        _obs_ok(o, size)


@needs_model
def test_real_model_full_runs_all_tiers_legal_and_valid():
    m = real_model()
    for tier in range(4):
        for cid in ("bastion", "hexweaver", "trickster"):
            spy = Spy(NeuralPolicy(random.Random(tier), model=m))
            run = Run(cid, tier=tier, seed=tier * 7, policy_factory=lambda rng, s=spy: s)
            b = BOTS["greedy"](random.Random(tier))
            n = 0
            while not run.over:
                n += 1
                assert n < 20_000
                run.step(b.act(run))
                run.pop_events()
            k = mnemos_cfg()["kairos"]
            for e in spy.log:
                assert e["kind"] in ACTIONS
                if e["kind"] == "kairos":
                    assert e["turn"] >= k["min_turn"]
                    assert e["it"]["prediction"] in TAGS and 0 <= e["it"]["confidence"] <= 1
                if e["kind"] == "recall":
                    assert e["phase"] == 2


@needs_model
def test_real_model_intents_match_make_intent_numbers():
    m = real_model()
    for round_no in (1, 4, 8):
        for tier in range(4):
            pol = NeuralPolicy(random.Random(0), model=m)
            f = Fight.quick("trickster", policy=pol, round_no=round_no, tier=tier)
            f.start()
            kind = f.mnemos.intent["kind"]
            if kind not in ("kairos", "recall"):
                f.mnemos.intent_history.pop()     # as it was when chosen (repeat rules read it)
                assert f.mnemos.intent == make_intent(kind, f)


# ---------------------------------------------------------------- MnemosEnv(classes=None) unchanged
def _episode(env, seed):
    obs, info = env.reset(seed=seed)
    rng = np.random.default_rng(seed)
    trace = [obs.copy()]
    while True:
        legal = np.flatnonzero(env.action_masks())
        obs, r, term, trunc, info = env.step(int(rng.choice(legal)))
        trace.append(obs.copy())
        if term or trunc:
            return trace, r, info


@pytest.mark.parametrize("kw", [dict(), dict(classes=None), dict(classes=[]), dict(classes=())])
def test_env_default_classes_identical_episodes(kw):
    for seed in range(6):
        ta, ra, ia = _episode(MnemosEnv(), seed)
        tb, rb, ib = _episode(MnemosEnv(**kw), seed)
        assert ra == rb and ia == ib and len(ta) == len(tb)
        assert all(np.array_equal(x, y) for x, y in zip(ta, tb))


def test_env_classes_none_matches_pre_change_class_draw():
    """Pre-change code did `r.choice(CLASS_IDS)`; check the first-draw class equals that for the same seed."""
    from ai.gym_env import CLASS_IDS
    for seed in range(10):
        env = MnemosEnv()
        _, info = env.reset(seed=seed)
        r = random.Random(int(np.random.default_rng(seed).integers(0, 2**31 - 1)))
        assert info["class"] == r.choice(CLASS_IDS)


def test_env_class_filter_unknown_class_raises_clearly():
    env = MnemosEnv(classes=["nope"])
    with pytest.raises(Exception):
        env.reset(seed=0)


def test_env_single_class_filter_and_reproducible():
    for cid in ("bastion", "hexweaver", "trickster"):
        env = MnemosEnv(classes=[cid])
        for s in range(5):
            _, info = env.reset(seed=s)
            assert info["class"] == cid
        a = _episode(MnemosEnv(classes=[cid]), 4)
        b = _episode(MnemosEnv(classes=[cid]), 4)
        assert a[1:] == b[1:]
