"""Amendment, the shot: the target's place against OUR FEET AT THE THROW (the cast's MP fall, the star's release)
instead of at the press / the floor left - does the band and the reach hold better there? Helper of amend_shot.py
(reads its JSON for the casts and targets).

    python tools/brain/amend_shot_dy.py NAME [NAME ...]   -> shot/<NAME>_release.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_shot import CAPS, OUT, pct  # noqa: E402
from capload import Cap  # noqa: E402

for name in sys.argv[1:]:
    d = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))
    cp = Cap(CAPS[name][0])
    R = d["R"]
    lag = d["casts"]["mp_lag"]["p50"]
    rows = []
    for c in d["_casts"]:
        if not c["tg"] or c["tg"]["dx"] <= 0:
            continue
        i0 = cp.at(c["t"])
        i1 = cp.at(c["t"] + lag)
        if np.isnan(cp.me[i1, 0]) or np.isnan(cp.me[i0, 0]):
            continue
        m1 = next((m for m in cp.mobs[i1] if m[0] == c["tg"]["id"]), None)
        if m1 is None:
            continue
        f = 1 if c["tg"]["dx"] * 1 > 0 and (next((m for m in cp.mobs[i0] if m[0] == c["tg"]["id"]), m1)[2] - cp.me[i0, 0]) > 0 else -1
        rows.append(dict(dx1=(m1[2] - cp.me[i1, 0]) * f, dy1=m1[3] - cp.me[i1, 1], dyg=c["tg"]["dyg"], dx0=c["tg"]["dx"],
                         kind=c["kind"], up1=None))
    out = {"n": len(rows), "lag": lag,
           "dx_at_release": pct([r["dx1"] for r in rows], (1, 10, 50, 90, 99)),
           "beyond_R_at_press": sum(1 for r in rows if r["dx0"] > R),
           "beyond_R_at_release": sum(1 for r in rows if r["dx1"] > R),
           "dy_feet_at_release": pct([r["dy1"] for r in rows], (1, 2, 10, 50, 90, 98, 99)),
           "high_targets(dy_floor<-80)": {"n": sum(1 for r in rows if r["dyg"] < -80),
                                          "dy_feet_at_release": pct([r["dy1"] for r in rows if r["dyg"] < -80], (2, 10, 50, 90, 98))},
           "jump_shots_dy_feet_at_release": pct([r["dy1"] for r in rows if r["kind"] in ("moving jump", "jump in place", "turn in chord", "start")], (2, 10, 50, 90, 98)),
           "ground_dy_feet_at_release": pct([r["dy1"] for r in rows if r["kind"] in ("ground", "held")], (2, 10, 50, 90, 98))}
    print(name, json.dumps(out))
    (OUT / f"{name}_release.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
