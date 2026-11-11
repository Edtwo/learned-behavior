"""Helper for tests/test_rivals_default_off.py: canonical hashes of seeded run summaries.

The hashes in tests/data/rivals_off_golden.json were captured BEFORE the Rivals system existed, so the
test proves that the default (rivals off) game plays out exactly as it did. Only the new "enemy" log key
is stripped before hashing (the log now labels each fight "wolf" or "rival")."""
import hashlib
import json

CONFIGS = [("bastion", 0, "greedy", 3, False), ("hexweaver", 1, "combo", 11, False),
           ("trickster", 0, "turtle", 5, True), ("bastion", 1, "adaptive", 21, True),
           ("hexweaver", 0, "random", 8, False), ("trickster", 1, "healer", 13, True)]


def _strip(o):
    if isinstance(o, dict):
        return {k: _strip(v) for k, v in o.items() if k != "enemy"}
    if isinstance(o, list):
        return [_strip(v) for v in o]
    return o


def digest(summary: dict) -> str:
    return hashlib.sha256(json.dumps(_strip(summary), sort_keys=True).encode()).hexdigest()


def compute() -> dict:
    from sim.run import play_game
    out = {}
    for cls, tier, bot, seed, npcs in CONFIGS:
        r = play_game(cls, tier, bot, seed, npcs=npcs)
        assert "summary" in r, r
        out[f"{cls}/{tier}/{bot}/{seed}/{npcs}"] = digest(r["summary"])
    return out


if __name__ == "__main__":
    print(json.dumps(compute(), indent=1))
