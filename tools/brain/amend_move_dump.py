"""Amendment, movement measurements: dump one capture's per-frame arrays (feet, place, node, HP, MP) and the user's
presses into a compact npz + json beside the outputs, so amend_move.py runs from them without holding a Cap.

    python tools/brain/amend_move_dump.py SHORT CAP     e.g. JJ2 "20261210_001917_1#0"
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capload import Cap  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\amend\move\data")


def nan(v):
    return np.array([np.nan if x is None else float(x) for x in v])


def main():
    short, cap = sys.argv[1], sys.argv[2]
    c = Cap(cap)
    OUT.mkdir(parents=True, exist_ok=True)
    # each node's footholds: slope of the platform under our feet is read later from the node's segments
    nodes = {}
    try:
        for nd in getattr(c.g, "nodes", []):
            pass
    except Exception:
        pass
    np.savez_compressed(OUT / f"{short}.npz", T=c.T, me=c.me, place=c.place, node=c.node, hp=nan(c.hp),
                        mp=nan(c.mp), hpmax=nan(c.hp_max), mpmax=nan(c.mp_max), vx=c.vx, vy=c.vy)
    meta = {"cap": cap, "short": short, "map": c.stay.get("map"), "dur": c.dur, "kept": c.kept,
            "places": list(c.PLACES), "STAND": c.STAND, "AIR": c.AIR, "ROPE": c.ROPE,
            "pr": {k: v for k, v in c.pr.items()},
            "keys": [[e["t"], e["key"], bool(e["down"])] for e in c.keys]}
    (OUT / f"{short}.json").write_text(json.dumps(meta), encoding="utf-8")
    print(short, cap, "frames", c.n, "dur", round(c.dur, 1), "kept", c.kept, "places", c.PLACES,
          "keys", sorted(c.pr, key=lambda k: -len(c.pr[k]))[:16])
    print("graph attrs", [a for a in dir(c.g) if not a.startswith("__")][:60])


if __name__ == "__main__":
    main()
