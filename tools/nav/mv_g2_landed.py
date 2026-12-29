"""Movement plan, G2: the false flags "the model on the floor after a landing, the tracker on the floor too, sideways" (30 looks): what the keys, the
swing and the ground were, and who moved.

    python tools/nav/mv_g2_landed.py [K4 M2 K3 REF ...]     -> G2/landed.json

seen / model: px moved in the 0.25 s to the flag; pin: a swing the model believes at the flag's key time, and s since its start / to its end; slope: the
ground's fall per px in the direction we moved (+ = downhill); since: s since the tracker's landing.
"""
from collections import Counter

import numpy as np

from mv_g2_lib import A, S, V, args, save, track
from mv_g_model import y_at

for s in args(("K4", "M2", "K3", "REF")):
    tr, e = track(s)
    c, T, me, pl = tr.c, tr.T, tr.me, tr.place
    r = V.look(tr, "30", limit=10.0, runs=2)
    ok = V.normal(tr, e, r["t"])
    rows = []
    for f in np.flatnonzero(r["flag"]):
        i, t = int(r["idx"][f]), float(r["t"][f])
        if not ok[f] or r["mode"][f] != S or pl[i] != S or r["why"][f] not in ("landed", "resync"):
            continue
        j, fb = max(0, i - 15), max(0, f - 7)
        seen = me[i, 0] - me[j, 0]
        model = seen - (r["gx"][f] - (r["gx"][fb] if np.isfinite(r["gx"][fb]) else 0))
        g = np.sign(seen) or 1
        nd = tr.byid.get(int(tr.node[i]))
        q = (y_at(nd, me[i, 0]) - y_at(nd, me[i, 0] - 16 * g)) / 16 if nd else 0
        tk = t - tr.lag
        p = next((p for p in tr.pins if p[0] <= tk + 0.02 and p[1] >= tk - 0.05), None)
        since = next((T[i] - T[k] for k in range(i, max(0, i - 120), -1) if pl[k] == A), None)
        rows.append(dict(t=round(t, 2), gx=round(float(r["gx"][f])), seen=round(float(seen)), model=round(float(model)), slope=round(float(q), 2),
                         walk=("L" if c.held(tk, "left") else "") + ("R" if c.held(tk, "right") else ""),
                         pin=None if p is None else [round(tk - p[0], 2), round(p[1] - tk, 2)], since=None if since is None else round(float(since), 2)))
    kind = Counter(("we moved more" if abs(x["seen"]) > abs(x["model"]) else "the model moved more", "swing believed" if x["pin"] else "no swing") for x in rows)
    print(s, len(rows), dict(kind))
    for x in rows:
        print("   ", x)
    save("landed", s, rows)
