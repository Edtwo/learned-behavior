"""Build the web game into web/dist/ (a folder you can serve as static files).

    python web/build.py            then   python -m http.server 8000 --directory web/dist

It packs ONLY the browser-safe Python (the engine, the NumPy inference/study code, webgame/) plus the game data
and the two .npz networks into dist/game.zip. The page loads Pyodide (Python compiled for the browser) and
NumPy from a CDN, unpacks game.zip and plays through webgame/session.py. No PyTorch, no Gymnasium.
"""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "web" / "src"
DIST = ROOT / "web" / "dist"

PY_FILES = ["ai/boss_view.py", "ai/features.py", "ai/mnemos_policy.py", "ai/ghost.py", "ai/ghost_numpy.py"]
PY_DIRS = ["engine", "webgame"]
DATA = ["models/mnemos_draw.npz", "models/ghost_draw.npz", "art/palette.json"]


def build() -> Path:
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(SRC, DIST)
    with zipfile.ZipFile(DIST / "game.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for rel in PY_FILES + DATA:
            z.write(ROOT / rel, rel)
        for d in PY_DIRS:
            for f in sorted((ROOT / d).rglob("*")):
                if f.is_file() and "__pycache__" not in f.parts and f.suffix in (".py", ".json"):
                    z.write(f, f.relative_to(ROOT).as_posix())
    shutil.copy(ROOT / "art" / "palette.json", DIST / "palette.json")
    # art/ is the single source of truth for sprites (art/manifest.json + any hand-drawn PNGs, see
    # art/HOW_TO_REPLACE_ART.md): copy it whole, so new art ships with no code change.
    shutil.copytree(ROOT / "art", DIST / "art", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__", "*.py"))
    # open-licensed fonts (assets/fonts/, each with its license file)
    shutil.copytree(ROOT / "assets" / "fonts", DIST / "fonts", ignore=shutil.ignore_patterns(".gitkeep"))
    return DIST


if __name__ == "__main__":
    out = build()
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"built {out} ({size / 1024:.0f} KB). Serve it: python -m http.server 8000 --directory web/dist")
