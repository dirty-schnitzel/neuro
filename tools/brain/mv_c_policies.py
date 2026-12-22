"""Movement plan, measurements C and D: the policies compared in mv_c_sim. Each answers one question at a decision (about
every 0.3 s on the ground): which cell to be at next. What it may use: the View (the mobs seen or remembered, when each
spawn point was last on screen), the world's seconds table, and the map's respawn rule as a belief: a spawn point last
seen empty tau seconds ago holds a mob with probability dinf x (1 - exp(-tau / Tr)) (`belief`: from the capacity, the
points and the kill rates; nothing of the simulated mobs is read).

    make = Policy.bind(delta=1.5, ...)     -> something mv_c_sim.run takes
"""
import json

import mv_c_sim  # noqa: F401  (first: it sets one thread a process)
import numpy as np

from mv_c_sim import DOWN, EXP, OUT, REACH, UP, Body, Env, World

E = np.array([EXP.get(i, 28.) for i in range(40)])


def belief(W, env, ours=.42):
    """(dinf, Tr) of a spawn point out of view. ours = our kills a second"""
    C = env.C or W.C
    a = C * .95
    free = W.np - 1.35 * a if W.np > 2 * a else W.np * .7
    b = (a * (env.h_out if not env.spots else .3 * 800 / 5000 * env.spots) + ours) / free
    h = env.h_out
    Tr = 1 / (b + h)
    return min(b * Tr, .6), Tr


class Bound:
    def __init__(self, cls, kw):
        self.cls, self.kw = cls, kw

    def make(self, W, body, env, rng, area):
        p = self.cls()
        p.setup(W, body, env, rng, area)
        p.init(**self.kw)
        return p


class Policy:
    @classmethod
    def bind(cls, **kw):
        return Bound(cls, kw)

    def setup(self, W, body, env, rng, area):
        self.W0, self.body, self.env, self.rng, self.area = W, body, env, rng, area
        self.dinf, self.Tr = belief(W, env)
        self.h = env.h_out + .003
        self.tk = body.gap + body.swing + (.35 if body.delay else 0.) + body.loot_s
        self.tk /= body.kill
        self.ek = E[W.pk]
        self.W = None
        self.use(W)
        self.gain = 0.

    def use(self, W):
        """the parts that hang on the world (with / without Haste: the cells are the same, the seconds are not)"""
        if self.W is W:
            return
        self.W = W
        n = W.nf
        self.ok = np.array([self.area is None or W.rep[int(q)] in self.area for q in W.cn[:n]])
        self.bad = np.where(self.ok, 0, np.inf).astype(np.float32)
        self.segs = [i for i, s in enumerate(W.S) if self.area is None or W.rep[s["node"]] in self.area]
        self.scell = np.array([W.S[i]["cell"] for i in self.segs])
        self.SD = W.D[np.ix_(self.scell, self.scell)]
        self.slo, self.shi = np.array([W.S[i]["lo"] for i in self.segs]), np.array([W.S[i]["hi"] for i in self.segs])
        self.sy = np.array([W.cy[c] for c in self.scell])
        self.PM = np.zeros((len(self.segs), W.np), np.float32)
        for k, i in enumerate(self.segs):
            self.PM[k, W.S[i]["pts"]] = 1
        self.spts = self.PM @ self.ek
        self.band = np.zeros(n, int)
        b, last = -1, None
        for q in range(n):
            key = (int(W.cn[q]), int((W.cx[q] - W.cx[W.c0[int(W.cn[q])]]) // 700))
            if key != last:
                b, last = b + 1, key
            self.band[q] = b
        self.nb = b + 1

    def init(self):
        pass

    def win(self, v):
        """cells x known mobs: is it shootable from there (at 3/4 of the reach)"""
        W, n = self.W, self.W.nf
        dy = v.my[None] - W.cy[:n, None]
        return (np.abs(v.mx[None] - W.cx[:n, None]) <= .75 * REACH) & (dy >= UP + 10) & (dy <= DOWN - 10)

    def weight(self, v):
        return np.exp(-self.h * v.mage)

    def exp_points(self, v, ahead=0.):
        """EXP expected on each spawn point, from when it was last on screen"""
        return self.dinf * (1 - np.exp(-(np.maximum(v.t - v.lt, 0.) + ahead) / self.Tr)) * self.ek

    def reach(self, v):
        """per known mob: seconds to the nearest allowed cell that can shoot it, and the cell"""
        d = v.w.D[v.cell, :v.w.nf] + self.bad
        M = np.where(self.win(v), d[:, None], np.inf)
        c = M.argmin(0)
        return M[c, np.arange(M.shape[1])], c

    def unseen(self, v):
        """nothing known: the segment not seen for longest, the nearer the better"""
        tau = self.PM @ (v.t - v.lt) / np.maximum(self.PM.sum(1), 1)
        d = v.w.D[v.cell, self.scell]
        return int(self.scell[np.argmax(np.minimum(tau, 60) / (d + 3))])


class UserLike(Policy):
    """"I target clusters of nearby mobs that will yield lots of exp, if there are none I travel to a known platform where
    there should be": every cell is worth the known mobs' EXP it can shoot + lam x the EXP expected on the points it can
    shoot that are out of sight, over (seconds there + delta + the seconds to clear them); a personal taste (`theta`,
    log-normal, a new draw per place for each new choice), `keep` = how much better another place must be, `hop` = the seconds
    a change of floor feels longer than it is."""

    def init(self, delta=1.5, lam=.5, theta=.4, keep=.3, hop=0., power=1.):
        self.delta, self.lam, self.theta, self.keep, self.hop, self.power = delta, lam, theta, keep, hop, power
        self.noise = np.ones(self.nb)
        self.goal = None

    def choose(self, v):
        self.use(v.w)
        W, n = v.w, v.w.nf
        val = self.lam * (W.WP @ self.exp_points(v))
        cnt = val / 30.
        if len(v.mx):
            w = self.weight(v)
            M = self.win(v)
            val = val + M @ (w * E[v.mk])
            cnt = cnt + M @ w
        d = W.D[v.cell, :n] + self.bad
        if v.arrived and self.theta:
            self.noise = np.exp(self.theta * self.rng.standard_normal(self.nb))
        if self.hop:
            d = d + self.hop * (W.cn[:n] != W.cn[v.cell])
        s = val ** self.power / (d + self.delta + self.tk * cnt) * self.noise[self.band]
        q = int(s.argmax())
        g = v.goal
        if g is not None and g < n and s[g] * (1 + self.keep) >= s[q] and not (v.arrived and s[g] < .02 * s[q]):
            if not v.arrived or s[g] * (1 + self.keep) >= s[q]:
                return g
        return q


class Nearest(Policy):
    """D1: the nearest known mob (its platform), else the place not seen for longest"""
    crowd, turn, margin = False, 0., .3

    def init(self):
        pass

    def choose(self, v):
        self.use(v.w)
        if len(v.mx):
            T, c = self.reach(v)
            s = T.copy()
            if self.crowd:
                same = (np.abs(v.mx[:, None] - v.mx[None]) <= 120) & (np.abs(v.my[:, None] - v.my[None]) < 15)
                s = s - .25 * np.minimum(same.sum(1) - 1, 3)
            if self.turn:
                s = s + self.turn * ((np.sign(v.mx - v.x) != v.face) & (np.abs(v.my - v.y) < 15))
            j = int(np.argmin(s))
            if np.isfinite(s[j]):
                g = v.goal
                if g is not None and g < v.w.nf and not v.arrived:
                    # keep going for the mob we were going for unless another is `margin` s nearer
                    m = self.win(v)[g]
                    if m.any() and v.w.D[v.cell, g] - (.25 if self.crowd else 0) <= s[j] + self.margin:
                        return g
                return int(c[j])
        return self.fallback(v)

    def fallback(self, v):
        if v.goal is not None and not v.arrived:
            return v.goal
        return self.unseen(v)


class V2(Nearest):
    """D2: brain v2's targeting (seconds of the way + 0.25 s for a turn - 0.25 s for each other mob within 120 px, at most
    three; another must be 0.5 s better), and with nothing known its idle walk: to where the map spawns densest"""
    crowd, turn, margin = True, .25, .5

    def fallback(self, v):
        n = v.w.nf
        z = v.w.WP.sum(1) - (self.bad > 0) * 99 - .02 * v.w.D[v.cell, :n]
        return int(np.argmax(z))


class Nodes(Policy):
    """D3 (PLAN-utility B3 / B6): a place (a floor, a long one in pieces of 700 px) is worth the EXP known there + lam x
    what is expected to have come back by the arrival (measurement B's refill instead of "due" points); value = gain -
    rho x (the way + the clear time); `ahead` 1: the place alone, 2: + the best next one's"""

    WAIT, LEAST = 7.09, .25             # B6's wait: one round; an option must promise at least this many mobs

    def init(self, lam=1., ahead=2, rho=None, margin=.35):
        self.lam, self.ahead, self.rho0, self.margin = lam, ahead, rho, margin
        self.cur = None

    def rho(self, v):
        return self.rho0 if self.rho0 else v.rate

    def known(self, v):
        g = np.zeros(len(self.segs))
        if len(v.mx):
            M = (v.mx[None] >= self.slo[:, None] - 60) & (v.mx[None] <= self.shi[:, None] + 60) & (np.abs(v.my[None] - self.sy[:, None]) < 45)
            M = M / np.maximum(M.sum(0), 1)
            g = M @ (self.weight(v) * E[v.mk])
        return g

    def tables(self, v):
        tau = self.PM @ np.maximum(v.t - v.lt, 0) / np.maximum(self.PM.sum(1), 1)
        return self.known(v), tau

    def back(self, tau):
        return self.lam * self.dinf * (1 - np.exp(-tau / self.Tr)) * self.spts

    def goal_in(self, v, k):
        """the cell to go to for place k: the nearest one that shoots a known mob of it, else its middle"""
        if len(v.mx):
            q = (v.mx >= self.slo[k] - 60) & (v.mx <= self.shi[k] + 60) & (np.abs(v.my - self.sy[k]) < 45)
            if q.any():
                T, c = self.reach(v)
                T = np.where(q, T, np.inf)
                j = int(np.argmin(T))
                if np.isfinite(T[j]):
                    return int(c[j])
        return int(self.scell[k])

    def values(self, v):
        K, tau = self.tables(v)
        rho = self.rho(v)
        d1 = v.w.D[v.cell, self.scell].astype(float)
        here = (np.abs(self.sy - v.y) < 15) & (self.slo <= v.x) & (self.shi >= v.x)
        d1 = np.where(here & (K > 0), 0, np.where(here, self.WAIT, d1))
        ek = 28. if self.W.C < 20 else 42.
        g1 = K + self.back(tau + d1)
        c1 = g1 / ek * self.tk
        V = g1 - rho * (d1 + c1)
        V[(g1 < self.LEAST * ek) & ~here] = -1e6
        if self.ahead >= 2:
            t = (d1 + c1)[:, None] + self.SD
            g2 = K[None] + self.back(tau[None] + t)
            V2_ = g2 - rho * (self.SD + g2 / ek * self.tk)
            np.fill_diagonal(V2_, -np.inf)
            V2_[g2 < self.LEAST * ek] = -1e5
            V = V + V2_.max(1)
        return V

    def choose(self, v):
        self.use(v.w)
        V = self.values(v)
        k = int(np.argmax(V))
        if self.cur is not None and self.cur < len(V) and V[k] - V[self.cur] < self.margin * self.rho(v) and not v.arrived:
            k = self.cur
        self.cur = k
        if V[k] < -9e4:
            return self.unseen(v)
        return self.goal_in(v, k)


class Beam(Nodes):
    """D5: the same worth, looked ahead over whole routes with the respawn belief: a beam search over `depth` places
    (`width` routes kept), the route with the best EXP less rho x seconds"""

    def init(self, lam=1., depth=5, width=16, margin=.35, rho=None):
        super().init(lam=lam, margin=margin, rho=rho)
        self.depth, self.width = depth, width

    def values(self, v):
        K, tau = self.tables(v)
        rho = self.rho(v)
        n = len(self.segs)
        ek = 28. if self.W.C < 20 else 42.
        d1 = v.w.D[v.cell, self.scell].astype(float)
        here = (np.abs(self.sy - v.y) < 15) & (self.slo <= v.x) & (self.shi >= v.x)
        d1 = np.where(here & (K > 0), 0, np.where(here, self.WAIT, d1))
        g = K + self.back(tau + d1)
        t = d1 + g / ek * self.tk
        score = g - rho * t
        score[(g < self.LEAST * ek) & ~here] = -1e6
        best = score.copy()                                     # by first place: the best route starting there
        first, last = np.arange(n), np.arange(n)
        seen = np.eye(n, dtype=bool)
        for _ in range(self.depth - 1):
            if len(first) > self.width:
                q = np.argpartition(-score, self.width)[:self.width]
                first, last, seen, score, t = first[q], last[q], seen[q], score[q], t[q]
            sd = self.SD[last]
            ta = t[:, None] + sd
            g = np.where(seen, 0, K * np.exp(-self.h * ta) + self.back(tau + ta))
            dt = sd + g / ek * self.tk
            z = score[:, None] + g - rho * dt
            z[seen] = -np.inf
            z[(g < self.LEAST * ek) & ~seen] -= 1e4
            m = min(self.width, z.size)
            q = np.argpartition(-z.ravel(), m - 1)[:m]
            b, j = np.unravel_index(q, z.shape)
            q = np.isfinite(z[b, j])
            b, j = b[q], j[q]
            if not len(b):
                break
            score, t = z[b, j], t[b] + dt[b, j]
            first, last = first[b], j
            seen = seen[b].copy()
            seen[np.arange(len(b)), j] = True
            np.maximum.at(best, first, score)
        return best


class Circuit(Policy):
    """D4: a fixed tour over the `share` of the places with the most spawn points a second of way, walked round and round;
    at each place whatever can be shot is shot first"""

    def init(self, share=1.):
        n = len(self.segs)
        k = max(2, int(round(n * share)))
        rng = np.random.default_rng(1)
        D = self.SD.astype(float)
        if k < n:
            # grow a compact group from each place, keep the best points / tour seconds
            best = None
            for s in range(n):
                g = [s]
                while len(g) < k:
                    r = [(self.spts[j] / (min(D[i, j] + D[j, i] for i in g) + 1), j) for j in range(n) if j not in g]
                    g.append(max(r)[1])
                o, c = self.tour(g, D, rng, 200)
                z = self.spts[g].sum() / (c + self.tk * .25 * self.PM[g].sum())
                if best is None or z > best[0]:
                    best = (z, g)
            g = best[1]
        else:
            g = list(range(n))
        self.order, self.cost = self.tour(g, D, rng, 3000)
        self.k = None

    @staticmethod
    def tour(g, D, rng, it):
        def cost(o):
            return float(D[o, np.roll(o, -1)].sum())
        best = None
        for s in range(3):
            o = [g[s % len(g)]]
            r = set(g) - {o[0]}
            while r:
                j = min(r, key=lambda j: D[o[-1], j])
                o.append(j); r.discard(j)
            o = np.array(o); c = cost(o)
            for _ in range(it):
                i, j = sorted(rng.integers(len(o), size=2))
                if rng.random() < .5:
                    z = np.concatenate([o[:i], o[i:j + 1][::-1], o[j + 1:]])
                else:
                    z = np.delete(o, i); z = np.insert(z, min(j, len(z)), o[i])
                q = cost(z)
                if q < c:
                    o, c = z, q
            if best is None or c < best[1]:
                best = (o, c)
        return best

    def choose(self, v):
        self.use(v.w)
        if self.k is None:
            self.k = int(np.argmin(v.w.D[v.cell, self.scell[self.order]]))
        s = self.order[self.k]
        if len(v.mx):
            M = self.win(v)
            if M[v.cell].any() and v.mage[M[v.cell]].min() < .5:
                return v.cell                                     # shoot what is here
            q = (v.mx >= self.slo[s] - 60) & (v.mx <= self.shi[s] + 60) & (np.abs(v.my - self.sy[s]) < 45)
            if q.any():
                T, c = self.reach(v)
                T = np.where(q, T, np.inf)
                j = int(np.argmin(T))
                if np.isfinite(T[j]):
                    return int(c[j])
        if v.cell == self.scell[s] or v.w.D[v.cell, self.scell[s]] < .15 or (len(v.mx) == 0 and v.t - (self.PM[s] @ v.lt) / max(1, self.PM[s].sum()) < .5):
            self.k = (self.k + 1) % len(self.order)
            s = self.order[self.k]
        return int(self.scell[s])


# ------------------------------------------------------------------ bodies and surroundings from the measured tables
_B = None


def tables():
    global _B
    if _B is None:
        _B = (json.loads((OUT / "body.json").read_text(encoding="utf-8")), json.loads((OUT / "others.json").read_text(encoding="utf-8")))
    return _B


def body_of(part, **kw):
    b = tables()[0][part]
    s, sp = b["class_s"], b["speed"]
    w = [(s[k], sp[k]) for k in ("runup", "pass", "approach", "search") if k in sp]
    walk = sum(a * c for a, c in w) / sum(a for a, _ in w)
    sw = sorted((float(k), n) for k, n in b["swing"].items())
    d = {k: z["surv"] for k, z in b["delay"].items()}
    r = dict(delay=d, gap=b["key_gap"][3], swing=sw[0][0], swing_slow=sw[-1][0], kill=b["kill"], walk=min(walk, 1.), cyc_v=min(1., b["cycle_net_v"][1]),
             loot_s=b["loot_s"], loot_v=sp["loot"], tax=b["tax"], leave=b["leave"]["mean"], up=sw[0][1] / sum(n for _, n in sw))
    r.update(kw)
    return Body(**r)


def limits_off(b):
    """no human limits: no delay, no gap, full speed, no failed moves (tax: the knocks and the buffs stay)"""
    from dataclasses import replace
    return replace(b, delay=None, gap=.02, walk=1., cyc_v=1., leave=0., over=0., think=.1, tax=.6 * b.tax, loot_v=1.)


def env_of(part, **kw):
    o = tables()[1][part]
    r = dict(h_in=o["h_in"], h_out=o["h_out"], offy=(o["offy"] or [0, 480, 0])[1], ui=tuple(tuple(u) for u in o["ui"]), rate=17.9 if part[0] == "M" else 10.8)
    r.update(kw)
    return Env(**r)


class Stand(Policy):
    """platform mode's wait: `inner` while something is known that the marked set can shoot; else to the marked cell that
    overlooks the most spawn points of the set, and stay there"""

    def init(self, inner=None):
        self.inner = inner.make(self.W0, self.body, self.env, self.rng, self.area)
        w = self.W0.WP[:, [i for i in range(self.W0.np) if self.W0.rep[int(self.W0.pn[i])] in self.area]].sum(1)
        self.post = int(np.argmax(np.where(self.ok, w, -1)))

    def choose(self, v):
        self.use(v.w)
        if len(v.mx) and np.isfinite(self.reach(v)[0]).any():
            return self.inner.choose(v)
        return self.post


class Leave(Policy):
    """platform mode's other answer: with nothing known on the marked set for `after` s, roam (the same policy with no
    fence) until `away` s have gone by, then come back"""

    def init(self, inner=None, after=2., away=15.):
        a = (self.body, self.env, self.rng)
        self.home, self.out = inner.make(self.W0, *a, self.area), inner.make(self.W0, *a, None)
        self.after, self.away = after, away
        self.empty, self.until = None, -1e9

    def choose(self, v):
        self.use(v.w)
        if v.t < self.until:
            return self.out.choose(v)
        if len(v.mx) and np.isfinite(self.reach(v)[0]).any():
            self.empty = None
        elif self.empty is None:
            self.empty = v.t
        elif v.t - self.empty > self.after:
            self.empty, self.until = None, v.t + self.away
            return self.out.choose(v)
        return self.home.choose(v)
