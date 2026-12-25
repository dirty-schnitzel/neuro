"""Simulator plan, measurement C, part 1: the real casts with a known target that the simulated star did not repeat, one by one.

    python tools/sim/c_cases.py K1 [--variant both] [--n 20] [--upto 2]     prints: the cast, the real target's place at the game's moment, what the star took"""
import argparse
import json
import random

import c_windows as W
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("cap"); ap.add_argument("--variant", default="both"); ap.add_argument("--n", type=int, default=20); ap.add_argument("--upto", type=float, default=2); ap.add_argument("--from_", type=float, default=0)
a = ap.parse_args()
tp = W.Tape(a.cap)
rows = [json.loads(x) for x in open(W.OUT / f"win_{a.cap}_{a.variant}.jsonl", encoding="utf-8")]
bad = []
for r in rows:
    if r["seed"]:
        continue
    for q in r["rcasts"]:
        if not a.from_ <= q[0] < a.upto or q[1] is None:
            continue
        s = min(r["scasts"], key=lambda z: abs(z[0] - q[0]), default=None)
        if s is None or abs(s[0] - q[0]) > 0.12 or s[1] != q[1]:
            bad.append((r, q, s))
print(len(bad), "of", sum(a.from_ <= q[0] < a.upto and q[1] is not None for r in rows if not r["seed"] for q in r["rcasts"]))


def at(i, t):
    v = tp.tr.get(i)
    if v is None:
        return None
    k = min(max(int(np.searchsorted(v.f, np.searchsorted(tp.T, t))), 0), len(v.f) - 1)
    return v.x[k], v.y[k], v.s[k], round(float(tp.T[v.f[k]]) - t, 2)


random.seed(1)
for r, q, s in sorted(random.sample(bad, min(a.n, len(bad))), key=lambda z: z[0]["t0"]):
    t = r["t0"] + q[0]
    i = int(np.searchsorted(tp.T, t + tp.r.lag))
    x, y, p = tp.r.x[i], tp.r.y[i] - tp.r.off, tp.r.place[i]
    f = W.bisect.bisect_right(tp.ct, t + 1e-3) - 1
    g = at(q[1], t + tp.r.lag)
    o = None if s is None or s[1] is None else at(s[1], t + tp.r.lag)
    print(f"t {t:.2f} +{q[0]:.2f} {q[2]:5} {q[5]:6} us {x:.0f},{y:.0f} p{p} f{tp.casts[f]['f']:+d} | real {q[1]} kind {q[3]}", None if g is None else f"dx {(g[0]-x)*tp.casts[f]['f']:.0f} dy {g[1]-y:.0f} {g[2]} {g[3]}",
          "| sim", None if s is None else (round(s[0] - q[0], 2), s[1], s[2], "us", s[4], s[5], s[6], s[7]), None if o is None else f"dx {(o[0]-x)*tp.casts[f]['f']:.0f} dy {o[1]-y:.0f} {o[2]} {o[3]}")
