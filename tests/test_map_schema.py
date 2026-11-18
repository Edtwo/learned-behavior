"""The playtest export accepts the new map path_log entries and rejects malformed ones (A-016)."""
import random
from datetime import date

from analysis.cp6_report import analyze  # noqa: F401  (the report still loads)
from analysis.schema import validate_export
from webgame.session import GameSession


def _log(seed=11):
    from sim.bots import BOTS
    s = GameSession("bastion", seed=seed, condition="adaptive")
    bot = BOTS["greedy"](random.Random(seed))
    view = s.view()
    for _ in range(6000):
        if view["done"]:
            break
        view = s.act(bot.act(s.run))
    return s.log()


def _export(run):
    return {"format": "wolf-playtest-1", "player_id": "abcdefgh1234", "consent": True,
            "created": date.today().isoformat(), "runs": [{**run, "survey": {}, "started": "r1"}]}


def test_the_web_session_uses_the_map_and_its_log_validates():
    log = _log()
    assert log["path_log"] and all({"row", "kind", "node"} <= set(p) for p in log["path_log"])
    assert validate_export(_export(log)) == []


def test_bad_path_log_entries_are_rejected():
    log = _log(12)
    for bad in ({"choice": "draft", "hp_pct": 1.0, "name": "Sam"},                       # unknown key
                {"choice": "teleport", "hp_pct": 1.0},                                    # unknown choice
                {"choice": "draft", "hp_pct": 1.0, "row": 3, "kind": "lair", "node": "r3c0"},   # unknown kind
                {"choice": "draft", "hp_pct": 1.0, "kind": "draft"}):                     # half a map entry
        assert validate_export(_export({**log, "path_log": log["path_log"] + [bad]})) != []
    assert validate_export(_export({**log, "path_log": log["path_log"] + [
        {"choice": "fight", "hp_pct": 0.5, "row": 3, "kind": "fight", "node": "r3c0", "beast": "briar_boar",
         "result": "win", "round": 1}]})) == []


def test_the_report_ignores_beast_turns_and_fights():
    from analysis import cp6_report
    import inspect
    src = inspect.getsource(cp6_report)
    assert src.count("not in NOT_WOLF") >= 3 and set(cp6_report.NOT_WOLF) == {"rival", "beast", "elite"}
