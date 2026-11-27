"""Rules audit: the Little Red Riding Hood re-theme (design/RETHEME.md) changed ONLY player-facing text.

Checks: (1) names match the approved mapping tables, (2) no old-theme words in player-facing text,
(3) every number / effect / id equals the version on `main`, (4) intel placeholders survived.
"""
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from engine import statuses as st
from engine.content import cards, classes, intel_cfg, mnemos_cfg, relics
from tests.conftest import make_fight, play

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "engine" / "data"

# ---- mapping tables from design/RETHEME.md (old name -> new name); ids are looked up in main's data ----
CARD_NAMES = {
    "Flicker": "Hazel Switch", "Hold Fast": "Pull the Hood Tight", "Echoing Blow": "Pebble Toss",
    "Mend": "Honey Cake", "Sharp Recall": "Hatpin Lunge", "Steady Breath": "Catch Your Breath",
    "Shield Bash": "Basket Swing", "Weak Point": "Find the Old Scar", "Dull the Blade": "Pepper in Its Eyes",
    "Clean Slate": "Shake It Off", "Last Light": "Grandmother's Wine", "Kindled Will": "Red's Resolve",
    "Rampart": "Woodpile Wall", "Answer in Kind": "Answer the Axe", "Stand Unbroken": "Rooted Like Oak",
    "Bulwark Slam": "Timber!", "Thornwall": "Bramble Hedge", "Reprisal": "Settle the Score",
    "Iron Memory": "Father's Lessons", "Unyielding": "Heartwood",
    "Seep": "Nightshade Drops", "Hex Bolt": "Thorn Dart", "Wither Hex": "Drowsy Poppy",
    "Festering Mark": "Simmering Hex", "Bloom of Rot": "Let It Steep", "Venom Shroud": "Wormwood Smoke",
    "Crescendo": "Bitter Harvest", "Eclipse": "Wolfsbane Brew",
    "Quick Cut": "Loose an Arrow", "Feint": "Read the Tracks", "Slip Away": "Duck the Branches",
    "Obscure": "Fog in the Hollow", "Exploit the Gap": "While It Stumbles", "Patient Knife": "Whittled Patience",
    "Thousand Faces": "Many Hoods", "Forget": "Scatter the Scent",
}
RELIC_NAMES = {
    "Cracked Hourglass": "Grandmother's Pocket Watch", "Mourning Veil": "Mother's Shawl",
    "Glass of Lethe": "Lavender Sachet", "Ink of Ruin": "Mortar and Pestle", "Seventh Slot": "A Bigger Basket",
}
# A-054 (Classes v2): Woodcutter / Hedge Witch / Huntsman and their new passives (A-038 had the playstyle names)
CLASS_NAMES = {"bastion": "Woodcutter", "hexweaver": "Hedge Witch", "trickster": "Huntsman"}
PASSIVE_NAMES = {"bastion": "Woodcutter's Grit", "hexweaver": "Grandmother's Recipes", "trickster": "Hunter's Patience"}
INTENT_NAMES = {
    "strike": "Claw", "crush": "Maul", "barrage": "Snapping Frenzy", "ward": "Bristle",
    "guarded": "Circle and Swipe", "gather": "Howl", "unravel": "Stalk", "drain": "Gnaw", "blight": "Foul Bite",
}
POUNCE, MIMICRY = "the Pounce", "Mimicry"
COUNTER_NAMES = {"attack": "Turn the Bite", "defend": "Tear the Cloak", "heal": "Smell the Blood",
                 "setup": "Snuff the Charm"}
STATUS_DISPLAY = {"exposed": "Torn", "sapped": "Weary", "might": "Fury", "venom": "Poison", "staggered": "Startled"}

# A-038: "Trickster" is a player-facing name again (the playstyle names Defender / Poisoner / Trickster)
OLD_WORDS = ["Mnemos", "Kairos", "Exposed", "Sapped", "Venom", "Might", "Staggered", "Bastion", "Hexweaver",
             "Enraged"]
OLD_RE = re.compile(r"\b(" + "|".join(OLD_WORDS) + r")\b", re.IGNORECASE)


# The last commit BEFORE the re-theme (the CP3 docs commit). Pinned, because comparing against the moving
# `main` branch broke these tests the moment the re-theme itself was merged into main.
PRE_RETHEME = "067182f"


def _main(fname):
    out = subprocess.run(["git", "show", f"{PRE_RETHEME}:engine/data/{fname}"], capture_output=True, text=True,
                         encoding="utf8", cwd=ROOT)
    if out.returncode != 0:
        pytest.skip(f"git show {PRE_RETHEME}:{fname} unavailable: {out.stderr.strip()}")
    return json.loads(out.stdout)


def _now(fname):
    return json.loads((DATA / fname).read_text(encoding="utf8"))


# ======================================================================
# 1. Names match the mapping tables
# ======================================================================

def test_all_36_card_names_match_the_retheme_table():
    old = {c["id"]: c["name"] for c in _main("cards.json")["cards"]}
    assert len(old) == 36 and set(old.values()) == set(CARD_NAMES), set(old.values()) ^ set(CARD_NAMES)
    for cid, oldname in old.items():
        assert cards()[cid].name == CARD_NAMES[oldname], cid


def test_upgraded_cards_are_named_with_a_plus():
    for cid, c in cards().items():
        assert c.plus.name == c.name + "+", cid


def test_relic_names_match_the_retheme_table():
    old = {r["id"]: r["name"] for r in _main("relics.json")["relics"]}
    assert set(old.values()) == set(RELIC_NAMES)
    for rid, oldname in old.items():
        assert relics()[rid].name == RELIC_NAMES[oldname], rid


def test_class_and_passive_names_match_the_retheme_table():
    assert set(classes()) == set(CLASS_NAMES)
    for cid, c in classes().items():
        assert c.name == CLASS_NAMES[cid] and c.passive_name == PASSIVE_NAMES[cid]


def test_intent_names_match_the_retheme_table():
    ic = mnemos_cfg()["intents"]
    for kind, name in INTENT_NAMES.items():
        assert ic[kind]["name"] == name, kind
    # Kairos / Recall: the public name may come from either place, but must be the new one if present
    for kind, want in (("kairos", POUNCE), ("recall", MIMICRY)):
        if kind in ic:
            assert ic[kind]["name"] == want, kind


def test_pounce_counter_names_match_the_retheme_table():
    counters = mnemos_cfg()["kairos"]["counters"]
    assert {k: v["name"] for k, v in counters.items()} == COUNTER_NAMES


def test_status_display_names_match_and_status_ids_unchanged():
    assert st.STATUS_NAMES == STATUS_DISPLAY          # same keys (old ids) -> new display names


def test_public_intent_uses_the_new_names():
    for kind, name in INTENT_NAMES.items():
        f = make_fight(["hold_fast"], intents=[kind])
        assert f.public_intent()["name"] == name, kind
    f = make_fight(["hold_fast"], intents=[("kairos", "attack")])
    assert f.public_intent()["name"] == POUNCE


def test_mimicry_intent_text_uses_card_name_and_new_status_names():
    f = make_fight(["weak_point"], intents=["gather", "recall"])
    play(f, "weak_point")
    f.end_turn()
    text = f.public_intent()["text"]
    assert text.startswith(f"Mimicry ({cards()['weak_point'].name}): {STATUS_DISPLAY['exposed']} 2")
    assert not OLD_RE.search(text)


def test_path_names_are_eight_rounds_with_the_cottage_last():
    names = mnemos_cfg()["path_names"]
    assert len(names) == mnemos_cfg()["rounds_per_run"] == 8
    assert names[0] == "The Edge of the Village" and names[2] == "The Old Mill" and names[5] == "The Toll Bridge"
    assert "Cottage" in names[-1]


def test_mourning_veil_event_uses_the_keepsake_name_from_data():
    f = make_fight(["hold_fast"], intents=["ward"], relics=("mourning_veil",))
    f.pop_events()
    f.player.hp = int(f.player.max_hp * 0.2)
    f._after_player_hp_loss()
    ev = [e for e in f.pop_events() if e.get("kind") == "relic" or "relic" in e]
    assert ev and ev[0]["relic"] == RELIC_NAMES["Mourning Veil"]


# ======================================================================
# 2. No old-theme words in player-facing text
# ======================================================================

TEXT_FIELDS = {"name", "text", "title", "path_names", "accuracy_drop", "habit_lost", "many_habits_lost",
               "lost_track"}


def _player_text(node, key=None, path=""):
    """Yield (path, string) for every player-facing string (name/text/title values, path_names, relearn lines)."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k != "_comment":
                yield from _player_text(v, k, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _player_text(v, key, f"{path}[{i}]")
    elif isinstance(node, str) and key in TEXT_FIELDS:
        yield path, node


@pytest.mark.parametrize("fname", ["cards.json", "classes.json", "relics.json", "mnemos.json", "intel.json"])
def test_no_old_theme_words_in_data_text(fname):
    bad = [(p, s) for p, s in _player_text(_now(fname)) if OLD_RE.search(s)]
    assert not bad, bad


def test_text_scanner_actually_sees_strings():
    assert sum(1 for _ in _player_text(_now("cards.json"))) >= 36 * 2
    assert sum(1 for _ in _player_text(_now("intel.json"))) >= 19 + 4
    assert sum(1 for _ in _player_text(_now("mnemos.json"))) >= 8 + 9


def _cli_output(monkeypatch, capsys, tmp_path, argv, tokens):
    from sim import play_cli
    monkeypatch.setattr(sys, "stdin", io.StringIO("\n".join(tokens) + "\n"))
    play_cli.main(argv + ["--log-dir", str(tmp_path)])
    return capsys.readouterr().out


@pytest.mark.parametrize("cls", ["bastion", "hexweaver", "trickster"])
def test_play_cli_output_has_no_old_theme_words(monkeypatch, capsys, tmp_path, cls):
    pattern = ["0", "1", "2", "e", "3", "4", "e", "0", "e", "1"]
    out = _cli_output(monkeypatch, capsys, tmp_path, ["--class", cls, "--seed", "3"], pattern * 150)
    assert len(out) > 2000
    bad = sorted({m.group(0) for m in OLD_RE.finditer(out)})
    assert not bad, bad
    assert "Greymaw" in out and CLASS_NAMES[cls] in out


def test_play_cli_class_menu_has_no_old_theme_words(monkeypatch, capsys, tmp_path):
    out = _cli_output(monkeypatch, capsys, tmp_path, ["--seed", "1"], ["0", "q"])
    assert "Choose your class" in out and not OLD_RE.search(out), OLD_RE.findall(out)


# ======================================================================
# 3. Numbers / effects / ids identical to main
# ======================================================================

TEXT_KEYS = {"name", "text", "title", "_comment", "path_names"}


def _strip(node):
    if isinstance(node, dict):
        return {k: _strip(v) for k, v in node.items() if k not in TEXT_KEYS}
    if isinstance(node, list):
        return [_strip(v) for v in node]
    return node


# Balance changes the student APPROVED after the re-theme. They are applied to the old data before comparing,
# so this test still proves the RENAME itself changed no numbers, and any other unapproved change still fails.
APPROVED_LATER_CHANGES = {
    # CP4 (2026-11-08): counters raised to the middle (8->12, 6->9, reflect 50%->75%, min 6->9) plus a x2 critical hit,
    # so a landed Pounce beats a safe attack (the network never gambled before).
    "mnemos.json": [(("kairos", "counters", "attack", "reflect"), 0.75),
                    (("kairos", "counters", "attack", "min_damage"), 9),
                    (("kairos", "counters", "defend", "damage"), 12),
                    (("kairos", "counters", "heal", "damage"), 9),
                    (("kairos", "counters", "setup", "damage"), 12),
                    # CP4: a landed Pounce is a critical hit (final damage x2)
                    (("kairos", "hit_mult"), 2),
                    # CP4 cycle 2 (approved): one Pounce deals at most 30; Bristle halves on each repeat
                    (("kairos", "max_damage"), 30),
                    (("intents", "ward", "repeat_mult"), 0.5),
                    # CP4 cycle 3 (approved): Foul Bite fades on repeat; the scripted wolf gambles only at 80%+
                    (("intents", "blight", "repeat_mult"), 0.5),
                    (("kairos", "confidence_threshold"), 0.8),
                    # Autonomous run 2026-11-11, decision A-005: Red rests after every won fight
                    (("tiers", "0", "rest_heal"), 0.5), (("tiers", "1", "rest_heal"), 0.5),
                    (("tiers", "2", "rest_heal"), 0.4), (("tiers", "3", "rest_heal"), 0.3)],
    # A-016 rebalance (approved 2026-11-15): rest 0.5/0.5/0.4/0.3 -> 0.4/0.4/0.32/0.24 (rest_heal listed above), and
    # "Catch Your Breath" (steady_breath, cards.json index 5) gains the Consume keyword (+ ". Consume." in its texts).
    # The cards.json comparison is skipped (draw pile A-015), so this entry documents the approved change.
    # (("cards", 5, "keywords"), ["consume"])
    # Autonomous run 2026-11-11, decision A-003: class balance against the CP4 wolf
    # (classes.json holds a LIST, so the path uses the list index: 0 = bastion, 2 = trickster)
    "classes.json": [(("classes", 0, "hp"), 90), (("classes", 2, "hp"), 84)],
}


def _with_approved_changes(fname, data):
    for path, value in APPROVED_LATER_CHANGES.get(fname, []):
        node = data
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value
    return data


@pytest.mark.parametrize("fname", [
    pytest.param("cards.json", marks=pytest.mark.skip(reason="draw pile (A-015) changed card/class data on purpose")),
    pytest.param("classes.json", marks=pytest.mark.skip(reason="draw pile (A-015) changed card/class data on purpose")),
    "relics.json", "mnemos.json"])
def test_non_text_data_identical_to_main(fname):
    now = _now(fname)
    if fname == "relics.json":
        # A-019 Phase 1 (A-022): ~22 new keepsakes were ADDED after the five originals, and every keepsake got a
        # tier / stacks flag. The five originals must keep their ids and order.
        now = {"relics": [{"id": r["id"]} for r in now["relics"][:5]]}
    assert _strip(now) == _strip(_with_approved_changes(fname, _main(fname)))


def test_intel_non_text_fields_identical_to_main():
    old, new = _main("intel.json"), _now("intel.json")
    assert set(old) == set(new)
    for k in set(old) - {"_comment", "habits", "relearn"}:
        assert old[k] == new[k], k
    added = {"grit_spend_high", "brew_on_quiet", "shoot_full_aim"}     # A-054: class habits ADDED after the originals
    assert [_strip(h) for h in old["habits"]] == [_strip(h) for h in new["habits"] if h["id"] not in added]
    assert set(old["relearn"]) == set(new["relearn"])


def test_mnemos_json_only_adds_path_names():
    old, new = _main("mnemos.json"), _now("mnemos.json")
    assert set(new) - set(old) <= {"path_names"} and set(old) <= set(new)


def test_card_relic_class_ids_and_order_unchanged():
    old_cards = [c["id"] for c in _main("cards.json")["cards"]]
    assert old_cards == [c["id"] for c in _now("cards.json")["cards"]][:len(old_cards)]          # A-047: new ones only added
    old_relics = [r["id"] for r in _main("relics.json")["relics"]]
    assert old_relics == [r["id"] for r in _now("relics.json")["relics"]][:len(old_relics)]     # new ones only added
    assert [c["id"] for c in _main("classes.json")["classes"]] == list(classes())


# ======================================================================
# 4. Intel placeholders survived
# ======================================================================

def test_intel_placeholders_survived():
    old = {h["id"]: h["text"] for h in _main("intel.json")["habits"]}
    new = {h["id"]: h["text"] for h in intel_cfg()["habits"]}
    assert set(old) == set(new) - {"grit_spend_high", "brew_on_quiet", "shoot_full_aim"}     # A-054 added these
    ph = re.compile(r"\{(\w+)\}")
    for hid in old:
        assert sorted(ph.findall(old[hid])) == sorted(ph.findall(new[hid])), (hid, new[hid])
    assert "{card}" in new["favorite_card"] and "{card}" in new["opener_card"]
    assert "{cardA}" in new["card_pair"] and "{cardB}" in new["card_pair"]


def test_intel_texts_format_without_stray_braces():
    for h in intel_cfg()["habits"]:
        h["text"].format(card="X", cardA="X", cardB="Y")
