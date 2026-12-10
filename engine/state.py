"""Plain data objects that hold the game state. No rules live here (those are in combat.py / run.py)."""
from __future__ import annotations

from dataclasses import dataclass, field

from engine.content import CardDef, CardStats, cards


class Combatant:
    """Anything with HP, Block and statuses (the player or Mnemos)."""

    def __init__(self, name: str, max_hp: int, hp: int | None = None):
        self.name = name
        self.max_hp = max_hp
        self.hp = max_hp if hp is None else hp
        self.block = 0
        self.statuses: dict[str, int] = {}
        self.fresh: set[str] = set()   # statuses applied this turn by Mnemos (see statuses.py)
        self.was_hit = False           # hit by an attack this turn (Exposed counts down)
        self.attacked = False          # made an attack this turn (Sapped counts down)

    @property
    def hp_pct(self) -> float:
        return self.hp / self.max_hp if self.max_hp else 0.0

    @property
    def alive(self) -> bool:
        return self.hp > 0


@dataclass
class OwnedCard:
    """A card in the player's run deck (persists between fights)."""
    card_id: str
    upgraded: bool = False

    @property
    def card(self) -> CardDef:
        return cards()[self.card_id]

    @property
    def stats(self) -> CardStats:
        return self.card.stats(self.upgraded)


@dataclass
class Slot:
    """One card of the deck during a fight, with its fight-only state. Slot i = deck card i, for the whole fight;
    which PILE it is in (draw / hand / discard / spent) is kept by PlayerFighter as lists of slot numbers."""
    owned: OwnedCard
    used_up: bool = False       # Consume cards after use, Rituals after their one play (they go to the spent pile)
    plays: int = 0              # times played this fight
    temp: bool = False          # A-049: a card made during this fight (it is gone after the fight, never in the deck)

    @property
    def card(self) -> CardDef:
        return self.owned.card

    @property
    def stats(self) -> CardStats:
        return self.owned.stats


class PlayerFighter(Combatant):
    """The player inside one fight."""

    def __init__(self, class_id: str, max_hp: int, hp: int, deck: list[OwnedCard], relics: tuple = ()):
        super().__init__("Player", max_hp, hp)
        self.class_id = class_id
        self.slots = [Slot(owned=c) for c in deck]
        # The draw pile (decision A-015). Each pile is a list of slot numbers. The draw pile's END is its top.
        self.draw_pile: list[int] = []
        self.hand: list[int] = []
        self.discard: list[int] = []
        self.spent: list[int] = []        # Consumed cards and played Rituals: gone for the rest of the fight
        self.relics = set(relics)
        # Copies of each keepsake (stacking keepsakes, A-022): Run passes its list, which may repeat an id
        from collections import Counter
        self.relic_counts = Counter(relics)
        self.energy = 0
        self.bonus_energy_next = 0        # extra energy promised for next turn
        self.bonus_draw_next = 0          # extra cards promised for next turn (Woodsman's Rhythm, A-047)
        self.rituals: dict[str, int] = {}  # active Ritual effects -> value
        self.hp_lost_last_enemy_turn = 0  # for Reprisal
        self.veil_used = False            # Mourning Veil (once per fight)
        # A-049 data Rituals ("power" op): id -> {"hook", "filter", "effects", "n" (copies played), "slot"}
        self.powers: dict[str, dict] = {}
        self.bonus_block_next = 0         # Block promised for the start of next turn
        # Classes v2 (A-054, design/CLASSES_V2.md): each class's own resource. Any card may touch any of them,
        # but only the matching class gains them for free (Woodcutter: Grit from hits; Huntsman: a full quiver).
        self.grit = 0                     # Woodcutter: +1 per blow that costs HP or is fully blocked; cards spend it
        self.arrows = 0                   # Huntsman: Shot cards cost 1 Arrow each (plus Energy)
        self.aim = 0                      # Huntsman: + damage on each hit of the next Shot, then back to 0
        self.cauldron: list = []          # Hedge Witch: Brew cards waiting to go off at the start of the next turn


class Mnemos(Combatant):
    enemy = "wolf"        # a rival (engine/rivals.py) overrides this with "rival"
    gimmick = None        # rivals only: {"op": "toll" | "antidote" | "fury_on_break", ...}
    night_dmg_mult = 1.0  # act mode (A-034): the night makes the Wolf's attacks this much stronger

    def __init__(self, max_hp: int):
        super().__init__("Mnemos", max_hp)
        self.intent: dict | None = None
        self.phase = 1
        self.last_kairos_turn = -99
        self.intent_history: list[str] = []
