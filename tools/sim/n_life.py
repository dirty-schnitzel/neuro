"""Letter n: how a number lives, frame by frame (60 a second): where it starts over the mob, how it rises, how it fades.
The digits' opacity = the slope of the picture against the digit's own colours (its last digit, the pixels nothing covers).

    python tools/sim/n_life.py M2 40"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_read import *
import n_assign as NA, random
s, n = sys.argv[1], int(sys.argv[2]); random.seed(3); c = Cap(s); R = Reader(SMALL[s], bool(c.card))
tr = [z for z in NA.tracks(s) if z["n"] >= 11 and z["emax"] < 5]; tr = sorted(random.sample(tr, n), key=lambda z: z["i0"]); A, Y = [], []
for z in tr:
    f = c.fr.read(c.clip.run, c.name[z["i0"]]); q = [r for r in R.read(f) if r[0] == z["v"] and abs(r[2] - z["X"]) < 3]
    if not q: continue
    g, x0, y0 = q[0][5][0]; a, yy = [], []; T0 = c.T[z["i0"]]; ya = y0; back = 0
    # a number first seen on an even row may have begun one row earlier
    if z["i0"]:
        f1 = c.fr.read(c.clip.run, c.name[z["i0"] - 1]); dx, dy = (c.cam[z["i0"]] - c.cam[z["i0"] - 1]).astype(int)
        if min(g.rms(f1, x0 + dx + u, y0 + dy + v, np.ones(f1.shape[:2], bool))[0] for u in (-1, 0, 1) for v in (0, 1, 2)) < 40: T0 = c.T[z["i0"] - 1]; back = 1
    for k in range(0, 78, 3):
        i = z["i0"] + k; f = c.fr.read(c.clip.run, c.name[i]); sh = c.cam[z["i0"]] - c.cam[i]; best = (-1, 0)
        for v in range(-4, 2):
            X, Yy = int(x0 + sh[0]), int(ya + v)
            yb = Yy + int(sh[1])
            if X < 0 or yb < 0 or X + g.w > f.shape[1] or yb + g.h > 690: continue
            p = f[yb:yb + g.h, X:X + g.w][g.m].astype(np.float32); t = g.var[0][g.m]; pc, tc = p - p.mean(0), t - t.mean(0)
            r = float((pc * tc).sum() / np.sqrt((pc ** 2).sum() * (tc ** 2).sum() + 1e-6)); best = max(best, (r, v, float((pc * tc).sum() / (tc ** 2).sum())))
        if best[0] > .6: ya += best[1]; yy.append((c.T[i] - T0, y0 - ya))
        a.append((c.T[i] - T0, best[2] if best[0] > .6 else 0.))
    A.append(a); Y += yy
A = np.array(A); print(s, "numbers", len(A)); print("time s   opacity p10 p50 p90")
for k in range(A.shape[1]): print(f"  {np.median(A[:, k, 0]):.3f}   {np.percentile(A[:, k, 1], 10):.2f} {np.median(A[:, k, 1]):.2f} {np.percentile(A[:, k, 1], 90):.2f}   risen {np.median([y for t, y in Y if abs(t - np.median(A[:, k, 0])) < .02] or [np.nan]):.0f} px")
