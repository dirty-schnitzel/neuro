"""Movement plan, G2: is the miss at time T foretold? The body copied 2 frames after the flight's start, flown on (as mv_g2_ends.py question 2).

    python tools/nav/mv_g2_one.py K1 1119.47
"""
import sys

import numpy as np

from mv_g2_lib import A, I, NAMES, S, V, fly, track

s = sys.argv[1]
I.register(s) if s in I.CARD else None
tr, e = track(s)
for t in map(float, sys.argv[2:]):
    im = i = int(np.searchsorted(tr.T, t))
    while tr.place[i - 1] != S and tr.T[im] - tr.T[i] < 0.9:
        i -= 1
    for way, step, lim in (("60", 1, 8.0), ("30", 2, 10.0)):
        i0 = int(np.searchsorted(tr.T, tr.T[i] - 1.5))
        j = -(-(i + 2 - i0) // step)
        snaps = {j: None}
        r = V.look(tr, way, lo=tr.T[i0], hi=tr.T[i] + 0.3, limit=lim, snaps=snaps)
        b = snaps[j]
        if b is None or b.mode != A:
            print(s, t, way, "body", None if b is None else NAMES[b.mode], "start", round(float(tr.T[i]), 2))
            continue
        b, q = fly(V.M.clone(b), float(tr.T[r["idx"][j]]))
        print(s, t, way, "start", round(float(tr.T[i]), 2), "ends on", NAMES[b.mode], b.node, "at", round(float(q), 2))
