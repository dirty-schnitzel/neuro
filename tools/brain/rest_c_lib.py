"""Rest plan, part c: the shared definitions (import only; the data = rest_c_cache.py's pickles).

  stop      a stretch of 2 s or more without a play key (mv_a2_lib's `rests`: hanging still on a rope with up / down held counts)
  episode   stops with no cast between them, together. A REST here = an episode whose stops add up to MIN_S = 10 s or more
  outage    the last cast's key before the episode -> the first cast's start after it
  to_s      the last cast's key -> the start of the first stop;  from_s = the end of the last stop -> the first cast's start;
  between   seconds between an episode's stops (moving, no cast);  overhead = to_s + between + from_s = outage - stopped seconds
  play      all seconds outside the outages of the rests, the chat, and before the first / after the last cast
  journey   the last cast's key on one floor -> the first cast's start on the next floor with a cast, no stop >= 2 s and no chat inside
  kill      an EXP step (two mobs in one frame = one step); the level-up's own step is put back as the median step
"""
import numpy as np

from rest_c_cache import OUT, get, idle  # noqa: F401

MIN_S = 10.0
ALONE, ALL = ("REF", "K1", "K2", "K3", "N5"), ("REF", "K1", "K2", "K3", "N5", "K4", "JJ2", "SP")


def q(v, nd=2):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if not len(v):
        return dict(n=0)
    p = np.percentile(v, [0, 25, 50, 75, 100])
    return dict(n=len(v), **{k: round(float(x), nd) for k, x in zip(("min", "p25", "p50", "p75", "max"), p)}, mean=round(float(v.mean()), nd))


def qs(d):
    return "n 0" if not d["n"] else f"n {d['n']}: {d['min']} | {d['p25']} / {d['p50']} / {d['p75']} | {d['max']} (mean {d['mean']})"


def boot(v, f=np.mean, n=4000, seed=1):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    r = np.random.default_rng(seed)
    b = [f(v[r.integers(0, len(v), len(v))]) for _ in range(n)]
    return [round(float(x), 3) for x in np.percentile(b, [2.5, 97.5])]


class Cp:
    def __init__(self, s, min_s=MIN_S):
        self.s, d = s, get(s)
        self.d, self.T = d, d["T"]
        self.t0, self.t1 = float(self.T[0]), float(self.T[-1])
        self.casts = sorted(d["casts"])
        self.cs, self.ck = np.array([c[0] for c in self.casts]), np.array([c[1] for c in self.casts])
        self.cf = np.array([c[3] for c in self.casts])
        ex = list(d["exp"]) + [(t, float(np.median([z[1] for z in d["exp"]]))) for t in d["levelups"]]
        ex.sort()
        self.xt, self.xv = np.array([z[0] for z in ex]), np.array([z[1] for z in ex])
        self.stops = [(a, b) for a, b, _ in d["rests"] if b - a >= 2]
        E = []
        for a, b in self.stops:
            if E and not ((self.ck > E[-1][-1][1] - .3) & (self.ck < a + .3)).any():
                E[-1].append((a, b))
            else:
                E.append([(a, b)])
        self.eps = []
        for z in E:
            a, b = z[0][0], z[-1][1]
            k = int(np.searchsorted(self.ck, a + .3)) - 1
            m = int(np.searchsorted(self.cs, b - .3))
            s_ = sum(y - x for x, y in z)
            lc, fc = (self.ck[k] if k >= 0 else np.nan), (self.cs[m] if m < len(self.cs) else np.nan)
            j = np.searchsorted(self.xt, b - .1)
            self.eps.append(dict(s=s, a=float(a), b=float(b), stop=float(s_), n=len(z), stops=z, lc=float(lc), fc=float(fc), kl=k, kf=m,
                                 fx=float(self.xt[j]) if j < len(self.xt) else np.nan, to_s=float(a - lc), from_s=float(fc - b),
                                 between=float(b - a - s_), overhead=float(fc - lc - s_),
                                 chat=any(x < fc and y > lc for x, y in d["chat"])))
        self.rests = [e for e in self.eps if e["stop"] >= min_s]
        off = np.zeros(len(self.T), bool)
        off[self.T < self.ck[0]] = off[self.T > self.ck[-1]] = True
        self.edge = off.copy()
        for e in self.rests:
            off[(self.T >= (e["lc"] if np.isfinite(e["lc"]) else -1)) & (self.T < (e["fc"] if np.isfinite(e["fc"]) else 1e9))] = True
        for x, y in d["chat"]:
            off[(self.T >= x) & (self.T < y)] = True
        self.play = ~off
        self.cum = np.concatenate([[0], np.cumsum(d["dt"] * self.play)])
        self.play_s = float(self.cum[-1])
        f = lambda t: self.play[np.clip(np.searchsorted(self.T, t), 0, len(self.T) - 1)]  # noqa: E731
        self.R = dict(exp=float(self.xv[f(self.xt)].sum()) / self.play_s * 60, kills=float(f(self.xt).sum()) / self.play_s * 60,
                      casts=float(f(self.ck).sum()) / self.play_s * 60)

    def ix(self, t):
        return int(np.clip(np.searchsorted(self.T, t), 0, len(self.T)))

    def rate(self, t0, t1, need=0.5, stops_only=False):
        """a minute, each over the capture's play average; seconds of other rests' outages, chat and edges are left out; None when
        less than `need` of the window is left"""
        i, j = self.ix(t0), self.ix(t1)
        s = self.cum[j] - self.cum[i]
        if s < need * (t1 - t0) or t0 < self.t0 or t1 > self.t1 + .05:
            return None
        def n(t, v=None):
            k = (t >= t0) & (t < t1)
            k[k] = self.play[np.clip(np.searchsorted(self.T, t[k]), 0, len(self.T) - 1)]
            return float(k.sum() if v is None else v[k].sum())
        return dict(exp=n(self.xt, self.xv) / s * 60 / self.R["exp"], kills=n(self.xt) / s * 60 / self.R["kills"],
                    casts=n(self.ck) / s * 60 / self.R["casts"])

    def journeys(self):
        out = []
        for k in range(len(self.casts) - 1):
            a, b = self.ck[k], self.cs[k + 1]
            if self.cf[k] == self.cf[k + 1] or any(x < b and y > a for x, y in self.stops + list(self.d["chat"])):
                continue
            j = np.searchsorted(self.xt, b + .08)
            out.append(dict(lc=float(a), fc=float(b), s=float(b - a), fx=float(self.xt[j] - a) if j < len(self.xt) else np.nan))
        return out
