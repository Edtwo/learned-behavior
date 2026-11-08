from sim.bots.noisy import NoisyBot
from sim.bots.styles import BOTS as _STYLE_BOTS

BOTS = {**_STYLE_BOTS, NoisyBot.name: NoisyBot}
