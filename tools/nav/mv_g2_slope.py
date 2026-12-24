"""Movement plan, G2: how much of the sideways speed a landing keeps, by the slope of the ground there (the first wave: half, measured on level
ground), and a trial of the rule found.

    python tools/nav/mv_g2_slope.py [REF K1 K2 K3 K4 M1 M2 M3]      -> G2/slope.json

A landing: 8 air frames, then 18 floor frames, no walk key down from 0.05 s before to 0.28 s after (key time), flight > 100 px/s, normal play, no jump
in it. kept = sqrt(2 x 800 x slide) / flight speed, the slide = px along x from the landing until the feet stop (<= 0.28 s). slope = the ground's
fall over the first 16 px in the direction of the flight (+ = downhill).
"""
import numpy as np

from mv_g2_lib import A, S, V, args, pc, save, track, txt
from mv_g_model import y_at

BINS = ((-9, -0.2), (-0.2, -0.05), (-0.05, 0.05), (0.05, 0.2), (0.2, 9))


def main():
    tot = {b: [] for b in BINS}
    for s in args(("REF", "K1", "K2", "K3", "K4", "M1", "M2", "M3")):
        tr, e = track(s)
        T, me, pl, c = tr.T, tr.me, tr.place, tr.c
        ok = V.normal(tr, e, T)
        got = {b: [] for b in BINS}
        for i in range(12, tr.n - 24):
            if not (pl[i] == S and (pl[i - 8:i] == A).all() and (pl[i:i + 18] == S).all() and ok[i - 8] and ok[i + 17]):
                continue
            tk = T[i] - tr.lag
            if any(c.held(t, k) for t in np.arange(tk - 0.05, tk + 0.281, 0.03) for k in ("left", "right")):
                continue
            v = (me[i - 1, 0] - me[i - 7, 0]) / (T[i - 1] - T[i - 7])
            nd = tr.byid.get(int(tr.node[i]))
            if nd is None or abs(v) < 100:
                continue
            g = float(np.sign(v))
            x = float(me[i, 0])
            q = (y_at(nd, x + 16 * g) - y_at(nd, x)) / 16
            d = max(0.0, float(me[i + 17, 0] - x) * g)
            b = next(b for b in BINS if b[0] <= q < b[1])
            got[b].append(((1600 * d) ** 0.5 / abs(v), d))
            tot[b].append(got[b][-1])
        out = {f"{a} to {z}": dict(kept=pc([v[0] for v in got[a, z]], 2), slide=pc([v[1] for v in got[a, z]], 0)) for a, z in BINS}
        print(s, "slope (+ downhill): n, slide px p50, kept p50:", {k: (v["kept"]["n"], v["slide"].get("p50"), v["kept"].get("p50")) for k, v in out.items()}, flush=True)
        save("slope", s, out)
    for b in BINS:
        print("all", b, "kept", txt(pc([v[0] for v in tot[b]], 2)), "| slide px", txt(pc([v[1] for v in tot[b]], 0)))


if __name__ == "__main__":
    main()
