"""Movement plan, G2: is the error after a real hole the model's, or the tracker's at the hole's edge (a tag half behind the grass)?

    python tools/nav/mv_g2_edge.py K3 [K1 K2]      -> G2/edge.json

The body as mv_g2_holes.py (corrected a b c e, 30 looks), run open loop from the last sighting (or from 4 looks EARLIER, `from -4`, before the
tag began to go) over the hole and on for 0 / 2 / 4 / 8 more looks, all seen; no hit inside. Signed dx (toward right +), dy (down +) = tracker - model.
"""
import numpy as np

import mv_g2_better
from mv_g2_lib import V, args, pc, save, track, txt


def main():
    mv_g2_better.apply("abce")
    for s in args(("K3",)):
        tr, e = track(s)
        idx = np.arange(0, tr.n, 2)
        T, me, seen = tr.T, tr.me, tr.place[idx] >= 0
        hits = np.array(sorted([k["t"] if k["t"] else k["hp_t"] - 0.45 for k in e["knock"]]))
        g = np.flatnonzero(np.diff(np.concatenate([[1], seen.astype(int), [1]])))
        H = [(int(p) - 1, int(q)) for p, q in zip(g[::2], g[1::2]) if p > 20 and q < len(idx) - 12 and T[idx[q]] - T[idx[p - 1]] >= 0.2]
        H = [(p, q) for p, q in H if seen[q:q + 9].all() and seen[p - 5:p + 1].all()
             and not ((hits > T[idx[p - 5]] - 0.05) & (hits < T[idx[q + 8]] + 0.05)).any()]
        snaps = {j: None for p, _ in H for j in (p, p - 4)}
        V.look(tr, "30", limit=10.0, runs=2, snaps=snaps)
        out = {}
        for a, b in ((0.2, 0.5), (0.5, 1.0), (1.0, 99)):
            for back in (0, 4):
                for on in (0, 2, 4, 8):
                    dx, dy = [], []
                    for p, q in H:
                        i, j = int(idx[p - back]), int(idx[q + on])
                        if not a <= T[idx[q]] - T[idx[p]] < b or snaps[p - back] is None:
                            continue
                        z = V.M.clone(snaps[p - back])
                        z.run(float(T[i]), float(T[j]))
                        dx.append(me[j, 0] - z.x)
                        dy.append(me[j, 1] - tr.off - z.y)
                    if len(dx) < 5:
                        continue
                    k = f"{a}-{b} s, from -{back}, seen +{on}"
                    out[k] = dict(abs_dx=pc(np.abs(dx), 1), abs_dy=pc(np.abs(dy), 1), dx=pc(dx, 1), dy=pc(dy, 1))
                    print(s, k, "| |dx|", txt(out[k]["abs_dx"]), "| |dy|", txt(out[k]["abs_dy"]), "| signed dy p10/50/90", out[k]["dy"]["p10"], out[k]["dy"]["p50"], out[k]["dy"]["p90"])
        save("edge", s, out)


if __name__ == "__main__":
    main()
