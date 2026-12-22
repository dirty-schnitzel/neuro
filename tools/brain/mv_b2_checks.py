"""Movement plan, B2: why more births are seen in view than the kills foretell (mv_b2_supply.py).
  lag       a death counts for a round only if it is `lag` s older than it: births = a x deaths (R before - lag, R - lag] x the
            share in view; the squared error by lag; and the first death after a wait -> the round
  near us   do spawns fall nearer to us than the free points in view? the rank of the spawned point's distance among the free
            ones in view (0 nearest .. 1 farthest; 0.5 = a random draw), and spawns a free point by the distance
  waits     births seen while the clock should wait (no death known since the last round + 7.08 s)

    python tools/brain/mv_b2_checks.py K1 K2 REF       -> B2/checks.json
"""
import json

import numpy as np

import mv_b2_lib as L

NAMES = L.args()
from mv_b2_chase import feet  # noqa: E402
from mv_b2_clock import deaths, use  # noqa: E402

use()
for n in NAMES:
    d, R, view, rows = L.tab(n)
    F = float(json.loads((L.OUT2 / "belief.json").read_text(encoding="utf-8"))[n]["free points on the map at a round (belief)"][2])
    D, me = deaths(d), feet(d)
    fr, sp = np.zeros(len(R)), np.zeros(len(R))
    by = {}
    for x in rows:
        if x["near"] >= 100:
            fr[x["r"]] += 1
            sp[x["r"]] += x["spawn"]
            by.setdefault(x["r"], []).append((x["p"], x["spawn"]))
    r = dict(lag={})
    for lag in (0, .25, .5, .75, 1, 1.25, 1.5, 2, 3):
        e = np.histogram(D, np.r_[-9, R - lag])[0] * fr / F
        a = float((e * sp).sum() / (e * e).sum())
        q = np.histogram(D, np.r_[-9, R - lag])[0]
        r["lag"][lag] = dict(corr=round(float(np.corrcoef(e, sp)[0, 1]), 3), ratio=round(float(sp.sum() / e.sum()), 3), sq=round(float(((sp - a * e) ** 2).sum()), 1),
                             births_with_no_death=int(sp[q == 0].sum()))
    P = np.array([(p["x"], p["y"]) for p in d["pts"]])
    rk, Q = [], []
    for k, v in by.items():
        m = me[min(int(np.searchsorted(d["T"], R[k])), len(me) - 1)]
        dist = np.array([np.hypot(*(P[p] - m)) for p, _ in v])
        s = np.array([b for _, b in v])
        Q += list(zip(dist, s))
        if s.any() and len(s) > 1:
            o = np.argsort(np.argsort(dist)) / (len(s) - 1)
            rk += list(o[s])
    Q = np.array(Q, float)
    r["distance rank of the spawned point"] = dict(mean=round(float(np.mean(rk)), 3), se=round(float(np.std(rk) / np.sqrt(len(rk))), 3), n=len(rk))
    r["spawns a free point by the distance to us"] = {f"{a}-{b}": (int(Q[(Q[:, 0] >= a) & (Q[:, 0] < b), 1].sum()), int(((Q[:, 0] >= a) & (Q[:, 0] < b)).sum()), round(float(Q[(Q[:, 0] >= a) & (Q[:, 0] < b), 1].mean()), 3))
                                                      for a, b in ((0, 200), (200, 350), (350, 500), (500, 700), (700, 1200))}
    print("==", n)
    for k, v in r.items():
        print("  ", k)
        for a, b in v.items():
            print("      ", a, b)
    L.save("checks", n, r)
