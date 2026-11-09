"""Simulations must not depend on Python's hash seed (CLAUDE.md: deterministic seeding everywhere).

Python randomizes the order of sets between processes (PYTHONHASHSEED). Any game logic that loops over a
set can then break ties differently on different runs. This test runs the same games in two processes
with different hash seeds and checks the results are byte-for-byte identical.
"""
import os
import subprocess
import sys

CODE = ("from sim.run import play_game; import json, hashlib; "
        "s = [play_game(c, 1, b, i).get('summary') for c in ('bastion', 'hexweaver', 'trickster') "
        "for b in ('noisy', 'combo', 'adaptive') for i in range(4)]; "
        "print(hashlib.md5(json.dumps(s, sort_keys=True).encode()).hexdigest())")


def _digest(hash_seed: str) -> str:
    env = {**os.environ, "PYTHONHASHSEED": hash_seed}
    out = subprocess.run([sys.executable, "-c", CODE], env=env, capture_output=True, text=True,
                         cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), check=True)
    return out.stdout.strip()


def test_results_do_not_depend_on_hash_seed():
    assert _digest("1") == _digest("2") == _digest("123")
