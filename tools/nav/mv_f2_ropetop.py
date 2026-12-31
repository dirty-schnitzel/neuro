"""Movement plan, measurement F2: the pause at a rope's top. For every held climb (up down from the catch to the top): the seconds with
the feet still in the last 0.25 s on the rope, by rope; ladder or rope, its length, the px from its end to the floor.

    python tools/nav/mv_f2_ropetop.py REF K1 K2 K3 M1 M2 M3 # after mv_f2_climb.py of the same captures -> F2/ropetop.json
"""
import collections
import json
import sys

import numpy as np

import mv_f2_graph as F

C = json.loads((F.OUT / "climb.json").read_text(encoding="utf-8"))
out = {}
for c in sys.argv[1:]:
    u = F.load(c)
    at = {round(m["t0"] - u.T[0], 2): m for m in u.moves if m["src"] != m["dst"]}
    by = collections.defaultdict(list)
    for z in C[c]:
        m = at.get(z["t"])
        if m is None or not z["held"]:
            continue
        i0, i1 = m["steps"][0]["b"], m["steps"][-1]["a"]
        k = np.arange(max(i0 + 8, i1 - 15), i1 + 1)
        by[(z["rope"], "ladder" if z["ladder"] else "rope")].append((float(np.sum(np.abs(np.diff(u.y[k])) < 0.5)) / 60, z["climb"], z["top"], float(u.y[i1] - u.g.ropes[-1 - z["rope"]].top)))
    v = np.array([x for w in by.values() for x in w])
    print(f"{c}: held climbs {len(v)}, still at the top s p10/p50/p90 {np.percentile(v[:, 0], (10, 50, 90)).round(3)}, share >= 0.05 s {np.mean(v[:, 0] >= .05):.2f}")
    for (r, kind), w in sorted(by.items(), key=lambda z: -len(z[1]))[:8]:
        w = np.array(w)
        print(f"    {kind} {r}: n {len(w)} still p50 {np.median(w[:, 0]):.3f} (>= 0.05 s: {int(np.sum(w[:, 0] >= .05))}), climb s lost p50 {np.median(w[:, 1]):.3f}, floor over its top {np.median(w[:, 2]):.0f} px, last seen {np.median(w[:, 3]):.0f} px under the top")
    out[c] = {f"{kind} {r}": w for (r, kind), w in by.items()}
(F.OUT / "ropetop.json").write_text(json.dumps(out, default=F.js), encoding="utf-8")
