"""The six scripted bot styles (CLAUDE.md section 7)."""
from __future__ import annotations

from engine import statuses as st
from sim.bots.base import Bot


class RandomBot(Bot):
    """Picks uniformly among legal actions, everywhere."""
    name = "random"

    def act(self, run) -> dict:
        return self.rng.choice(run.legal_actions())


class GreedyBot(Bot):
    """Maximizes damage. Barely blocks."""
    name = "greedy"
    weights = {"damage": 1.0, "block": 0.15, "heal": 0.1, "setup": 0.3}
    intent_aware = False
    sanctum_below = 0.30
    clearing_rate = 0.25
    hunt_rate = 0.60           # likes a fight when healthy


class TurtleBot(Bot):
    """Blocks a lot, whatever Mnemos intends."""
    name = "turtle"
    weights = {"damage": 0.5, "block": 1.2, "heal": 0.4, "setup": 0.3}
    intent_aware = False
    sanctum_below = 0.50
    clearing_rate = 0.35
    hunt_rate = 0.10           # avoids optional fights

    def relic_action(self, run):
        for i, r in enumerate(run.offers):
            if r in ("mourning_veil", "seventh_slot"):
                return {"type": "relic", "pick": i}
        return {"type": "relic", "pick": 0}


class HealerBot(Bot):
    """Plays normally, but heals whenever below 40% HP and retreats to the Sanctum when hurt."""
    name = "healer"
    weights = {"damage": 0.8, "block": 0.5, "heal": 1.5, "setup": 0.3}
    sanctum_below = 0.50
    hunt_rate = 0.25

    def style_weights(self, run, fight):
        w = dict(self.weights)
        w["heal"] = 3.0 if fight.player.hp_pct < 0.4 else 0.1
        return w


class ComboBot(Bot):
    """Sets up statuses and Rituals first, then cashes in with big hits."""
    name = "combo"
    weights = {"damage": 0.8, "block": 0.4, "heal": 0.3, "setup": 1.5}
    sanctum_below = 0.35
    hunt_rate = 0.40

    def style_weights(self, run, fight):
        w = dict(self.weights)
        debuffs = sum(1 for d in st.DEBUFFS if st.has(fight.mnemos, d))
        if debuffs >= 2:
            w["setup"], w["damage"] = 0.3, 1.3   # payoff time
        return w

    def relic_action(self, run):
        for i, r in enumerate(run.offers):
            if r in ("ink_of_ruin", "cracked_hourglass"):
                return {"type": "relic", "pick": i}
        return {"type": "relic", "pick": 0}


class AdaptiveBot(Bot):
    """Changes style every 3 rounds: greedy -> turtle -> combo (then healer)."""
    name = "adaptive"
    CYCLE = (GreedyBot, TurtleBot, ComboBot, HealerBot)

    def __init__(self, rng):
        super().__init__(rng)
        self.styles = [cls(rng) for cls in self.CYCLE]

    def current(self, run) -> Bot:
        return self.styles[((run.round - 1) // 3) % len(self.styles)]

    def act(self, run):
        return self.current(run).act(run)


BOTS = {cls.name: cls for cls in (RandomBot, GreedyBot, TurtleBot, HealerBot, ComboBot, AdaptiveBot)}
