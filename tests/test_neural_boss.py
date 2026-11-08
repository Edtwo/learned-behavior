"""CP2: training script, evaluation output, and the NeuralPolicy wrapper.

These use tiny/untrained networks so they run in seconds; they test the PLUMBING (legal intents,
reproducibility, files written), not how strong the trained Mnemos is (that's ai.evaluate_boss)."""
import csv
import json
import random

import pytest

from ai.gym_env import A_KAIROS, A_RECALL, ACTIONS, MnemosEnv
from engine.combat import Fight
from engine.run import Run
from sim.bots import BOTS


@pytest.fixture(scope="module")
def tiny_model():
    from sb3_contrib import MaskablePPO
    return MaskablePPO("MlpPolicy", MnemosEnv(), n_steps=64, batch_size=64, seed=0, device="cpu")


@pytest.fixture(scope="module")
def trained(tmp_path_factory):
    """A real (but very short) training run: a few hundred steps, one eval in the middle."""
    from ai.train_boss import train
    d = tmp_path_factory.mktemp("train")
    model, cb = train(512, seed=3, name="smoke", n_envs=2, eval_freq=256, eval_episodes=3,
                      subproc=False, out_csv=str(d / "csv"), out_models=str(d / "models"), n_steps=128,
                      batch_size=64, n_epochs=1)
    return d, model, cb


# --------------------------------------------------------------------------- train_boss
def test_train_smoke_writes_model_and_csvs(trained):
    d, model, cb = trained
    assert (d / "models" / "smoke.zip").exists()
    rows = list(csv.DictReader(open(d / "csv" / "smoke_eval.csv")))
    assert {r["bot"] for r in rows} == set(BOTS)
    steps = sorted({int(r["timesteps"]) for r in rows})
    assert steps[0] == 0 and steps[-1] >= 512           # curve starts at the untrained network
    for r in rows:
        assert 0.0 <= float(r["mnemos_win_rate"]) <= 1.0
        assert float(r["mean_episode_length"]) >= 1
    assert list(csv.DictReader(open(d / "csv" / "smoke_train.csv")))
    meta = json.load(open(d / "csv" / "smoke_meta.json"))
    assert meta["reward_shaping"] == 0.0 and meta["seed"] == 3


def test_training_is_reproducible(tmp_path):
    from ai.train_boss import train
    hist = []
    for k in range(2):
        _, cb = train(256, seed=11, name=f"r{k}", n_envs=2, eval_freq=10_000, eval_episodes=3, subproc=False,
                      out_csv=str(tmp_path / "csv"), out_models=str(tmp_path / f"m{k}"), n_steps=128,
                      batch_size=64, n_epochs=1)
        hist.append([{k2: v for k2, v in h.items()} for h in cb.history])
    assert hist[0] == hist[1]


def test_plots_are_written(trained, tmp_path):
    from ai.plot_training import plot_all
    d, _, _ = trained
    made = plot_all("smoke", csv_dir=str(d / "csv"), out_dir=str(tmp_path))
    assert len(made) == 2 and all(p.stat().st_size > 1000 for p in made)


# --------------------------------------------------------------------------- evaluate_boss
def test_evaluate_output_shape(tiny_model):
    from ai.evaluate_boss import evaluate
    res = evaluate(tiny_model, bots=["random", "noisy"], classes=["bastion"], tiers=[0, 3], episodes=3, seed=1)
    assert set(res["by_bot"]) == {"random", "noisy"}
    assert set(res["by_bot_class_tier"]) == {"random/bastion/t0", "random/bastion/t3",
                                            "noisy/bastion/t0", "noisy/bastion/t3"}
    assert res["overall"]["episodes"] == 12
    for m in res["by_bot"].values():
        assert 0.0 <= m["mnemos_win_rate"] <= 1.0
        assert m["kairos_success_rate"] is None or 0.0 <= m["kairos_success_rate"] <= 1.0


def test_evaluate_cli_writes_json(trained, tmp_path):
    from ai.evaluate_boss import main
    d, _, _ = trained
    main(["--model", str(d / "models" / "smoke.zip"), "--opponent", "random", "--class", "trickster",
          "--tier", "1", "--episodes", "2", "--out", str(tmp_path), "--name", "e.json"])
    rep = json.load(open(tmp_path / "e.json"))
    assert rep["config"]["synthetic"] is True and rep["by_bot"]["random"]["episodes"] == 2


def test_evaluate_is_deterministic(tiny_model):
    from ai.evaluate_boss import evaluate_bot
    assert evaluate_bot(tiny_model, "noisy", 5, 42) == evaluate_bot(tiny_model, "noisy", 5, 42)


def test_env_class_filter_keeps_default_seeds():
    """Restricting classes must not change anything for the default (all classes) env."""
    a, b = MnemosEnv(), MnemosEnv(classes=None)
    oa, _ = a.reset(seed=5)
    ob, _ = b.reset(seed=5)
    assert (oa == ob).all()
    env = MnemosEnv(classes=["hexweaver"])
    for s in range(10):
        _, info = env.reset(seed=s)
        assert info["class"] == "hexweaver"


# --------------------------------------------------------------------------- NeuralPolicy
class _Checked:
    """Wraps a policy and records whether every chosen intent was legal at that moment."""

    def __init__(self, policy):
        self.policy, self.view, self.log = policy, MnemosEnv(), []

    def choose_intent(self, fight):
        self.view.fight = fight
        mask = self.view.action_masks()
        it = self.policy.choose_intent(fight)
        self.log.append((mask.copy(), it["kind"], fight.mnemos.phase))
        return it


def _play_fight(policy, seed, class_id="bastion", bot="random"):
    f = Fight.quick(class_id, policy=policy, seed=seed, round_no=3)
    b = BOTS[bot](random.Random(seed))
    f.start()
    guard = 0
    while not f.over:
        guard += 1
        assert guard < 2000
        f.step(b.rng.choice(f.legal_actions()) if bot == "random" else b.fight_action(None, f))
    return f


def test_neural_policy_only_picks_legal_intents(tiny_model):
    from ai.mnemos_policy import NeuralPolicy
    for seed in range(15):
        chk = _Checked(NeuralPolicy(random.Random(seed), model=tiny_model))
        _play_fight(chk, seed, class_id=("bastion", "hexweaver", "trickster")[seed % 3])
        for mask, kind, phase in chk.log:
            assert kind in ACTIONS and mask[ACTIONS.index(kind)]
            if kind == "recall":
                assert phase == 2
        assert chk.log


def test_neural_policy_kairos_and_recall_respect_masks_when_forced():
    """A fake 'model' that always WANTS Kairos/Recall: the mask must still stop illegal picks."""
    import numpy as np

    from ai.mnemos_policy import NeuralPolicy

    class Greedy:
        def predict(self, obs, action_masks, deterministic=True):
            for a in (A_RECALL, A_KAIROS):
                if action_masks[a]:
                    return np.int64(a), None
            return np.int64(int(np.flatnonzero(action_masks)[0])), None

    chk = _Checked(NeuralPolicy(random.Random(0), model=Greedy()))
    f = _play_fight(chk, 1)
    kinds = [k for _, k, _ in chk.log]
    assert kinds[0] != "kairos"                       # never on turn 1
    for mask, kind, _ in chk.log:
        assert mask[ACTIONS.index(kind)]
    assert f.over


def test_neural_policy_is_deterministic(tiny_model):
    from ai.mnemos_policy import NeuralPolicy
    a = _play_fight(NeuralPolicy(random.Random(9), model=tiny_model), 9, "trickster")
    b = _play_fight(NeuralPolicy(random.Random(9), model=tiny_model), 9, "trickster")
    assert a.mnemos.intent_history == b.mnemos.intent_history and a.result == b.result


def test_neural_policy_matches_env_choice(tiny_model):
    """Same fight state -> NeuralPolicy picks the same intent the env-driven model would."""
    from ai.mnemos_policy import NeuralPolicy
    env = MnemosEnv()
    for s in range(10):
        obs, _ = env.reset(seed=s)
        a, _ = tiny_model.predict(obs, action_masks=env.action_masks(), deterministic=True)
        pol = NeuralPolicy(random.Random(0), model=tiny_model)
        pol.choose_intent(env.fight)
        assert pol.last_action == int(a)


def test_full_run_with_neural_boss(tiny_model):
    from ai.mnemos_policy import NeuralPolicy
    run = Run("hexweaver", tier=1, seed=4, policy_factory=lambda rng: NeuralPolicy(rng, model=tiny_model))
    bot = BOTS["greedy"](random.Random(4))
    steps = 0
    while not run.over:
        steps += 1
        assert steps < 20_000
        run.step(bot.act(run))
    assert run.summary()["rounds_cleared"] >= 0


def test_sim_run_neural_flag(trained, tmp_path):
    from sim import run as sim_run
    d, _, _ = trained
    rep = sim_run.main(["--class", "bastion", "--opponent", "random", "--games", "3", "--workers", "1",
                        "--boss", "neural", "--model", str(d / "models" / "smoke.zip"), "--out", str(tmp_path)])
    assert rep["config"]["boss"] == "neural"
    assert rep["overall"]["crashes"] == 0 and rep["overall"]["invariant_failures"] == 0


def test_sim_run_default_is_scripted(tmp_path):
    from sim import run as sim_run
    rep = sim_run.main(["--class", "bastion", "--opponent", "random", "--games", "2", "--workers", "1",
                        "--out", str(tmp_path)])
    assert rep["config"]["boss"] == "scripted" and rep["config"]["model"] is None


def test_unknown_boss_rejected():
    from sim.run import policy_factory
    assert policy_factory("scripted") is None
    with pytest.raises(ValueError):
        policy_factory("oracle")
