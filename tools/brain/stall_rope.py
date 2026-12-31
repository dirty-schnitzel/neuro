"""The cast cycles with a rope in them (stall_cycles.py's group `rope`), cut in parts, s a minute and s a journey: BEFORE (the swing's end -> first on a rope), ON it moving / still (stall_moments.py's
classes; every rope of the journey), BETWEEN (off the ropes, between two), AFTER (last off a rope -> the next cast). Then the 95 % intervals of the budget's groups, blocks of 60 s drawn again.

    python tools/brain/stall_rope.py
"""
import json
import sys

import numpy as np

import stall_lib as Z
from stall_cycles import GROUPS, gaps
from stall_moments import grid, pc


def main():
    rng = np.random.default_rng(1)
    J = {}
    for s in Z.BOTS + Z.USERS:
        z = Z.load(s)
        g = grid(z)
        rows = []
        for q in gaps(z):
            if q["k"] != "rope":
                continue
            a, b = np.searchsorted(g.t, q["t"] + q["sw"]), np.searchsorted(g.t, q["t"] + q["cyc"])
            r = np.flatnonzero(g.rope[a:b])
            if not len(r):
                continue
            c = g.c[a:b]
            y = g.y[a:b]
            still = c == "rope still"
            # the still seconds at the bottom / top of the climb and after how much
            rows.append(dict(t=q["t"], gap=q["gap"], before=r[0] / 60, move=(c == "rope move").sum() / 60, still=still.sum() / 60, between=(~g.rope[a:b][r[0]:r[-1] + 1]).sum() / 60, after=(b - a - 1 - r[-1]) / 60,
                             dead=g.dead[a:b].sum() / 60, dy=float(y[r[0]] - y[r[-1]]), px=float(np.abs(np.diff(y[r[0]:r[-1] + 1])).sum()), shoot=bool(g.shoot[a:b][r[-1]]), n=int((np.diff(r) > 1).sum()) + 1))
        J[s] = rows
        z.nr = len(rows)
    print("a journey: n (a minute); mean s of the parts; the p50 of each")
    for s, v in J.items():
        m = Z.load(s).min
        print(f"  {s} {len(v):4d} ({len(v) / m:.2f})  " + "  ".join(f"{k} {np.mean([r[k] for r in v]):.2f}/{np.median([r[k] for r in v]):.2f}" for k in ("gap", "before", "move", "still", "between", "after", "px", "n")) + f"  speed on the moving part {sum(r['px'] for r in v) / sum(r['move'] for r in v):.0f} px/s; up {np.mean([r['dy'] > 20 for r in v]):.2f}")
    print("s a minute:")
    for s, v in J.items():
        m = Z.load(s).min
        print(f"  {s}  " + "  ".join(f"{k} {sum(r[k] for r in v) / m:.2f}" for k in ("gap", "before", "move", "still", "between", "after")))
    print("AFTER, by a mob to shoot at the exit: p10 p50 p90")
    for s, v in J.items():
        print(f"  {s}  there: {len([1 for r in v if r['shoot']])} {pc([r['after'] for r in v if r['shoot']])}   none: {len([1 for r in v if not r['shoot']])} {pc([r['after'] for r in v if not r['shoot']])}")
    print("\nBLOCKS of 60 s: s a minute in each group's gaps, casts a minute [95 %]")
    for s in Z.BOTS + Z.USERS:
        Q = gaps(Z.load(s))
        b = {}
        for q in Q:
            b.setdefault(int(q["t"] // 60), []).append(q)
        k = list(b)
        D = []
        for _ in range(1000):
            v = sum((b[i] for i in rng.choice(k, len(k))), [])
            m = sum(q["cyc"] for q in v) / 60
            D.append([sum(q["gap"] for q in v if q["k"] == g) / m for g in GROUPS] + [len(v) / m])
        lo, hi = np.percentile(D, [2.5, 97.5], axis=0)
        print(f"  {s}  " + "  ".join(f"{g} [{a:.1f} {c:.1f}]" for g, a, c in zip(GROUPS + ("casts",), lo, hi)))
    json.dump(J, open(Z.OUT / "rope.json", "w"), default=float)


if __name__ == "__main__":
    main()
