"""Loads game content (cards, classes, relics, Mnemos numbers, intel lines) from engine/data/*.json.

Keeping content in JSON means numbers can change without touching rules code,
and the AI can later read card *features* (damage, block, cost...) straight from this data.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

# Every card has exactly one tag. A turn's "category" (used by Kairos and Mnemos's memory)
# is whichever tag the player spent the most energy on that turn.
TAGS = ("attack", "defend", "heal", "setup")
CARD_TYPES = ("strike", "technique", "ritual")
RARITIES = ("common", "uncommon", "rare")


@dataclass(frozen=True, eq=False)
class CardStats:
    """The numbers for one version of a card (base or upgraded)."""
    name: str
    cost: int
    effects: tuple       # tuple of effect dicts, run in order by the engine
    text: str


@dataclass(frozen=True, eq=False)
class CardDef:
    id: str
    name: str
    owner: str           # "shared" or a class id
    type: str            # strike / technique / ritual
    rarity: str
    tag: str             # attack / defend / heal / setup
    keywords: tuple      # "echo", "consume", "keep", "brew" (A-054), ...
    starter: bool
    base: CardStats
    plus: CardStats
    act_only: bool = False      # A-049: only in act mode (the web game); the old modes keep their golden results
    end_turn: tuple = ()        # A-049 curses: effects that happen if the card is still in the hand at the end of the turn
    arrows: int = 0             # A-054 Shot cards: Arrows spent to play it (on top of Energy); Aim adds to its hits

    @property
    def is_shot(self) -> bool:
        return self.arrows > 0

    @property
    def is_brew(self) -> bool:          # A-054 Brew: goes into the Cauldron and its effects happen next turn
        return "brew" in self.keywords

    def stats(self, upgraded: bool) -> CardStats:
        return self.plus if upgraded else self.base

    @property
    def is_echo(self) -> bool:
        return "echo" in self.keywords

    @property
    def is_consume(self) -> bool:
        return "consume" in self.keywords

    @property
    def is_ritual(self) -> bool:
        return self.type == "ritual"

    # A-049 keywords
    @property
    def is_keep(self) -> bool:          # Keep: stays in the hand at the end of the turn (Slay the Spire's Retain)
        return "keep" in self.keywords

    @property
    def unplayable(self) -> bool:       # curses (and a few odd cards) can never be played
        return "unplayable" in self.keywords

    @property
    def is_curse(self) -> bool:
        return self.type == "curse"


@dataclass(frozen=True, eq=False)
class ClassDef:
    id: str
    name: str
    title: str
    hp: int
    passive_id: str
    passive_name: str
    passive_text: str
    starting_deck: tuple


@dataclass(frozen=True, eq=False)
class RelicDef:
    id: str
    name: str
    text: str
    tier: str = "common"        # common / uncommon / rare / boss (A-022)
    stacks: bool = False        # True = copies allowed, the effect scales with the count
    classic: bool = False       # one of the five original keepsakes (the old path and stretch map offer only these)
    effects: tuple = ()         # data-driven effects run by engine/keepsakes.py (the classic five are coded by id)


def _load(name: str) -> dict:
    with open(DATA_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def _card_from_json(d: dict) -> CardDef:
    base = CardStats(
        name=d["name"],
        cost=-1 if d["cost"] == "X" else d["cost"],      # A-049: "X" = spend all your Energy (stored as -1)
        effects=tuple(d["effects"]),
        text=d["text"],
    )
    p = d.get("plus", {})
    plus = CardStats(
        name=d["name"] + "+",
        cost=p.get("cost", base.cost),
        effects=tuple(p.get("effects", d["effects"])),
        text=p.get("text", base.text),
    )
    return CardDef(
        id=d["id"], name=d["name"], owner=d["owner"], type=d["type"], rarity=d["rarity"],
        tag=d["tag"], keywords=tuple(d.get("keywords", [])), starter=d.get("starter", False),
        base=base, plus=plus, act_only=bool(d.get("act_only", False)), end_turn=tuple(d.get("end_turn", ())),
        arrows=int(d.get("arrows", 0)),
    )


@lru_cache(maxsize=None)
def cards() -> dict[str, CardDef]:
    return {c["id"]: _card_from_json(c) for c in _load("cards.json")["cards"]}


@lru_cache(maxsize=None)
def classes() -> dict[str, ClassDef]:
    out = {}
    for c in _load("classes.json")["classes"]:
        out[c["id"]] = ClassDef(
            id=c["id"], name=c["name"], title=c["title"], hp=c["hp"],
            passive_id=c["passive"]["id"], passive_name=c["passive"]["name"],
            passive_text=c["passive"]["text"], starting_deck=tuple(c["starting_deck"]),
        )
    return out


@lru_cache(maxsize=None)
def relics() -> dict[str, RelicDef]:
    path = DATA_DIR / "relics.json"
    if not path.exists():
        return {}
    return {r["id"]: RelicDef(r["id"], r["name"], r["text"], tier=r.get("tier", "common"),
                              stacks=bool(r.get("stacks", False)), classic=bool(r.get("classic", False)),
                              effects=tuple(r.get("effects", ())))
            for r in _load("relics.json")["relics"]}


@lru_cache(maxsize=None)
def mnemos_cfg() -> dict:
    return _load("mnemos.json")


@lru_cache(maxsize=None)
def intel_cfg() -> dict:
    path = DATA_DIR / "intel.json"
    return _load("intel.json") if path.exists() else {"habits": [], "relearn": {}}


@lru_cache(maxsize=None)
def blessings_cfg() -> dict:
    """Mother's Parting Gift (A-041): the four rows of gifts offered before the first fight."""
    return _load("blessings.json")


@lru_cache(maxsize=None)
def remedies_cfg() -> dict:
    """Remedies (A-042): one-use pocket items, their drops and prices."""
    return _load("remedies.json")


def remedy_defs() -> dict:
    return {r["id"]: r for r in remedies_cfg()["remedies"]}


def draft_pool(class_id: str, act: bool = False) -> list[CardDef]:
    """Cards a class can be offered in a Draft: its own class cards + the shared pool (starters excluded).
    act=False leaves out the act-mode-only cards (A-049), so the old modes, the training env and the bots' random
    decks stay exactly as they were."""
    return [c for c in cards().values() if c.owner in ("shared", class_id) and not c.starter and (act or not c.act_only)]


def curse_ids() -> list[str]:
    """A-049: every curse (owner "curse"). Curses are never offered as rewards; events and some keepsakes add them."""
    return sorted(c.id for c in cards().values() if c.owner == "curse")
