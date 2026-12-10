"""Amendment, the shot: why reactions find no cast (helper of amend_shot.py).

    python tools/brain/amend_shot_diag.py CAP
"""
import bisect
import collections
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capload import Cap  # noqa: E402

cp = Cap(sys.argv[1])
T, mobs, me = cp.T, cp.mobs, cp.me
prev = {}
reac = []
seq = collections.defaultdict(list)
for i in range(cp.n):
    for m in mobs[i]:
        p = prev.get(m[0])
        if p != m[5]:
            seq[m[0]].append((round(T[i], 2), m[5]))
        if p is not None:
            if m[5] == "hit" and p in ("live", "tentative"):
                reac.append((T[i], m[0], "hit", i, m))
            elif m[5] == "dying" and p != "dying":
                reac.append((T[i], m[0], "dying", i, m))
        prev[m[0]] = m[5]
print("reactions", collections.Counter(r[2] for r in reac), "unique dying ids", len({r[1] for r in reac if r[2] == "dying"}))
dy = collections.Counter(r[1] for r in reac if r[2] == "dying")
print("dying per id", collections.Counter(dy.values()))
ex = [k for k, v in dy.items() if v > 1][:4]
for k in ex:
    print(k, seq[k][:30])
A = sorted(t for t, _ in cp.pr.get("space", []))
gap = []
for tr, mid, s, i, m in reac:
    j = bisect.bisect_right(A, tr - 0.05) - 1
    gap.append(tr - A[j] if j >= 0 else 99)
print("reaction - last attack press:", np.percentile(gap, [10, 25, 50, 75, 90]).round(2), "over 1.3 s:", sum(g > 1.3 for g in gap))
far = [(tr, mid, s, abs(m[2] - me[i, 0]) if not np.isnan(me[i, 0]) else None) for (tr, mid, s, i, m), g in zip(reac, gap) if g > 1.3]
print("far-from-press reactions: dist to us", np.nanpercentile([f[3] for f in far if f[3] is not None], [10, 50, 90]).round(0), collections.Counter(f[2] for f in far))
print(far[:10])
