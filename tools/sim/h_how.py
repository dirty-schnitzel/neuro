"""Letter h: SPEED, STANDING, HOPPING, KINDS, OTHER PLAYERS' HITS, FLOOR CHANGES. python tools/sim/h_how.py"""
import collections
import numpy as np
from h_lib import idle, load
from h_segs import MAIN, NAMES, allsegs, segs
from h_turns import legs, way
from h_follow import control, giveup, table


def speeds(L):
    """px/s of whole walking legs of 0.8 s and more, 0.2 s cut off each end"""
    out = collections.defaultdict(list)
    for s in L:
        for a, b, w in legs(s):
            b = min(b, len(s.tau) - 1)
            if w and s.tau[b] - s.tau[a] >= .8 and abs(s.y[a] - s.y[b]) < 40:
                p, q = a + 12, b - 12
                out[s.kind].append(abs(s.x[q] - s.x[p]) / (s.tau[q] - s.tau[p]))
    return out


def hops(d, s):
    """starts of a hop: the mob over 12 px above its feet line (the largest y within 0.5 s)"""
    y = s.y
    base = np.array([y[max(0, i - 30):i + 31].max() for i in range(len(y))])
    up = base - y > 12
    return int((np.diff(up.astype(int)) == 1).sum())


if __name__ == "__main__":
    idle()
    S, C, D = [], [], {}
    O = []
    for c in MAIN:
        d = load(c)
        a, b, o = segs(d), control(d), segs(d, ours=False)
        S += a
        C += b
        O += o
        for s in C[-len(b):] if b else []:
            pass
    A, B = speeds(S), speeds(C)
    print("SPEED of walking legs over 0.8 s, px/s: kind (client's 1.25 x (speed + 100)) | after a hit n, p10 p50 p90 | never hit")
    for k in sorted(A, key=lambda k: -len(A[k])):
        f = lambda v: (len(v), *np.round(np.percentile(v, [10, 50, 90])).tolist()) if len(v) else None  # noqa: E731
        print(f"   {NAMES[k][0]:16s} {NAMES[k][1]:.0f} | {f(A[k])} | {f(B.get(k, []))}")
    print("WALKS TOWARDS US by kind, one floor, 0.5 s and more after the hit pose, |dx| > 60, not within 2 s after passing: mobs, s, towards / away / stands || never hit")
    def sh(L, t0):
        acc, ids = collections.defaultdict(lambda: np.zeros(3)), collections.defaultdict(set)
        near = np.zeros(3)
        for s in L:
            w, side, last = way(s), np.sign(s.mx - s.x), -9
            for i in range(len(w)):
                if i and side[i] != side[i - 1]:
                    last = s.tau[i]
                if not s.same[i] or s.tau[i] < t0:
                    continue
                z = 0 if w[i] == side[i] else 1 if w[i] else 2
                if abs(s.mx[i] - s.x[i]) <= 40:
                    near[z] += 1 / 60
                elif abs(s.mx[i] - s.x[i]) > 60 and s.tau[i] - last > 2:
                    acc[s.kind][z] += 1 / 60
                    ids[s.kind].add((s.cap, s.id))
        return acc, ids, near
    a, ia, na = sh(S, .5)
    b, ib, nb = sh(C, .5)
    for k in sorted(a, key=lambda k: -a[k].sum()):
        print(f"   {NAMES[k][0]:16s} {len(ia[k])} {a[k].sum():.0f} {np.round(a[k] / a[k].sum(), 2)} || {len(ib[k])} {b[k].sum():.0f} {np.round(b[k] / max(b[k].sum(), .01), 2)}")
    print("within 40 px of us: s, stands: after a hit", na.sum().round(), round(na[2] / na.sum(), 3), " never hit", nb.sum().round(), round(nb[2] / nb.sum(), 3))
    print("HOPS a second of walking time: kind | after a hit | never hit")
    for k in (21, 9, 7, 23):
        r = []
        for L in (S, C):
            q = [s for s in L if s.kind == k and s.dur > .5]
            tw = sum((way(s) != 0).sum() / 60 for s in q)
            n = sum(hops(None, s) for s in q)
            r.append((len(q), round(tw), n, round(n / max(tw, .1), 2)))
        print("   ", NAMES[k][0], r)
    # the floor changes of mobs, chasing
    ch = collections.Counter()
    for s in S:
        f = s.fl[s.fl > 0]
        ch[NAMES[s.kind][0], "changed" if len(set(f.tolist())) > 1 else "kept"] += s.dur
    print("floor (node joined) changed within a segment, seconds:", {k: round(v) for k, v in ch.items()})
    for s in S:
        f = s.fl
        e = np.flatnonzero(np.diff(f))
        for i in e:
            if f[i] > 0 and f[i + 1] > 0 and i + 40 < len(f) and i > 20 and (f[i + 1:i + 40] == f[i + 1]).mean() > .9 and abs(s.y[min(i + 40, len(f) - 1)] - s.y[i - 20]) > 15:
                print("   ", s.cap, NAMES[s.kind][0], s.id, "t", round(s.t0 + s.tau[i], 1), "y", s.y[i - 20], "->", s.y[i + 40], "x", s.x[i], "ends", s.ends)
    # other players' hits: does it come at us or not
    print("AFTER ANOTHER PLAYER'S HIT, no hit of ours before (AT4): towards us when on one floor")
    o1 = [s for s in O if s.cap in ("K4", "K5", "K6", "M1", "M2")]
    a, ia, _ = sh(o1, .5)
    v = sum(a.values())
    print("   mobs", sum(len(z) for z in ia.values()), "s", round(v.sum()), np.round(v / v.sum(), 2), "n segs", len(o1))
    a, ia, _ = sh([s for s in S if s.cap in ("K4", "K5", "K6", "M1", "M2") and s.prev_other], .5)
    v = sum(a.values())
    print("   our hit after another's:", sum(len(z) for z in ia.values()), "s", round(v.sum(), 1), np.round(v / v.sum(), 2))
    # by which hit
    for n in (1, 2, 3, 4):
        a, ia, _ = sh([s for s in S if (s.nth == n if n < 4 else s.nth >= 4)], .5)
        v = sum(a.values())
        print("   hit number", n, "mobs", sum(len(z) for z in ia.values()), "s", round(v.sum()), np.round(v / v.sum(), 3))
