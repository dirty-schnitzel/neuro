"""W: the lengths the two worlds DRAW for a mob's walks and stands, straight from their own `_leg`, against the table's mean.    python tools/sim/w_legs.py CELL"""
import sys
from collections import defaultdict

import numpy as np

from w_same import New, Old, idle

idle()
cell = sys.argv[1]
for name in ("floors", "w16"):
    D, C = defaultdict(list), defaultdict(int)
    for seed in range(4):
        w = Old(cell, 900 + seed) if name == "floors" else New(cell, 4900 + seed, 1 / 60)
        o = w.f if name == "floors" else w.w
        o._touch = lambda *a: None
        leg = o._leg

        def spy(m, t, way, leg=leg):
            leg(m, t, way)
            D[abs(way)].append((m["leg_until"] if name == "floors" else m.leg) - t)
            C["n"] += 1
        o._leg = spy
        for i in range(1, 30 * 240 + 1):
            w.run(i / 30)
            if name != "floors":
                [o._at(m, i / 30) for m in o.mobs.values()]
    print(cell, name, {k: (len(v), round(float(np.mean(v)), 3), round(float(np.std(v) / len(v) ** .5), 3)) for k, v in D.items()})
    if name == "w16":
        for k, (still, secs) in o.s.legs.items():
            p = np.diff([0.0] + [1 + x for x in still])
            print("  the table", k, round(float((p * secs).sum() + (1 - p.sum()) * secs[-1]), 3), "longest", secs[-1])
