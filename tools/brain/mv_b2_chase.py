"""Movement plan, B2, question 5: does a mob seen spawning come towards us? For every traced birth: its displacement over
the first 1 / 2 / 3 s against the direction to our feet at the spawn: cos of the angle (1 = straight at us), the share that
got nearer to that place, the distance gained. Controls: our place at another birth of the recording (500 draws, only
draws that would have had this spawn in view: |dx| < 683, |dy| < 400), so that the camera's and the map's shape cancel.
Also older mobs (3 s and more after the spawn, id chains not used), and mobs never seen hit.

    python tools/brain/mv_b2_chase.py K2 K1 REF       -> B2/chase.json
"""
import numpy as np

import mv_b2_lib as L

NAMES = L.args(("K2", "K1"))
import mv_b_data as B  # noqa: E402

rng = np.random.default_rng(3)


def feet(d):
    me = np.array(d["me"], float).copy()
    ok = np.nonzero(~np.isnan(me[:, 0]))[0]
    for k in range(2):
        me[:, k] = np.interp(np.arange(len(me)), ok, me[ok, k])
    return me


def stat(z):
    """z rows: x0 y0 x1 y1 mx my"""
    a, b = z[:, 2:4] - z[:, :2], z[:, 4:6] - z[:, :2]
    n = np.hypot(*a.T) * np.hypot(*b.T)
    ok = (np.hypot(*a.T) > 40) & (np.hypot(*b.T) > 100)
    c = (a * b).sum(1)[ok] / n[ok]
    g = (np.hypot(*b.T) - np.hypot(z[:, 4] - z[:, 2], z[:, 5] - z[:, 3]))[ok]
    sx = (np.sign(a[ok, 0]) == np.sign(b[ok, 0]))[(np.abs(a[ok, 0]) > 40) & (np.abs(b[ok, 0]) > 60)]
    sy = (np.sign(a[ok, 1]) == np.sign(b[ok, 1]))[(np.abs(a[ok, 1]) > 30) & (np.abs(b[ok, 1]) > 60)]
    m = lambda v: round(float(np.mean(v)), 3) if len(v) else None  # noqa: E731
    return dict(n=int(ok.sum()), cos=m(c), nearer=m(g > 0), gained_px=m(g), same_side_x=m(sx), same_side_y=m(sy))


for n in NAMES if __name__ == "__main__" else ():
    d = B.load(n)
    me, T = feet(d), d["T"]
    H = [b for b in d["births"].values() if b["point"] is not None and b["id"] in d["tr"]]
    M = np.array([me[min(int(np.searchsorted(T, b["t"])), len(T) - 1)] for b in H])
    r = {}
    for a, b_ in ((0, 1), (0, 2), (0, 3), (1, 2), (2, 4), (3, 6), (6, 10)):
        z, ctl = [], [[] for _ in range(100)]
        for b in H:
            f, x, y, s, st = d["tr"][b["id"]]
            t = T[f] - b["t"]
            i, j = np.searchsorted(t, [max(a, t[0]), b_])
            if j >= len(f) or not (s[i] and s[j]) or st[j] == 1:
                continue
            m0 = me[f[i]]
            row = (x[i], y[i], x[j], y[j])
            z.append((*row, *m0))
            c = np.nonzero((np.abs(M[:, 0] - x[i]) < 683) & (np.abs(M[:, 1] - y[i]) < 400))[0]
            for q in ctl:
                q.append((*row, *M[rng.choice(c)]) if len(c) else (*row, *m0))
        if len(z) < 8:
            continue
        S, K = stat(np.array(z)), [stat(np.array(q)) for q in ctl]
        r[f"{a}-{b_} s after the spawn"] = dict(seen=S, chance={k: round(float(np.mean([q[k] for q in K if q[k] is not None])), 3) for k in S if K[0][k] is not None},
                                               chance_cos_p95=round(float(np.percentile([q["cos"] for q in K if q["cos"] is not None], 95)), 3))
    print("==", n)
    for k, v in r.items():
        print("  ", k, v)
    L.save("chase", n, r)
