"""The headless harness: every bot can finish runs of every class without crashes or invariant failures."""
import json
import subprocess
import sys

import pytest

from engine.content import classes
from engine.run import Run
from sim.bots import BOTS
from sim.invariants import InvariantError, check_fight
from sim.run import play_game


@pytest.mark.parametrize("bot", sorted(BOTS))
@pytest.mark.parametrize("class_id", sorted(classes()))
def test_bot_runs_cleanly(bot, class_id):
    for seed in range(3):
        out = play_game(class_id, 1, bot, seed)
        assert "summary" in out, out.get("trace")


def test_six_bot_styles_exist():
    assert set(BOTS) == {"random", "greedy", "turtle", "healer", "combo", "adaptive", "noisy"}


def test_simulation_is_deterministic():
    assert play_game("hexweaver", 0, "combo", 5) == play_game("hexweaver", 0, "combo", 5)


def test_invariant_checker_catches_bad_block_reset():
    r = Run("bastion", seed=0)
    bad = [{"type": "block_reset", "who": "player", "before": 8, "after": 5}]
    with pytest.raises(InvariantError):
        check_fight(r.fight, bad)


def test_invariant_checker_catches_bad_hp():
    r = Run("bastion", seed=0)
    r.fight.player.hp = r.fight.player.max_hp + 1
    with pytest.raises(InvariantError):
        check_fight(r.fight, [])


def test_play_cli_json_mode_end_to_end(tmp_path):
    """Drive the CLI as an agent would: always pick legal action 0 until the run ends."""
    proc = subprocess.Popen([sys.executable, "-m", "sim.play_cli", "--json", "--class", "bastion", "--seed", "4",
                             "--log-dir", str(tmp_path)],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    done = None
    for _ in range(3000):
        line = proc.stdout.readline()
        if not line:
            break
        msg = json.loads(line)
        if msg.get("done"):
            done = msg
            break
        assert msg["legal_actions"], "a pending decision must have legal actions"
        proc.stdin.write("0\n")
        proc.stdin.flush()
    proc.stdin.close()
    proc.wait(timeout=10)
    assert done is not None and "summary" in done
    assert list(tmp_path.glob("cli_*.json"))
