"""THE SPOT ON A PLATFORM AND HOLDING IT (the careful recording): the shared pieces of cf_spot_place / _hold / _shot / _cost / _more.py.

    import cf_spot_lib as Z;  z = Z.load("CF")      # or "K3": z.h = cf_hits.H, z.tr = the mobs' tracks, z.V = the visits, z.G = the stands

FLOORS    the raised ones, joined ids: 50, 96, 47, 37, 43. The half blind ground (17) is left out everywhere.
VISIT     a stay on a raised floor (mv_a_lib: air in between that lands on the same floor does not end it), 0.5 s or longer
STAND     the longest stretch of a visit in which our feet stay inside a window W = 50 px wide and in which 2 or more casts were begun
          (longest first, no overlap; the feet's x at every frame, air too, so a hop in place belongs to it). t0 = the first frame inside the window,
          x = the median. A stretch cut by a hit's throw ends there. W is a parameter: 30 and 80 are tried for the spread
MOB       live / hit / tentative, its track joined by mv_s2_lib's root; from the key of the cast that kills it on it is no mob ("doomed").
          surviving = the same. own = its floor is ours. body gap = |dx| - half the body (Ligator 43, Jr. Necki 14 px)
"""
import bisect
import collections
from types import SimpleNamespace

import cf_lib as L
import numpy as np

import cf_hits as CH

RAISED = (50, 96, 47, 37, 43)
HALF = CH.HALF
LIVE = ("live", "hit", "tentative")
NAME = {29: "Ligator", 18: "Jr. Necki"}
R = 400.0


def q(v, nd=0):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if not len(v):
        return "n 0"
    return f"n {len(v)}: p10 {np.percentile(v, 10):.{nd}f} p50 {np.percentile(v, 50):.{nd}f} p90 {np.percentile(v, 90):.{nd}f} max {v.max():.{nd}f}"


def pc(k, n):
    return f"{k}/{n} {100 * k / n if n else float('nan'):.0f}%"


def boot(v, blk, n=2000, f=np.mean):
    """the 90 % interval of f(v), 60 s blocks redrawn"""
    v, blk = np.asarray(v, float), np.asarray(blk)
    u = np.unique(blk)
    ix = [np.flatnonzero(blk == b) for b in u]
    rng = np.random.default_rng(1)
    r = [f(v[np.concatenate([ix[k] for k in rng.integers(0, len(u), len(u))])]) for _ in range(n)]
    return tuple(np.percentile(r, [5, 95]))


class Z:
    def __init__(self, s, W=50.0):
        self.s, self.h, self.W = s, CH.H(s), W
        h = self.h
        self.a, self.d, self.T, self.x, self.y, self.cp = h.a, h.d, h.T, h.x, h.y, h.cp
        a, d = self.a, self.d
        self.doomed = {k["mob"]: d.casts[k["cast"]]["t"] for k in d.kills if k["mob"] is not None}
        self.ends = {f: (float(a.lines[f][0].min()), float(a.lines[f][0].max())) for f in RAISED}
        self.tr = collections.defaultdict(dict)               # root -> {frame: (x, y, floor, state, kind)}
        self.at_ = []
        for i, ms in enumerate(self.cp.mobs):
            for m in ms:
                r = d.root.get(m[0], m[0])
                fl = a.rep.get(int(m[4]), None) if m[4] else None
                self.tr[r][i] = (m[2], m[3], fl, m[5], m[1])
        self.ct = [c["t"] for c in d.casts]
        self.visits()
        self.stands()

    def ix(self, t):
        return self.a.ix(t)

    def mobs(self, i, own=None, t=None):
        """[(root, x, y, floor, kind, v)] the live, not doomed mobs of frame i; own = only those on that floor; v = their speed over 0.3 s, px/s"""
        t = float(self.T[i]) if t is None else t
        out = []
        for m in self.cp.mobs[i]:
            r = self.d.root.get(m[0], m[0])
            if m[5] not in LIVE or t > self.doomed.get(r, 1e9) + 1e-6:
                continue
            fl = self.a.rep.get(int(m[4]), None) if m[4] else None
            if own is not None and fl != own:
                continue
            tr = self.tr[r]
            j = next((j for j in range(i - 18, i - 5) if j in tr), None)
            v = (m[2] - tr[j][0]) / (self.T[i] - self.T[j]) if j is not None else 0.0
            out.append((r, float(m[2]), float(m[3]), fl, m[1], float(v)))
        return out

    def floor_y(self, f, x):
        return float(np.interp(x, *self.a.lines[f][:2]))

    def shootable(self, i, f, x):
        """live mobs within the reach of a cast from the place x of floor f, -130..+80 px of its ground"""
        y = self.floor_y(f, x)
        return [m for m in self.mobs(i) if abs(m[1] - x) <= R and -130 <= m[2] - y <= 80]

    def visits(self):
        a = self.a
        self.V = []
        for k, s in enumerate(a.S):
            if s["node"] not in RAISED or s["tb"] - s["ta"] < 0.5 or not self.d.play[s["ia"]:s["ib"] + 1].mean() > 0.7:
                continue
            X = next((x for x in a.X if x["k"] == k - 1), None)
            Y = next((x for x in a.X if x["k"] == k), None)
            cs = [j for j in range(bisect.bisect_left(self.ct, s["ta"] - 0.05), bisect.bisect_right(self.ct, s["tb"]))]
            self.V.append(dict(k=k, f=s["node"], ia=s["ia"], ib=s["ib"], ta=s["ta"], tb=s["tb"], x=float(self.x[s["ia"]]), casts=cs,
                               by=X["kind"] if X else None, out=Y["kind"] if Y else None, to=Y["b"] if Y else None, frm=X["a"] if X else None))

    def stands(self):
        x = self.x
        self.G = []
        for vi, v in enumerate(self.V):
            free = [(v["ia"], v["ib"])]
            got = []
            while free:
                p, r = free.pop()
                best = None
                # the longest window of width W in [p, r] with 2 casts: two pointers with monotone queues replaced by a plain scan (short stays)
                i = p
                lo, hi = collections.deque(), collections.deque()
                for j in range(p, r + 1):
                    while lo and x[lo[-1]] >= x[j]:
                        lo.pop()
                    while hi and x[hi[-1]] <= x[j]:
                        hi.pop()
                    lo.append(j)
                    hi.append(j)
                    while x[hi[0]] - x[lo[0]] > self.W:
                        i += 1
                        while lo[0] < i:
                            lo.popleft()
                        while hi[0] < i:
                            hi.popleft()
                    if best is None or j - i > best[1] - best[0]:
                        n = bisect.bisect_right(self.ct, self.T[j]) - bisect.bisect_left(self.ct, self.T[i] - 0.05)
                        if n >= 2:
                            best = (i, j)
                if best is None:
                    continue
                i, j = best
                got.append((i, j))
                if i - 1 > p:
                    free.append((p, i - 1))
                if j + 1 < r:
                    free.append((j + 1, r))
            for n, (i, j) in enumerate(sorted(got)):
                cs = list(range(bisect.bisect_left(self.ct, self.T[i] - 0.05), bisect.bisect_right(self.ct, self.T[j])))
                self.G.append(dict(v=vi, n=n, f=v["f"], i=i, j=j, t0=float(self.T[i]), t1=float(self.T[j]), x=float(np.median(x[i:j + 1])), casts=cs,
                                   last=j >= v["ib"] - 1))


_c = {}


def load(s, W=50.0):
    if (s, W) not in _c:
        _c[(s, W)] = Z(s, W)
    return _c[(s, W)]


if __name__ == "__main__":
    for s in ("K3", "CF"):
        for W in (30.0, 50.0, 80.0):
            z = Z(s, W)
            sec = sum(v["tb"] - v["ta"] for v in z.V)
            g = sum(g["t1"] - g["t0"] for g in z.G)
            nc = sum(len(v["casts"]) for v in z.V)
            print(s, "W", W, "visits", len(z.V), "with a cast", sum(len(v["casts"]) > 0 for v in z.V), "with a stand", len({g["v"] for g in z.G}), "stands", len(z.G),
                  f"raised time {sec:.0f} s, in stands {g / sec:.0%}; casts {nc}, in stands {sum(len(g['casts']) for g in z.G) / nc:.0%}")
            print("   length s", q([g["t1"] - g["t0"] for g in z.G], 1), "| casts", q([len(g["casts"]) for g in z.G]), "| from the arrival s (first stand)", q([g["t0"] - z.V[g["v"]]["ta"] for g in z.G if g["n"] == 0], 1),
                  "| from the arrival px", q([abs(g["x"] - z.V[g["v"]]["x"]) for g in z.G if g["n"] == 0]))
