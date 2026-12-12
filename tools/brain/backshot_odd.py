"""PLAN-utility step 2a: the cases that do not fit the backward shot's definition (backshot_measure.py: keys class KB
xor a backward flight) - each with its walk / jump / attack key events from 0.8 s before the jump key-down to 0.7 s
after it, our feet's x every 3 frames over the flight, and whether a mob hit us (our HP fell) in that window.

    python tools/brain/backshot_odd.py [KEYS/MOTION ...]     e.g. FWD/back NONE_AT_J/back KB/place
    -> prints; F:/dev/maple-corpus/work/utility-plan/step2a/odd.json
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from backshot_measure import OUT  # noqa: E402
from capload import Cap  # noqa: E402

want = sys.argv[1:] or ["FWD/back", "NONE_AT_J/back", "KB/place", "KB/fwd", "KB/unseen"]
d = json.loads((OUT / "backshot.json").read_text(encoding="utf-8"))
caps = {}
out = []
why = collections.Counter()
for r in d["casts"]:
    tag = f"{r.get('keys')}/{r.get('motion')}"
    if "tj" not in r or tag not in want:
        continue
    cp = caps.get(r["cap"]) or caps.setdefault(r["cap"], Cap(r["cap"]))
    tj = r["tj"]
    keys = cp.profile.roles()
    names = {"left": "L", "right": "R", keys["jump"]: "J", keys["attack"]: "S"}
    ev = [(e["t"] - tj, names[e["key"]] + ("v" if e["down"] else "^")) for e in cp.keys
          if e["key"] in names and tj - 0.8 <= e["t"] <= tj + 0.7]
    i0, i1 = cp.at(tj - 0.3), cp.at(tj + 0.8)
    xs = [None if np.isnan(cp.me[k, 0]) else int(cp.me[k, 0]) for k in range(i0, i1, 4)]
    hit = cp.step(cp.hp, tj - 0.4, 1.0, -1)
    # the body's speed along f in the 0.15 s before the jump key-down (the picture: a frame or two late)
    a, b = cp.at(tj - 0.15), cp.at(tj)
    v_pre = None if np.isnan(cp.me[a, 0]) or np.isnan(cp.me[b, 0]) else \
        float((cp.me[b, 0] - cp.me[a, 0]) / max(cp.T[b] - cp.T[a], 1e-3) * r["f"])
    rec = {"stretch": r["stretch"], "t": round(tj, 2), "tag": tag, "f": r["f"], "along": r.get("along"),
           "v_pre_along": None if v_pre is None else round(v_pre), "hp_fall": hit,
           "keys": " ".join(f"{t:+.3f}{k}" for t, k in ev), "x": xs}
    out.append(rec)
    print(f"{rec['stretch']:6s} {tag:15s} tj {tj:8.2f} f {r['f']:+d} along {r.get('along')} v_pre {rec['v_pre_along']} "
          f"hp_fall {hit}\n    {rec['keys']}\n    x {xs}")
(OUT / "odd.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
