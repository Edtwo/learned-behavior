"""Export the trained networks to plain .npz files for the web build (no PyTorch needed to load them).

    python -m ai.export_web_models

Writes models/mnemos_cp4.npz (the wolf's policy) and models/ghost_cp3.npz (the Ghost, with its training
settings so it can still STUDY the player in the browser, see ai/ghost_numpy.py).
"""
from __future__ import annotations

import argparse

from ai.ghost import DEFAULT_GHOST, load_ghost, numpy_layers
from ai.ghost_numpy import export_ghost_npz
from ai.mnemos_policy import DEFAULT_MODEL, export_numpy, load_model


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--boss", default=DEFAULT_MODEL)
    ap.add_argument("--ghost", default=DEFAULT_GHOST)
    args = ap.parse_args(argv)
    boss_out = args.boss.replace(".zip", ".npz")
    export_numpy(load_model(args.boss), boss_out)
    net, meta = load_ghost(args.ghost)
    ghost_out = args.ghost.replace(".pt", ".npz")
    keep = {k: meta[k] for k in ("n_features", "hidden", "dropout") if k in meta}
    keep.setdefault("dropout", 0.1)
    export_ghost_npz(numpy_layers(net), keep, ghost_out)
    print("wrote", boss_out, "and", ghost_out)


if __name__ == "__main__":
    main()
