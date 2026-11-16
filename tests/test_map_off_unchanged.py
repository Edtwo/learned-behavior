"""Run(map=False) (the default) must change nothing: the same seeded runs give byte-identical summaries to the code
before the node map existed. The hashes in tests/data/map_off_golden.json were made with that older code."""
import hashlib
import json
from pathlib import Path

from sim.run import play_game

COMBOS = [("bastion", "greedy", 1, False, False), ("hexweaver", "turtle", 2, False, False),
          ("trickster", "combo", 3, True, False), ("bastion", "healer", 4, True, True),
          ("hexweaver", "random", 5, False, True), ("trickster", "adaptive", 6, True, True),
          ("bastion", "noisy", 7, False, False), ("hexweaver", "greedy", 8, True, True)]


def test_map_off_runs_are_identical_to_before():
    golden = json.loads((Path(__file__).parent / "data" / "map_off_golden.json").read_text())
    for cls, bot, seed, npcs, rivals in COMBOS:
        r = play_game(cls, 0, bot, seed, True, "scripted", None, "counter", npcs, rivals)
        blob = json.dumps(r["summary"], sort_keys=True, default=str)
        assert hashlib.sha256(blob.encode()).hexdigest() == golden[f"{cls}/{bot}/{seed}/{npcs}/{rivals}"]


def test_map_off_keeps_the_old_path_actions():
    from engine.run import Run
    r = Run("bastion", seed=1, opening_draft=False)
    assert r.map_on is False
    while r.phase == "fight":
        r.step({"type": "end_turn"} if not r.legal_actions()[:1] or r.legal_actions()[0]["type"] != "play"
               else r.legal_actions()[0])
        if r.phase != "fight":
            break
    if r.phase == "path":
        assert all(a["type"] == "path" for a in r.legal_actions()) and "map" not in r.public_state()
