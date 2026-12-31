"""Letter h: HOW LONG THE CHASE LASTS WHEN WE ARE ON ANOTHER FLOOR, what the mob does at its floor's end, and what follows when we come back.
python tools/sim/h_off2.py

OFF PERIOD: from the frame our last floor stops being the mob's until it is again or the segment ends (0.3 s and more). It starts the clock of "since leaving";
"since the hit" = since the end of the hit pose. Periods that begin after the mob gave up in an earlier one are left out.
GAVE UP there = the first of: a stand of 1 s and more; 2.5 s in one go of walking away from us with us over 60 px off (the first moment of either).
BOUNCE: at the end nearer to us (we beyond it): how far from the end it turns about, how long it walks back before it comes again.
BACK: we return to its floor: the share of the time it walks towards us from 0.3 s after, |dx| > 60, by whether it had given up.
"""
import collections, json
import numpy as np
from h_lib import OUT, idle, load
from h_segs import MAIN, NAMES, allsegs
from h_turns import km, legs, way
from h_follow import control

T_AT = (0.5, 1, 2, 3, 4, 6, 8, 10, 12)


def periods(s):
    e = np.flatnonzero(np.diff(np.concatenate([[0], (~s.same).astype(int), [0]])))
    return [(a, min(b, len(s.tau) - 1)) for a, b in zip(e[::2], e[1::2]) if s.tau[min(b, len(s.tau) - 1)] - s.tau[a] >= 0.3]


def end_of(s, a, b, stand=1.0, away=2.5):
    """the frame it gave up between a and b, or None"""
    w, side = way(s), np.sign(s.mx - s.x)
    best = None
    for p, q, k in legs(s):
        if k == 0 and min(q, b) > a:
            p2 = max(p, a)
            q2 = min(q, len(s.tau) - 1)
            if s.tau[q2] - s.tau[p2] >= stand:
                best = p2
                break
    t0 = None
    for i in range(a, b):
        if w[i] == side[i] or abs(s.mx[i] - s.x[i]) <= 60:
            t0 = None
        else:
            t0 = i if t0 is None else t0
            if s.tau[i] - s.tau[t0] > away:
                return t0 if best is None else min(best, t0)
    return best


def curve(L):
    t, e = np.array([z[0] for z in L]), [z[1] for z in L]
    K = km(t, e)
    return dict(n=len(L), events=int(sum(e)), s=round(float(t.sum())), S={z: (round(next((S for u, S, _ in reversed(K) if u <= z), 1.0), 2), int((t >= z).sum())) for z in T_AT})


def off(S):
    R = []
    for s in S:
        for a, b in periods(s):
            g = end_of(s, a, b)
            i = g if g is not None else b
            dy = float(np.median(s.gy[a:b] - s.y[a:b]))
            R.append(dict(s=s, a=a, b=b, left=s.tau[i] - s.tau[a], hit=s.tau[i], ev=g is not None, dy=dy, back=b < len(s.tau) - 1 and bool(s.same[b]), g=g))
            if g is not None:
                break
    return R


if __name__ == "__main__":
    idle()
    S = allsegs()
    R = off(S)
    C = off([s for c in MAIN for s in control(load(c), same=False)])
    AL = ("K3", "JJ2", "J3", "J4", "N5", "SP")
    P = lambda nm, L: print(f"{nm:44s}", curve(L)) if L else None  # noqa: E731
    P("hit, since leaving", [(r["left"], r["ev"]) for r in R])
    P("   alone captures", [(r["left"], r["ev"]) for r in R if r["s"].cap in AL])
    P("   Ant Tunnel IV", [(r["left"], r["ev"]) for r in R if r["s"].cap not in AL])
    P("never hit, since a random moment", [(r["left"], r["ev"]) for r in C])
    P("hit, since the hit", [(r["hit"], r["ev"]) for r in R])
    for lo, hi in ((-999, -200), (-200, -100), (-100, -1), (-1, 100), (100, 200), (200, 999)):
        P(f"   we {'above' if hi <= 0 else 'below'} by {lo}..{hi}", [(r["left"], r["ev"]) for r in R if lo <= r["dy"] < hi])
    for k in (19, 21, 29, 11, 6, 23):
        P("   " + NAMES[k][0], [(r["left"], r["ev"]) for r in R if r["s"].kind == k])
    P("   its first hit 0-1 s before leaving", [(r["left"], r["ev"]) for r in R if r["s"].tau[r["a"]] < 1])
    P("   over 1 s", [(r["left"], r["ev"]) for r in R if r["s"].tau[r["a"]] >= 1])
    # rate by the time since leaving
    for lo, hi in ((0, 1), (1, 2), (2, 4), (4, 6), (6, 9), (9, 15), (15, 40)):
        ex = sum(min(r["left"], hi) - lo for r in R if r["left"] > lo)
        ev = sum(r["ev"] and lo <= r["left"] < hi for r in R)
        print(f"   gives up {lo}-{hi} s: {ev} in {ex:.0f} s = {ev / max(ex, .1):.3f} a second")
    # bounce
    turn, back, n_edge = [], [], 0
    for r in R:
        s = r["s"]
        z = r["g"] if r["g"] is not None else r["b"]
        L = [q for q in legs(s) if q[0] >= r["a"] and q[1] <= z]
        for q0, q1, q2 in zip(L, L[1:], L[2:] + [None]):
            j = q1[0]
            for e, sg in ((s.ends[0], -1), (s.ends[1], 1)):
                if q0[2] == sg and abs(s.x[j] - e) < 80 and (s.mx[j] - e) * sg > -20:
                    turn.append((abs(s.x[j] - e), NAMES[s.kind][0], q1[2]))
                    if q1[2] == -sg and q2 is not None:
                        back.append((s.tau[q1[1]] - s.tau[j], abs(s.x[q1[1]] - s.x[j]), NAMES[s.kind][0], q2[2]))
    print("at the end nearer to us:", len(turn), "arrivals; then", collections.Counter("turns about" if t[2] else "stands" for t in turn), "distance to the end, px", np.percentile([t[0] for t in turn], [0, 10, 50, 90, 100]))
    print("  the way back: n", len(back), "s", np.round(np.percentile([b[0] for b in back], [0, 10, 25, 50, 75, 90, 100]), 2), "px", np.round(np.percentile([b[1] for b in back], [10, 50, 90])), "then", collections.Counter(b[3] != 0 for b in back))
    # back on its floor
    acc = {k: [np.zeros(3), set()] for k in ("had not given up", "had given up")}
    for s in S:
        w, side = way(s), np.sign(s.mx - s.x)
        gave = False
        for a, b in periods(s):
            gave = gave or end_of(s, a, b) is not None
            if b >= len(s.tau) - 1:
                continue
            k = "had given up" if gave else "had not given up"
            i, last = b, -9
            while i < len(w) and s.same[i]:
                if side[i] != side[i - 1]:
                    last = s.tau[i]
                if s.tau[i] - s.tau[b] > .3 and abs(s.mx[i] - s.x[i]) > 60 and s.tau[i] - last > 2:
                    acc[k][0][0 if w[i] == side[i] else 1 if w[i] else 2] += 1 / 60
                    acc[k][1].add((s.cap, s.id))
                i += 1
    for k, (v, ids) in acc.items():
        print("we come back, it", k, "mobs", len(ids), "s", round(v.sum(), 1), "towards / away / stands", np.round(v / max(v.sum(), .01), 2))
