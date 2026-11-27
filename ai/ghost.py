"""The Ghost: a small neural network that predicts the player's next turn (CP3).

What it predicts: the CATEGORY of the player's next turn (attack / defend / heal / setup), the same thing
Kairos bets on.

How it learns (two stages, see learning/NOTES.md):
  1. PRETRAINING with BEHAVIOR CLONING: we record thousands of turns played by scripted bots (SYNTHETIC
     data), each turn = (what the player saw, what the player did). The network learns to copy that
     mapping, so it starts every run knowing how players act in general.
  2. ADAPTATION ("Mnemos is studying you..."): between rounds of a run, a copy of the pretrained network
     is FINE-TUNED on this player's own turns, so it learns YOUR habits. It always restarts from the
     pretrained weights, so one run's player never leaks into the next.

Where it plugs in: engine Fight/Run accept a `predictor`. This class implements:
  predict(fight, intent_cat) -> Prediction     (same object the frequency counter returns)
  on_turn_open(fight, rec)                     (snapshots what the player sees, into the turn record)
  adapt(records)                               (the between-round study step)
THE HAND (draw pile, decision A-015). Red now holds a random hand each turn, so "she didn't heal" can mean "she
had no heal". The Ghost's input therefore includes the HAND (each card by its features, and whether she could afford
it), plus a "hand known" flag. It is trained on every turn TWICE: once with the hand shown, once with the hand hidden
(flag 0, hand numbers zeroed; hide_hand()). So one network answers two questions:
  hand shown   "given what she held, what did she CHOOSE?"  -> her real preferences (analysis, choice accuracy)
  hand hidden  "what will she do, not knowing her cards?"   -> what the Wolf uses to Pounce (it never sees the hand)
Forced turns (only one kind of turn was possible) teach nothing about her and are left out of training and study.

Trickster hooks still work: Forget erases records from Mnemos's memory, so they are never studied, and the
"last 3 turns" input is read from that same memory. Obscure is applied by the policy, as before.
"""
from __future__ import annotations

import copy
import time
from pathlib import Path

import numpy as np

from ai.features import HAND_MAX, N_CLASS_RES, N_DECK, N_HAND, class_resource_features, deck_features, hand_features
from engine import statuses as st
from engine.content import TAGS, classes
from engine.memory import Prediction, hp_band

DEFAULT_GHOST = "models/ghost_v2.pt"      # A-054 classes v2 (278 inputs); ghost_draw.pt = the pre-v2 draw-pile Ghost
INTENT_KINDS = ("strike", "crush", "barrage", "ward", "guarded", "gather",
                "unravel", "drain", "blight", "kairos", "recall")
INTENT_CATS = ("attack", "defend", "buff", "debuff", "kairos", "special")
CLASS_IDS = tuple(sorted(classes()))
RITUALS = ("thornwall", "iron_memory", "venom_shroud", "eclipse", "thousand_faces")
HISTORY = 3                 # how many of the player's previous turns the Ghost sees


def _c(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else float(x)


# ---------------------------------------------------------------------------
# 1. Features: the game from the PLAYER's side of the table, as numbers in [0, 1]
# ---------------------------------------------------------------------------
def ghost_features(fight, intent: dict | None = None, hand_known: bool = True) -> np.ndarray:
    """Everything the player can see when deciding their turn.

    hand_known=False: the same view without her hand (what the Wolf may know), see hide_hand().

    intent: the intent Mnemos is showing. Default = the one it actually committed this turn.
    For a Kairos decision Mnemos asks "what would they do if I showed '?'", so the caller passes
    {"kind": "kairos", "cat": "kairos"} before committing.
    """
    p, m = fight.player, fight.mnemos
    it = intent if intent is not None else (m.intent or {})
    o: list[float] = []
    # --- the visible intent (the most important input: players react to it) ---
    o += [1.0 if it.get("kind") == k else 0.0 for k in INTENT_KINDS]
    o += [1.0 if it.get("cat") == c else 0.0 for c in INTENT_CATS]
    shown_dmg = fight.intent_total_damage() if (intent is None and it.get("damage")) else 0
    o += [_c(shown_dmg / 30), _c(it.get("hits", 0) / 3), _c(it.get("block", 0) / 20)]
    o += [_c(it.get("apply", {}).get(s, 0) / 4) for s in ("exposed", "sapped", "venom")]
    # --- the player ---
    o += [p.hp_pct, _c(p.block / 50), _c(p.energy / 5), _c(p.hp_lost_last_enemy_turn / 30)]
    o += [_c(st.get(p, s) / d) for s, d in (("exposed", 4), ("sapped", 4), ("might", 10), ("venom", 10))]
    o += [1.0 if p.class_id == c else 0.0 for c in CLASS_IDS]
    o += [1.0 if r in p.rituals else 0.0 for r in RITUALS]
    # --- Mnemos as the player sees it ---
    o += [m.hp_pct, _c(m.block / 50), float(m.phase == 2)]
    o += [_c(st.get(m, s) / d) for s, d in (("exposed", 4), ("sapped", 4), ("staggered", 2),
                                             ("might", 10), ("venom", 10))]
    # --- the fight ---
    o += [_c(fight.turn / 20), _c(fight.round_no / 8), _c(fight.kairos_misses / 5), float(fight.last_kairos_missed)]
    # --- her HAND (by what the cards do, not by name), then the deck as anyone watching knows it ---
    o += [1.0]                                           # HAND_FLAG: 1 = the hand below is real
    for pos in range(HAND_MAX):
        o += hand_features(fight, pos)
    o += deck_features(fight)
    # --- the player's last few turns, as Mnemos remembers them (Forget can erase these) ---
    recent = fight.memory.records[-HISTORY:]
    recent = [None] * (HISTORY - len(recent)) + [r["category"] for r in recent]
    for cat in recent:
        o += [1.0 if cat == t else 0.0 for t in TAGS]
    o += class_resource_features(fight)                  # A-054: Grit, Arrows, Aim, Brews brewing
    x = np.asarray(o, dtype=np.float32)
    return x if hand_known else hide_hand(x)


HAND_FLAG = len(INTENT_KINDS) + len(INTENT_CATS) + 6 + 4 + 4 + len(CLASS_IDS) + len(RITUALS) + 3 + 5 + 4
HAND_COLS = slice(HAND_FLAG, HAND_FLAG + 1 + HAND_MAX * N_HAND)      # the flag and every hand number
N_FEATURES = HAND_FLAG + 1 + HAND_MAX * N_HAND + N_DECK + HISTORY * len(TAGS) + N_CLASS_RES


def hide_hand(X: np.ndarray) -> np.ndarray:
    """The same view(s) with the hand hidden: flag 0 and all hand numbers 0. Works on one row or a batch."""
    X = np.array(X, dtype=np.float32, copy=True)
    X[..., HAND_COLS] = 0.0
    return X


def with_hidden_copies(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Training data for both questions: every turn once with the hand shown and once hidden."""
    return np.concatenate([X, hide_hand(X)]), np.concatenate([y, y])

KAIROS_VIEW = {"kind": "kairos", "cat": "kairos"}


# ---------------------------------------------------------------------------
# 2. The network
# ---------------------------------------------------------------------------
def build_net(n_in: int = N_FEATURES, hidden=(128, 64), dropout: float = 0.1):
    """A small multi-layer perceptron: inputs -> 128 -> 64 -> 4 scores (one per turn category).
    Dropout randomly switches off 10% of neurons during training so the network can't memorize (overfit)."""
    import torch.nn as nn
    layers, prev = [], n_in
    for h in hidden:
        layers += [nn.Linear(prev, h), nn.ReLU(), nn.Dropout(dropout)]
        prev = h
    layers.append(nn.Linear(prev, len(TAGS)))
    return nn.Sequential(*layers)


def save_ghost(net, path: str, meta: dict) -> None:
    import torch
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    torch.save({"state_dict": net.state_dict(), "meta": meta}, path)


_CACHE: dict[str, tuple] = {}


def load_ghost(path: str = DEFAULT_GHOST):
    """Load a saved Ghost once per process. Returns (net, meta)."""
    if path not in _CACHE:
        import torch
        torch.set_num_threads(1)
        ckpt = torch.load(path, map_location="cpu", weights_only=False)
        meta = ckpt["meta"]
        net = build_net(meta["n_features"], tuple(meta["hidden"]), meta.get("dropout", 0.1))
        net.load_state_dict(ckpt["state_dict"])
        net.eval()
        _CACHE[path] = (net, meta)
    return _CACHE[path]


# ---------------------------------------------------------------------------
# 3. The predictor that plugs into the engine
# ---------------------------------------------------------------------------
class GhostPredictor:
    """The player model Mnemos uses. record_only=True just snapshots features and lets the frequency
    counter predict (used to collect training data and as the evaluation baseline)."""

    def __init__(self, path: str = DEFAULT_GHOST, net=None, record_only: bool = False, adapt: bool = True,
                 adapt_steps: int = 10, adapt_lr: float = 1e-3, min_study_turns: int = 4, seed: int = 0):
        # adapt_steps=10: chosen by experiment (reports/ghost_cp3_study_experiment.json). 40 steps OVERFIT to a
        # player's few turns (it lowered accuracy on familiar styles); 10 steps kept almost all of the gain on
        # styles the Ghost had never seen (+2.5 points on average, turtle +11) at almost no cost elsewhere.
        self.record_only = record_only
        self.adapt_enabled = adapt
        self.adapt_steps = adapt_steps
        self.adapt_lr = adapt_lr
        self.min_study_turns = min_study_turns
        self.seed = seed
        self.base = None
        self.dropout = 0.1
        if not record_only:
            if net is None and str(path).endswith(".npz"):
                # NumPy-only Ghost (the web build): a list of (W, b) layers, studied with ai/ghost_numpy.py
                from ai.ghost_numpy import load_ghost_npz
                layers, meta = load_ghost_npz(path)
                self.base, self.dropout = layers, meta.get("dropout", 0.1)
            else:
                self.base = net if net is not None else load_ghost(path)[0]
                self.base.eval()
        self.net = self.base                 # current (possibly adapted) network
        self._np_for = None                  # which net the cached NumPy weights belong to
        self._np_layers: list = []

    # --- engine hook: snapshot what the player sees at the start of their turn ---
    def on_turn_open(self, fight, rec: dict) -> None:
        rec["ghost_x"] = ghost_features(fight).tolist()

    # --- engine hook: what will they do? ---
    def predict(self, fight, intent_cat: str) -> Prediction:
        if self.record_only:
            return fight.memory.predict(intent_cat, hp_band(fight.player.hp_pct))
        # The Wolf asks WITHOUT her hand: it never sees her cards (A-015)
        x = ghost_features(fight, KAIROS_VIEW if intent_cat == "kairos" else None, hand_known=False)
        probs = self.predict_proba(x[None, :])[0]
        return Prediction({t: float(probs[i]) for i, t in enumerate(TAGS)},
                          samples=1 + len(fight.memory.records))

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Turn-category probabilities for each row of X.

        Uses plain NumPy instead of PyTorch: running a trained network is just
        'multiply by weights, add bias, ReLU' layer after layer, and for one row at a time NumPy is
        ~15x faster than PyTorch (which is built for big batches and training)."""
        if self._np_for is not self.net:
            self._np_layers = self.net if isinstance(self.net, list) else numpy_layers(self.net)
            self._np_for = self.net
        return numpy_forward(self._np_layers, np.asarray(X, dtype=np.float32))

    # --- run hook: the STUDY step between rounds ---
    def adapt(self, records: list[dict], steps: int | None = None) -> dict:
        """Fine-tune a fresh copy of the pretrained Ghost on this player's turns so far.
        steps: None = the full study (adapt_steps). Act mode passes a few steps for the LIGHT study after every beast,
        elite or rival fight (A-019: the Wolf watches every fight, the full study stays before Wolf fights)."""
        n_steps = self.adapt_steps if steps is None else steps
        if self.record_only or not self.adapt_enabled:
            return {"turns_studied": 0, "seconds": 0.0}
        recs = [r for r in records if "ghost_x" in r and r.get("category") in TAGS and not r.get("forced")]
        if len(recs) < self.min_study_turns:
            self.net = self.base
            return {"turns_studied": len(recs), "seconds": 0.0}
        X = np.asarray([r["ghost_x"] for r in recs], dtype=np.float32)
        y = np.asarray([TAGS.index(r["category"]) for r in recs], dtype=np.int64)
        X, y = with_hidden_copies(X, y)          # learn her choices AND what to expect without seeing her hand
        t0 = time.perf_counter()
        if isinstance(self.base, list):          # NumPy Ghost: backprop + Adam by hand (ai/ghost_numpy.py)
            from ai.ghost_numpy import fine_tune_numpy
            self.net = fine_tune_numpy(self.base, X, y, steps=n_steps, lr=self.adapt_lr,
                                       seed=self.seed + len(recs), dropout=self.dropout)
        else:
            self.net = fine_tune(self.base, X, y, steps=n_steps, lr=self.adapt_lr,
                                 seed=self.seed + len(recs))
        half = len(recs)                          # accuracy on the hand-hidden copies = what the Wolf will use
        acc = float((self.predict_proba(X[half:]).argmax(1) == y[half:]).mean())
        return {"turns_studied": len(recs), "seconds": round(time.perf_counter() - t0, 3),
                "fit_accuracy": round(acc, 3)}


def numpy_layers(net) -> list[tuple[np.ndarray, np.ndarray]]:
    """Copy the weights (W) and biases (b) of every Linear layer out of a PyTorch network."""
    import torch.nn as nn
    return [(m.weight.detach().numpy().T.copy(), m.bias.detach().numpy().copy())
            for m in net if isinstance(m, nn.Linear)]


def numpy_forward(layers, X: np.ndarray) -> np.ndarray:
    """The network's forward pass by hand: x -> ReLU(x W1 + b1) -> ReLU(... ) -> scores -> softmax.
    (Dropout only acts during training, so it is simply skipped here.)"""
    h = X
    for i, (W, b) in enumerate(layers):
        h = h @ W + b
        if i < len(layers) - 1:
            h = np.maximum(h, 0.0)                       # ReLU
    h = h - h.max(axis=1, keepdims=True)                 # softmax, made numerically safe
    e = np.exp(h)
    return e / e.sum(axis=1, keepdims=True)


def fine_tune(base, X: np.ndarray, y: np.ndarray, steps: int = 40, lr: float = 1e-3, seed: int = 0,
              weight_decay: float = 1e-3):
    """Copy `base` and nudge it toward this player's data with a few gradient-descent steps.

    Few steps + weight decay + always starting from the pretrained weights = it learns the player's
    strongest habits without overfitting to a handful of turns."""
    import torch
    torch.manual_seed(seed)
    net = copy.deepcopy(base)
    net.train()
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=weight_decay)
    Xt, yt = torch.as_tensor(X), torch.as_tensor(y)
    loss_fn = torch.nn.CrossEntropyLoss()
    for _ in range(steps):
        opt.zero_grad()
        loss = loss_fn(net(Xt), yt)
        loss.backward()
        opt.step()
    net.eval()
    return net
