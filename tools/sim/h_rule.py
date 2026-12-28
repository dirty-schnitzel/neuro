"""Letter h: THE RULE BESIDE THE RECORDINGS. python tools/sim/h_rule.py -> tables, h/rule.json, h/sheet_rule.png

Every segment of 1 s and more after a hit of ours is played again: the mob starts where it stood when its hit pose ended, OUR REAL PATH is imposed, and it moves for as
long as the real one was watched, by
  today   the simulator of before 2026-12-26: 97 % come at us for a time drawn from 0.7 1.1 1.6 2.2 3.0 4.0 s (direction towards us while |dx| > 60, else as it was), then its
          legs as drawn from neuro/sim/data/mob_legs.json
  new     `New` below
20 draws a segment. Compared at 1, 2, 4, 8, 15 s: our distance |dx| (quantiles, the KS distance of the pooled draws from the real ones), how far the played mob is
from the real one, and the share walking to our side when |dx| > 60 on one floor.
"""
import json, math, random
import numpy as np
from h_lib import OUT, ROOT, idle
from h_segs import NAMES, allsegs
from h_sheet import draw
from h_turns import way

LEGS = json.loads((ROOT / "neuro/sim/data/mob_legs.json").read_text(encoding="utf-8"))
COME_S = (0.7, 1.1, 1.6, 2.2, 3.0, 4.0)
AT = (1, 2, 4, 8, 15)
DT = 1 / 60


class Walk:
    """the walk about of the simulator of before"""
    def __init__(self, s, r):
        self.r, self.x, self.v = r, float(s.x[0]), s.vw
        lo, hi = s.ends if np.isfinite(s.ends[0]) else (-1e9, 1e9)
        self.lo, self.hi = (lo + 20, hi - 20) if hi - lo > 60 else ((lo + hi) / 2,) * 2
        self.lo, self.hi = min(self.lo, self.x), max(self.hi, self.x)
        self.dir = self.way = 0
        self.until = 0.0

    def leg(self, t, way):
        self.way = self.dir = way
        u, (secs, still) = self.r.random(), LEGS["walk" if way else "stand"]
        self.until = t + next((s for s, v in zip(secs, still) if v <= u), secs[-1])

    def wander(self, t):
        r = self.r
        if t >= self.until:
            self.leg(t, r.choice((-1, 1)) if not self.way else 0 if r.random() < LEGS["stand after a walk"] else -self.dir)
        nx = self.x + self.dir * self.v * DT
        if not self.lo <= nx <= self.hi and self.dir:
            self.leg(t, 0 if r.random() < LEGS["stand at an edge"] else 1 if nx < self.lo else -1)
        self.x = min(max(nx, self.lo), self.hi)


class Today(Walk):
    def __init__(self, s, r):
        super().__init__(s, r)
        self.come = r.choice(COME_S) if r.random() < .97 else 0.0
        self.way = 1

    def step(self, t, me, same):
        if t < self.come:
            d = me - self.x
            if abs(d) > 60 or not self.dir:
                self.dir = 1 if d > 0 else -1
            self.until = self.come
            self.x = min(max(self.x + self.dir * self.v * DT, self.lo), self.hi)
        else:
            self.wander(t)


class New(Walk):
    WRONG, LAG, FAR, BACK, GIVE = 0.07, (0.8, 2.0), 80.0, (0.3, 0.9), (1.0, 12.0)

    def __init__(self, s, r):
        super().__init__(s, r)
        side = 1 if s.mx[0] > self.x else -1
        self.dir = -side if r.random() < self.WRONG else side
        self.turn_at = r.uniform(*self.LAG)                     # the first moment it may turn, when it walks away from us
        self.was = self.dir == side
        self.back = 0.0
        self.give, self.off = r.uniform(*self.GIVE), 0.0
        self.on = True

    def step(self, t, me, same):
        if self.on and not same:
            self.off += DT
            if self.off >= self.give:
                self.on, self.way = False, 1
                self.leg(t, 0)
        elif same:
            self.off = 0.0
        if not self.on:
            return self.wander(t)
        side = 1 if me > self.x else -1
        if self.dir == side:
            self.was = True
        else:
            if self.was:                                        # it has just passed us
                self.was, self.turn_at = False, t + self.r.uniform(*self.LAG)
            if t >= self.turn_at and abs(me - self.x) >= self.FAR and t >= self.back or self.back and t >= self.back:
                self.dir, self.was = side, True
        if t >= self.back:
            self.back = 0.0
        nx = self.x + self.dir * self.v * DT
        if not self.lo <= nx <= self.hi:                        # its floor's end: about, a short way back, and again
            self.dir = 1 if nx < self.lo else -1
            self.back = t + self.r.uniform(*self.BACK)
            self.was = False
            nx = self.x
        self.x = nx


def play(cls, s, seed):
    m = cls(s, random.Random(seed))
    out = np.empty(len(s.tau))
    for i, t in enumerate(s.tau):
        out[i] = m.x
        k = max(1, round((s.tau[i + 1] - t) / DT)) if i + 1 < len(s.tau) else 1
        for _ in range(k):
            m.step(t, s.mx[i], s.same[i])
    return out


def ks(a, b):
    a, b = np.sort(a), np.sort(b)
    z = np.concatenate([a, b])
    return float(np.max(np.abs(np.searchsorted(a, z, side="right") / len(a) - np.searchsorted(b, z, side="right") / len(b))))


def compare(S, N=20):
    out = {}
    P = {c.__name__: [[play(c, s, 1000 * j + n) for j in range(N)] for n, s in enumerate(S)] for c in (Today, New)}
    for z in AT:
        q = [(n, int(np.searchsorted(s.tau, z))) for n, s in enumerate(S) if s.dur >= z]
        if not q:
            continue
        real = np.array([abs(S[n].x[i] - S[n].mx[i]) for n, i in q])
        row = {"n": len(q), "real": np.percentile(real, [10, 25, 50, 75, 90]).round().astype(int).tolist(), "mean": round(float(real.mean()))}
        for c, L in P.items():
            sim = np.array([[abs(L[n][j][i] - S[n].mx[i]) for j in range(N)] for n, i in q])
            err = np.array([[abs(L[n][j][i] - S[n].x[i]) for j in range(N)] for n, i in q])
            row[c] = dict(dx=np.percentile(sim, [10, 25, 50, 75, 90]).round().astype(int).tolist(), mean=round(float(sim.mean())), ks=round(ks(real, sim.ravel()), 3),
                          off_real_p50_90=np.percentile(err, [50, 90]).round().astype(int).tolist())
        out[z] = row
    # walking to our side
    sh = {}
    for nm in ("real", *P):
        acc = {}
        for n, s in enumerate(S):
            for x in ([s.x] if nm == "real" else P[nm][n][:4]):
                v = np.zeros(len(x))
                v[8:-7] = (x[15:] - x[:-15]) / (s.tau[15:] - s.tau[:-15])
                side = np.sign(s.mx - x)
                far = (np.abs(s.mx - x) > 60) & s.same
                far[:8] = far[-7:] = False
                for a, b in ((0, 1), (1, 2), (2, 4), (4, 8), (8, 30)):
                    m = far & (s.tau >= a) & (s.tau < b)
                    k = acc.setdefault((a, b), [0, 0])
                    k[0] += int((v[m] * side[m] > .35 * s.vw).sum())
                    k[1] += int(m.sum())
        sh[nm] = {f"{a}-{b}": round(k[0] / max(k[1], 1), 2) for (a, b), k in acc.items()}
    return out, sh, P


if __name__ == "__main__":
    idle()
    S = [s for s in allsegs() if s.dur >= 1 and np.isfinite(s.ends[0]) and not (NAMES[s.kind][2] and len(set(s.fl[s.fl > 0].tolist())) > 1)]
    J = {}
    for nm, L in (("all", S), ("on our floor throughout", [s for s in S if s.same.all()]), ("we left its floor", [s for s in S if not s.same.all()]),
                  ("Perion", [s for s in S if s.cap in ("JJ2", "J3", "J4")]), ("Ant Tunnel IV", [s for s in S if s.cap in ("K4", "K5", "K6", "M1", "M2")]),
                  ("K3 Ligator", [s for s in S if s.cap == "K3"]), ("N5 + SP", [s for s in S if s.cap in ("N5", "SP")])):
        o, sh, P = compare(L)
        J[nm] = dict(at=o, towards=sh)
        print("==", nm, len(L))
        for z, r in o.items():
            print(f"  {z:2d} s n {r['n']:4d} real |dx| p10-25-50-75-90 {r['real']} mean {r['mean']}")
            for c in ("Today", "New"):
                print(f"         {c:6s} {r[c]['dx']} mean {r[c]['mean']} KS {r[c]['ks']} | from the real mob p50 p90 {r[c]['off_real_p50_90']}")
        print("  walks to our side (one floor, |dx| > 60) by s after the hit:", sh)
        if nm == "all":
            idx = sorted(range(len(L)), key=lambda n: -L[n].dur)[:24]
            pos = {id(L[n]): n for n in idx}

            def extra(im, s, X, Y):
                import cv2
                n = pos[id(s)]
                for c, col in (("Today", (0, 170, 255)), ("New", (60, 160, 40))):
                    for j in range(3):
                        cv2.polylines(im, [np.int32(np.stack([X(s.tau), Y(P[c][n][j])], 1))], False, col, 1, cv2.LINE_AA)
            draw([L[n] for n in idx], OUT / "sheet_rule.png", extra=extra)
    (OUT / "rule.json").write_text(json.dumps(J, indent=1, default=float), encoding="utf-8")
