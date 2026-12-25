"""Letter h: does a kind that hops leave its floor? python tools/sim/h_jumpoff.py
Every arrival of a walking mob within 25 px of its floor's end (or over it), by kind, after our hit (still following: h_off2.end_of) and never hit: what comes in the next
1.5 s: LEAVES (its feet over 25 px off the floor's line, or on another node, 40 px and more in y), or not. An arrival ends when it is 60 px away again.
"""
import collections
import numpy as np
from h_lib import idle, load
from h_segs import MAIN, NAMES, segs
from h_follow import control


def arrivals(s):
    out, armed = [], True
    f0 = s.fl[0]
    for i in range(len(s.tau)):
        if s.fl[i] != f0 or not np.isfinite(s.ends[0]):
            break
        e = min(s.ends, key=lambda z: abs(z - s.x[i]))
        d = abs(s.x[i] - e)
        if armed and d <= 25:
            armed = False
            j = min(np.searchsorted(s.tau, s.tau[i] + 1.5), len(s.tau) - 1)
            n = s.fl[i:j + 1]
            q = np.flatnonzero((n != f0) & (n != 0))
            left = len(q) and abs(s.y[j] - s.y[i]) > 25
            if left or s.tau[j] - s.tau[i] > 1.2:
                sg = 1 if e == s.ends[1] else -1
                out.append((bool(left), "beyond it" if (s.mx[i] - e) * sg > 0 else "inside", "below" if s.gy[i] - s.y[i] > 40 else "above" if s.gy[i] - s.y[i] < -40 else "level"))
        elif d > 60:
            armed = True
    return out


if __name__ == "__main__":
    idle()
    R = collections.defaultdict(collections.Counter)
    for c in MAIN:
        d = load(c)
        E = [z for z in segs(d)]
        # never hit: whole tracks, on any floor, once (every 30 s of life)
        C = control(d, every=20.0, same=False) + control(d, every=20.0)
        for nm, L in (("hit", E), ("never", C)):
            seen = set()
            for s in L:
                if (s.cap, s.id, s.i0) in seen:
                    continue
                seen.add((s.cap, s.id, s.i0))
                m = s.tau <= 20 if nm == "never" else s.tau <= 99
                for f in ("tau", "x", "y", "fl", "mx", "gy"):
                    setattr(s, f, getattr(s, f)[m])
                for l, where, lvl in arrivals(s):
                    R[NAMES[s.kind][0], nm][l] += 1
                    if NAMES[s.kind][2]:
                        R[NAMES[s.kind][0], nm, "we are", where, lvl][l] += 1
    for k, v in sorted(R.items(), key=str):
        print(*k, f": leaves {v[True]} of {v[True] + v[False]}")
