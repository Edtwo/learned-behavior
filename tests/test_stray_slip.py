"""A-036: the Stray's blocked blows Startle beasts, elites and rivals (engine/combat.py STRAY_SLIP).
A fully blocked attack from a non-wolf enemy leaves the attacker Staggered (1 turn); the Wolf never; other classes never."""
import random

from engine import statuses as st
from engine.beasts import BeastFighter, beast_defs
from engine.combat import Fight
from engine.mnemos import FixedPolicy
from engine.state import OwnedCard, PlayerFighter
from tests.conftest import make_fight


def _beast_fight(class_id="trickster"):
    bid = "grey_gander"
    fighter = BeastFighter(200, beast_id=bid, start_block=beast_defs()[bid]["start_block"])
    player = PlayerFighter(class_id, 90, 90, [OwnedCard("flicker")] * 5)
    f = Fight(player, fighter, FixedPolicy(["strike"]), rng=random.Random(2))
    f.start()
    return f


def test_fully_blocked_beast_attack_staggers_the_attacker():
    f = _beast_fight()
    f.player.block = 50                      # Claw (7) is swallowed whole
    f.step({"type": "end_turn"})
    assert f.player.hp == f.player.max_hp
    assert st.has(f.mnemos, "staggered")


def test_partly_blocked_beast_attack_does_not_stagger():
    f = _beast_fight()
    f.player.block = 3                       # 7 - 3 = 4 gets through
    f.step({"type": "end_turn"})
    assert f.player.hp < f.player.max_hp
    assert not st.has(f.mnemos, "staggered")


def test_the_wolf_is_never_startled_by_the_slip():
    f = make_fight(["flicker"], class_id="trickster", intents=["strike"], mnemos_hp=200)
    assert f.mnemos.enemy == "wolf"
    f.player.block = 50
    f.step({"type": "end_turn"})
    assert f.player.hp == f.player.max_hp
    assert not st.has(f.mnemos, "staggered")


def test_other_classes_never_startle_a_beast():
    f = _beast_fight("bastion")
    f.player.block = 50
    f.step({"type": "end_turn"})
    assert not st.has(f.mnemos, "staggered")
