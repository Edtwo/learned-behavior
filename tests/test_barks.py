"""Speech bubble lines (A-039, engine/data/barks.json): every beast, elite and rival has a voice, and lines fit."""
import json
from pathlib import Path

from engine.beasts import beast_defs
from engine.rivals import rivals_cfg

BARKS = json.loads((Path(__file__).parent.parent / "engine" / "data" / "barks.json").read_text(encoding="utf-8"))
KINDS = {"start", "attack", "defend", "buff", "debuff", "hurt", "low", "red_low", "pounce_hit", "pounce_miss"}


def test_every_foe_has_lines():
    for bid in beast_defs():
        assert bid in BARKS, bid
    for arch in rivals_cfg()["archetypes"]:
        assert "rival_" + arch in BARKS, arch
    assert {"start", "attack", "hurt", "pounce_hit", "pounce_miss"} <= set(BARKS["wolf"])


def test_lines_are_short_and_kinds_known():
    for who, d in BARKS.items():
        if who.startswith("_comment"):
            continue
        assert set(d) <= KINDS, (who, set(d) - KINDS)
        for kind, lines in d.items():
            assert lines and all(isinstance(s, str) and 0 < len(s) <= 70 for s in lines), (who, kind)


def test_fallback_covers_every_kind_a_beast_can_hit():
    assert {"start", "attack", "defend", "buff", "debuff", "hurt", "low", "red_low"} <= set(BARKS["_beast"])
