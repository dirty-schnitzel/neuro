"""Cases drawn at random (seeded), every state change of a look with its piece: clear_leave_view.py SEED N hunts..."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_leave_lib as L  # noqa: E402

D = L.cache()
rng = np.random.default_rng(int(sys.argv[1]))
pool = [v for s in sys.argv[3:] for v in D[s] if v["c"] and v["after"] > 0.3]
for v in [pool[i] for i in rng.choice(len(pool), int(sys.argv[2]), replace=False)]:
    q = L.Src(v["s"])
    z = q.z
    print(f"\n### {v['s']} {v['g']} -> {v['to']} by {v['how']}; last cast {v['c'][-1][0]:.2f} ({v['kind']}), swing's end {v['e']:.2f}, left {v['tb']:.2f} (next stand {v['tn']:.2f}); kills {v['nk']}, left alive {v['left']}; x key {v['xk']:.0f} end {v['xe']:.0f} out {v['xo']:.0f}; "
          + str({k: round(float(x), 2) for k, x in v["P"].items() if x > 0.01}))
    last, bot = None, v["s"] not in L.USER
    for i in range(q.at(v["c"][-1][0]) - 1, q.at(v["tb"] + 0.25)):
        ks = "+".join(sorted(k[2] for k in q.K if k[0] <= q.T[i] < k[1]))
        t = ""
        if bot:
            r = z.R[i]
            p = r["where"].get("pick")
            a = [x.get("act") + str(x.get("side", x.get("move", ""))) for x in r["acts"] or []]
            t = f"{r['fg']}/{r['terms'].get('state')} pick {p and (p[0], round(p[2]))} opts {sorted({o[0] for o in r['opts']})[:3]} {a}"
        lab = v["lab"].get(i, "swing" if q.T[i] < v["e"] else "OUT")
        hit = "HIT" if any(abs(h - q.T[i]) < 0.03 for h in q.hit) else ""
        key = (q.pl[i], ks, lab, t.split(" opts")[0], hit)
        if key != last:
            n = [(int(m[2] - q.x[i]), int(m[3] - q.y[i]), m[5][:2]) for m in z.mobs[i] if abs(m[3] - q.y[i]) < 90 and abs(m[2] - q.x[i]) < 420 and m[5] in ("live", "hit", "dying")]
            print(f" {q.T[i]:8.2f} {q.pl[i]} x {q.x[i]:5.0f} y {q.y[i]:5.0f} v {q.v[i]:+4.0f} [{ks}] {lab:14s}{hit} {t[:190]} mobs {n[:4]}")
        last = key
