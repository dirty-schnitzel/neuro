"""Letter h: WE ARE NOT ON ITS FLOOR. python tools/sim/h_off.py -> tables, h/sheet_off.png, h/sheet_stand.png
For mobs we hit and mobs never hit: the share of the time (|dx| > 60 px, our x inside its floor's ends by 40 px, not within 2 s after passing) it walks to our side /
away / stands, by the seconds since we left its floor and by above / below; and the time to its first stand of over 1 s (KM).
"""
import collections
import numpy as np
from h_lib import OUT, idle, load
from h_segs import MAIN, NAMES, allsegs
from h_turns import km, legs, way
from h_follow import control, giveup
from h_sheet import draw

BINS = (1, 2, 4, 8, 16, 1e9)
LBL = ("0-1", "1-2", "2-4", "4-8", "8-16", "16+")


def left_since(s):
    """seconds since we left its floor (NaN on it); from the segment's start if we were off then"""
    out, t0 = np.full(len(s.tau), np.nan), None
    for i, q in enumerate(s.same):
        if q:
            t0 = None
        else:
            t0 = s.tau[i] if t0 is None else t0
            out[i] = s.tau[i] - t0
    return out


def shares(L, by="time", inside=True):
    acc = collections.defaultdict(lambda: np.zeros(3))
    ids = collections.defaultdict(set)
    for s in L:
        w, side, ls = way(s), np.sign(s.mx - s.x), left_since(s)
        last = -9
        for i in range(len(w)):
            if i and side[i] != side[i - 1]:
                last = s.tau[i]
            if np.isnan(ls[i]) or abs(s.mx[i] - s.x[i]) <= 60 or s.tau[i] - last <= 2 and last > -9:
                continue
            ins = s.ends[0] + 40 < s.mx[i] < s.ends[1] - 40
            if ins != inside:
                continue
            dy = s.gy[i] - s.y[i]
            t = LBL[next(k for k, z in enumerate(BINS) if ls[i] < z)]
            k = {"time": (t,), "side": ("above" if dy < 0 else "below",), "dy": (("above " if dy < 0 else "below ") + ("<100" if abs(dy) < 100 else "100-200" if abs(dy) < 200 else "200+"),)}[by]
            acc[k][0 if w[i] == side[i] else 1 if w[i] else 2] += 1 / 60
            ids[k].add((s.cap, s.id))
    return {k[0]: (len(ids[k]), round(float(v.sum())), *np.round(v / v.sum(), 2).tolist()) for k, v in sorted(acc.items())}


def first_stand(L, mn=1.0, on=False):
    t, e = [], []
    for s in L:
        i0 = 0
        if not on:
            j = np.flatnonzero(~s.same)
            if not len(j):
                continue
            i0 = j[0]
        n = next((i for i in range(i0, len(s.same)) if s.same[i] != on), len(s.same))
        if s.tau[n - 1] - s.tau[i0] < 0.2:
            continue
        ev = None
        for a, b, w in legs(s):
            a, b = max(a, i0), min(b, n)
            if w == 0 and b - a > mn * 60:
                ev = s.tau[a] - s.tau[i0]
                break
        t.append(ev if ev is not None else s.tau[n - 1] - s.tau[i0])
        e.append(ev is not None)
    K = km(t, e)
    t = np.array(t)
    return dict(n=len(t), events=int(sum(e)), S={z: (next((S for u, S, _ in reversed(K) if u <= z), 1.0), int((t >= z).sum())) for z in (0.1, .5, 1, 2, 3, 4, 6, 8, 12)})


if __name__ == "__main__":
    idle()
    S = allsegs()
    Cs = [s for c in MAIN for s in control(load(c), same=True)]
    Co = [s for c in MAIN for s in control(load(c), same=False)]
    for nm, L in (("HIT", S), ("NEVER HIT", Co)):
        for ins in (True, False):
            print(nm, "our x", "inside" if ins else "beyond", "its floor's ends: (mobs, s, towards, away, stands)")
            for by in ("time", "dy"):
                print("   ", shares(L, by, ins))
    print("first stand > 1 s, on one floor: hit", first_stand(S, on=True))
    print("                          never hit", first_stand(Cs, on=True))
    print("first stand > 1 s, off: hit", first_stand(S))
    print("                  never hit", first_stand(Co))
    g = [s for s in S if (giveup(s) or (0, 0))[1]]
    st = [s for s in S if any(w == 0 and s.same[a:b].all() and b - a > 30 and abs(s.mx[a] - s.x[a]) > 60 for a, b, w in legs(s))]
    print("stands over 0.5 s on our floor:", len(st), collections.Counter((s.cap, NAMES[s.kind][0]) for s in st))
    draw(g + sorted(st, key=lambda s: -s.dur)[:20], OUT / "sheet_stand.png")
