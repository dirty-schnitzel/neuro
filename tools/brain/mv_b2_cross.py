"""Movement plan, B2: do mobs cross a seam inside a joined floor (two graph nodes, one ground to a player)? Every track on the
floor: crossings of the seam's x by 25 px and more on both sides, left to right and right to left, beside the same count at
other x of the floor; the kind; walks that come within 60 px of the seam and turn back; the live mobs a second each side.

    python tools/brain/mv_b2_cross.py K3       -> B2/cross.json
"""
import numpy as np

import mv_b2_lib as L

NAMES = L.args(("K3",))
import mv_b_data as B  # noqa: E402
from mv_a2_lib import load  # noqa: E402

for n in NAMES:
    a, d, r = load(n), B.load(n), {}
    for m1, m2 in a.merged:
        o1, o2 = a.g.outline(m1), a.g.outline(m2)
        A, C = (o1, o2) if np.mean(o1[0]) < np.mean(o2[0]) else (o2, o1)
        seam = (float(max(A[0])) + float(min(C[0]))) / 2
        lx, ly = a.lines[a.rep.get(m1, m1)]
        q = r[f"{m1}+{m2}"] = dict(seam=seam, y_left_right=[float(A[1][np.argmax(A[0])]), float(C[1][np.argmin(C[0])])], ends=[float(lx[0]), float(lx[-1])])
        for off in (-240, -180, -120, -60, 0, 60, 120, 180, 240):
            s0, lr, rl, tl, tr_ = seam + off, 0, 0, 0, 0
            if not lx[0] + 60 < s0 < lx[-1] - 60:
                continue
            for i, (f, x, y, s, st) in d["tr"].items():
                if i not in d["births"]:
                    continue
                k = s & (st != 1) & (np.abs(y - np.interp(x, lx, ly)) < 45) & (x >= lx[0]) & (x <= lx[-1])
                x = x[k][::3]
                side = np.where(x < s0 - 25, -1, np.where(x > s0 + 25, 1, 0))
                z = side[side != 0]
                lr += int(((z[:-1] == -1) & (z[1:] == 1)).sum())
                rl += int(((z[:-1] == 1) & (z[1:] == -1)).sum())
                # came near and went back
                e = np.where(np.abs(x - s0) <= 60, 0, np.where(x < s0, -1, 1))
                c = np.nonzero(np.diff(e))[0]
                for u, v in zip(c, c[1:]):
                    if e[u + 1] == 0 and e[u] == e[v + 1]:
                        tl += e[u] == -1
                        tr_ += e[u] == 1
            q[f"at seam {off:+d}"] = dict(left_to_right=lr, right_to_left=rl, came_from_the_left_and_turned=int(tl), from_the_right=int(tr_))
    print("==", n)
    for k, v in r.items():
        print("  ", k)
        for x in v.items():
            print("      ", *x)
    L.save("cross", n, r)
