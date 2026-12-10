"""BossView: what the wolf's network SEES (the observation), what it MAY do (the action mask) and how its
chosen action becomes an intent. Shared by training (MnemosEnv) and play (NeuralPolicy).

It lives in its own module with NO Gymnasium and NO bot imports, so the exact same code runs in the browser
(Pyodide) as in training. That is the whole point: if training and play built the observation differently, the
network would be seeing numbers it was never trained on (a distribution shift, NOTES concept 32).
"""
from __future__ import annotations

import numpy as np

from ai.features import N_CLASS_RES, N_DECK, class_resource_features, deck_features
from engine import statuses as st
from engine.content import TAGS, classes, mnemos_cfg
from engine.mnemos import make_intent

ACTIONS = ("strike", "crush", "barrage", "ward", "guarded", "gather",
           "unravel", "drain", "blight", "kairos", "recall")
A_KAIROS = ACTIONS.index("kairos")
A_RECALL = ACTIONS.index("recall")
CLASS_IDS = tuple(sorted(classes()))
MAX_DECK = 20              # deck size is scaled by this (no cap since the draw pile, A-015)
RITUALS = ("thornwall", "iron_memory", "venom_shroud", "eclipse", "thousand_faces")
STATUS_SCALE = {"exposed": 4, "sapped": 4, "staggered": 2, "might": 10, "venom": 10}


def _clip(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else float(x)


class BossView:
    """Needs two attributes: `fight` (the current Fight) and `rng` (a seeded random.Random for the Pounce guess)."""

    fight = None
    rng = None

    # ------------------------------------------------------------------
    def action_masks(self) -> np.ndarray:
        """True = this intent is allowed right now. Only real game rules are masked here,
        not style rules (the scripted 'never Crush twice' rule is something the network may learn or not)."""
        f = self.fight
        mask = np.ones(len(ACTIONS), dtype=bool)
        if f is None or f.over:
            return mask
        k = mnemos_cfg()["kairos"]
        cd = k["cooldown_phase2"] if f.mnemos.phase == 2 else k["cooldown"]
        kairos_ready = f.turn >= k["min_turn"] and f.turn - f.mnemos.last_kairos_turn >= cd
        has_prediction = f.predict_next("kairos").samples > 0
        # Fog in the Hollow (Obscure) and the Lamplighter's lantern: while a confidence scale is pending,
        # the Wolf is "too unsure of you to Pounce". The scripted wolf obeys this through its confidence bar;
        # the network needs it as a rule, or the card's text would be a lie against it (decision A-002).
        fogged = f.memory.peek_scale() < 1.0
        mask[A_KAIROS] = kairos_ready and has_prediction and not fogged
        mask[A_RECALL] = f.mnemos.phase == 2
        return mask

    def _make_intent(self, action: int) -> dict:
        kind = ACTIONS[action]
        f = self.fight
        scale = f.memory.take_scale()            # Obscure hook, consumed once per decision
        if kind != "kairos":
            return make_intent(kind, f)
        # The network decides WHETHER to gamble; WHAT it guesses comes from its memory (later: the Ghost),
        # sampled from the belief so a mostly-predictable player can still slip through.
        pred = f.predict_next("kairos")
        cats = [t for t in TAGS if pred.probs[t] > 0]
        guess = self.rng.choices(cats, weights=[pred.probs[t] for t in cats])[0]
        return make_intent("kairos", f, prediction=guess, confidence=pred.confidence * scale)

    # ------------------------------------------------------------------
    def _zero_obs(self) -> list[float]:
        return [0.0] * (14 + len(CLASS_IDS) + len(RITUALS) + N_DECK
                        + 10 + 6 + 6 + len(ACTIONS) + N_CLASS_RES)

    def _obs(self) -> np.ndarray:
        f = self.fight
        p, m = f.player, f.mnemos
        o: list[float] = []
        # --- the player (14 + class one-hot + rituals) ---
        o += [p.hp_pct, _clip(p.max_hp / 100), _clip(p.block / 50), _clip(p.energy / 5)]
        o += [_clip(st.get(p, s) / STATUS_SCALE[s]) for s in ("exposed", "sapped", "might", "venom")]
        o += [_clip(p.hp_lost_last_enemy_turn / 30), float(p.veil_used),
              _clip(len(p.slots) / MAX_DECK), _clip(len(p.relics) / 5),
              float("glass_of_lethe" in p.relics and not f.lethe_used), _clip(p.bonus_energy_next / 2)]
        o += [1.0 if p.class_id == c else 0.0 for c in CLASS_IDS]
        o += [1.0 if r in p.rituals else 0.0 for r in RITUALS]
        # --- the player's deck as the Wolf knows it: NOT her hand (A-015), only the public pile counts and the
        #     mix of cards it has not seen since the last shuffle (by features, not IDs) ---
        o += deck_features(f)
        # --- Mnemos itself (10) ---
        o += [m.hp_pct, _clip(m.max_hp / 200), _clip(m.block / 50), float(m.phase == 2)]
        o += [_clip(st.get(m, s) / STATUS_SCALE[s]) for s in ("exposed", "sapped", "staggered", "might", "venom")]
        o += [_clip((f.turn - m.last_kairos_turn) / 6)]
        # --- the fight (6) ---
        o += [_clip(f.turn / f.turn_limit), _clip(f.round_no / 8), _clip(f.tier / 3),
              _clip(f.kairos_misses / 5), _clip(f.kairos_hits / 5), float(f.mnemos.last_kairos_turn == f.turn - 1)]
        # --- what Mnemos's memory predicts (4 probabilities + confidence + amount of data) (6) ---
        pred = f.predict_next("kairos")      # the Ghost when plugged in, else the counter
        # (the confidence it sees is already dimmed by a pending Obscure scale: a defined hook, never hidden)
        o += [pred.probs[t] for t in TAGS] + [pred.confidence * f.memory.peek_scale(), _clip(pred.samples / 30)]
        # --- Mnemos's PREVIOUS intent (one-hot) ---
        prev = m.intent_history[-1] if m.intent_history else None
        o += [1.0 if prev == a else 0.0 for a in ACTIONS]
        # --- A-054: her class resource (Grit / Arrows / Aim / Brews brewing), public like her Block ---
        o += class_resource_features(f)
        return np.asarray(o, dtype=np.float32)
