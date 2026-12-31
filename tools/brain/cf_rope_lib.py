"""THE CAREFUL RECORDING, ropes and landings: what cf_rope_*.py and cf_land_*.py share. Import it first (it imports cf_lib).

    import cf_rope_lib as R;  w = R.W("CF")
    w.climbs     every climb toward a rope's top: a stay on a rope that went 30 px up or ended at the top (w.a.pl == ROPE; holes of our tag
                 under 0.4 s bridged). t0 the grab, t1 the end, end 'top' / 'leap' / 'down' / 'let go', y0, y1, under(t) px of our feet under the top
    w.mobs[id]   a mob's joined track (S2's roots): t, x, y, kind, ok (live / hit / tentative / hidden: not dying, not off the screen), hit, floor
    w.near(t, x, y, dy)     [(gap, id, x, v)] the mobs whose feet are within dy px of height y, gap = |their x - x| - half a body (Ligator 43, Jr. Necki 14)
    w.v(id, t)   its walking speed: a straight line through the last 0.30 s of its track (causal)
    w.ahead(id, t, s, how)  its x in s seconds: 'stay', 'walk' = on at v, turning at its floor's ends (joined floors)
    w.touched(t0, t1)       (touched, hit) by cf_touch / cf_hits's contacts
"""
import cf_lib as L
import numpy as np

import cf_hits as CH

HALF = CH.HALF
OK = ("live", "hit", "tentative", "hidden")
JOIN = {60: 17, 83: 47, 100: 96}
V_S = 0.30


class M:
    pass


class W:
    def __init__(self, s):
        self.s = s
        self.h = h = CH.H(s)
        self.d, self.a, self.cp, self.T, self.x, self.y, self.ok = h.d, h.a, h.cp, h.T, h.x, h.y, h.ok
        self.g = self.a.g
        self.play_h = float(self.a.dt[self.d.play].sum()) / 3600
        self.tops = {-1 - k: float(v) for k, v in enumerate(self.g.rope_top)}
        self.bots = {-1 - k: float(r.bottom) for k, r in enumerate(self.g.ropes)}
        self.rx = {-1 - k: float(v) for k, v in enumerate(self.g.rope_x)}
        P = self.g.platforms
        self.ends = {}
        for i, p in P.items():
            j = JOIN.get(int(i), int(i))
            a, b = self.ends.get(j, (1e9, -1e9))
            self.ends[j] = (min(a, p.left), max(b, p.right))
        self._mobs()
        tch = [(e["t"], e["kind"]) for e in h.touch if e["kind"] in ("hit", "miss")]
        seen = [t for t, k in tch]
        tch += [(z["t"], "hit") for z in h.hits if z["by"] != "number" and not any(abs(z["t"] - t) < 0.5 for t in seen)]
        self.tch = sorted(tch)
        self._climbs()

    def _mobs(self):
        root, acc = self.d.root, {}
        for i, fr in enumerate(self.cp.mobs):
            for m in fr:
                acc.setdefault(int(root.get(m[0], m[0])), []).append((i, m[1], m[2], m[3], m[4], m[5]))
        self.mobs = {}
        self.at_frame = [[] for _ in range(len(self.T))]
        for k, v in acc.items():
            last, w = -1, []
            for r in v:                                              # two pieces of one mob in a frame: the first
                if r[0] != last:
                    w.append(r)
                    last = r[0]
            z = M()
            z.i = np.array([r[0] for r in w])
            z.t = self.T[z.i]
            z.kind = w[0][1]
            z.x, z.y = np.array([r[2] for r in w], float), np.array([r[3] for r in w], float)
            z.ok = np.array([r[5] in OK for r in w])
            z.seen = np.array([r[5] in ("live", "hit") for r in w])
            z.hit = np.array([r[5] == "hit" for r in w])
            z.dying = np.array([r[5] == "dying" for r in w])
            z.floor = np.array([JOIN.get(int(r[4] or 0), int(r[4] or 0)) for r in w])
            self.mobs[k] = z
            for n, r in enumerate(w):
                if r[5] in OK:
                    self.at_frame[r[0]].append((k, n))

    def v(self, k, n):
        """speed at the track's n-th sample from the last V_S seconds"""
        z = self.mobs[k]
        m = int(np.searchsorted(z.t, z.t[n] - V_S))
        if n - m < 4 or z.t[n] - z.t[m] < 0.12:
            return 0.0
        t = z.t[m:n + 1] - z.t[n]
        t = t - t.mean()
        return float((t * z.x[m:n + 1]).sum() / (t * t).sum())

    def ahead(self, k, n, s, how):
        z = self.mobs[k]
        x = float(z.x[n])
        if how == "stay":
            return x
        v = self.v(k, n)
        if abs(v) < 15:
            return x
        q = x + v * s
        a, b = self.ends.get(int(z.floor[n]), (-1e9, 1e9))
        a, b = min(a, x), max(b, x)
        if q > b:
            q = 2 * b - q
        if q < a:
            q = 2 * a - q
        return float(q)

    def near(self, i, x, y, dy=40.0, s=0.0, how="stay"):
        out = []
        for k, n in self.at_frame[i]:
            z = self.mobs[k]
            if abs(z.y[n] - y) < dy:
                out.append((abs(self.ahead(k, n, s, how) - x) - HALF[z.kind], k, float(z.x[n]), n))
        return sorted(out)

    def gap(self, i, x, y, dy=40.0, s=0.0, how="stay"):
        q = self.near(i, x, y, dy, s, how)
        return q[0][0] if q else 999.0

    def touched(self, t0, t1):
        k = [k for t, k in self.tch if t0 <= t <= t1]
        return bool(k), "hit" in k

    def _climbs(self):
        a, T, cp = self.a, self.T, self.cp
        on = (a.pl == cp.ROPE)
        e = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0]))
        runs = []
        for p, q in zip(e[::2], e[1::2]):
            r = int(a.nd[q - 1])
            if runs and runs[-1][2] == r and T[p] - T[runs[-1][1] - 1] < 0.4 and not self.ok[runs[-1][1]:p].any():
                runs[-1][1] = q
            else:
                runs.append([p, q, r])
        self.climbs = []
        for p, q, r in runs:
            if q >= len(T) or T[q - 1] - T[p] < 0.1:
                continue
            top = self.tops[r]
            under = self.y[p:q] - top
            isup = under[-1] <= 25
            up30 = under[0] - under.min() >= 30
            if not (up30 or (isup and under[0] > 40)):
                continue
            # where it went: the next floor stood on
            j = q
            while j < len(T) - 1 and a.floor[j] < 0 and T[j] - T[q] < 2.5:
                j += 1
            nxt = int(a.floor[j]) if T[j] - T[q] < 2.5 else 0
            jump = any(T[q] - 0.25 <= t <= T[q] + 0.05 for t, _ in cp.pr.get("shift", []))
            end = "top" if isup else "leap" if jump else "let go" if under[-1] > self.bots[r] - top - 25 else "off?"
            if self.climbs and self.climbs[-1]["r"] == r and T[p] - self.climbs[-1]["t1"] < 0.4:
                continue
            self.climbs.append(dict(r=r, i0=int(p), i1=int(q), t0=float(T[p]), t1=float(T[q]), end=end, u0=float(under[0]), u1=float(under[-1]),
                                    umin=float(under.min()), next=nxt, rx=self.rx[r], top=top))
