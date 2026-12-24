"""Movement plan, G2: climbing out at a rope's top with a walk key held - the largest single kind of false flag beside a hidden name tag.
How far the model is ahead of our feet, and whether the tag is hidden there.

    python tools/nav/mv_g2_top.py [REF K1 K2 ...]      -> G2/top.json

An exit = rope, then (hidden or not) standing on the rope's top floor within 0.3 s, up held, exactly one walk key held through the
0.25 s after. ahead = (model x - tracked x) x the walk's direction, px, at the first frame seen >= 0.10 s after the last rope frame
(60 looks, the flag's limit raised to 40 px so that the model is not reset); still = s from the last rope frame until our x is 2 px off
the rope.
"""
import numpy as np

from mv_g2_lib import R, S, args, pc, save, track, txt, V


def main():
    for s in args():
        tr, e = track(s)
        T, pl, x, c = tr.T, tr.place, tr.me[:, 0], tr.c
        r = V.look(tr, "60", limit=40.0, runs=2)
        ahead, hole, still = [], [], []
        for i in range(10, tr.n - 40):
            if not (pl[i] == R and pl[i + 1] != R and (pl[i - 8:i + 1] == R).all()):
                continue
            j = next((k for k in range(i + 1, i + 19) if pl[k] >= 0), None)
            if j is None or pl[j] != S or not c.held(T[i] - tr.lag, "up"):
                continue
            q = [[c.held(t - tr.lag, k) for t in np.arange(T[i], T[i] + 0.25, 0.03)] for k in ("left", "right")]
            if all(q[0]) == all(q[1]) or any(q[0]) and any(q[1]):
                continue
            d = -1 if all(q[0]) else 1
            hole.append(T[j] - T[i])
            m = next((k for k in range(i + 1, i + 40) if np.isfinite(x[k]) and abs(x[k] - x[i]) >= 2), None)
            if m:
                still.append(T[m] - T[i])
            k = next((k for k in range(i + 1, i + 30) if T[k] - T[i] >= 0.10 and pl[k] >= 0), None)
            if k is not None and np.isfinite(r["gx"][k]):
                ahead.append(-r["gx"][k] * d)
        res = dict(ahead_px=pc(ahead, 1), hole_s=pc(hole), hidden=sum(h > 0.025 for h in hole), still_s=pc(still), over_10=sum(a > 10 for a in ahead))
        print(f"== {s}: exits {len(hole)}, the tag hidden at it {res['hidden']}; the first frame after it, s {txt(res['hole_s'])}\n"
              f"   the model ahead, px {txt(res['ahead_px'])} (over 10: {res['over_10']}); s until 2 px off the rope {txt(res['still_s'])}")
        save("top", s, res)


if __name__ == "__main__":
    main()
