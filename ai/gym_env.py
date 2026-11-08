"""Gymnasium environment: Mnemos as a reinforcement-learning AGENT (Checkpoint 1 skeleton, no training yet).

The four RL ideas, in this game (full explanations in learning/NOTES.md):
  OBSERVATION  what Mnemos "sees" when it must choose: a list of ~240 numbers describing both fighters,
               the player's cards, the fight, and what its memory predicts the player will do.
  ACTION       which intent to show this turn: one of 11 (Strike, Crush, ..., Kairos, Recall).
  REWARD       the score signal: +1 when Mnemos wins the fight, -1 when it loses (optionally a small
               bonus each step for HP swings). PPO adjusts the network to collect more reward.
  POLICY       the network that maps observation -> action probabilities (trained in CP2).

ACTION MASKING: some intents are illegal at some moments (Kairos on cooldown, Recall before phase 2).
action_masks() returns True/False per action; MaskablePPO (sb3-contrib) never picks a masked action.

One EPISODE = one fight against a scripted bot with a randomized class, deck, round and HP,
so Mnemos learns to handle every class (the class is a one-hot input).
"""
from __future__ import annotations

import random

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from ai.features import N_SLOT, slot_features
from engine import statuses as st
from engine.combat import Fight
from engine.content import TAGS, classes, draft_pool, mnemos_cfg, relics
from engine.memory import Memory, hp_band
from engine.mnemos import make_intent, mnemos_max_hp
from engine.state import Mnemos, OwnedCard, PlayerFighter
from sim.bots import BOTS
from sim.bots.noisy import NOISE, NoisyBot
from sim.bots.styles import AdaptiveBot, RandomBot

ACTIONS = ("strike", "crush", "barrage", "ward", "guarded", "gather",
           "unravel", "drain", "blight", "kairos", "recall")
A_KAIROS = ACTIONS.index("kairos")
A_RECALL = ACTIONS.index("recall")
CLASS_IDS = tuple(sorted(classes()))
MAX_SLOTS = 7
RITUALS = ("thornwall", "iron_memory", "venom_shroud", "eclipse", "thousand_faces")
STATUS_SCALE = {"exposed": 4, "sapped": 4, "staggered": 2, "might": 10, "venom": 10}
MAX_PLAYER_STEPS = 200          # safety cap on bot actions in one player turn


def _clip(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else float(x)


class MnemosEnv(gym.Env):
    metadata = {"render_modes": ["ansi"]}

    def __init__(self, tier: int | None = None, opponents=None, reward_shaping: float = 0.0,
                 render_mode: str | None = None, classes=None):
        """tier: fixed difficulty tier, or None to randomize. opponents: bot names to train against.
        reward_shaping: weight of the optional per-step HP-swing bonus (0 = only win/loss reward).
        classes: class ids to draw from (None = all three; used by evaluation to test one class at a time)."""
        super().__init__()
        self.tier = tier
        self.class_ids = tuple(classes) if classes else CLASS_IDS
        self.opponents = list(opponents or BOTS)
        self.reward_shaping = reward_shaping
        self.render_mode = render_mode
        self.action_space = spaces.Discrete(len(ACTIONS))
        self.obs_size = len(self._zero_obs())
        self.observation_space = spaces.Box(0.0, 1.0, shape=(self.obs_size,), dtype=np.float32)
        self.fight: Fight | None = None

    # ------------------------------------------------------------------
    def reset(self, *, seed: int | None = None, options: dict | None = None):
        super().reset(seed=seed)
        self.rng = random.Random(int(self.np_random.integers(0, 2**31 - 1)))
        r = self.rng
        class_id = r.choice(self.class_ids)
        cdef = classes()[class_id]
        tier = self.tier if self.tier is not None else r.randint(0, 3)
        round_no = r.randint(1, mnemos_cfg()["rounds_per_run"])

        # Randomized deck: the starting deck plus 0-1 drafted cards, some upgraded
        deck_ids = list(cdef.starting_deck)
        pool = [c.id for c in draft_pool(class_id) if c.id not in deck_ids]
        deck_ids += r.sample(pool, k=r.randint(0, 1))
        deck = [OwnedCard(cid, r.random() < 0.3) for cid in deck_ids]
        relic_ids = tuple(r.sample(sorted(relics()), k=r.randint(0, 2)))
        hp = max(1, int(cdef.hp * r.uniform(0.5, 1.0)))

        player = PlayerFighter(class_id, cdef.hp, hp, deck, relic_ids)
        boss = Mnemos(mnemos_max_hp(round_no, tier))
        self.fight = Fight(player, boss, policy=None, memory=Memory(), tier=tier, round_no=round_no)
        self.bot_name = r.choice(self.opponents)
        self.bot = BOTS[self.bot_name](random.Random(r.random()))
        self.fight.start()                       # pauses at Mnemos's first decision
        self._last_hp = (player.hp, boss.hp)
        self.last_action = None
        return self._obs(), self._info()

    def step(self, action: int):
        f = self.fight
        assert f is not None and f.awaiting_intent, "call reset() first"
        mask = self.action_masks()
        illegal = not mask[action]
        if illegal:                              # only random-action testers do this; MaskablePPO never will
            action = ACTIONS.index("strike")
        f.commit_intent(self._make_intent(int(action)))
        self.last_action = int(action)

        # The scripted bot plays its whole turn, then Mnemos's intent resolves, then the next turn starts
        for _ in range(MAX_PLAYER_STEPS):
            if f.over or f.awaiting_intent:
                break
            f.step(self._bot_action())
        f.pop_events()

        reward, terminated, truncated = 0.0, False, False
        if f.over:
            terminated = f.result in ("win", "loss")
            truncated = f.result == "timeout"
            reward = {"loss": 1.0, "win": -1.0, "timeout": 0.0}[f.result]   # "loss" = the PLAYER lost
        if self.reward_shaping:
            p_hp, m_hp = f.player.hp, f.mnemos.hp
            dmg_dealt = (self._last_hp[0] - p_hp) / f.player.max_hp
            dmg_taken = (self._last_hp[1] - m_hp) / f.mnemos.max_hp
            reward += self.reward_shaping * (dmg_dealt - dmg_taken)
            self._last_hp = (p_hp, m_hp)
        if illegal:
            reward -= 0.01
        info = self._info()
        info["illegal_action"] = illegal
        return self._obs(), float(reward), terminated, truncated, info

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
        has_prediction = f.memory.predict("kairos", hp_band(f.player.hp_pct)).samples > 0
        mask[A_KAIROS] = kairos_ready and has_prediction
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
        pred = f.memory.predict("kairos", hp_band(f.player.hp_pct))
        cats = [t for t in TAGS if pred.probs[t] > 0]
        guess = self.rng.choices(cats, weights=[pred.probs[t] for t in cats])[0]
        return make_intent("kairos", f, prediction=guess, confidence=pred.confidence * scale)

    def _bot_action(self) -> dict:
        f, bot = self.fight, self.bot
        if isinstance(bot, RandomBot) or (isinstance(bot, NoisyBot) and bot.rng.random() < NOISE):
            return bot.rng.choice(f.legal_actions())
        if isinstance(bot, AdaptiveBot):
            style = bot.styles[((f.round_no - 1) // 3) % len(bot.styles)]
            return style.fight_action(None, f)
        return bot.fight_action(None, f)

    # ------------------------------------------------------------------
    def _zero_obs(self) -> list[float]:
        return [0.0] * (14 + len(CLASS_IDS) + len(RITUALS) + MAX_SLOTS * N_SLOT
                        + 10 + 6 + 6 + len(ACTIONS))

    def _obs(self) -> np.ndarray:
        f = self.fight
        p, m = f.player, f.mnemos
        o: list[float] = []
        # --- the player (14 + class one-hot + rituals) ---
        o += [p.hp_pct, _clip(p.max_hp / 100), _clip(p.block / 50), _clip(p.energy / 5)]
        o += [_clip(st.get(p, s) / STATUS_SCALE[s]) for s in ("exposed", "sapped", "might", "venom")]
        o += [_clip(p.hp_lost_last_enemy_turn / 30), float(p.veil_used),
              _clip(len(p.slots) / MAX_SLOTS), _clip(len(p.relics) / 5),
              float("glass_of_lethe" in p.relics and not f.lethe_used), _clip(p.bonus_energy_next / 2)]
        o += [1.0 if p.class_id == c else 0.0 for c in CLASS_IDS]
        o += [1.0 if r in p.rituals else 0.0 for r in RITUALS]
        # --- the player's equipped cards (by features, not IDs) ---
        for i in range(MAX_SLOTS):
            o += slot_features(f, i if i < len(p.slots) else None)
        # --- Mnemos itself (10) ---
        o += [m.hp_pct, _clip(m.max_hp / 200), _clip(m.block / 50), float(m.phase == 2)]
        o += [_clip(st.get(m, s) / STATUS_SCALE[s]) for s in ("exposed", "sapped", "staggered", "might", "venom")]
        o += [_clip((f.turn - m.last_kairos_turn) / 6)]
        # --- the fight (6) ---
        o += [_clip(f.turn / f.turn_limit), _clip(f.round_no / 8), _clip(f.tier / 3),
              _clip(f.kairos_misses / 5), _clip(f.kairos_hits / 5), float(f.mnemos.last_kairos_turn == f.turn - 1)]
        # --- what Mnemos's memory predicts (4 probabilities + confidence + amount of data) (6) ---
        pred = f.memory.predict("kairos", hp_band(p.hp_pct))
        o += [pred.probs[t] for t in TAGS] + [pred.confidence, _clip(pred.samples / 30)]
        # --- Mnemos's PREVIOUS intent (one-hot) ---
        prev = m.intent_history[-1] if m.intent_history else None
        o += [1.0 if prev == a else 0.0 for a in ACTIONS]
        return np.asarray(o, dtype=np.float32)

    def _info(self) -> dict:
        f = self.fight
        return {"class": f.player.class_id, "opponent": self.bot_name, "turn": f.turn,
                "round": f.round_no, "tier": f.tier, "result": f.result}

    def render(self):
        if self.render_mode == "ansi" and self.fight is not None:
            from sim.play_cli import render_fight
            return render_fight({"round": self.fight.round_no, "rounds": 8, "tier": self.fight.tier,
                                 "fight": self.fight.public_state()})
        return None
