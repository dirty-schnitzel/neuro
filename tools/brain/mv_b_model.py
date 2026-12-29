"""Movement plan, measurement B: THE RESPAWN MODEL as a simulation of one map, its error against the footage, and the
supply it implies.

The rule (measured by mv_b_rounds.py / mv_b_points.py / mv_b_alive.py): every 7.09 s the map is filled back up to its
capacity C (mv_b_capacity.py): C - alive new mobs on points drawn at random among the FREE ones; a point is free when no
live mob of ITS OWN kind stands within 100 px (no cooldown after a death; its own earlier mob may still live elsewhere).
Mobs walk on their platform (legs of ~LEG s left / right / standing at their kind's seen speed) and do not leave it.

    python tools/brain/mv_b_model.py check      the recorded camera and our place are played back over the simulated map;
                                                mobs die at the capture's own rates (a mob-second near us / else in view)
                                                and at one off-view rate, fitted on the FIT capture only -> births, kills
                                                a minute in view, mobs in view, mobs met by time away: against the footage
    python tools/brain/mv_b_model.py supply     the largest kills / EXP an hour, one player's share, a player who camps
    python tools/brain/mv_b_model.py refill     per platform: the mobs there t seconds after it was emptied
    -> OUT/model_*.json
"""
import json
import sys
from collections import defaultdict

import numpy as np

from mv_b_alive import BINS, census
from mv_b_capacity import A, forms
from mv_b_data import OUT, load
from mv_b_rounds import on_screen, table, ui_of

P, LEG, STAND, DT = 7.09, 1.3, .25, .5
SPEED = {14: 139., 19: 112., 21: 112.}
EXP = {14: 28, 19: 41, 21: 45}


class Map:
    def __init__(self, mid):
        from pathlib import Path
        from neuro.track.graph import Graph
        g = Graph.for_map(mid, Path(__file__).resolve().parents[2] / "assets" / "mcw", edges=False)
        m = json.loads((A / str(mid) / "map.json").read_text(encoding="utf-8"))
        self.C = forms(m)["footholds, no walls"][0]
        self.x, self.y = np.array(g.spawn_x, float), np.array(g.spawn_y, float)
        self.kind, self.node = np.array(g.spawn_kind, int), np.array(g.spawn_node, int)
        self.lo, self.hi = {}, {}
        for n in set(self.node.tolist()):
            xs = g.outline(n)[0]
            self.lo[n], self.hi[n] = float(min(xs)) + 15, float(max(xs)) - 15
        self.n = len(self.x)


class Sim:
    def __init__(self, m, rng, C=None, fill=True):
        self.m, self.rng, self.C = m, rng, C or m.C
        self.x, self.y, self.k, self.nd, self.v, self.lo, self.hi, self.p = (np.zeros(0) for _ in range(8))
        if fill:
            self.round()

    def free(self):
        m = self.m
        if not len(self.x):
            return np.ones(m.n, bool)
        d = np.hypot(m.x[:, None] - self.x[None], m.y[:, None] - self.y[None])
        return ~((d < 100) & (m.kind[:, None] == self.k[None])).any(1)

    def round(self):
        m, K = self.m, self.C - len(self.x)
        f = np.nonzero(self.free())[0]
        new = self.rng.choice(f, min(K, len(f)), replace=False) if K > 0 and len(f) else np.zeros(0, int)
        nd = m.node[new]
        add = dict(x=m.x[new], y=m.y[new], k=m.kind[new], nd=nd, v=np.zeros(len(new)), p=new,
                   lo=np.array([m.lo[n] for n in nd]), hi=np.array([m.hi[n] for n in nd]))
        for a, b in add.items():
            setattr(self, a, np.r_[getattr(self, a), b])
        self._turn(np.arange(len(self.x) - len(new), len(self.x)))
        return new

    def _turn(self, i):
        s = np.array([SPEED.get(int(k), 110.) for k in self.k[i]])
        u = self.rng.random(len(i))
        self.v[i] = np.where(u < STAND, 0, np.where(u < STAND + (1 - STAND) / 2, -s, s))

    def move(self, dt=DT):
        self._turn(np.nonzero(self.rng.random(len(self.x)) < dt / LEG)[0])
        self.x = self.x + self.v * dt
        out = (self.x < self.lo) | (self.x > self.hi)
        self.x, self.v = np.clip(self.x, self.lo, self.hi), np.where(out, -self.v, self.v)

    def kill(self, mask):
        for a in ("x", "y", "k", "nd", "v", "p", "lo", "hi"):
            setattr(self, a, getattr(self, a)[~mask])
        return int(mask.sum())


def zones(d, i, x, y, ui):
    v = on_screen(d, i, x, y, ui)
    me = d["me"][i]
    near = v & (np.abs(x - me[0]) < 400) & (np.abs(y - me[1]) < 110) if not np.isnan(me[0]) else np.zeros(len(x), bool)
    return v, near


def observed(d, rows, R, a, b):
    """Kill rates per mob-second (near us / else in view), births and deaths a minute in view, mobs in view, t in [a, b)."""
    T, ui = d["T"], ui_of(d)
    F = np.arange(0, len(T), 30)
    F = F[(T[F] >= a) & (T[F] < b)]
    fx = set(F.tolist())
    X = defaultdict(list)
    for m, (f, x, y, s, st) in d["tr"].items():
        if m in d["births"]:
            for q in np.nonzero((f % 30 == 0) & (st != 1))[0]:
                if int(f[q]) in fx:
                    X[int(f[q])].append((x[q], y[q]))
    sn = sf = 0
    for i in F:
        z = np.array(X[int(i)]).reshape(-1, 2)
        v, near = zones(d, i, z[:, 0], z[:, 1], ui)
        sn += near.sum() * .5
        sf += (v & ~near).sum() * .5
    dn = df = 0
    for q in d["deaths"]:
        if a <= q["t"] < b:
            i = max(0, int(np.searchsorted(T, q["t"])) - 6)
            v, near = zones(d, i, np.array([q["x"]]), np.array([q["y"]]), ui)
            dn += int(near[0])
            df += int(v[0] and not near[0])
    B = sum(x["spawn"] for x in rows if a <= x["t"] < b)
    mins = (b - a) / 60
    return dict(h_near=dn / sn, h_far=df / sf, births_min=B / mins, deaths_min=(dn + df) / mins,
                in_view=(sn + sf) / (.5 * len(F)), minutes=mins)


def replay(d, m, R, obs, h_out, rng, a, b, C=None):
    T, ui = d["T"], ui_of(d)
    s = Sim(m, rng, C)
    w = np.array(d["R0"])
    births = deaths = 0
    seen, off, last, away, S = 0, 0, np.full(m.n, -1.), defaultdict(list), 0
    prev = np.zeros(m.n, bool)
    from mv_b_alive import cells
    Cx = d["cells"]
    ts = np.arange(a, b, DT)
    ri = int(np.searchsorted(w, a))
    per_round = []
    for t in ts:
        i = min(int(np.searchsorted(T, t)), len(T) - 1)
        if np.isnan(d["cam"][i, 0]):
            continue
        while ri < len(w) and w[ri] <= t:
            new = s.round()
            bv = int(on_screen(d, i, m.x[new], m.y[new], ui).sum()) if len(new) else 0
            births += bv
            per_round.append(bv)
            ri += 1
        s.move()
        v, near = zones(d, i, s.x, s.y, ui)
        seen += v.sum()
        full = on_screen(d, i, Cx[0], Cx[2], ui) & on_screen(d, i, Cx[1], Cx[2], ui)
        for p in np.nonzero(full & ~prev)[0]:
            tau = t - last[p] if last[p] >= 0 else 1e8
            if tau > 2:
                c = int((v & (s.x >= Cx[0][p]) & (s.x < Cx[1][p]) & (np.abs(s.y - Cx[2][p]) < 60)).sum())
                away[int(np.searchsorted(BINS, tau, side="right") - 1)].append(c)
        last[full] = t
        prev = full
        h = np.where(near, obs["h_near"], np.where(v, obs["h_far"], h_out))
        k = rng.random(len(s.x)) < 1 - np.exp(-h * DT)
        deaths += int((k & v).sum())
        off += int((k & ~v).sum())
        s.kill(k)
    mins = (b - a) / 60
    return dict(births_min=births / mins, deaths_min=deaths / mins, in_view=seen / len(ts), off_min=off / mins,
                away={k: float(np.mean(z)) for k, z in away.items()}, per_round=per_round)


def prep(name):
    from mv_b_alive import cells
    d, R, view, rows = table(name)
    d["R0"] = R
    c = np.array(cells(d))
    lo, hi = d["pts"], d["pts"]
    d["cells"] = (np.maximum(c[:, 0], min(p["x"] for p in lo) - 100), np.minimum(c[:, 1], max(p["x"] for p in hi) + 100), c[:, 2])
    return d, R, rows


def mean(runs, k):
    return float(np.mean([r[k] for r in runs])), float(np.std([r[k] for r in runs]))


def check():
    out = {}
    H = np.array([.0, .002, .004, .006, .009, .013, .018, .025, .035, .05, .07, .1])
    D = {n: prep(n) for n in ("REF", "R2", "M1", "M2")}
    ends = {n: float(D[n][0]["T"][-1]) for n in D}
    half = ends["REF"] / 2
    plan = [("Line 1", ("REF", 0, half), [("REF", half, ends["REF"]), ("R2", 0, ends["R2"])]),
            ("Ant Tunnel IV", ("M1", 0, ends["M1"]), [("M2", 0, ends["M2"])]),
            ("Ant Tunnel IV, the other way", ("M2", 0, ends["M2"]), [("M1", 0, ends["M1"])])]
    for title, fit, tests in plan:
        d, R, rows = D[fit[0]]
        m = Map(d["map"])
        obs = observed(d, rows, R, *fit[1:])
        best = None
        for h in H:
            q = [replay(d, m, R, obs, h, np.random.default_rng(s), *fit[1:]) for s in range(4)]
            e = abs(mean(q, "births_min")[0] - obs["births_min"])
            if best is None or e < best[0]:
                best = (e, float(h), mean(q, "births_min")[0])
        print(f"== {title}: C {m.C} (the formula); fit on {fit[0]} {fit[1]:.0f}-{fit[2]:.0f} s: off-view deaths {best[1]} per mob-second; births {best[2]:.2f} against {obs['births_min']:.2f} a minute")
        out[title] = dict(C=m.C, fit=fit, h_out=best[1], tests=[])
        for nm, a, b in [fit] + tests:
            d, R, rows = D[nm]
            o = observed(d, rows, R, a, b)
            q = [replay(d, m, R, o, best[1], np.random.default_rng(100 + s), a, b) for s in range(8)]
            res = {k: dict(seen=round(o[k], 2), model=[round(z, 2) for z in mean(q, k)], error=round(mean(q, k)[0] / o[k] - 1, 3))
                   for k in ("births_min", "deaths_min", "in_view")}
            pr = np.concatenate([z["per_round"] for z in q])
            sb = defaultdict(int)
            for x in rows:
                if a <= x["t"] < b:
                    sb[x["r"]] += x["spawn"]
            hs = np.bincount([sb.get(r, 0) for r in range(len(R)) if a <= R[r] < b], minlength=9)[:9]
            hm = np.bincount(np.minimum(pr, 8), minlength=9)[:9] / 8
            den = census(d)[0]
            aw = {f"{BINS[k]}-{BINS[k + 1]:.0f}": (round(den[k][0], 2), den[k][1], round(float(np.mean([z["away"][k] for z in q if k in z["away"]] or [np.nan])), 2)) for k in den}
            print(f"  {'fit ' if (nm, a, b) == fit else 'TEST'} {nm} {a:.0f}-{b:.0f}: kill rates {o['h_near']:.3f} / {o['h_far']:.3f} a mob-second;", res)
            print(f"       births a round 0..8 seen {hs.tolist()} model {hm.round(0).astype(int).tolist()}; off-view deaths a minute {mean(q, 'off_min')[0]:.1f}")
            print("       mobs on a stretch when it comes back, by seconds away (seen, n, model):", aw)
            out[title]["tests"].append(dict(cap=nm, a=a, b=b, rates=o, res=res, births_round=[hs.tolist(), hm.tolist()], away=aw))
    # what a wrong capacity would do on the fit part
    for nm, t1 in (("REF", half), ("M1", ends["M1"])):
        d, R, rows = D[nm]
        m, o = Map(d["map"]), observed(*(D[nm][0], D[nm][2], D[nm][1]), 0, t1)
        for C in ([10, 13, 16, 20, 25, 30, 48] if nm == "REF" else [20, 26, 33, 40, 48]):
            bb = None
            for h in H:
                q = [replay(d, m, R, o, h, np.random.default_rng(s), 0, t1, C) for s in range(3)]
                e = sum(abs(np.log(mean(q, k)[0] / o[k])) for k in ("births_min", "deaths_min", "in_view"))
                if bb is None or e < bb[0]:
                    bb = (e, float(h), {k: round(mean(q, k)[0] / o[k] - 1, 2) for k in ("births_min", "deaths_min", "in_view")})
            print(f"   {nm}: capacity {C}: best summed log error {bb[0]:.3f} at off-view {bb[1]}: {bb[2]}")
            out[f"C {nm} {C}"] = bb
    (OUT / "model_check.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


def supply():
    out = {}
    for mid, name in ((10003061, "Line 1"), (10005063, "Ant Tunnel IV")):
        m, rng = Map(mid), np.random.default_rng(0)
        s = Sim(m, rng, fill=False)
        n = e = 0
        for _ in range(2000):
            new = s.round()
            n += len(new)
            e += sum(EXP[int(m.kind[p])] for p in new)
            s.kill(np.ones(len(s.x), bool))
        hrs = 2000 * P / 3600
        r = dict(C=m.C, kills_h=n / hrs, exp_h=e / hrs, exp_kill=e / n)
        # one player alone who camps: everything alive within `half` px on the screen's height dies at once, nobody else
        camp = {}
        for half in (400, 683):
            best = None
            for c in np.arange(m.x.min(), m.x.max(), 100):
                for cy in (np.unique(m.y) if mid == 10005063 else [100]):
                    k = ((np.abs(m.x - c) < half) & (np.abs(m.y - cy) < (330 if mid == 10005063 else 1000))).sum()
                    if best is None or k > best[0]:
                        best = (int(k), float(c), float(cy))
            K = np.zeros(1200)
            for rep in range(40):
                s = Sim(m, np.random.default_rng(rep))
                for q in range(1200):
                    if q % 14 == 13:
                        s.round()
                    s.move()
                    K[q] += s.kill((np.abs(s.x - best[1]) < half) & (np.abs(s.y - best[2]) < (330 if mid == 10005063 else 1000))) / 40
            mk = [round(float(K[120 * a:120 * (a + 1)].sum()), 1) for a in range(10)]
            camp[half] = dict(points=best[0], x=best[1], y=best[2], kills_per_minute=mk)
        r["camp_alone"] = camp
        out[name] = r
        print(name, r)
    (OUT / "model_supply.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def refill():
    out = {}
    marks = (7, 15, 30, 60, 90, 120, 180, 300, 600)
    for mid, name, ks in ((10003061, "Line 1", (2, 4)), (10005063, "Ant Tunnel IV", (3, 8))):
        m = Map(mid)
        for k in ks:                                # map-wide kills a round, all of them elsewhere
            tab = {}
            for n in sorted(set(m.node.tolist()), key=lambda z: -np.sum(m.node == z)):
                Z = np.zeros((60, len(marks)))
                for rep in range(60):
                    rng = np.random.default_rng(rep)
                    s = Sim(m, rng)
                    off = rng.random() * P
                    t = -200.
                    nxt = t + off
                    j = 0
                    while t < marks[-1] + .01:
                        if t >= 0 and t - DT < 0:
                            s.kill(s.nd == n)
                        if t >= nxt:
                            s.round()
                            nxt += P
                        s.move()
                        el = (s.nd != n) if t >= 0 else np.ones(len(s.x), bool)
                        if el.any():
                            c = min(rng.poisson(k * DT / P), int(el.sum()))
                            z = np.zeros(len(s.x), bool)
                            if c:
                                z[rng.choice(np.nonzero(el)[0], c, replace=False)] = True
                            s.kill(z)
                        while j < len(marks) and t >= marks[j]:
                            Z[rep, j] = (s.nd == n).sum()
                            j += 1
                        t += DT
                tab[int(n)] = dict(points=int(np.sum(m.node == n)), y=float(m.y[m.node == n].mean()), x=[m.lo[n], m.hi[n]],
                                   mean=Z.mean(0).round(2).tolist(), p10=np.percentile(Z, 10, axis=0).tolist(), p90=np.percentile(Z, 90, axis=0).tolist())
            out[f"{name}, {k} kills a round elsewhere"] = tab
            print(f"== {name}, C {m.C}, {k} kills a round on the rest of the map; seconds {marks}")
            for n, v in tab.items():
                print(f"   platform {n} (y {v['y']:.0f}, x {v['x'][0]:.0f}..{v['x'][1]:.0f}, {v['points']} points): {v['mean']}")
    (OUT / "model_refill.json").write_text(json.dumps(dict(seconds=marks, tables=out), indent=1), encoding="utf-8")


if __name__ == "__main__":
    {"check": check, "supply": supply, "refill": refill}[sys.argv[1]]()
