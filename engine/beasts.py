"""Lesser beasts: the small `fight` stops on the node map (decision A-016, data in engine/data/beasts.json).

A beast is a Mnemos-shaped enemy (HP, Block, statuses, one intent per turn) with `enemy = "beast"`, so the battle
engine knows: no Pounce, no phase 2, no prediction. They are fought like Hunts: the Run gives the fight a throw-away
Memory and NO Ghost, so nothing a beast sees ever reaches the Wolf's memory, the Ghost's study or the intel lines.
Every logged turn and fight says "enemy": "beast" so the analysis can leave them out.

Elites (A-019 Phase 1, A-021): entries with "elite": true. Harder beasts (about 1.6x the HP, one trait each), 3 per
act. They are labelled "enemy": "elite". In act mode (Run(map=True)) beasts and elites DO use the run's Memory and
the Ghost (the Wolf watches every fight, A-019); only the old stretch map keeps them isolated.
"""
from __future__ import annotations

import random
from functools import lru_cache

from engine.content import _load, mnemos_cfg
from engine.rivals import RivalPolicy
from engine.state import Mnemos


@lru_cache(maxsize=1)
def beast_defs() -> dict:
    return _load("beasts.json")["beasts"]


class BeastFighter(Mnemos):
    enemy = "beast"

    def __init__(self, max_hp: int, *, beast_id: str, start_block: int = 0):
        super().__init__(max_hp)
        d = beast_defs()[beast_id]
        self.name = d["name"]
        self.beast_id = beast_id
        self.elite = bool(d.get("elite"))
        if self.elite:
            self.enemy = "elite"
        self.gimmick = dict(d["gimmick"])
        self.fury_gained = 0
        self.block = start_block


def beast_max_hp(beast_id: str, round_no: int, tier: int) -> int:
    """HP scales with the round and the tier exactly like the Wolf's (same hp_mult)."""
    d = beast_defs()[beast_id]
    return int(round((d["hp"] + d["hp_per_round"] * (round_no - 1)) * mnemos_cfg()["tiers"][str(tier)]["hp_mult"]))


class BeastPolicy(RivalPolicy):
    """A seeded weighted pick from the beast's intent pool (same anti-repeat rules as the rivals)."""

    def __init__(self, rng: random.Random, beast_id: str):
        super().__init__(rng, "toll_keeper")        # any archetype: the spec is replaced right away
        self.spec = beast_defs()[beast_id]
        self.archetype = beast_id


def pick_beast(rng: random.Random, act: int | None = None) -> str:
    """A normal beast. act=None (the old stretch map): the three original beasts only, as before. Act mode (A-052):
    the original three (they roam every act) plus this act's own beasts."""
    if act is None:
        return rng.choice(sorted(k for k, d in beast_defs().items() if not d.get("elite") and not d.get("act_only")))
    return rng.choice(sorted(k for k, d in beast_defs().items() if not d.get("elite") and d.get("act") in (None, act)))


def pick_elite(rng: random.Random, act: int) -> str:
    """One of this act's elites."""
    return rng.choice(sorted(k for k, d in beast_defs().items() if d.get("elite") and d.get("act") == act))


def begin_beast_fight(beast_id: str, seed, round_no: int, tier: int, salt: str = "", hp_scale: float = 1.0,
                      dmg_scale: float = 1.0):
    """Returns (fighter, policy, intro). The policy has its own seeded stream (never the Wolf's).
    salt: act mode passes the node id, so two fights against the same beast at the same level differ.
    hp_scale / dmg_scale: act mode's per-act multipliers (engine/data/acts.json "beasts" / "elites")."""
    d = beast_defs()[beast_id]
    fighter = BeastFighter(int(round(beast_max_hp(beast_id, round_no, tier) * hp_scale)), beast_id=beast_id,
                           start_block=d["start_block"])
    fighter.dmg_scale = dmg_scale
    policy = BeastPolicy(random.Random(f"{seed}-beast-fight-{round_no}-{beast_id}{salt}"), beast_id)
    intro = {"beast_id": beast_id, "name": d["name"], "blurb": d["blurb"], "gimmick": d["gimmick"]["text"],
             "hp": fighter.max_hp, "elite": fighter.elite}
    return fighter, policy, intro
