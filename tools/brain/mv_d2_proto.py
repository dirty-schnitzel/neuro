"""Movement plan, measurement D2, second part: three changes of the where-to-go rule tried in the simulator (mv_d2_sim.py), one
set of numbers on every map. Structure only: no EXP is reported.

    python tools/brain/mv_d2_proto.py worlds [seeds]     every policy on the five worlds -> OUT/proto.json (12 seeds without)
    python tools/brain/mv_d2_proto.py blows [seeds]      the rule with and without "finish the mob begun", Line 1 at 1-4 casts a kill
                                                         and the Swamp -> OUT/proto_blows.json

WORLDS  L1 Line 1 alone, 1.15 casts a kill; AT Ant Tunnel IV alone, 1.43; ATM the same with M1's other players; MS The Murky
Swamp II alone, Jr. Necki 1 cast and Ligator 3 (K3), its floors 17 + 60, 47 + 83, 96 + 100 each counted as one (mv_a2_lib's
seams); MSup the same runs without the ground floor (17 + 60).

POLICIES (all: delta 2.5, keep 0.05, the body's own seconds a cast, the kind's own casts a kill)
  rule      the draft: lam 1 on the mobs expected out of sight. ORACLE: it is handed the hazard of the other players
  ratio     prototype A (a). The weight = found / expected at the places that came back into view, both summed with a memory of
            150 s, from 2 mobs / 2 mobs (1.0) at the start, held in 0..5. It multiplies EVERYTHING out of sight (remembered mobs and
            believed ones). The hazard is not handed to it: 0.003 a second everywhere
  ratio+h   the same, with the hazard handed over as to `rule`: the ratio alone, on the believed mobs only (found less remembered)
  places    prototype A (b), no respawn model. A place's mobs after `a` seconds away = held x e^(-a/T) + m x (1 - e^(-a/T)); held =
            what it held when last seen; m = the place's own mean of what was found (weights (1 - e^(-a/T))^2, memory 300 s) from the
            capacity shared by its spawn points with the weight of one visit; T = the best of 3, 6, 12, 25, 50, 100, 200 s by the
            run's own squared errors (memory 300 s)
  a PLACE = mv_c_sim's segments (a floor with spawn points, in pieces of 700 px at most). It is GONE when none of its points was on
  screen for 2 s, BACK when 90 % of them are: then expected (as it stood when the first came into view) and found are counted
  finish    prototype B (a): `rule`, but a mob we have hit that can be shot from where we stand is never left (goal = here)
  places+finish, ratio+finish, user|rule+finish   both
  user      prototype B (b): R2's fit. A floor's utility in seconds = - the way to its nearest cell + 1.46 (a live mob in view can be
            shot from it) + 0.40 log2(their number); the best floor; a new one must be 0.2 s better. Candidates: the floors with spawn
            points. MINE, not R2's (its fit is of the floor gone to, when the floor is left): the floor we are on takes part
            with the way 0 while a live mob in view can be shot from it, else it is out
  user+b    + 0.07 x the mobs believed there out of sight
  user seen MINE: user+b without the floors all of whose spawn points are on screen with no mob in view (known to be empty);
            seen draw the same, drawn
  known|rule MINE: `rule`, but while any live mob is in view the mobs expected out of sight count nothing
  user|rule MINE: R2's utility among the floors with a live mob in view; with none in view on any floor, `rule`.  user|rule draw
  user draw one drawn by exp(utility) when nothing can be shot from where we are; held until we arrive
  nearest, b3   as in mv_d2_run.py
"""
import json
import sys
import time
from multiprocessing import Pool

import mv_d2_run as R
import numpy as np

import mv_c_policies as Q
from mv_c_sim import DOWN, REACH, UP, World
from mv_d2_sim import OUT, Body2, raised, run2, structure

SEAMS = {"MS": {60: 17, 83: 47, 100: 96}}
KINDS = ((18, 1.), (29, 3.))
H0 = .003


def begun(v):
    """a mob we have hit, seen now, that can be shot from where we stand"""
    return len(v.mx) and bool(((v.mhp < 1) & (v.mage < .35) & (np.abs(v.mx - v.x) <= REACH) & (v.my - v.y >= UP) & (v.my - v.y <= DOWN)).any())


class Tuned(Q.UserLike):
    """the draft rule, the seconds to clear by the kind's casts; `more` / `unseen` are what the prototypes replace"""
    finish = False

    def init(self, delta=2.5, lam=1., keep=.05, finish=False, first=False):
        self.first = first
        super().init(delta=delta, lam=lam, theta=0., keep=keep)
        self.tk = self.body.gap + self.body.swing + .35           # one cast
        self.kc = np.full(60, float(self.body.k))
        for a, b in self.body.kinds:
            self.kc[a] = b
        self.finish = finish
        self.pkc = self.kc[self.W.pk]
        self.rec = []

    def unseen(self, v):
        """mobs believed on each spawn point now, and the weight of each known mob"""
        return self.lam * self.exp_points(v) / self.ek, self.weight(v)

    def note(self, v):
        pass

    def choose(self, v):
        self.use(v.w)
        self.note(v)
        W, n = v.w, v.w.nf
        if self.finish and begun(v):
            return v.cell
        e, w = self.unseen(v)
        if self.first and len(v.mx) and (v.mage < .35).any():
            e = np.zeros_like(e)
        val, cnt = W.WP @ (e * self.ek), W.WP @ (e * self.pkc)
        if len(v.mx):
            M = self.win(v)
            val = val + M @ (w * Q.E[v.mk])
            cnt = cnt + M @ (w * self.kc[v.mk])
        d = W.D[v.cell, :n] + self.bad
        s = val / (d + self.delta + self.tk * cnt)
        q, g = int(s.argmax()), v.goal
        return g if g is not None and g < n and s[g] * (1 + self.keep) >= s[q] else q


class Places(Tuned):
    """what both prototypes of A need: which places are gone, which came back, and what was found there"""
    def init(self, **kw):
        super().init(**kw)
        S = self.W.S
        self.pts = [s["pts"] for s in S]
        self.sy2 = np.array([self.W.cy[s["cell"]] for s in S])
        self.S0, self.S1 = np.array([s["lo"] for s in S]), np.array([s["hi"] for s in S])
        self.sn = np.array([s["node"] for s in S])
        self.gone, self.pend = np.ones(len(S), bool), [None] * len(S)
        self.t0, self.held = np.full(len(S), -1e9), np.zeros(len(S))
        self.tp = None
        self.old, self.pairs = None, []

    def at(self, v, k, fresh, old=None):
        mx, my, mage = old[1:] if old else (v.mx, v.my, v.mage)
        if not len(mx):
            return 0., np.zeros(0, bool)
        lo, hi = self.W.cx[self.W.c0[self.sn[k]]], self.W.cx[self.W.c0[self.sn[k]] + self.W.cnt[self.sn[k]] - 1]
        a = self.S0[k] - (60 if self.S0[k] <= lo + 1 else 0)
        b = self.S1[k] + (60 if self.S1[k] >= hi - 1 else 0)
        z = (mx >= a) & (mx < b) & (np.abs(my - self.sy2[k]) < 60) & ((mage < .35) if fresh else (mage >= .35))
        return float(z.sum()), z

    def note(self, v):
        dt = 0. if self.tp is None else v.t - self.tp
        self.tp = v.t
        self.fade(dt)
        old, self.old = self.old, (v.lt.copy(), v.mx, v.my, v.mage)   # what we knew one look ago: before a place came into view
        for k, p in enumerate(self.pts):
            tau = v.t - v.lt[p]
            on = float((tau < .35).mean())
            if self.gone[k]:
                if on > 0:
                    self.gone[k] = False
                    self.pend[k] = (v.t, self.expect(v, k, v.t - old[0][p], old, dt) if old else (0., 0.))
            if self.pend[k] is not None:
                if on >= .9:
                    f = self.at(v, k, True)[0]
                    if v.t > -200 and self.t0[k] > -1e8:
                        self.learn(v, k, self.pend[k][1], f)
                        if v.t > 0:
                            self.pairs.append((*self.pend[k][1], f))
                    self.pend[k] = None
                elif v.t - self.pend[k][0] > 5:
                    self.pend[k] = None
            if on >= .5:
                self.t0[k], self.held[k] = v.t, self.at(v, k, True)[0]
            if not self.gone[k] and tau.min() > 2:
                self.gone[k], self.pend[k] = True, None

    def fade(self, dt):
        pass


class Ratio(Places):
    def init(self, oracle=False, mem=150., **kw):
        super().init(**kw)
        self.oracle, self.mem = oracle, mem
        self.f = self.e = 0.
        self.wt = 1.
        if not oracle:
            env = Q.env_of("REF", h_in=H0, h_out=H0)
            self.dinf, self.Tr = Q.belief(self.W0, env)
            self.h = H0

    def fade(self, dt):
        z = np.exp(-dt / self.mem)
        self.f, self.e = self.f * z, self.e * z
        self.wt = float(np.clip((2 + self.f) / (2 + self.e), 0, 5))
        if self.tp > 0:
            self.rec.append(self.wt)

    def expect(self, v, k, tau, old, dt):
        b = float((self.dinf * (1 - np.exp(-np.minimum(tau, 1e4) / self.Tr))).sum())
        n, z = self.at(v, k, False, old)
        return b, float(np.exp(-self.h * (old[3][z] + dt)).sum()) if n else 0.

    def learn(self, v, k, e, f):
        b, r = e
        if self.oracle:
            self.f, self.e = max(0., self.f + f - r), self.e + b
        else:
            self.f, self.e = self.f + f, self.e + b + r

    def unseen(self, v):
        e, w = self.exp_points(v) / self.ek, self.weight(v)
        return self.wt * e, w if self.oracle else np.where(v.mage < .35, 1., self.wt * w)


class Own(Places):
    TT = np.array([3., 6., 12., 25., 50., 100., 200.])

    def init(self, mem=300., **kw):
        super().init(**kw)
        self.mem = mem
        share = np.array([len(p) for p in self.pts], float)
        self.prior = (self.env.C or self.W0.C) * share / share.sum()
        n, m = len(self.pts), len(self.TT)
        self.A, self.B, self.err, self.seen = np.zeros((n, m)), np.zeros((n, m)), np.zeros(m), 0.
        self.T = 3

    def fade(self, dt):
        z = np.exp(-dt / self.mem)
        for a in (self.A, self.B, self.err):
            a *= z
        if self.tp > 0:
            self.rec.append((self.TT[self.T], float(self.means()[:, self.T].sum())))

    def means(self):
        return (self.prior[:, None] + self.A) / (1 + self.B)

    def pred(self, k, a, held):
        g = 1 - np.exp(-a / self.TT)
        return held * (1 - g) + self.means()[k] * g, g

    def expect(self, v, k, tau, old, dt):
        return max(0., v.t - self.t0[k]), self.held[k]

    def learn(self, v, k, e, f):
        a, held = e
        p, g = self.pred(k, a, held)
        self.err += (p - f) ** 2
        self.seen += 1
        if self.seen >= 10:
            self.T = int(np.argmin(self.err))
        self.A[k] += g * (f - held * (1 - g))
        self.B[k] += g ** 2

    def unseen(self, v):
        e = np.zeros(self.W.np)
        M = np.maximum(self.means()[:, self.T], 0)
        for k, p in enumerate(self.pts):
            off = v.t - v.lt[p] >= .35
            if off.any():
                g = 1 - np.exp(-max(0., v.t - self.t0[k]) / self.TT[self.T])
                e[p[off]] = (self.held[k] * (1 - g) + M[k] * g) / len(p)
        return e, (v.mage < .35).astype(float)               # what it held stands in the place's own number


class User(Q.Policy):
    def init(self, believed=0., draw=False, seen=False, other=None, finish=False):
        self.finish = finish
        self.b, self.draw, self.skip = believed, draw, seen
        self.other = other and other.make(self.W0, self.body, self.env, self.rng, self.area)
        W = self.W0
        self.fl = np.array([W.rep[int(q)] for q in W.cn[:W.nf]])
        self.F = sorted({W.rep[int(n)] for n in W.pn if self.area is None or W.rep[int(n)] in self.area})
        self.IN = np.array([self.fl == f for f in self.F])
        self.own = [np.array([W.rep[int(q)] == f for q in W.pn]) for f in self.F]
        self.tgt, self.tcell = None, None
        env = Q.env_of("REF", h_in=H0, h_out=H0)
        self.dinf, self.Tr = Q.belief(W, env)

    def choose(self, v):
        self.use(v.w)
        W, n = v.w, v.w.nf
        z = v.mage < .35
        if self.finish and begun(v):
            return v.cell
        cnt = self.win(v)[:, z].sum(1) if z.any() else np.zeros(n, int)
        d = W.D[v.cell, :n].astype(float)
        home = self.fl[v.cell]
        num = np.where(self.IN, cnt[None], 0).max(1)
        way = np.where(self.IN, d[None], np.inf).min(1)
        U = -way + 1.46 * (num > 0) + .4 * np.log2(np.maximum(num, 1))
        if self.b:
            U = U + self.b * np.where(self.IN, (W.WP @ (self.exp_points(v) / self.ek))[None], 0).max(1)
        h = np.array([f == home for f in self.F])
        if self.other:
            if not (num > 0).any():
                self.tgt = None
                return self.other.choose(v)
            U[num == 0] = -np.inf
        U[h & (num == 0)] = -np.inf
        if self.skip:                                        # all of its points on screen and no mob: known to be empty
            U[np.array([v.t - v.lt[o].min() < .35 for o in self.own]) & (num == 0)] = -np.inf
        if not np.isfinite(U).any():
            return self.unseen(v)
        if self.draw:
            if cnt[v.cell]:
                self.tgt = None
                return v.cell
            keep = self.tgt is not None and home != self.F[self.tgt] and np.isfinite(U[self.tgt])
            U[h] = -np.inf
            if not np.isfinite(U).any():
                return self.unseen(v)
            k = self.tgt if keep else int(np.argmax(U + self.rng.gumbel(size=len(U))))
        else:
            k = int(np.argmax(U))
            if self.tgt is not None and np.isfinite(U[self.tgt]) and U[self.tgt] + .2 >= U[k]:
                k = self.tgt
        self.tgt = k
        c = np.nonzero(self.IN[k] & (cnt > 0))[0]
        if not len(c):
            c = np.nonzero(self.IN[k])[0]
        return int(c[np.argmin(d[c])])


class B3K(R.B3):
    def init(self, **kw):
        super().init(**kw)
        k = dict(self.body.kinds)
        if k:
            self.tk = (self.body.gap + self.body.swing + .35) * float(np.mean([k[int(a)] for a in self.W0.pk]))


POL = {"rule": (Tuned, {}), "ratio": (Ratio, {}), "ratio+h": (Ratio, dict(oracle=True)), "places": (Own, {}), "finish": (Tuned, dict(finish=True)),
       "ratio+finish": (Ratio, dict(finish=True)), "places+finish": (Own, dict(finish=True)), "user": (User, {}), "user+b": (User, dict(believed=.07)), "user draw": (User, dict(draw=True)), "user seen": (User, dict(believed=.07, seen=True)), "seen draw": (User, dict(believed=.07, seen=True, draw=True)),
       "user|rule": (User, dict(other=Tuned.bind())), "user|rule+finish": (User, dict(other=Tuned.bind(), finish=True)), "known|rule": (Tuned, dict(first=True)), "user|rule draw": (User, dict(other=Tuned.bind(), draw=True)), "nearest": (R.Near, {}), "b3": (B3K, dict(ahead=1, lam=1., margin=.2))}
WORLDS = {"L1": ("L1", 1.15, {}, ()), "AT": ("AT", 1.43, {}, ()), "ATM": ("AT", 1.43, R.M1, ()), "MS": ("MS", 1., {}, KINDS)}


def one(a):
    key, (mp, k, ek, kinds), pol, secs, seed = a
    W = World.get(R.MAPS[mp], "haste")
    for x, y in SEAMS.get(mp, {}).items():
        for i, r in W.rep.items():
            if r == x:
                W.rep[i] = y
    b = Q.body_of("REF", up=1., loot_p=0., loot_s=0., kill=1.)
    body = Body2(**{**b.__dict__, "k": k, "kinds": kinds})
    env = Q.env_of("REF", **{**dict(h_in=R.H[mp], h_out=R.H[mp], rate=10.8, warm=300.), **ek})
    c, kw = POL[pol]
    keep = []

    class P(c):
        def init(self, **q):
            super().init(**q)
            keep.append(self)
    log, ex, _ = run2(W, body, env, P.bind(**kw), secs, seed=seed)
    out = [(key, {**structure(log), **ex})]
    p = keep[0]
    if getattr(p, "rec", None):
        z = np.array(p.rec, float)
        if z.ndim == 1:
            out[0][1].update(weight=float(z.mean()), weight_lo=float(np.percentile(z, 10)), weight_hi=float(np.percentile(z, 90)))
        else:
            out[0][1].update(T_s=float(np.median(z[:, 0])), sum_m=float(z[:, 1].mean()))
    if getattr(p, "pairs", None):
        z = np.array(p.pairs)
        out[0][1].update(n_back=float(len(z)), found=float(z[:, 2].mean()), believed=float(z[:, 0].mean()), remembered=float(z[:, 1].mean()))
    if mp == "MS":
        u = raised(log, 17)
        out[0][1].update({q: u[q] for q in ("ground_time", "ground_kills", "low_exp_kills")})
        out.append((key.replace("MS", "MSup", 1), {**u, **ex}))
    return out


SHOW = R.SHOW + ("n_back", "found", "believed", "remembered", "ground_time", "ground_kills", "low_exp_kills", "weight", "weight_lo", "weight_hi", "T_s", "sum_m")


def go(name, J):
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(-1, 0x40)        # idle priority: other sessions compute here
    t, D = time.time(), {}
    with Pool(4) as pool:
        for z in pool.imap_unordered(one, J, chunksize=2):
            for k, r in z:
                D.setdefault(k, []).append(r)
    out = {k: {m: dict(mean=float(np.mean([r[m] for r in v])), sd=float(np.std([r[m] for r in v])), n=len(v)) for m in SHOW if m in v[0]} for k, v in sorted(D.items())}
    (OUT / name).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("s", round(time.time() - t))


if __name__ == "__main__":
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    if sys.argv[1] == "worlds":
        go("proto.json", [(f"{w} | {p}", a, p, 3600, s) for w, a in WORLDS.items() for p in POL if "seen" not in p and p != "places+finish" for s in range(n)])
    elif sys.argv[1] == "blows":
        go("proto_blows.json", [(f"L1 {k} | {p}", ("L1", float(k), {}, ()), p, 3600, s) for k in (1, 2, 3, 4) for p in ("rule", "finish", "user|rule", "user|rule+finish") for s in range(n)])
