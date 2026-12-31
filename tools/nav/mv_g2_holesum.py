"""Movement plan, G2: short sums over G2/holes.json's real holes (K3 K1 K2): by how the hole ended, and hidden take-offs.

    python tools/nav/mv_g2_holesum.py
"""
import json

import numpy as np

d = json.load(open(r"F:\dev\maple-corpus\work\movement-plan\G2\holes.json", encoding="utf-8"))
for s in ("K3", "K1", "K2"):
    R = [r for r in d[s]["real rows"] if "model" in r]
    h = [r for r in R if r["kind"] == "hit"]
    print(s, "holes with the model running", len(R), "with a hit inside", len(h), "| of hits: right and <= 20 px", sum(r["model"][2] and r["model"][0] <= 20 for r in h))
    N = [r for r in R if r["kind"] != "hit"]
    for a, b in ((0.2, 1.0), (1.0, 99)):
        for nm, f in (("ends standing", lambda r: r["end"] == 0), ("ends in the air", lambda r: r["end"] == 1), ("ends on a rope, not begun on it", lambda r: r["end"] == 3 and r["start"] != 3),
                      ("begins standing, ends in the air or on a rope (a hidden take-off)", lambda r: r["start"] == 0 and r["end"] != 0)):
            z = [r["model"] for r in N if f(r) and a <= r["dur"] < b]
            if z:
                dx = [v[0] for v in z]
                print(f"  {a}-{b} s {nm}: n {len(z)}, right {np.mean([v[2] for v in z]):.2f}, right and <= 10 px {np.mean([v[2] and v[0] <= 10 for v in z]):.2f}, "
                      f"<= 20 px {np.mean([v[2] and v[0] <= 20 for v in z]):.2f}, dx p50/p90/max {np.percentile(dx, 50):.0f}/{np.percentile(dx, 90):.0f}/{max(dx):.0f}")
