"""W: THE MOBS ALONE in today's `Floors` and in the new world: nobody plays (we stand still on a rope's height off every mob: no touch). A share of time walking, the lengths of walks and
stands, how near a floor's ends they are, the births by kind.       python tools/sim/w_mobs.py [CELL ...] [--seeds 12]    -> w/mobs.json"""
import json
import math
import sys
from collections import Counter, defaultdict

import numpy as np

from w_same import OUT, New, Old, idle

idle()
cells, out = [a for a in sys.argv[1:] if not a.startswith("-")] or ["AT4", "HHG2", "L1"], []
for cell in cells:
    res = {}
    for name in ("floors", "w16"):
        rows = []
        for seed in range(12):
            w = Old(cell, 900 + seed) if name == "floors" else New(cell, 4900 + seed, 1 / 60)
            if name == "floors":
                w.f._touch = lambda *a: None
            else:
                w.w._touch = lambda *a: None
            prev, legs, run = {}, defaultdict(list), {}
            walk, edge, kinds, wide, n = [], [], Counter(), [], 0
            for i in range(1, 30 * 240 + 1):
                t = i / 30 + 0.0043                             # (off the 0.1 s the legs' lengths are multiples of: a turn in the very middle of two looks reads as no walk)
                w.run(t)
                if name == "floors":
                    M = [(m["id"], m["x"], m["node"], m["kind"], m["fly"]) for m in w.f.mobs]
                    fl = w.f.nav.platforms
                else:
                    M = [(m.id, w.w._at(m, t), m.node, m.k.id, m.k.fly) for m in w.w.mobs.values()]
                    fl = w.w.s.map.floors
                for a, x, node, kind, fly in M:
                    if a not in prev:
                        kinds[kind] += 1
                        wide.append(fl[node].right - fl[node].left)
                    elif not fly:
                        mv = abs(x - prev[a]) > 1e-6
                        walk.append(mv)
                        k0, t0 = run.get(a, (mv, t))
                        if k0 != mv:
                            legs[k0].append(t - t0)
                            t0 = t
                        run[a] = (mv, t0)
                        edge.append(min(x - fl[node].left, fl[node].right - x) < 30)
                    prev[a] = x
            rows.append(dict(walk=np.mean(walk), edge=np.mean(edge), walk_s=np.mean(legs[True]), stand_s=np.mean(legs[False]), wide=np.mean(wide), first_kind=max(kinds.values()) / sum(kinds.values()), mobs=sum(kinds.values())))
        res[name] = rows
    r = {"cell": cell}
    for q in res["w16"][0]:
        a, b = (np.array([z[q] for z in res[k]], float) for k in ("floors", "w16"))
        r[q] = [round(float(a.mean()), 4), round(float(b.mean()), 4), round(float((b.mean() - a.mean()) / math.sqrt((a.var(ddof=1) + b.var(ddof=1)) / len(a) + 1e-12)), 2)]
    out.append(r)
    print(r, flush=True)
(OUT / "mobs.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
