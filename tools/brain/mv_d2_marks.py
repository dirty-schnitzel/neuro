"""Movement plan, measurement D2, third part: PLATFORM MODE against K4 (Ant Tunnel IV, the user on nodes 194 and 231). The
policies of mv_d2_proto.py as they were written before K4 was read, nothing retuned, their candidates cut to the two marked
floors. Structure only; kills a minute as information.

    python tools/brain/mv_d2_marks.py user            K4 by mv_d2_sim.structure + marks: rests cut out; rests under 10 s kept; by 5-minute
                                                      block of the recording -> OUT/marks_user.json
    python tools/brain/mv_d2_marks.py fit             the other hunter's pace and the off-view hazard: births in view a minute and others' deaths
                                                      in view a minute as on K4 (never our kills or our structure) -> OUT/marks_fit.json
    python tools/brain/mv_d2_marks.py drain           alone, from a full map: our kills and the share of time with nothing shootable by minute
    python tools/brain/mv_d2_marks.py run [seeds]     every policy, and stand / patrol / leave -> OUT/marks.json (8 seeds x 60 min)

THE WORLD  Ant Tunnel IV, Horny Mushroom 1.82 casts, Zombie Mushroom 1.99 (K4's blows a kill). OTHERS: a hunter who works 477, 235 and
468 in turn (chosen by the deaths there that paid us nothing, 136 / 129 / 83), 20-60 s each, a kill every `pace` s; on the
marks h_in = 0.008 a mob-second (30 such deaths in 29.7 min); every other floor `h_out`. Supplies: "K4" the whole recording's mean, "rich" its
richest block (600-900 s), "poor" its last one (1500-1782 s); "alone": nobody else.
A shot at a mob in reach is allowed anywhere, a route may cross any floor.
WHEN THE MARKS ARE EMPTY (no live mob in view that can be shot from anywhere on them):
  as it is   what the policy does by itself (it goes on among the marks by its own expectation)
  stand      stays where it is, on the marks (thrown off: back to the nearest marked floor)
  patrol     walks to the middle of the other marked floor, then back, and so on
  leave      after 2 s of it, the same policy with no fence for 10.8 s (the user's median outing), then back
"""
import json
import sys
import time
from multiprocessing import Pool

import mv_d2_proto as PR
import numpy as np

import mv_c_policies as Q
from mv_c_sim import World
from mv_d2_sim import OUT, Body2, Env2, marks, run2, shootable, structure

AREA = {194, 231}
KINDS = ((19, 1.82), (21, 1.99))
HUNT = ((477, 136.), (235, 129.), (468, 83.))
H_ON = .008
TARGET = {"K4": (25.3, 0, 1782), "rich": (37.0, 600, 900), "poor": (10.0, 1500, 1782)}
CHAT = ((350., 400.), (1220., 1230.))


class Edge(Q.Policy):
    """`inner`, and another answer while the marks are empty"""
    def init(self, inner=None, how="stand"):
        a = (self.W0, self.body, self.env, self.rng)
        self.inner, self.how = inner.make(*a, self.area), how
        self.out = inner.make(*a, None) if how == "leave" else None
        self.cells = np.nonzero(self.ok)[0]
        fl = sorted(self.area)
        self.mid = [int(max((s for s in self.W0.S if self.W0.rep[s["node"]] == f), key=lambda s: len(s["pts"]))["cell"]) for f in fl]
        self.fl, self.since, self.until, self.to = fl, None, -1e9, None

    def choose(self, v):
        self.use(v.w)
        W = v.w
        z = v.mage < .35
        if self.how == "leave" and v.t < self.until:
            return self.out.choose(v)
        if W.rep[int(W.cn[v.cell])] not in self.area:         # an outing is over (or we were thrown off): back first
            self.since = self.to = None
            return int(self.cells[np.argmin(W.D[v.cell, self.cells])])
        if shootable(W, self.cells, v.mx[z], v.my[z]):
            self.since = self.to = None
            return self.inner.choose(v)
        self.since = v.t if self.since is None else self.since
        home = W.rep[int(W.cn[v.cell])]
        if self.how == "leave" and v.t - self.since > 2:
            self.since, self.until = None, v.t + 10.8
            return self.out.choose(v)
        if self.how == "patrol":
            if self.to is None or v.cell == self.to:
                self.to = self.mid[1 - self.fl.index(home)]
            return self.to
        return v.cell


P = {k: PR.POL[k] for k in ("rule", "ratio", "known|rule", "user|rule", "user|rule+finish", "nearest", "b3")}
for k in ("rule", "known|rule", "user|rule"):
    c, kw = PR.POL[k]
    for how in ("stand", "patrol", "leave"):
        P[f"{k}, {how}"] = (Edge, dict(inner=c.bind(**kw), how=how))


def env(sup):
    base = dict(offy=530., ui=((0, 0, 215, 195), (1140, 45, 1366, 160), (285, 630, 850, 768), (930, 620, 1085, 705), (285, 700, 1366, 768)), rate=14., warm=300., marks=tuple(AREA))
    if sup == "alone":
        return Env2(h_in=0., h_out=0., **base)
    if isinstance(sup, tuple):
        pace, h = sup
    else:
        pace, h = json.loads((OUT / "marks_fit.json").read_text(encoding="utf-8"))[sup]["best"]
    return Env2(h_in=H_ON, h_out=h, hunter=HUNT, pace=pace, **base)


def one(a):
    key, pol, sup, secs, seed = a
    W = World.get(10005063, "haste")
    b = Q.body_of("REF", up=1., loot_p=0., loot_s=0., kill=1.)
    c, kw = P[pol]
    log, ex, _ = run2(W, Body2(**{**b.__dict__, "kinds": KINDS}), env(sup), c.bind(**kw), secs, seed=seed, area=AREA)
    return key, {**structure(log), **ex, **marks(log, AREA)}


def batch(J):
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(-1, 0x40)
    D = {}
    with Pool(4) as pool:
        for k, r in pool.imap_unordered(one, J, chunksize=2):
            D.setdefault(k, []).append(r)
    return {k: {m: dict(mean=float(np.nanmean([r[m] for r in v])), sd=float(np.nanstd([r[m] for r in v])), n=len(v)) for m in v[0]} for k, v in D.items()}


def fit():
    out = {}
    G = [(p, h) for p in (1.5, 2.5, 3.5, 5., 8., 14.) for h in (0., .004, .01, .02, .04, .08, .16)]
    R = batch([((*g, q), q, g, 1200, 50 + s) for g in G for q in ("nearest", "rule") for s in range(2)])
    obs = json.loads((OUT / "marks_user.json").read_text(encoding="utf-8"))["seen"]
    for sup, o in obs.items():
        def loss(g):
            z = [R[(*g, q)] for q in ("nearest", "rule")]
            b, d = (np.mean([r[m]["mean"] for r in z]) for m in ("births_min", "others_min"))
            return (b / o["births_min"] - 1) ** 2 + (d / o["others_min"] - 1) ** 2, b, d, np.mean([r["view"]["mean"] for r in z])
        L = sorted((loss(g), g) for g in G)
        out[sup] = dict(best=L[0][1], births_min=L[0][0][1], others_min=L[0][0][2], view=L[0][0][3], loss=L[0][0][0], seen=o, next=[(list(g), [round(float(q), 3) for q in z]) for z, g in L[1:4]])
        print(sup, "pace, h_out", L[0][1], "| births in view a minute %.1f, others' deaths %.1f, mobs in view %.2f" % L[0][0][1:], "| K4", o, "| next best", out[sup]["next"])
    (OUT / "marks_fit.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


def ulog(a, W, short):
    """mv_d2_user.log with the rests under `short` s kept, the chat cut out, and `ns` / `empty`"""
    import mv_d2_user as U
    cl = a.cl.copy()
    for x, y, _ in a.rests:
        if y - x < short:
            i, j = np.searchsorted(a.T, x), np.searchsorted(a.T, y)
            cl[i:j][cl[i:j] == "rest"] = "wait0"
    for x, y in CHAT:
        cl[np.searchsorted(a.T, x):np.searchsorted(a.T, y)] = "rest"
    was, a.cl = a.cl, cl
    keep = cl != "rest"
    pt = np.concatenate([[0], np.cumsum(np.where(keep, a.dt, 0))])[:-1]
    lg = U.log(a)
    a.cl = was
    ok = lambda t: keep[a.ix(t)]  # noqa: E731
    lg["casts"], lg["kills"] = [c for c, r in zip(lg["casts"], a.casts) if ok(r["start"])], [k for k, r in zip(lg["kills"], a.kills) if ok(a.casts[r["cast"]]["start"] if r["cast"] is not None else r["t"])]
    n = len(lg["x"])
    fr = np.clip(np.searchsorted(pt, (np.arange(n) + .5) * lg["dt"], side="right") - 1, 0, a.n - 1)
    cells = np.nonzero([W.rep[int(q)] in AREA for q in W.cn[:W.nf]])[0]
    doom = {k["vic"][0]: a.casts[k["cast"]]["t"] for k in a.kills if k["vic"]}
    e = np.zeros(n, bool)
    for q, i in enumerate(fr):
        m = [m for m in a.cp.mobs[i] if m[5] in ("live", "hit", "tentative") and a.T[i] < doom.get(m[0], 1e9)]
        e[q] = not shootable(W, cells, np.array([z[2] for z in m]), np.array([z[3] for z in m]))
    lg["ns"], lg["empty"] = a.M["shoot"][fr], e
    return lg, pt


def piece(g, t0, t1):
    i0, i1 = int(t0 / g["dt"]), int(t1 / g["dt"])
    ks = [k for k, s in enumerate(g["stays"]) if s[2] >= t0 and s[1] < t1]
    z = lambda s: min(max(s - ks[0], 0), len(ks) - 1)  # noqa: E731
    f = lambda L: [(q[0] - t0, z(q[1]), *q[2:]) for q in L if t0 <= q[0] < t1]  # noqa: E731
    return dict(dt=g["dt"], seconds=t1 - t0, stays=[(g["stays"][k][0], max(0, g["stays"][k][1] - t0), min(t1, g["stays"][k][2]) - t0) for k in ks], casts=f(g["casts"]), kills=f(g["kills"]),
                acts=f(g["acts"]), **{k: g[k][i0:i1] for k in ("x", "y", "cyc", "lost", "ns", "empty")})


def user():
    from mv_a2_lib import load
    import mv_i0_card as I
    a = load("K4")
    W = World.get(10005063, "haste")
    out = {}
    for nm, short in (("rests cut", 0.), ("rests under 10 s kept", 10.)):
        g, pt = ulog(a, W, short)
        full = lambda z: {**structure(z), **marks(z, AREA)}  # noqa: E731
        out[nm] = {**full(g), "minutes": g["seconds"] / 60, "dist": structure(g, dist=True)["dist"]}
        for t in range(0, 1800, 300):
            x, y = float(pt[a.ix(t)]), float(pt[a.ix(min(t + 300, a.t1))])
            out[f"{nm} | {t}"] = {**full(piece(g, x, y)), "minutes": (y - x) / 60}
    I.steps5()
    from mv_b_model import observed, prep
    from mv_b_rounds import on_screen, ui_of
    d, R, rows = prep("K4")
    ui, kt = ui_of(d), sorted(k["t"] for k in a.kills)
    # each EXP step takes the one nearest death on screen -0.2..+0.9 s after it: the rest are another's
    D = [(q["t"], q["x"], q["y"]) for q in d["deaths"] if on_screen(d, max(0, int(np.searchsorted(d["T"], q["t"])) - 6), np.array([q["x"]]), np.array([q["y"]]), ui)[0]]
    free = set(range(len(D)))
    for t in kt:
        c = [i for i in free if -.2 <= D[i][0] - t <= .9]
        if c:
            free.discard(min(c, key=lambda i: abs(D[i][0] - t - .3)))
    out["seen"] = {}
    for sup, (_, x, y) in TARGET.items():
        o = observed(d, rows, R, x, y)
        out["seen"][sup] = dict(births_min=float(o["births_min"]), view=float(o["in_view"]), others_min=sum(x <= D[i][0] < y for i in free) / (y - x) * 60)
    (OUT / "marks_user.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    print(out["seen"])
    show({k: v for k, v in out.items() if k != "seen"})


SHOW = ("minutes", "kills_min", "casts_kill", "floors_min", "floors_kill", "between_min", "outings_min", "outing_s", "off", "share_194", "visit_mean", "visit_p50", "kills_visit", "zero_visits", "on_visit", "on_visit_p50",
        "on_kills_visit", "on_zero", "shoot", "travel", "engage", "other_floor", "hold_mean", "still", "nothing", "empty", "empty_p50", "empty_p90", "empty_max", "empty_still", "full_still", "empty_changes", "split",
        "births_min", "others_min", "view", "alive")


def show(R):
    ks = list(R)
    v = lambda r, m: (r[m]["mean"] if isinstance(r[m], dict) else r[m]) if m in r else None  # noqa: E731
    for i in range(0, len(ks), 9):
        print("\n" + " " * 14 + "".join(k[-20:].rjust(21) for k in ks[i:i + 9]))
        for m in SHOW:
            print(m.ljust(14) + "".join(("-" if v(R[k], m) is None else f"{v(R[k], m):.3g}").rjust(21) for k in ks[i:i + 9]))


def drain_one(a):
    pol, seed = a
    W = World.get(10005063, "haste")
    b = Q.body_of("REF", up=1., loot_p=0., loot_s=0., kill=1.)
    e = env("alone")
    e.warm = .1
    c, kw = P[pol]
    log, _, _ = run2(W, Body2(**{**b.__dict__, "kinds": KINDS}), e, c.bind(**kw), 900, seed=seed, area=AREA)
    t = np.array([k[0] for k in log["kills"]])
    return pol, np.histogram(t, np.arange(0, 901, 60))[0], (log["ns"] == 0)[:9000].reshape(15, -1).mean(1), t.max() if len(t) else 0.


def drain():
    R = {}
    with Pool(4) as pool:
        for p, k, n, last in pool.imap_unordered(drain_one, [(p, s) for p in ("known|rule", "known|rule, patrol", "known|rule, leave") for s in range(12)]):
            R.setdefault(p, []).append((k, n, last))
    out = {p: dict(kills=np.mean([z[0] for z in v], 0).round(1).tolist(), nothing=np.mean([z[1] for z in v], 0).round(2).tolist(), last_kill_s=np.percentile([z[2] for z in v], [0, 50, 100]).round().tolist()) for p, v in R.items()}
    (OUT / "marks_drain.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for p, v in out.items():
        print(p, v)


def main(seeds):
    t = time.time()
    J = [(f"{sup} | {p}", p, sup, 3600, s) for sup in ("K4", "alone") for p in P for s in range(seeds)]
    J += [(f"{sup} | {p}", p, sup, 3600, s) for sup in ("rich", "poor") for p in ("rule", "known|rule", "user|rule", "nearest", "b3", "user|rule, stand", "user|rule, patrol", "user|rule, leave") for s in range(max(2, seeds // 2))]
    f = OUT / "marks.json"
    old = json.loads(f.read_text(encoding="utf-8")) if len(sys.argv) > 3 and f.exists() else {}      # a third argument: only these again
    R = batch([j for j in J if not old or any(w in j[0] for w in sys.argv[3].split(","))])
    R = {k: R.get(k, old.get(k)) for k in dict.fromkeys(j[0] for j in J)}
    (OUT / "marks.json").write_text(json.dumps(R, indent=1), encoding="utf-8")
    for sup in ("K4", "alone", "rich", "poor"):
        show({k: v for k, v in R.items() if k.startswith(sup)})
        b = R[f"{sup} | rule"]["kills_min"]
        print("kills a minute against rule, % (in sd):", {k.split(" | ", 1)[1]: (round(100 * (v["kills_min"]["mean"] / max(b["mean"], 1e-9) - 1), 1), round((v["kills_min"]["mean"] - b["mean"]) / max(1e-9, np.hypot(b["sd"], v["kills_min"]["sd"])), 1))
                                                        for k, v in R.items() if k.startswith(sup)})
    print("s", round(time.time() - t))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"user": user, "fit": fit, "drain": drain, "run": lambda: main(int(sys.argv[2]) if len(sys.argv) > 2 else 8)}[sys.argv[1]]()
