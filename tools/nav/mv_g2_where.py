"""Movement plan, G2: WHERE the delay stepped - the adapter puts the cut on the longest frame gap within 60 s of the best split, which may be the wrong gap.

    python tools/nav/mv_g2_where.py [K2 K4]      -> G2/where.json

The best split of the level jumps' delays (60 looks, 25-175 ms... outliers clipped to +-30 ms of the median) by the least squares of two means; a 95 % range by
re-sampling the residuals (500 times); the frame gaps over 20 ms near it; the notice of the running medians and the model's false flags with the cut there.
"""
import numpy as np

from mv_g2_delay import measured
from mv_g2_lib import I, V, args, save, track
from mv_g_model import observe


def split(v, lo=20):
    n = len(v)
    c1, c2 = np.cumsum(v), np.cumsum(v * v)
    k = np.arange(lo, n - lo)
    a, b = c1[k - 1], c1[-1] - c1[k - 1]
    cost = c2[-1] - a * a / k - b * b / (n - k)
    return int(k[np.argmin(cost)])


for s in args(("K2", "K4")):
    tr, e = track(s)
    J = measured(tr, s, 1)
    kt = np.array([j[0] for j in J])                                    # the key's time (aligned)
    v = np.array([j[2] for j in J]) * 1000
    v = np.clip(v, np.median(v) - 30, np.median(v) + 30)
    k = split(v)
    a, b = v[:k].mean(), v[k:].mean()
    rng = np.random.default_rng(0)
    boot = []
    for _ in range(500):
        w = np.concatenate([a + rng.choice(v[:k] - a, k), b + rng.choice(v[k:] - b, len(v) - k)])
        boot.append(kt[split(w)])
    lo, hi = np.percentile(boot, [2.5, 97.5])
    g = np.diff(tr.T)
    gaps = [(round(float(tr.T[i]), 2), round(float(g[i]) * 1000, 1)) for i in np.flatnonzero(g > 0.020) if lo - 60 < tr.T[i] < hi + 180]
    cut0 = I.delay(s)[1][0]
    print(f"{s}: the adapter's cut {cut0}; best split between keys at {kt[k - 1]:.1f} and {kt[k]:.1f} s ({a:.1f} -> {b:.1f} ms, n {k} / {len(v) - k}); 95 % {lo:.0f}-{hi:.0f} s; "
          f"gaps over 20 ms near {gaps}")
    out = dict(adapter=cut0, best=[float(kt[k - 1]), float(kt[k])], range95=[float(lo), float(hi)], means=[float(a), float(b)], gaps=gaps)
    if abs(cut0 - kt[k]) > 20:
        p0, p1 = float(kt[k]), cut0
        w = (kt >= p0) & (kt < p1)
        print(f"   the {w.sum()} jumps between: median {np.median(v[w]):.1f} ms; before {np.median(v[kt < p0]):.1f}, after {np.median(v[kt >= p1]):.1f}")
        # the notice, from the true cut
        J3 = measured(tr, s, 2)
        t, x = np.array([j[1] for j in J3]), np.array([j[2] for j in J3]) * 1000
        half = (np.median(x[t < p0]) + np.median(x[t >= p0])) / 2
        for n in (5, 10, 20, 40):
            m = np.array([np.median(x[max(0, i + 1 - n):i + 1]) for i in range(len(x))])
            j = int(np.searchsorted(t, p0))
            q = next((i for i in range(j, len(x)) if m[i:i + 5].min() >= half), None)
            pre = m[n:j] >= half
            out[f"last {n}"] = [q - j + 1, round(float(t[q] - p0), 1), round(float(pre.mean()), 3)]
            print(f"   last {n}: noticed after {q - j + 1} jumps, {t[q] - p0:.1f} s; over half before the step {100 * pre.mean():.1f} % of the time")
        # the false flags: the keys between p0 and p1 believed at the old delay (as aligned) / at the new one
        idx = np.arange(0, tr.n, 2)
        TT = tr.T[idx]
        step = I.delay(s)[1][1] - I.delay(s)[0][1]
        for nm, noise in (("as aligned by the adapter", np.zeros(len(idx))), ("the cut put right", np.where((TT >= p0) & (TT < p1), -step, 0.0)),
                          ("never noticed", np.where(TT >= p1, step, 0.0))):
            r = observe(tr, idx=idx, noise=noise, spread=0.017, limit=10.0, runs=2)
            okk = V.normal(tr, e, r["t"])
            dt = np.diff(r["t"], append=r["t"][-1])
            res = {}
            for z, c0, c1 in (("before", 0, p0), ("between", p0, p1), ("after", p1, 1e9)):
                h = okk & (r["t"] >= c0) & (r["t"] < c1)
                res[z] = [int((h & r["flag"]).sum()), round(float(dt[h].sum()) / 60, 2)]
            fa = V.judge(tr, e, r)
            out[nm] = dict(false_min=round(fa[0], 2), throws=V.say(fa[2]), parts=res)
            print(f"   {nm}: false {fa[0]:.2f} a minute, throws {V.say(fa[2])}, flags / minutes {res}")
    save("where", s, out)
