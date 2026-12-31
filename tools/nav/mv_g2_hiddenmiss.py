"""Movement plan, G2: rope misses the first wave's `missed` list does not hold, because the tracker's false `rope` cut the flight: a false rope
(mv_g2_ends.cleaned) after the take-off of a jump key, up held during it. Prints them beside the list.

    python tools/nav/mv_g2_hiddenmiss.py [REF K1 K2 ...]
"""
import numpy as np

from mv_g2_ends import cleaned
from mv_g2_lib import R, args, track

for s in args():
    tr, e = track(s)
    cl, n = cleaned(tr)
    i = np.flatnonzero((tr.place == R) & (cl != R))
    runs = np.split(i, np.flatnonzero(np.diff(i) > 1) + 1) if len(i) else []
    known = [k["t"] for k in e["missed"]]
    new = [round(float(tr.T[r[0]]), 2) for r in runs if tr.c.held(tr.T[r[0]] - tr.lag, "up") and not any(-0.8 < tr.T[r[0]] - k < 1.2 for k in known)]
    print(s, "false ropes", len(runs), "with up held and not in the list", new)
