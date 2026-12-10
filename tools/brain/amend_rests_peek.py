"""Scratch checks on one capture (amend_rests' helper): the minimap reading against our feet; the EXP, HP and MP
readings' steps (sizes, glitches); the MP falls after key 1 / 2 / space."""
import collections
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capload import Cap  # noqa: E402

cp = Cap(sys.argv[1])
both = [(cp.me[i], cp.mpos[i]) for i in range(0, cp.n, 7) if cp.mpos[i] is not None and not np.isnan(cp.me[i, 0])]
d = np.array([[m[0] - p[0], m[1] - p[1]] for p, m in both])
print("mpos vs me (me - mpos): n", len(d), "median", np.median(d, 0), "p10", np.percentile(d, 10, 0), "p90", np.percentile(d, 90, 0))
ex = [(cp.T[i], v) for i, v in enumerate(cp.exp) if v is not None]
print("exp readings", len(ex), "of", cp.n)
dif = collections.Counter()
prev = None
for t, v in ex:
    if prev is not None and v != prev:
        dif[v - prev] += 1
    prev = v
print("exp diffs", sorted(dif.items())[:15], "...", sorted(dif.items())[-15:])
for nm, arr in (("hp", cp.hp), ("mp", cp.mp)):
    dif = collections.Counter()
    prev = None
    for v in arr:
        if v is None:
            continue
        if prev is not None and v != prev:
            dif[v - prev] += 1
        prev = v
    print(nm, "None", sum(v is None for v in arr), "diffs", dif.most_common(25))
print("hpmax", collections.Counter(cp.hp_max).most_common(4), "mpmax", collections.Counter(cp.mp_max).most_common(4))
for k in ("1", "2", "space", "c", "q"):
    sz = collections.Counter()
    for t0, _ in cp.pr.get(k, []):
        s = cp.step(cp.mp, t0, 1.6 if k in "12" else 0.35, -1)
        sz[None if s is None else s[0]] += 1
    print(k, sz.most_common(12))
