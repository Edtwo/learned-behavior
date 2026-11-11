"""Copy validated playtest exports into data/human/ (one file per anonymous player).

    python -m analysis.ingest path/to/export1.json path/to/export2.json ...

Refuses (and explains) any file that fails analysis/schema.py: no consent, synthetic data, unknown fields.
Re-ingesting the same player merges runs by (seed, started) so nothing is counted twice.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from analysis.schema import validate_export

HUMAN_DIR = Path("data/human")


def ingest(path: Path, out_dir: Path = HUMAN_DIR) -> tuple[bool, list[str]]:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    errs = validate_export(d)
    if errs:
        return False, errs
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"{d['player_id']}.json"
    if dest.exists():
        old = json.loads(dest.read_text(encoding="utf-8"))
        seen = {(r["seed"], r.get("started")) for r in old["runs"]}
        old["runs"] += [r for r in d["runs"] if (r["seed"], r.get("started")) not in seen]
        d = old
    dest.write_text(json.dumps(d), encoding="utf-8")
    return True, [f"stored {len(d['runs'])} run(s) in {dest}"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default=str(HUMAN_DIR))
    args = ap.parse_args(argv)
    bad = 0
    for f in args.files:
        ok, msgs = ingest(Path(f), Path(args.out))
        bad += not ok
        print(("OK   " if ok else "SKIP ") + f + ": " + "; ".join(msgs))
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
