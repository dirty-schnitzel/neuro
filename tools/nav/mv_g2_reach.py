"""Movement plan, G2: how far from a rope the game catches us in the air, before the rope and past it (the model's one number,
24 px, called two flights of K1 / K2 a catch that were none: both already past the rope at the jump's top).

    python tools/nav/mv_g2_reach.py [REF K1 K2 JJ2 M1 M2 ...]      -> G2/reach.json

Flights with up held, no swing, falling (after the top), the feet inside the rope's height: the catch = the first frame of a sideways
step of > 5 px toward the rope or of reaching it (<= 1 px) when we then hang on it for > 12 frames, the distance = the frame before; signed: + the
rope is still ahead of our flight, - behind. Beside it every such frame that caught nothing. A share per distance = frames
that caught of all.
"""
import numpy as np

from mv_g2_ends import cleaned
from mv_g2_lib import A, R, args, pc, save, track, txt


def main():
    tot = {}
    for s in args(("REF", "K1", "K2", "JJ2", "M1", "M2")):
        tr, _ = track(s)
        pl, _ = cleaned(tr)
        x, y, T, c = tr.me[:, 0] - 1, tr.me[:, 1] - tr.off, tr.T, tr.c
        x = tr.me[:, 0]
        up = np.zeros(tr.n, bool)
        for d, u in c.pr["up"]:
            up[np.searchsorted(T, d + tr.lag):np.searchsorted(T, u + tr.lag)] = True
        got, no = [], []
        i = 1
        while i < tr.n - 14:
            if pl[i] != A or pl[i - 1] == A:
                i += 1
                continue
            a = i
            while i < tr.n - 14 and pl[i] == A:
                i += 1
            b = i
            seg = np.arange(a, b + 1)
            if len(seg) < 12 or not np.isfinite(x[seg]).all():
                continue
            top = a + int(np.argmin(y[a:b + 1]))
            vx = (x[min(top, a + 10)] - x[a]) / max(1, min(top, a + 10) - a)
            if abs(vx) < 0.5:
                continue
            sg = np.sign(vx)
            hang = pl[b] == R and (pl[b:b + 12] == R).all()
            rope = tr.ropes[-1 - int(tr.node[b])] if hang else None
            cat = None
            if hang:
                cat = next((k for k in range(max(top, a + 2), b + 4) if (rope[0] - x[k - 1]) * (x[k] - x[k - 1]) > 0 and abs(x[k] - x[k - 1]) > 5
                            or abs(x[k] - rope[0]) <= 1), None)
                if cat is not None:
                    got.append((round(float((rope[0] - x[cat - 1]) * sg)), round(float(T[cat]), 2)))
            for k in range(top + 1, cat - 1 if cat is not None else b):
                if not up[k] or not up[k - 1] or tr.pinned(T[k] - tr.lag):
                    continue
                for r in tr.ropes:
                    if r[1] <= y[k] - 5 <= r[2] and abs(r[0] - x[k]) <= 40:
                        no.append((round(float((r[0] - x[k]) * sg)), round(float(T[k]), 2)))
        g, n = np.array([v for v, _ in got]), np.array([v for v, _ in no])
        print(f"== {s}: catches after the top {len(g)}: rope ahead {txt(pc(g[g > 0], 0))}; behind {txt(pc(-g[g <= 0], 0))}")
        tab = {}
        for lo in range(-30, 40, 5):
            p, q = int(((g >= lo) & (g < lo + 5)).sum()), int(((n >= lo) & (n < lo + 5)).sum())
            tab[lo] = [p, q]
            tot.setdefault(lo, [0, 0])
            tot[lo][0] += p
            tot[lo][1] += q
        print("   px of the rope (+ ahead): [catches, frames without]", tab)
        save("reach", s, dict(catches=got, table=tab, without=no))
    print("== all", tot)


if __name__ == "__main__":
    main()
