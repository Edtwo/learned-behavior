"""The 'noisy' bot (FUN_REPORT C3): a stand-in for a human.

Plays like the Healer bot, but 30% of the time it makes a random legal choice instead.
Real people are not perfectly consistent, so Kairos accuracy is tuned against this bot,
not against the perfectly predictable scripted bots.
"""
from __future__ import annotations

from sim.bots.styles import HealerBot

NOISE = 0.30


class NoisyBot(HealerBot):
    name = "noisy"

    def act(self, run) -> dict:
        if self.rng.random() < NOISE:
            return self.rng.choice(run.legal_actions())
        return super().act(run)
