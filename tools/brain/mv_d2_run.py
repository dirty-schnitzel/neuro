"""Movement plan, measurement D2: does ONE where-to-go rule, told only the casts a kill takes and the map, change its
behaviour with the casts a kill by itself? The simulator and the definitions: mv_d2_sim.py. No EXP is reported.

    python tools/brain/mv_d2_run.py main        three policies x three maps x the casts a kill -> OUT/main.json
    python tools/brain/mv_d2_run.py off         the rule with each of its parts switched off in turn -> OUT/off.json
    python tools/brain/mv_d2_run.py world       the simulator's own assumptions moved -> OUT/world.json
    python tools/brain/mv_d2_run.py probe       at the same moments: does the rule choose another place when told another
                                                number of casts a kill -> OUT/probe.json
    (a second argument: seeds, 24 without)

THE POLICIES, ONE SET OF NUMBERS FOR EVERY MAP: those tuned on Line 1 (D/tune.json, "roam").
  rule      mv_c_policies.UserLike, delta 2.5, lam 1, theta 0, keep 0.05 ("its rule, tuned"); rule_at: the numbers tuned on
            Ant Tunnel IV (delta 5, lam 0.2), to see how much of an answer is the numbers
  nearest   mv_c_policies.Nearest;   b3: Nodes(ahead=1), lam 1, margin 0.2 (its EXP a mob taken from the map)
THE BODY is REF's on every map (Haste and Claw Booster up, no loot: the pet), only `k`, the casts a kill, changes.
THE OTHERS one hazard H[map] a mob-second everywhere: about 5 % of all deaths at 1 cast a kill with the rule. "M1's players":
the hazards of the November recording of Ant Tunnel IV.
Runs of 60 min after 5 min of warm-up; every setting gets the same seeds.
"""
import json
import sys
import time
from multiprocessing import Pool

import mv_d2_sim as D2                                       # first: threads, the maps' mobs, the cache's folder
import numpy as np

import mv_c_policies as Q
from mv_c_sim import EXP, World
from mv_d2_sim import OUT, Body2, run2, structure

Q.OUT = OUT.parent / "C"                                    # its measured tables: the first wave's, read only
Q.E = np.array([EXP.get(i, 28.) for i in range(40)])
MAPS = {"L1": 10003061, "AT": 10005063, "MS": 10003111}
KS = {"L1": (1, 2, 3, 4), "AT": (1, 2, 3), "MS": (1, 2, 3)}
REAL = {"L1": 1.15, "AT": 1.43, "MS": 2.33}                  # the user's own casts a kill: K1; M1 + M2; M3
H = {"L1": .0026, "AT": .0012, "MS": .0022}
M1 = dict(h_in=.037, h_out=.15)                              # mv_c: others.json's in-view rate, test.json's off-view one
EIGHT = {477, 16, 468, 194, 231, 235, 330, 363}


class Told:
    """the seconds a mob takes: from what the policy is told, not from the body"""
    def tell(self, body, told):
        kk = told if told is not None else body.k
        self.tk = (body.gap + body.swing + .35) * kk


class Rule(Told, Q.UserLike):
    def init(self, delta=2.5, lam=1., keep=.05, told=None, price="real", left=False, births=False, probe=False):
        super().init(delta=delta, lam=lam, theta=0., keep=keep)
        self.tell(self.body, told)
        self.price, self.left, self.births = price, left, births
        self.stats = dict(n=0, diff={}, moved={}) if probe else None

    def score(self, v, tk, val, cnt, d):
        return val / (d + self.delta + tk * cnt)

    def choose(self, v):
        self.use(v.w)
        W, n = v.w, v.w.nf
        if self.births:                                      # the births a round as the run itself sees them: by our own kills
            self.dinf, self.Tr = Q.belief(self.W0, self.env, ours=max(.02, v.krate))
        ex = self.exp_points(v)
        val = self.lam * (W.WP @ ex)
        cnt = self.lam * (W.WP @ (ex / self.ek))
        if len(v.mx):
            w, M = self.weight(v), self.win(v)
            val = val + M @ (w * Q.E[v.mk])
            cnt = cnt + M @ (w * v.mhp if self.left else w)
        d = W.D[v.cell, :n] + self.bad
        if self.price == "flat":                             # every other piece of floor costs the same 1.5 s
            d = np.where(self.band == self.band[v.cell], d, 1.5) + self.bad
        s = self.score(v, self.tk, val, cnt, d)
        if self.stats is not None and v.t > 0:
            z = self.stats
            z["n"] += 1
            q0 = int(s.argmax())
            for kk in (0, 1, 2, 3, 4):
                q = int(self.score(v, self.tk / self.body.k * kk, val, cnt, d).argmax())
                z["diff"][kk] = z["diff"].get(kk, 0) + (q != q0)
                z["moved"][kk] = z["moved"].get(kk, 0) + (abs(W.cx[q] - W.cx[q0]) > 200 or W.rep[int(W.cn[q])] != W.rep[int(W.cn[q0])])
        q = int(s.argmax())
        g = v.goal
        if g is not None and g < n and s[g] * (1 + self.keep) >= s[q]:
            return g
        return q


class B3(Told, Q.Nodes):
    def init(self, told=None, **kw):
        super().init(**kw)
        self.tell(self.body, told)
        self.em = float(self.ek.mean())

    def values(self, v):                                     # mv_c_policies.Nodes.values, one ahead, the map's own EXP a mob
        K, tau = self.tables(v)
        rho = self.rho(v)
        d1 = v.w.D[v.cell, self.scell].astype(float)
        here = (np.abs(self.sy - v.y) < 15) & (self.slo <= v.x) & (self.shi >= v.x)
        d1 = np.where(here & (K > 0), 0, np.where(here, self.WAIT, d1))
        g1 = K + self.back(tau + d1)
        V = g1 - rho * (d1 + g1 / self.em * self.tk)
        V[(g1 < self.LEAST * self.em) & ~here] = -1e6
        return V


class Near(Q.Nearest):
    pass


POL = {"rule": (Rule, {}), "nearest": (Near, {}), "b3": (B3, dict(ahead=1, lam=1., margin=.2)), "rule_at": (Rule, dict(delta=5., lam=.2))}
OFF = {"as it is": {}, "told 1 cast a kill": dict(told=1.), "told 3 casts a kill": dict(told=3.), "no seconds to clear": dict(told=0.), "nothing expected out of sight": dict(lam=0.),
       "every way 1.5 s": dict(price="flat"), "no delta": dict(delta=.01), "keep 0": dict(keep=0.), "keep 0.3": dict(keep=.3), "counts a wounded mob's hits left": dict(left=True),
       "births measured by its own kills": dict(births=True)}


def one(a):
    key, mp, k, pol, bk, ek, area, secs, seed = a
    W = World.get(MAPS[mp], "haste")
    b = Q.body_of("REF", up=1., loot_p=0., loot_s=0., kill=1.)
    body = Body2(**{**b.__dict__, "k": k, **bk})
    env = Q.env_of("REF", **{**dict(h_in=H[mp], h_out=H[mp], rate=10.8, warm=300.), **ek})
    c, kw = pol
    log, ex, st = run2(W, body, env, c.bind(**kw), secs, seed=seed, area=area)
    return key, {**structure(log), **ex}, st


SHOW = ("casts_kill", "kills_min", "floors_min", "floors_kill", "visit_mean", "visit_p50", "visit_p90", "kills_visit", "zero_visits", "shoot", "cyc", "trip", "leave", "travel", "engage", "lost",
        "shoot_of", "other_floor", "px_min", "px_kill", "hold_mean", "hold_p90", "hold_tw", "area_mean", "area_tw", "still", "others", "alive", "view", "shoot0", "split", "unfinished")


def go(name, J):
    t = time.time()
    R, S = {}, {}
    with Pool(4) as pool:
        for k, r, st in pool.imap_unordered(one, J, chunksize=2):
            R.setdefault(k, []).append(r)
            if st:
                S.setdefault(k, []).append(st)
    out = {}
    for k in dict.fromkeys(j[0] for j in J):
        v = R[k]
        out[k] = {m: dict(mean=float(np.nanmean([r[m] for r in v])), sd=float(np.nanstd([r[m] for r in v])), min=float(np.nanmin([r[m] for r in v])), max=float(np.nanmax([r[m] for r in v])), n=len(v)) for m in SHOW}
    (OUT / name).write_text(json.dumps(out, indent=1), encoding="utf-8")
    show(out)
    print("s", round(time.time() - t))
    return S


def show(out):
    grp = {}
    for k in out:
        grp.setdefault(k.rsplit(" | ", 1)[0], []).append(k)
    for g, ks in grp.items():
        print("\n==", g, "(mean, ± the spread between runs)")
        print(" " * 12 + "".join(k.rsplit(" | ", 1)[1].rjust(16) for k in ks))
        for m in SHOW:
            print(m.ljust(12) + "".join(f"{out[k][m]['mean']:9.3g} ±{out[k][m]['sd']:5.2g}".rjust(16) for k in ks))


def main(seeds):
    J = []
    for mp in MAPS:
        for p in POL:
            for k in (*KS[mp], REAL[mp]):
                J += [(f"{mp} | {p} | k {k}", mp, float(k), POL[p], {}, {}, None, 3600, s) for s in range(seeds)]
    for nm, area in (("AT with M1's players", None), ("AT with M1's players, the eight platforms", EIGHT)):
        for p in ("rule", "b3", "nearest"):
            for k in (*KS["AT"], REAL["AT"]):
                J += [(f"{nm} | {p} | k {k}", "AT", float(k), POL[p], {}, M1, area, 3600, s) for s in range(seeds)]
    go("main.json", J)


def off(seeds):
    J = [(f"{mp} | {o} | k {k}", mp, float(k), (Rule, kw), {}, {}, None, 3600, s) for mp in MAPS for o, kw in OFF.items() for k in KS[mp] for s in range(seeds)]
    J += [(f"{mp} | b3 {o} | k {k}", mp, float(k), (B3, {**POL['b3'][1], **kw}), {}, {}, None, 3600, s) for mp in MAPS for o, kw in (("told 1 cast a kill", dict(told=1.)), ("nothing expected", dict(lam=0.)))
          for k in KS[mp] for s in range(seeds)]
    go("off.json", J)


WORLD = {"as it is": ({}, {}), "no delay for the next cast at a wounded mob": (dict(recast0=True), {}), "feet still during a cycle": (dict(cyc_v=0.), {}), "others 5x": ({}, dict(_h=5)), "capacity x2": ({}, dict(_c=2)),
         "capacity x0.5": ({}, dict(_c=.5)), "mobs stand": ({}, dict(mob_v=0.))}


def world(seeds):
    J = []
    for mp in MAPS:
        for o, (bk, ek) in WORLD.items():
            ek = dict(ek)
            if "_h" in ek:
                h = H[mp] * ek.pop("_h")
                ek.update(h_in=h, h_out=h)
            if "_c" in ek:
                ek["C"] = int(round(World.get(MAPS[mp], "haste").C * ek.pop("_c")))
            J += [(f"{mp} | {o} | k {k}", mp, float(k), POL["rule"], bk, ek, None, 3600, s) for k in KS[mp] for s in range(seeds)]
    for o, kw in (("as it is", {}), ("nothing expected out of sight", dict(lam=0.)), ("lam 0.2, delta 5", dict(lam=.2, delta=5.)), ("keep 0.3", dict(keep=.3)), ("every way 1.5 s", dict(price="flat")),
                  ("told 1 cast a kill", dict(told=1.))):
        J += [(f"AT with M1's players, {o} | k {k}", "AT", float(k), (Rule, kw), {}, M1, None, 3600, s) for k in (1, REAL["AT"], 3) for s in range(seeds)]
    go("world.json", J)


def probe(seeds):
    J = [(f"{mp} | probe | k {k}", mp, float(k), (Rule, dict(probe=True)), {}, {}, None, 1800, s) for mp in MAPS for k in KS[mp] for s in range(seeds)]
    S = go("probe_runs.json", J)
    out = {}
    print("\nshare of the decisions where the best place is another when told another number of casts a kill (told 0 / 1 / 2 / 3 / 4): any other cell | over 200 px away or another floor")
    for k, v in S.items():
        n = sum(z["n"] for z in v)
        out[k] = dict(n=n, **{m: {kk: sum(z[m][kk] for z in v) / n for kk in range(5)} for m in ("diff", "moved")})
        print(k.ljust(22), n, [f"{out[k]['diff'][i]:.4f}" for i in range(5)], [f"{out[k]['moved'][i]:.4f}" for i in range(5)])
    (OUT / "probe.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"main": main, "off": off, "world": world, "probe": probe}[sys.argv[1]](int(sys.argv[2]) if len(sys.argv) > 2 else 24)
