"""Download every playtest run from the hosted game's storage (Upstash Redis via Vercel) into data/human/.

    set KV_REST_API_URL and KV_REST_API_TOKEN (Vercel > Storage > your database > the ".env.local" tab), then:
    python -m analysis.fetch_playtests

Each stored item is one run, sent by api/submit.js when a player who joined finishes a run. This script groups
them by anonymous player, saves the raw downloads in data/inbox/ (kept out of git), and stores them in
data/human/ ONLY through analysis/ingest.py, i.e. after the full analysis/schema.py check. Runs that fail the
check are listed and skipped, never stored.
"""
from __future__ import annotations

import argparse
import json
import os
import urllib.request
from pathlib import Path

from analysis.ingest import HUMAN_DIR, ingest

INBOX = Path("data/inbox")


def redis(url: str, token: str, *command: str):
    """One Upstash REST call: POST the command as a JSON array, get {"result": ...} back."""
    req = urllib.request.Request(url.rstrip("/"), data=json.dumps(list(command)).encode(),
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())["result"]


def fetch(url: str, token: str, call=redis) -> dict[str, dict]:
    """Return {player_id: one export holding all of that player's runs}."""
    players: dict[str, dict] = {}
    for pid in sorted(call(url, token, "SMEMBERS", "pt:players") or []):
        for item in call(url, token, "LRANGE", f"pt:{pid}", "0", "-1") or []:
            d = json.loads(item)
            if d.get("player_id") != pid:
                continue                        # filed under the wrong player: ignore
            head = {k: d[k] for k in ("format", "player_id", "consent", "created") if k in d}
            p = players.setdefault(pid, {**head, "runs": []})
            p["runs"] += d.get("runs", [])
    return players


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default=os.environ.get("KV_REST_API_URL") or os.environ.get("UPSTASH_REDIS_REST_URL"))
    ap.add_argument("--token",
                    default=os.environ.get("KV_REST_API_TOKEN") or os.environ.get("UPSTASH_REDIS_REST_TOKEN"))
    ap.add_argument("--out", default=str(HUMAN_DIR))
    a = ap.parse_args(argv)
    if not a.url or not a.token:
        raise SystemExit("set KV_REST_API_URL and KV_REST_API_TOKEN (see the top of this file)")
    players = fetch(a.url, a.token)
    INBOX.mkdir(parents=True, exist_ok=True)
    stored = 0
    for pid, export in players.items():
        f = INBOX / f"{pid}.json"
        f.write_text(json.dumps(export), encoding="utf-8")
        ok, msgs = ingest(f, Path(a.out))
        stored += ok
        print(("OK   " if ok else "SKIP ") + pid + ": " + "; ".join(msgs))
    print(f"{stored} of {len(players)} players stored in {a.out}. Next: python -m analysis.cp6_report")


if __name__ == "__main__":
    main()
