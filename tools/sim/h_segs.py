"""Letter h: the SEGMENTS after a hit. python tools/sim/h_segs.py  -> prints their number and lengths by capture and kind.

A segment begins at t0 = the end of the hit pose of a hit of OURS the mob outlives (no pose seen: the hit + 0.62 s) and ends at the first of: the
next hit on it (0.62 s earlier than nothing: at the reaction itself), its dying, its track lost (no sighting for over 0.7 s: hidden, off the screen, no entry), our place lost,
the recording's end. All of these are CENSORING. On the captures where the user hunted alone every hit pose counts as ours, but not N5's
(the Orange Mushroom's hit pose is misread there: only hits tied to a cast or a meter).
Per frame of a segment (60 a second): tau, x, y, fl, me x / gy / fl / place, same (our last floor = its floor), v (px/s over 0.25 s, centred).
"""
import collections, sys
from types import SimpleNamespace as NS
import numpy as np
from h_lib import CAPS, idle, load, names

ALONE = ("K3", "JJ2", "J3", "J4", "SP", "K2")
MAIN = ("K3", "JJ2", "J3", "J4", "N5", "SP", "K4", "M1", "M2", "K5", "K6")
NAMES = names()


def fill(T, t, i0, i1, hole=0.7):
    """x, y, fl of frames i0..i1 of a track; stops at a hole > `hole` s -> (x, y, fl, last frame, why)"""
    j0, j1 = i0 - t.i0, min(i1, t.i0 + t.n - 1) - t.i0
    st = t.st[j0:j1 + 1]
    seen = st <= 1
    ix = np.flatnonzero(seen)
    if len(ix) < 5:
        return None
    TT = T[i0:t.i0 + j1 + 1]
    end, why = len(st) - 1, "end"
    d = np.flatnonzero(st == 2)
    if len(d):
        end, why = d[0], "dying"
    ix = ix[ix <= end]
    if len(ix) < 5:
        return None
    if TT[ix[0]] - TT[0] > hole:
        return None
    g = np.diff(TT[ix])
    b = np.flatnonzero(g > hole)
    if len(b):
        end, why = ix[b[0]], "lost"
    elif TT[end] - TT[ix[-1]] > hole or why != "dying":
        end, why = ix[-1], ("lost" if why != "dying" or TT[end] - TT[ix[-1]] > hole else why)
    ix = ix[ix <= end]
    q = np.arange(end + 1)
    k = np.clip(np.searchsorted(ix, q, side="right") - 1, 0, len(ix) - 1)
    return np.interp(q, ix, t.x[j0:][ix]), np.interp(q, ix, t.y[j0:][ix]), t.fl[j0:][ix][k], end, why


def speed(T, x, w=0.125):
    a = np.searchsorted(T, T - w)
    b = np.minimum(np.searchsorted(T, T + w), len(T) - 1)
    return (x[b] - x[a]) / np.maximum(T[b] - T[a], 1e-6)


def make(d, a, i0, i1, why1, **kw):
    t = d.tr[a]
    r = fill(d.T, t, i0, i1)
    if r is None:
        return None
    x, y, fl, end, why = r
    if i0 + end >= i1 - 1 and why != "dying":
        why = why1
    s = slice(i0, i0 + end + 1)
    mx = d.me_x[s]
    bad = np.flatnonzero(~np.isfinite(mx))
    if len(bad):
        if bad[0] < 5:
            return None
        end, why = bad[0] - 1, "we lost"
        s = slice(i0, i0 + end + 1)
        x, y, fl, mx = x[:end + 1], y[:end + 1], fl[:end + 1], mx[:end + 1]
    T = d.T[s]
    if len(T) < 6:
        return None
    return NS(cap=d.s, id=a, kind=t.kind, i0=i0, t0=T[0], tau=T - T[0], x=x, y=y, fl=fl, mx=mx, my=d.me_y[s], gy=d.me_gy[s], mfl=d.me_fl[s],
              pl=d.me_pl[s], same=d.me_fl[s] == fl, v=speed(T, x), dur=T[-1] - T[0], why=why, vw=NAMES[t.kind][1], jumps=NAMES[t.kind][2],
              ends=d.ends.get(int(np.bincount(np.maximum(fl, 0)).argmax()), (np.nan, np.nan)), **kw)


def hits_of(d, a):
    H = d.hits.get(a, [])
    if d.s == "N5":
        return [h for h in H if h[1]]
    if d.s in ALONE:
        return [(h[0], True, h[2]) for h in H]
    return H


def trim(s, mx=1.0):
    """the killing blow holds the mob before its die pose is read: the stand (< 12 px/s) that runs into a death is cut off, at most `mx` s of it"""
    if s.why != "dying":
        return s
    n = len(s.tau)
    k = n
    while k > 1 and s.tau[-1] - s.tau[k - 2] < mx and (abs(s.v[k - 1]) < 12 or s.tau[-1] - s.tau[k - 1] < 0.15):
        k -= 1
    if k < 6:
        return None
    for f in ("tau", "x", "y", "fl", "mx", "my", "gy", "mfl", "pl", "same", "v"):
        setattr(s, f, getattr(s, f)[:k])
    s.dur = s.tau[-1]
    return s


def segs(d, ours=True):
    out = []
    n = len(d.T)
    for a, t in d.tr.items():
        H = hits_of(d, a)
        for k, h in enumerate(H):
            if h[1] != ours:
                continue
            i = int(np.searchsorted(d.T, h[0] - 1e-4))
            # the end of the hit pose
            j = i - t.i0
            st = t.st[j:j + 75]
            p = np.flatnonzero(st == 1)
            i0 = i + (p[-1] + 1 if len(p) else 37)
            if len(p):                                      # a pose with a hole of 0.2 s and more is another
                g = np.flatnonzero(np.diff(p) > 12)
                i0 = i + (p[g[0]] if len(g) else p[-1]) + 1
            i1, w = (int(np.searchsorted(d.T, H[k + 1][0])), "hit") if k + 1 < len(H) else (n - 1, "end")
            if i0 - t.i0 >= t.n or i0 >= i1 - 5:
                continue
            s = make(d, a, i0, i1, w, nth=k + 1, th=h[0], prev_other=any(not q[1] for q in H[:k]), next_ours=H[k + 1][1] if k + 1 < len(H) else None)
            if s is not None:
                s = trim(s)
            if s is not None:
                out.append(s)
    return out


def allsegs(caps=MAIN, ours=True):
    return [s for c in caps for s in segs(load(c), ours)]


if __name__ == "__main__":
    idle()
    S = allsegs()
    by = collections.defaultdict(list)
    for s in S:
        by[s.cap, NAMES[s.kind][0]].append(s)
    for k, v in sorted(by.items()):
        D = np.array([s.dur for s in v])
        print(k, "n", len(v), "median", round(np.median(D), 2), *[f">{z}s {int((D > z).sum())}" for z in (1, 2, 4, 8, 15)], "max", round(D.max(), 1),
              dict(collections.Counter(s.why for s in v)))
    D = np.array([s.dur for s in S])
    print(len(S), [int((D > z).sum()) for z in (1, 2, 4, 8, 15, 30)])
