"""HOW MUCH OF THE EXP GAP each part of the cast cycle is worth, for the newest hunt (H3) and the older two (H7 + H4), against CF and K3 - in EXP an hour at the bot's own EXP a cast. A cycle's mean
length splits exactly into the groups' (share x mean gap) + the swing; a group's part of the gap = its difference / the whole difference, x (the user's EXP an hour - the bot's). 95 %: blocks of 60 s.
    python tools/brain/stall_gap.py"""
import json

import numpy as np

import stall_lib as Z
from stall_cycles import GROUPS

Q = json.load(open(Z.OUT / "cycles.json", encoding="utf-8"))
rng = np.random.default_rng(5)
A = {}
for n, ss in {"H3": ("H3",), "H7+H4": ("H7", "H4"), "CF": ("CF",), "K3": ("K3",)}.items():
    b = {}
    for s in ss:
        for q in Q[s]:
            v = b.setdefault((s, int(q["t"] // 60)), np.zeros(len(GROUPS) + 2 + 2))
            v[GROUPS.index(q["k"])] += q["gap"]
            v[-4] += q["sw"]
            v[-3] += 1
            if q["k"] == "run" and q["side"] in (False, "False"):
                v[-2] += q["cyc"] - max(q["sw"], q["land"] or 0)
                v[-1] += 1
    A[n] = np.array(list(b.values()))


def parts(x):
    t = x.sum(0)
    return t[:len(GROUPS) + 1] / t[-3]


def e(ss):
    zz = [Z.load(s) for s in ss]
    return 60 * sum(e for z in zz for t, e in z.exp if z.inplay(t)) / sum(z.min for z in zz), sum(z.inplay(c[0]) for z in zz for c in z.C)


EXP = {"H3": e(("H3",))[0], "H7+H4": e(("H7", "H4"))[0], "CF": e(("CF",))[0], "K3": e(("K3",))[0]}
print({k: round(v) for k, v in EXP.items()})
for b in ("H3", "H7+H4"):
    for u in ("CF", "K3"):
        p, r = parts(A[b]), parts(A[u])
        d = p - r
        boots = []
        for _ in range(1000):
            x, y = (A[k][rng.integers(0, len(A[k]), len(A[k]))] for k in (b, u))
            boots.append(parts(x) - parts(y))
        lo, hi = np.percentile(boots, [2.5, 97.5], axis=0)
        g = EXP[u] - EXP[b]
        cyc = (60 / r.sum()) / (60 / p.sum()) - 1
        print(f"\n{b} against {u}: the gap {g:.0f} EXP an hour; casts a minute {60 / p.sum():.1f} -> {60 / r.sum():.1f} (+{100 * cyc:.0f} %), so {EXP[b] * cyc:.0f} of it is casts, {g - EXP[b] * cyc:.0f} EXP a cast")
        for i, k in enumerate((*GROUPS, "swing")):
            print(f"   {k:6s} {d[i]:+.3f} s a cast [{lo[i]:+.3f} {hi[i]:+.3f}] = {d[i] / d.sum() * EXP[b] * cyc:+6.0f} EXP an hour [{lo[i] / d.sum() * EXP[b] * cyc:+.0f} {hi[i] / d.sum() * EXP[b] * cyc:+.0f}]")
