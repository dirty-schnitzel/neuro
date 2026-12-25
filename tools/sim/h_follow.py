"""Letter h: FOLLOWING AND GIVING UP. python tools/sim/h_follow.py -> tables, h/follow.json

A mob FOLLOWS at a moment when it walks (h_turns.legs) to our side of it. It is excused (still following) for up to AWAY s in one go of walking away or
standing: it walks on after passing us (h_turns.overs), stands for a moment, begins the wrong way after the hit pose.
GAVE UP = one unbroken time over AWAY s in which it does not walk towards us, both on one floor and we over 30 px off sideways; its moment = the
start of that time. AWAY 2.5 s (the overshoot's 90 % and more), also shown with 1.5 and 4.
Censored: the segment's end (h_segs), or the moment we leave its floor (floor = the last stood on, so a hop is not leaving).
CONTROL: mobs never hit by anyone so far, on our floor, |dx| <= 400 px, taken every 4 s of their life while they walk TOWARDS us at that moment.
"""
import collections, json
import numpy as np
from h_lib import OUT, idle, load
from h_segs import MAIN, NAMES, allsegs, hits_of, make
from h_turns import km, way


def control(d, every=4.0, same=True, rng=np.random.default_rng(1)):
    out = []
    n = len(d.T)
    for a, t in d.tr.items():
        H = hits_of(d, a) if d.s == "N5" else d.hits.get(a, [])
        stop = int(np.searchsorted(d.T, H[0][0])) if H else n - 1
        i = t.i0 + int(rng.integers(0, int(every * 60)))
        while i < min(stop, t.i0 + t.n) - 30:
            j = i - t.i0
            if t.st[j] == 0 and np.isfinite(d.me_x[i]) and abs(d.me_x[i] - t.x[j]) <= 400 and (t.fl[j] == d.me_fl[i]) == same:
                s = make(d, a, i, stop, "hit", nth=0, th=d.T[i], prev_other=False, next_ours=None)
                if s is not None:
                    out.append(s)
            i += int(every * 60)
    return out


def giveup(s, AWAY=2.5, far=30):
    """(time, event)"""
    w, side = way(s), np.sign(s.mx - s.x)
    off = np.flatnonzero(~s.same)
    n = off[0] if len(off) else len(w)
    if n < 6:
        return None
    ok = (w[:n] == side[:n]) | (np.abs(s.mx[:n] - s.x[:n]) <= far)
    t0 = None
    for i in range(n):
        if ok[i]:
            t0 = None
        else:
            if t0 is None:
                t0 = i
            if s.tau[i] - s.tau[t0] > AWAY:
                return s.tau[t0], True
    return s.tau[n - 1], False


def share(L):
    """the share of the time (|dx| > 60, one floor, not within 2 s after passing) it walks towards us / away / stands, by time since the start"""
    acc = collections.defaultdict(lambda: np.zeros(3))
    for s in L:
        w, side = way(s), np.sign(s.mx - s.x)
        last = -9.0
        off = np.flatnonzero(~s.same)
        n = off[0] if len(off) else len(w)
        for i in range(n):
            if i and side[i] != side[i - 1]:
                last = s.tau[i]
            if abs(s.mx[i] - s.x[i]) > 60 and s.tau[i] - last > 2:
                b = next(k for k, z in enumerate((1, 2, 4, 8, 99)) if s.tau[i] < z)
                acc[b][0 if w[i] == side[i] else 1 if w[i] else 2] += 1 / 60
    return {("0-1", "1-2", "2-4", "4-8", "8+")[b]: dict(s=round(v.sum(), 1), towards=round(v[0] / v.sum(), 3), away=round(v[1] / v.sum(), 3), stands=round(v[2] / v.sum(), 3))
            for b, v in sorted(acc.items())}


def table(L, AWAY):
    R = [r for r in (giveup(s, AWAY) for s in L) if r]
    K = km([r[0] for r in R], [r[1] for r in R])
    t = np.array([r[0] for r in R])
    at = {z: (next((S for u, S, _ in reversed(K) if u <= z), 1.0), int((t >= z).sum())) for z in (0.5, 1, 2, 4, 6, 8, 10, 15, 20)}
    return dict(n=len(R), events=sum(r[1] for r in R), seconds=round(float(t.sum())), S=at)


if __name__ == "__main__":
    idle()
    S = allsegs()
    C = [s for c in MAIN for s in control(load(c))]
    Ct = [s for s in C if len(s.tau) > 10 and way(s)[0] == np.sign(s.mx[0] - s.x[0])]
    J = {}
    for A in (1.5, 2.5, 4.0):
        for nm, L in (("hit", S), ("control (walking towards us at the start)", Ct)):
            J[f"{nm} {A}"] = r = table(L, A)
            print(A, nm, r)
    kinds = sorted({s.kind for s in S}, key=lambda k: -sum(s.kind == k for s in S))
    for k in kinds:
        print(NAMES[k][0], table([s for s in S if s.kind == k], 2.5), "| control", {a: b for a, b in table([s for s in Ct if s.kind == k] or S[:1], 2.5).items()})
    print("share of the time, hit:", *share(S).items(), sep="\n  ")
    print("share of the time, control:", *share(C).items(), sep="\n  ")
    for s in S:
        r = giveup(s)
        if r and r[1]:
            print("gave up", s.cap, NAMES[s.kind][0], s.id, round(s.t0, 1), "at", round(r[0], 2), "dur", round(s.dur, 1), "other", s.prev_other, "nth", s.nth)
    (OUT / "follow.json").write_text(json.dumps(J, indent=1), encoding="utf-8")
