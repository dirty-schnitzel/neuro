"""Single cases of leaving, look by look.  clear_leave_cases.py list PIECE [bot|user] | show HUNT T [T1]"""
import sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_leave_lib as L  # noqa: E402

D = L.cache()
if sys.argv[1] == "list":
    p = sys.argv[2]
    V = [v for s in (L.BOT if "bot" in sys.argv else L.USER) for v in D[s] if v["c"] and (v["after"] if p == "ALL" else v["P"][p]) > 0.02]
    for v in sorted(V, key=lambda v: -(v["after"] if p == "ALL" else v["P"][p]))[:40]:
        print(v["s"], f"e {v['e']:.2f} tb {v['tb']:.2f} on {v['g']} -> {v['to']} by {v['how']} kills {v['nk']} xe {v['xe']:.0f} xo {v['xo']:.0f} after {v['after']:.2f}", {k: round(x, 2) for k, x in v["P"].items() if x > 0.02})
else:
    q = L.Src(sys.argv[2])
    z, a, b = q.z, q.at(float(sys.argv[3])), q.at(float(sys.argv[4]))
    step = int(sys.argv[5]) if len(sys.argv) > 5 else 3
    last = None
    for i in range(a, b, 1 if q.s in L.BOT else 2):
        m = [(x[0], round(x[2] - q.x[i]), round(x[3] - q.y[i]), x[5][:4]) for x in z.mobs[i] if abs(x[3] - q.y[i]) < 260 and abs(x[2] - q.x[i]) < 500 and x[5] in ("live", "hit", "tentative")]
        keys = [k[2] for k in q.K if k[0] <= q.T[i] < k[1]]
        note = ("CAST " if any(abs(c[0] - q.T[i]) < 0.02 for c in q.C) else "") + ("HIT " if (abs(q.hit - q.T[i]) < 0.02).any() else "") + ("KILL " if (abs(q.kill - q.T[i]) < 0.02).any() else "")
        t = ""
        if q.s in L.BOT:
            r = z.R[i]
            w, c = r["where"], r["terms"]
            t = f"fg {r['fg']} {c.get('state')} pick {w.get('pick')} opts {[(o[0], o[1]) for o in r['opts']][:4]} walk {c.get('walk')} free {c.get('free_at')} acts {[{k: v for k, v in x.items() if k != 'goal'} for x in r['acts'] or []]}"
        k = (q.pl[i], tuple(keys), t.split(" free ")[0], note)
        if k != last or (i - a) % step == 0:
            print(f"{q.T[i]:.2f} {q.pl[i]} {q.g[i]} x {q.x[i]:.0f} y {q.y[i]:.0f} v {q.v[i]:+.0f} {'+'.join(keys):12s} {note}{t} | {m[:6] if k != last else ''}"[:430])
        last = k
