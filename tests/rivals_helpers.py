"""Shared helpers for the rivals tests (tests/test_rivals_*.py)."""
import random

from engine.combat import Fight
from engine.memory import Memory
from engine.rivals import RivalFighter, RivalPolicy, archetypes, make_rival_intent
from engine.run import Run
from engine.state import OwnedCard, PlayerFighter
from sim.bots import BOTS


def make_run(seed=0, cls="bastion", tier=0, profile=None, **kw):
    return Run(cls, tier=tier, seed=seed, rivals=({} if profile is None else profile), **kw)


def advance_to_hunt(run, bot_name="greedy", seed=0, want_rounds=(2, 4, 5, 7)):
    """Play wolf fights (and decline hunts) until a Hunt is on offer. Returns True if one is."""
    bot = BOTS[bot_name](random.Random(seed))
    for _ in range(5000):
        if run.over:
            return False
        if run.phase == "path" and run.hunt is not None and run.round in want_rounds:
            return True
        if run.phase == "path":
            run.step({"type": "path", "choice": "sanctum"})
            continue
        run.step(bot.act(run))
    raise AssertionError("did not finish")


def start_hunt(run):
    run.step({"type": "path", "choice": "hunt"})
    assert run.phase == "fight" and run.enemy_kind == "rival"


def force_end(run, won: bool, finisher=None, player_hp=None, rival_hp_pct=None):
    """End the current rival fight now, as a win or a loss, the way the engine would."""
    f = run.fight
    if won:
        f.mnemos.hp = 0
        if finisher:
            f.last_blow_enemy = finisher
        if player_hp is not None:
            f.player.hp = player_hp
        f._after_mnemos_hp_loss()
    else:
        f.player.hp = 0
        if finisher:
            f.last_blow_player = finisher
        if rival_hp_pct is not None:
            f.mnemos.hp = max(1, int(f.mnemos.max_hp * rival_hp_pct))
        f._after_player_hp_loss()
    assert f.over
    run._drain_fight_events()
    run._end_fight()


class PickPolicy:
    """Always uses the named intent of an archetype (a controlled rival for gimmick tests)."""

    def __init__(self, archetype, kinds):
        self.by_kind = {s["kind"]: s for s in archetypes()[archetype]["intents"]}
        self.kinds = list(kinds)
        self.i = 0

    def choose_intent(self, fight):
        kind = self.kinds[self.i % len(self.kinds)]
        self.i += 1
        return make_rival_intent(self.by_kind[kind], fight)


def rival_fight(archetype, kinds=None, *, hp=90, rival_hp=60, deck=("flicker", "hold_fast", "rampart"), class_id="bastion", policy=None,
                tier=0, round_no=1, setup=None):
    """A started fight against a rival with a controlled intent sequence."""
    cards_ = [OwnedCard(c) for c in deck]
    player = PlayerFighter(class_id, 90, hp, cards_, ())
    r = RivalFighter(rival_hp, rival_id="t-1", display="Test", archetype=archetype,
                     start_block=archetypes()[archetype]["start_block"])
    if setup:
        setup(r)
    pol = policy or (PickPolicy(archetype, kinds) if kinds else RivalPolicy(random.Random(0), archetype))
    f = Fight(player, r, pol, memory=Memory(), tier=tier, round_no=round_no)
    f.start()
    return f
