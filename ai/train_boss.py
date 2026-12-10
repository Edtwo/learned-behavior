"""Train the base Mnemos with MaskablePPO (Checkpoint 2).

Examples:
    python -m ai.train_boss --timesteps 2000000 --seed 0 --name mnemos_cp2
    python -m ai.train_boss --timesteps 500 --eval-freq 250 --eval-episodes 5 --name smoke   # quick test

What happens, in plain words (full explanations in learning/NOTES.md):
  1. Several copies of the game (VECTORIZED envs) run fights side by side. In each one Mnemos picks
     intents with its current NEURAL NETWORK (the policy), against a random bot from all 7.
  2. Every `n_steps` decisions per env, PPO looks back at what happened: which intents came before a win
     (+1) and which before a loss (-1). It compares that with what the VALUE FUNCTION expected
     (the ADVANTAGE), and nudges the network's WEIGHTS with GRADIENT DESCENT so better-than-expected
     intents become a bit more likely. PPO "clips" each nudge so one lucky fight can't wreck the network.
  3. Every `eval_freq` timesteps we stop and test the network deterministically against each bot on the
     same fixed set of unseen fights and write one CSV row per bot. Those rows ARE the LEARNING CURVE.

Reward, masks and observation are exactly ai/gym_env.py (design/AI_DECISIONS.md, confirmed defaults).
Models go to models/ (gitignored except the final CP2 model). CSVs to reports/training/.
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np
import torch
from sb3_contrib import MaskablePPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv

from ai.evaluate_boss import evaluate_bot
from ai.gym_env import MnemosEnv
from sim.bots import BOTS

EVAL_FIELDS = ["timesteps", "bot", "mnemos_win_rate", "timeout_rate", "mean_reward",
               "mean_episode_length", "kairos_per_fight", "kairos_success_rate", "seconds"]
TRAIN_FIELDS = ["timesteps", "ep_reward_mean", "ep_length_mean", "episodes_seen", "seconds"]


class EvalLogger(BaseCallback):
    """Every `eval_freq` timesteps: evaluate vs each bot, append CSV rows, save a checkpoint model."""

    def __init__(self, name: str, eval_freq: int, eval_episodes: int, eval_seed: int,
                 bots, csv_dir: Path, model_dir: Path, env_kwargs: dict | None = None):
        super().__init__()
        self.env_kwargs = dict(env_kwargs or {})
        self.name, self.eval_freq, self.eval_episodes, self.eval_seed = name, eval_freq, eval_episodes, eval_seed
        self.bots = list(bots)
        self.eval_csv = csv_dir / f"{name}_eval.csv"
        self.train_csv = csv_dir / f"{name}_train.csv"
        self.model_dir = model_dir
        self.next_eval = 0
        self.t0 = time.time()
        self.episodes_seen = 0
        self.history: list[dict] = []
        self._last_train_log = -1

    def _on_training_start(self) -> None:
        for path, fields in ((self.eval_csv, EVAL_FIELDS), (self.train_csv, TRAIN_FIELDS)):
            with open(path, "w", newline="", encoding="utf-8") as fh:
                csv.DictWriter(fh, fields).writeheader()
        self._evaluate()                       # timestep 0 = the untrained network, the curve's start

    def _on_step(self) -> bool:
        self.episodes_seen += sum(1 for i in self.locals.get("infos", []) if "episode" in i)
        if self.num_timesteps >= self.next_eval:
            self._log_train()
            self._evaluate()
        return True

    def _on_training_end(self) -> None:
        self._log_train()
        if self.history and self.history[-1]["timesteps"] != self.num_timesteps:
            self._evaluate()

    def _log_train(self) -> None:
        buf = self.model.ep_info_buffer         # the last 100 finished TRAINING fights (with exploration)
        if not buf or self.num_timesteps == self._last_train_log:
            return
        self._last_train_log = self.num_timesteps
        row = {"timesteps": self.num_timesteps,
               "ep_reward_mean": round(float(np.mean([e["r"] for e in buf])), 4),
               "ep_length_mean": round(float(np.mean([e["l"] for e in buf])), 3),
               "episodes_seen": self.episodes_seen, "seconds": round(time.time() - self.t0, 1)}
        with open(self.train_csv, "a", newline="", encoding="utf-8") as fh:
            csv.DictWriter(fh, TRAIN_FIELDS).writerow(row)

    def _evaluate(self) -> None:
        rows = []
        for b in self.bots:
            m = evaluate_bot(self.model, b, self.eval_episodes, self.eval_seed, **self.env_kwargs)
            rows.append({"timesteps": self.num_timesteps, "bot": b, **{k: m[k] for k in EVAL_FIELDS[2:-1]},
                         "seconds": round(time.time() - self.t0, 1)})
        with open(self.eval_csv, "a", newline="", encoding="utf-8") as fh:
            csv.DictWriter(fh, EVAL_FIELDS).writerows(rows)
        self.history.append({"timesteps": self.num_timesteps, **{r["bot"]: r["mnemos_win_rate"] for r in rows}})
        txt = " ".join(f"{r['bot']}={r['mnemos_win_rate']:.2f}" for r in rows)
        print(f"[{self.num_timesteps:>9,d} steps, {time.time() - self.t0:6.0f}s] mnemos win: {txt}", flush=True)
        if self.num_timesteps > 0:
            self.model.save(self.model_dir / f"{self.name}_{self.num_timesteps}.zip")
        self.next_eval = self.num_timesteps + self.eval_freq


def make_env(opponents, reward_shaping: float, env_kwargs: dict | None = None):
    def _f():
        return MnemosEnv(tier=None, opponents=opponents, reward_shaping=reward_shaping, **(env_kwargs or {}))
    return _f


def train(timesteps: int, seed: int = 0, name: str = "mnemos", n_envs: int = 4, eval_freq: int = 50_000,
          eval_episodes: int = 200, eval_seed: int = 1_000_000, opponents=None, subproc: bool = True,
          out_csv: str = "reports/training", out_models: str = "models", n_steps: int = 512,
          batch_size: int = 256, learning_rate: float = 3e-4, ent_coef: float = 0.01,
          n_epochs: int = 10, verbose: int = 0, env_kwargs: dict | None = None, init_from: str | None = None):
    """Train and return (model, callback). Everything is seeded so the same command gives the same model.

    env_kwargs: MnemosEnv options, e.g. CP4's {"fights_per_episode": 3, "player_model": "ghost", "study": True}.
    init_from: start from an already-trained model's weights (TRANSFER LEARNING / warm start) instead of
    random weights, e.g. CP4 continues from models/mnemos_cp2.zip."""
    torch.set_num_threads(1)                     # small net: 1 thread is fastest and keeps runs reproducible
    opponents = list(opponents or BOTS)
    csv_dir, model_dir = Path(out_csv), Path(out_models)
    csv_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)

    vec_cls = SubprocVecEnv if (subproc and n_envs > 1) else DummyVecEnv
    venv = make_vec_env(make_env(opponents, 0.0, env_kwargs), n_envs=n_envs, seed=seed, vec_env_cls=vec_cls)
    hp = dict(n_steps=n_steps, batch_size=batch_size, learning_rate=learning_rate, ent_coef=ent_coef,
              n_epochs=n_epochs)
    old = MaskablePPO.load(init_from, device="cpu") if init_from else None
    if old is not None and old.observation_space.shape == venv.observation_space.shape:
        # Same network shape, so the old weights load directly.
        model = MaskablePPO.load(init_from, env=venv, device="cpu", seed=seed, verbose=verbose, **hp)
    elif old is not None:
        # The observation changed size (draw pile, A-015: 223 -> 87 numbers), so the old weights cannot load as
        # they are. WEIGHT SURGERY: build a fresh network and copy every weight that still means the same thing.
        model = MaskablePPO("MlpPolicy", venv, seed=seed, device="cpu", verbose=verbose, **hp)
        if venv.observation_space.shape[0] - old.observation_space.shape[0] == V2_NEW_INPUTS:
            transplant_v2(old, model)          # A-054: classes v2 added 7 inputs to the draw-pile wolf
        else:
            transplant(old, model)
    else:
        model = MaskablePPO("MlpPolicy", venv, seed=seed, device="cpu", verbose=verbose, **hp)
    cb = EvalLogger(name, eval_freq, eval_episodes, eval_seed, opponents, csv_dir, model_dir, env_kwargs)
    model.learn(total_timesteps=timesteps, callback=cb)
    model.save(model_dir / f"{name}.zip")
    venv.close()
    meta = {"name": name, "timesteps": int(model.num_timesteps), "seed": seed, "n_envs": n_envs,
            "opponents": opponents, "reward_shaping": 0.0, "env_kwargs": env_kwargs or {},
            "init_from": init_from, "hyperparameters": {
                "n_steps": n_steps, "batch_size": batch_size, "learning_rate": learning_rate,
                "ent_coef": ent_coef, "n_epochs": n_epochs, "net_arch": "sb3 default MLP (64, 64)"},
            "eval": {"episodes_per_bot": eval_episodes, "seed": eval_seed, "deterministic": True},
            "seconds": round(time.time() - cb.t0, 1), "final_eval": cb.history[-1] if cb.history else None}
    with open(csv_dir / f"{name}_meta.json", "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
    return model, cb


# Old (CP4, all cards available) observation layout -> new (draw pile) layout. Only the player's CARDS block changed:
# 7 equipped slots x 24 numbers (old) became one public deck summary (ai.features.deck_features). Everything before
# and after that block is the same numbers in the same order.
OLD_PREFIX, OLD_CARDS = 22, 7 * 24


def transplant(old, new) -> dict:
    """Copy the trained weights of `old` into `new`, input column by input column.

    In the first layer of each network (policy and value), every input number has its own column of weights.
    Columns of inputs that kept their meaning are copied; the new deck-summary columns start at ZERO, so on day one
    the transplanted wolf acts exactly like the old one would without looking at cards, and PPO then learns what
    the new inputs are worth. Every deeper layer is copied unchanged. (NOTES: transfer learning, weight surgery.)"""
    import torch
    from ai.features import N_DECK
    o_sd, n_sd = old.policy.state_dict(), new.policy.state_dict()
    copied, surgery = [], []
    with torch.no_grad():
        for k, w in n_sd.items():
            ow = o_sd.get(k)
            if ow is None:
                continue
            if ow.shape == w.shape:
                w.copy_(ow)
                copied.append(k)
            elif w.dim() == 2 and ow.shape[0] == w.shape[0] and ow.shape[1] == OLD_PREFIX + OLD_CARDS + (
                    w.shape[1] - OLD_PREFIX - N_DECK):
                tail = w.shape[1] - OLD_PREFIX - N_DECK
                w.zero_()
                w[:, :OLD_PREFIX] = ow[:, :OLD_PREFIX]
                w[:, OLD_PREFIX + N_DECK:] = ow[:, OLD_PREFIX + OLD_CARDS:OLD_PREFIX + OLD_CARDS + tail]
                surgery.append(k)
            else:
                raise ValueError(f"cannot transplant {k}: {tuple(ow.shape)} -> {tuple(w.shape)}")
    new.policy.load_state_dict(n_sd)
    print(f"transplant: {len(copied)} tensors copied, first-layer surgery on {surgery}")
    return {"copied": copied, "surgery": surgery}


# A-054 (classes v2): the draw-pile observation grew by 7 numbers: 3 new card features (shot, brew, grit) inside the
# deck summary's "mean card" block, and 4 class-resource numbers at the very end (Grit, Arrows, Aim, Brews brewing).
V2_NEW_INPUTS = 7


def v2_inserted_columns(n_new: int) -> list[int]:
    """Column numbers in the NEW observation that did not exist before classes v2."""
    from ai.boss_view import CLASS_IDS, RITUALS
    from ai.features import N_CARD, N_CLASS_RES
    deck_start = 14 + len(CLASS_IDS) + len(RITUALS)
    mean_start = deck_start + 4 + 4 + 4                    # deck sizes, unseen tags, deck tags, then the mean card
    new_card_cols = [mean_start + N_CARD - 3 + i for i in range(3)]   # the 3 new card features are its last 3
    return new_card_cols + [n_new - N_CLASS_RES + i for i in range(N_CLASS_RES)]


def transplant_v2(old, new) -> dict:
    """Weight surgery for classes v2: every old input column is copied to where that number now sits, and the 7
    new input columns start at ZERO, so on day one the wolf plays exactly like the draw-pile wolf and PPO then
    learns what Grit, Arrows, Aim and the Cauldron are worth (the same idea as transplant() above)."""
    import torch
    o_sd, n_sd = old.policy.state_dict(), new.policy.state_dict()
    copied, surgery = [], []
    with torch.no_grad():
        for k, w in n_sd.items():
            ow = o_sd.get(k)
            if ow is None:
                continue
            if ow.shape == w.shape:
                w.copy_(ow)
                copied.append(k)
            elif w.dim() == 2 and ow.shape[0] == w.shape[0] and w.shape[1] - ow.shape[1] == V2_NEW_INPUTS:
                new_cols = set(v2_inserted_columns(w.shape[1]))
                keep = [c for c in range(w.shape[1]) if c not in new_cols]
                w.zero_()
                w[:, keep] = ow
                surgery.append(k)
            else:
                raise ValueError(f"cannot transplant {k}: {tuple(ow.shape)} -> {tuple(w.shape)}")
    new.policy.load_state_dict(n_sd)
    print(f"transplant_v2: {len(copied)} tensors copied, first-layer surgery on {surgery}")
    return {"copied": copied, "surgery": surgery}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Train the base Mnemos with MaskablePPO.")
    ap.add_argument("--timesteps", type=int, default=2_000_000, help="total Mnemos decisions to train on")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--name", default="mnemos_cp2")
    ap.add_argument("--n-envs", type=int, default=4, help="fights run in parallel (one process each)")
    ap.add_argument("--eval-freq", type=int, default=50_000)
    ap.add_argument("--eval-episodes", type=int, default=200, help="fights per bot at each checkpoint")
    ap.add_argument("--opponent", default="all", help="bot names to train against (comma list or 'all')")
    ap.add_argument("--no-subproc", action="store_true", help="run envs in one process (slower, simpler)")
    ap.add_argument("--no-plots", action="store_true")
    ap.add_argument("--fights-per-episode", type=int, default=1, help="CP4: consecutive fights with shared memory")
    ap.add_argument("--player-model", choices=("counter", "ghost"), default="counter")
    ap.add_argument("--no-study", action="store_true", help="Ghost never studies between fights (frozen)")
    ap.add_argument("--init-from", default=None, help="start from this model's weights, e.g. models/mnemos_cp2.zip")
    ap.add_argument("--learning-rate", type=float, default=3e-4, help="PPO step size (A-054: raise to leave a plateau)")
    ap.add_argument("--ent-coef", type=float, default=0.01, help="entropy bonus: higher = explores more")
    args = ap.parse_args(argv)
    opps = list(BOTS) if args.opponent == "all" else args.opponent.split(",")
    env_kwargs = {}
    if args.fights_per_episode > 1 or args.player_model != "counter" or args.no_study:
        env_kwargs = {"fights_per_episode": args.fights_per_episode, "player_model": args.player_model,
                      "study": not args.no_study}
    _, cb = train(args.timesteps, args.seed, args.name, args.n_envs, args.eval_freq, args.eval_episodes,
                  opponents=opps, subproc=not args.no_subproc, env_kwargs=env_kwargs, init_from=args.init_from,
                  learning_rate=args.learning_rate, ent_coef=args.ent_coef)
    if not args.no_plots:
        from ai.plot_training import plot_all
        for p in plot_all(args.name):
            print("plot ->", p)
    print(f"final model -> models/{args.name}.zip")


if __name__ == "__main__":
    main()
