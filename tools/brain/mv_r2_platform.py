"""Movement plan, wave 2, R2 on K4 (Ant Tunnel IV, platform mode: 194 and 231 one above the other). Run mv_r2_choice.py K4 first.

    python tools/brain/mv_r2_platform.py K4            -> R2/platform_K4.json, R2/platform_K4.png
    python tools/brain/mv_r2_platform.py policies K1 K2 K3 K4   only part 4 (stay or go at every cast's end) -> R2/policies.json

1 changes   194 <-> 231. "Shootable" = live in view within 400 px, -130..+80 px of where we stand. Every 0.5 s on a home floor (rests of 10 s
            or more, the chat and the plain throws left out) is one row: is the floor left within the next 0.5 s? -> the rate of leaving by
            what is seen; a logistic fit on it (first half of the time -> second half); a random pair (left / not left) told apart (AUC).
            Respawn rounds: the phase of the births that faded in, folded at the period near 7.09 s that sharpens them most
2 place     60 px bins of the time standing, the casts and the killed mobs; the span of x inside a stay; where the user stands when
            nothing is shootable
3 outings   runs of floors other than the two; the decision = the end of the last cast at home (or the leaving, if first)
4 policies  at every cast's end, and at every second of play, each policy names a floor (our own floor takes part, way 0): `seen first` =
            the fitted choice among the floors with a live mob in view, the draft with none in view; `draft`; `nearest` = the nearest
            shootable live mob, nothing in view = stay. Against the floor of the user's next cast. No margin for keeping a goal, no memory
            of the last answer: this is what the score alone says
5 neighbours   477, 235, 468: in view from home, live mobs seen there, deaths there, our casts at them
"""
import bisect
import collections
import json
import pickle
import sys

import cv2
import numpy as np

import mv_r2_choice as CH
import mv_r2_lib as L

HOME = (194, 231)
NEXT = (477, 235, 468)


def cut(b, t):
    return any(a <= t <= z for a, z in L.PLAIN.get(b.s, ()))


def longrest(b, least=10.0):
    """frames inside a rest of `least` seconds or more"""
    out = np.zeros(b.n, bool)
    d = np.diff(np.concatenate([[0], b.rest.astype(int), [0]]))
    for i, j in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
        if b.T[min(j, b.n - 1)] - b.T[i] >= least:
            out[i:j] = True
    return out


def shootable(mobs, x, y):
    return [m for m in mobs if abs(m[2] - x) <= 400 and -130 <= m[3] - y <= 80]


class Ask:
    """the policies' answers at any moment"""

    def __init__(self, b):
        self.b, self.W = b, L.world(b)
        self.look = L.Look(b)
        W = self.W
        self.K = dict(kind={m[0]: m[1] for v in b.mobs for m in v}, cells=self.look.cells,
                      ptcell=np.array([L.cell(W, b.rep.get(int(n), int(n)), x, y) for n, x, y in zip(W.pn, W.px, W.py)]))
        self.tk = 1.02 * len(b.casts) / max(1, len(b.kills))

    def at(self, r, floor, x, y, allowed=None, gone=()):
        """-> (policy -> the floors in its order, live mobs a floor can shoot)"""
        W = self.W
        home = L.cell(W, floor, x, y)
        d = W.D[home, :W.nf]
        r.live2 = [m for m in r.live if m[0] not in gone]
        r.mem = [m for m in r.mem if m[0] not in gone]
        pf = L.per_floor(W, self.look, d, r.live2, self.tk, "shoot", *CH.worth(self.b.s, [m[1] for m in r.live2], self.tk))
        dr = CH.draft(self.b, W, self.K, r, home, tk=self.tk)
        ok = lambda f: allowed is None or f in allowed  # noqa: E731
        do = sorted((f for f in dr if ok(f) and dr[f] > 0), key=lambda f: -dr[f])
        seen = {f: v for f, v in pf.items() if ok(f)}
        # our own floor: way 0 while one of its mobs can be shot from it
        u = {f: -(0 if f == floor else v[0]) + 1.46 + .40 * np.log2(v[1]) for f, v in seen.items()}
        nr = sorted(seen, key=lambda f: seen[f][0])
        return {"seen first": sorted(u, key=lambda f: -u[f]) if u else do, "draft": do, "nearest": nr if nr else [floor]}, seen


def policies(b, ask, home=None):
    """every cast's end and every second"""
    out = {}
    vic = collections.defaultdict(set)
    for k in b.kills:
        if k["cast"] is not None and k["vic"]:
            vic[k["cast"]].add(k["vic"][0])
    lr = longrest(b)
    ct = np.array([c["t"] for c in b.casts])
    D = []
    for n, (c, d) in enumerate(zip(b.casts, b.casts[1:])):
        t = min(c["end"], d["start"])
        i = L.ix(b, t)
        if c["floor"] <= 0 or d["floor"] <= 0 or cut(b, t) or lr[i:L.ix(b, d["start"])].any() or not np.isfinite(b.x[i]) or b.floor[i] != c["floor"]:
            continue
        D.append(("cast ends", t, int(c["floor"]), int(d["floor"]), vic[n]))
    for t in np.arange(b.T[0] + 5, b.T[-1] - 5, 1.0):
        i = L.ix(b, t)
        n = bisect.bisect_right(ct, t)
        if n == 0 or n >= len(ct) or lr[i] or cut(b, t) or not np.isfinite(b.x[i]) or b.floor[i] <= 0 or b.casts[n]["floor"] <= 0:
            continue
        D.append(("every second", float(t), int(b.floor[i]), int(b.casts[n]["floor"]), vic[n - 1] if t - ct[n - 1] < 1.2 else set()))
    S = ask.look.snaps([z[1] for z in D])
    for allowed in ((None, home) if home else (None,)):
        for what in ("cast ends", "every second"):
            for pol in ("seen first", "draft", "nearest"):
                c = collections.Counter()
                for (w, t, f, nx, g), r in zip(D, S):
                    if w != what or r is None or r.blind or (home and (f not in home)) or (allowed and nx not in allowed):
                        continue
                    i = L.ix(b, t)
                    key = (what, t)
                    if (key, allowed is None) not in ask.__dict__.setdefault("memo", {}):
                        ask.memo[(key, allowed is None)] = ask.at(r, f, b.x[i], b.y[i], allowed, g)
                    o, seen = ask.memo[(key, allowed is None)]
                    o = o[pol] or [f]
                    c["n"] += 1
                    c["none in view"] += not seen
                    c["first right"] += o[0] == nx
                    c["first two right"] += nx in o[:2]
                    if nx == f:
                        c["user stays"] += 1
                        c["stays, policy goes"] += o[0] != f
                        if home:
                            c["user stays home"] += 1
                            c["stays home, policy leaves home"] += o[0] not in home
                            c["none in view: stays home"] += not seen
                            c["none in view: policy leaves home"] += (not seen) and o[0] not in home
                    else:
                        c["user goes"] += 1
                        c["goes, policy goes"] += o[0] != f
                        c["goes, policy goes there"] += o[0] == nx
                        if home and nx in home:
                            c["user stays home"] += 1
                            c["stays home, policy leaves home"] += o[0] not in home
                        if home and nx not in home:
                            c["user leaves home"] += 1
                            c["leaves, policy leaves home"] += o[0] not in home
                            c["leaves, policy goes there"] += o[0] == nx
                lab = f"{'only ' + str(home) if allowed else 'every floor'} | {what} | {pol}"
                out[lab] = dict(c)
                p = lambda a, z: f"{c[a] / max(1, c[z]):.1%} ({c[a]} of {c[z]})"  # noqa: E731
                print(f"  {lab}: first {p('first right', 'n')}, first two {p('first two right', 'n')}; user stays: policy goes {p('stays, policy goes', 'user stays')}; "
                      f"user goes: policy goes {p('goes, policy goes', 'user goes')}, there {p('goes, policy goes there', 'user goes')}"
                      + (f"; user keeps to the two: policy leaves them {p('stays home, policy leaves home', 'user stays home')}"
                         f" (with none in view {p('none in view: policy leaves home', 'none in view: stays home')}); user leaves them: policy too "
                         f"{p('leaves, policy leaves home', 'user leaves home')}, to that floor {c['leaves, policy goes there']}" if home and not allowed else ""))
    return out


def phase(b):
    """the respawn clock from the births that faded in -> (period, offset, sharpness)"""
    import mv_b_data as B
    import mv_i0_card as I
    I.steps5()
    d = B.load(b.s)
    t = np.array(sorted(x["t"] for x in d["births"].values() if x["how"] == "faded in"))
    P = np.arange(6.9, 7.3, .0005)
    R = np.abs(np.exp(2j * np.pi * t[None] / P[:, None]).mean(1))
    k = int(R.argmax())
    a = np.angle(np.exp(2j * np.pi * t / P[k]).mean())
    return d, float(P[k]), float(a / 2 / np.pi * P[k] % P[k]), float(R[k]), len(t)


def logit(X, y, l2=1e-2):
    X = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(X.shape[1])
    for _ in range(60):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        g = X.T @ (y - p) - l2 * w
        H = (X.T * (p * (1 - p))) @ X + l2 * np.eye(len(w))
        s = np.linalg.solve(H, g)
        w += s
        if np.abs(s).max() < 1e-7:
            break
    return w


def auc(s, y):
    o = np.argsort(s, kind="stable")
    r = np.empty(len(s))
    v = np.asarray(s, float)
    r[o] = np.arange(1, len(s) + 1)
    for u in np.unique(v):                                    # ties share their mean rank
        z = v == u
        r[z] = r[z].mean()
    a, n = y.sum(), len(y)
    return float((r[y].sum() - a * (a + 1) / 2) / (a * (n - a)))


def changes(b, ask, out):
    W, look = ask.W, ask.look
    lr = longrest(b)
    d, P, off, R, nb = phase(b)
    print(f"respawn clock: period {P:.3f} s, sharpness {R:.2f} (1 = all births at one phase) on {nb} births")
    out["clock"] = dict(period=P, offset=off, sharpness=R, births=nb)
    # state at every mob sample: what is shootable here / live on each floor
    tt = b.T[b.idx]
    rows = []
    leave = {}
    for s, x in zip(b.S, b.X):
        if s["node"] in HOME:
            leave[x["t0"]] = (x["a"], x["b"])
    lt = np.array(sorted(leave))
    times = np.arange(b.T[0] + 2, b.T[-1] - 2, .5)
    S = look.snaps(times)
    dry = 0.0
    cl = np.array([c["t"] for c in b.casts])
    cf = np.array([c["floor"] for c in b.casts])
    st = [s for s in b.S]
    s0 = np.array([s["ta"] for s in st])
    lastseen = {f: -1e9 for f in HOME}                         # the last moment with a live mob in view on it
    for t, r in zip(times, S):
        i = L.ix(b, t)
        if r.blind:
            continue
        on = {f: [m for m in r.live if m[4] == f] for f in HOME}
        for f in HOME:
            if on[f]:
                lastseen[f] = t
        f = int(b.floor[i])
        sh = shootable(r.live, b.x[i], b.y[i])
        dry = 0.0 if sh else dry + .5
        if f not in HOME or lr[i] or cut(b, t) or not np.isfinite(b.x[i]):
            continue
        o = HOME[1] if f == HOME[0] else HOME[0]
        j = bisect.bisect_left(lt, t)
        go = j < len(lt) and lt[j] < t + .5 and lt[j] >= t
        k = st[int(np.clip(np.searchsorted(s0, t, "right") - 1, 0, len(st) - 1))]
        z = np.flatnonzero(cf[:bisect.bisect_right(cl, t)] == o)
        rows.append(dict(t=float(t), f=f, go=bool(go), to=leave[lt[j]][1] if go else None, here=len(on[f]), sh=len(sh), there=len(on[o]), dry=dry,
                         since_arrival=t - k["ta"], since_other=t - cl[z[-1]] if len(z) else 999.0, clear_other=t - lastseen[o], phase=((t - off) % P) / P,
                         else_=sum(m[4] not in HOME for m in r.live)))
    y = np.array([r["go"] for r in rows])
    out["hazard_rows"] = dict(n=len(rows), leaves=int(y.sum()))
    print(f"{len(rows)} half seconds on the two floors, {int(y.sum())} leavings in them")
    tab = {}
    for lab, fn in (("live on this floor", lambda r: r["here"] > 0), ("shootable from here", lambda r: r["sh"] > 0)):
        for a in (True, False):
            for th in (0, 1, 2, 3):
                z = [r for r in rows if fn(r) == a and (min(r["there"], 3) == th)]
                if z:
                    g = sum(r["go"] for r in z)
                    tab[f"{lab} {a}, mobs on the other {th}{'+' if th == 3 else ''}"] = dict(seconds=len(z) / 2, leavings=g, per_s=g / (len(z) / 2))
                    print(f"  {lab}: {'yes' if a else 'no '} | live on the other: {th}{'+' if th == 3 else ' '} -> {g} leavings in {len(z) / 2:.0f} s = {g / (len(z) / 2):.3f} a second")
    out["rate"] = tab
    dr = {}
    for lo, hi in ((0, .1), (.1, 1), (1, 2), (2, 4), (4, 7.1), (7.1, 14.2), (14.2, 99)):
        for th in (0, 1):
            z = [r for r in rows if lo <= r["dry"] < hi and (r["there"] > 0) == bool(th)]
            if z:
                g = sum(r["go"] for r in z)
                dr[f"dry {lo}-{hi} s, other {'has' if th else 'empty'}"] = dict(seconds=len(z) / 2, leavings=g, per_s=g / (len(z) / 2))
                print(f"  nothing shootable for {lo}-{hi} s, the other floor {'has a live mob' if th else 'shows none'}: {g} in {len(z) / 2:.0f} s = {g / (len(z) / 2):.3f} a second")
    out["dry"] = dr
    for lab, lo_hi, key in (("since the last cast on the other floor", ((0, 3.5), (3.5, 7.1), (7.1, 14.2), (14.2, 28.4), (28.4, 1e4)), "since_other"),
                            ("since a live mob was last seen on the other", ((0, .1), (.1, 3.5), (3.5, 7.1), (7.1, 14.2), (14.2, 1e4)), "clear_other")):
        for lo, hi in lo_hi:
            z = [r for r in rows if lo <= r[key] < hi and r["here"] == 0]
            if z:
                g = sum(r["go"] for r in z)
                print(f"  this floor empty, {lab} {lo}-{hi} s: {g} in {len(z) / 2:.0f} s = {g / (len(z) / 2):.3f} a second")
                out.setdefault("since", {})[f"{key} {lo}-{hi}"] = dict(seconds=len(z) / 2, leavings=g)
    F = {"nothing shootable here": lambda r: r["sh"] == 0, "no live mob on this floor": lambda r: r["here"] == 0, "fewer live mobs on this floor": lambda r: -r["here"],
         "a live mob on the other": lambda r: r["there"] > 0, "more live mobs on the other": lambda r: min(r["there"], 4), "seconds since arriving": lambda r: r["since_arrival"],
         "seconds since the last cast on the other": lambda r: min(r["since_other"], 60), "seconds nothing shootable": lambda r: min(r["dry"], 15),
         "respawn phase (sin)": lambda r: np.sin(2 * np.pi * r["phase"]), "respawn phase (cos)": lambda r: np.cos(2 * np.pi * r["phase"])}
    A = {k: auc(np.array([float(f(r)) for r in rows]), y) for k, f in F.items()}
    X = np.array([[float(f(r)) for f in F.values()] for r in rows])
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd
    h = np.array([r["t"] for r in rows]) < b.T[-1] / 2
    names = list(F)
    M = {"this floor empty + the other has a mob": [1, 3], "this floor empty + number on the other": [2, 4], "+ time since arriving": [2, 4, 5],
         "+ time since the other": [2, 4, 5, 6], "+ respawn phase": [2, 4, 5, 6, 8, 9], "time since arriving alone": [5]}
    g = {}
    for k, ix in M.items():
        v = []
        for tr, te in ((h, ~h), (~h, h)):
            w = logit(Z[tr][:, ix], y[tr].astype(float))
            v.append(auc(np.column_stack([np.ones(te.sum()), Z[te][:, ix]]) @ w, y[te]))
        g[k] = v
    out["auc_single"], out["auc_held_out"] = A, g
    print("  told apart by one thing (0.5 = not at all):", {k: round(v, 2) for k, v in A.items()})
    print("  fitted on one half, graded on the other (both ways):", {k: [round(x, 2) for x in v] for k, v in g.items()})
    # the changes one by one
    ch = []
    for q, x in enumerate(b.X):
        if {x["a"], x["b"]} != set(HOME) or cut(b, x["t0"]):
            continue
        ch.append(x)
    SS = look.snaps([x["t0"] for x in ch])
    phases, C = [], []
    for x, r in zip(ch, SS):
        i = x["i0"]
        if r.blind:
            continue
        xx, yy = b.x[i], b.y[i]
        on = {f: [m for m in r.live if m[4] == f] for f in HOME}
        sh = shootable(r.live, xx, yy)
        rr = [q for q in rows if q["t"] <= x["t0"] + .01][-1:]
        near = lambda ms: min((abs(m[2] - xx) for m in ms), default=None)  # noqa: E731
        z = np.flatnonzero(cf[:bisect.bisect_right(cl, x["t0"])] == x["b"])
        C.append(dict(t=round(x["t0"], 1), a=x["a"], b=x["b"], kind=x["kind"], here=len(on[x["a"]]), there=len(on[x["b"]]), sh=len(sh),
                      kinds_there=dict(collections.Counter(m[1] for m in on[x["b"]])), near_here=near(on[x["a"]]), near_there=near(on[x["b"]]),
                      sh_floor=dict(collections.Counter(m[4] for m in sh)), dry=rr[0]["dry"] if rr else None, since_other=float(x["t0"] - cl[z[-1]]) if len(z) else None,
                      stay=float(b.S[x["k"]]["tb"] - b.S[x["k"]]["ta"]), share=r.share[x["b"]], phase=((x["t0"] - off) % P) / P, x=float(xx),
                      seen_there=None if x["b"] not in r.seen else r.t - r.seen[x["b"]][0]))
    out["changes"] = C
    n = len(C)
    for way in (None, 194, 231):
        c = [q for q in C if way is None or q["a"] == way]
        m = len(c)
        print(f"\n changes {'both ways' if way is None else str(way) + ' -> ' + str(HOME[1] if way == 194 else 194)}: {m}; how {dict(collections.Counter(q['kind'] for q in c))}")
        print(f"   live mobs on the floor gone to: {dict(sorted(collections.Counter(q['there'] for q in c).items()))} (none {sum(q['there'] == 0 for q in c) / m:.0%}); nearest of them "
              f"{L.qs([q['near_there'] for q in c], 0)} px sideways; kinds {sum((collections.Counter({k: v for k, v in q['kinds_there'].items()}) for q in c), collections.Counter())}")
        print(f"   live mobs on the floor left: {dict(sorted(collections.Counter(q['here'] for q in c).items()))}; nearest {L.qs([q['near_here'] for q in c], 0)} px; left with one "
              f"{sum(q['here'] > 0 for q in c) / m:.1%}; left with a mob shootable from where we stood, any floor {sum(q['sh'] > 0 for q in c) / m:.1%} (on the floor left "
              f"{sum(q['sh_floor'].get(q['a'], 0) > 0 for q in c) / m:.1%})")
        print(f"   seconds with nothing shootable before it {L.qs([q['dry'] for q in c], 1)}; the stay {L.qs([q['stay'] for q in c], 1)} s; since the last cast on the other {L.qs([q['since_other'] for q in c], 1)} s; "
              f"the other floor's share in view {L.qs([q['share'] for q in c], 2)}, last in view {L.qs([q['seen_there'] for q in c], 1)} s before")
        k = collections.Counter(("other has a mob" if q["there"] else "other empty") + ", " + ("this one empty" if not q["here"] else "this one not") for q in c)
        print("   ", {a: f"{v} ({v / m:.0%})" for a, v in k.items()})
    ph = np.exp(2j * np.pi * np.array([q["phase"] for q in C]))
    print(f"   respawn phase of the changes: resultant {abs(ph.mean()):.2f} (by chance p95 {np.sqrt(3 / n):.2f}); by sixths {np.histogram([q['phase'] for q in C], 6, (0, 1))[0].tolist()}")
    out["phase_resultant"] = [float(abs(ph.mean())), float(np.sqrt(3 / n))]
    ds = [q["stay"] for q in C]
    print(f"   the stays' spread: SD / mean {np.std(ds) / np.mean(ds):.2f}")
    out["stay_cv"] = float(np.std(ds) / np.mean(ds))
    # the moments it could have changed and did not: other has a mob, this one empty
    z = [r for r in rows if r["here"] == 0 and r["there"] > 0]
    print(f"   time spent with this floor empty and the other holding a live mob: {len(z) / 2:.0f} s of {len(rows) / 2:.0f}")
    return rows, d


def place(b, ask, rows, out):
    from neuro.track.graph import Graph
    g = Graph.for_map(b.map, L.ROOT / "assets" / "mcw", edges=False)
    W = ask.W
    lr = longrest(b)
    tt = b.T[b.idx]
    R = {}
    strips = []
    for f in HOME:
        x0, x1, y = b.outl[f]
        e = np.arange(x0, x1 + 60, 60)
        on = (b.floor == f) & (b.stay >= 0) & ~lr & np.isfinite(b.x) & (b.pl == b.STAND)
        T = np.histogram(b.x[on], e, weights=b.dt[on])[0]
        cs = [b.x[c["i"]] for c in b.casts if c["floor"] == f and not cut(b, c["t"])]
        C = np.histogram(cs, e)[0]
        kx = []
        for k in b.kills:
            if k["cast"] is not None and k["vic"] and k["vic"][4] == f:
                i = b.casts[k["cast"]]["i"]
                m = next((m for m in b.mobs[min(i // 6, len(b.mobs) - 1)] if m[0] == k["vic"][0]), None)
                if m:
                    kx.append(m[2])
        KX = np.histogram(kx, e)[0]
        rp = sorted({round(float(r.x)) for r in g.ropes if x0 - 20 <= r.x <= x1 + 20 and r.top - 30 <= y <= r.bottom + 90})
        sp = sorted(round(float(v)) for v, n in zip(W.px, W.pn) if b.rep.get(int(n)) == f)
        # where we stand while nothing is shootable
        q = [r for r in rows if r["f"] == f and r["sh"] == 0]
        wx = []
        for r in q:
            i = L.ix(b, r["t"])
            j, k = max(0, i - 15), min(b.n - 1, i + 15)
            if abs(b.x[k] - b.x[j]) <= 12 and b.stay[i] >= 0:
                wx.append(float(b.x[i]))
        WX = np.histogram(wx, e, weights=np.full(len(wx), .5))[0]
        spans = []
        for s in b.S:
            if s["node"] == f and s["tb"] - s["ta"] >= 2:
                v = b.x[s["ia"]:s["ib"] + 1]
                v = v[np.isfinite(v)]
                turns = 0
                lo = hi = v[0]
                dr = 0
                for z in v[::6]:
                    if dr >= 0 and z < hi - 150:
                        turns += dr != 0
                        dr, lo = -1, z
                    elif dr <= 0 and z > lo + 150:
                        turns += dr != 0
                        dr, hi = 1, z
                    hi, lo = max(hi, z) if dr >= 0 else hi, min(lo, z) if dr <= 0 else lo
                spans.append((np.ptp(v) / (x1 - x0), turns, s["tb"] - s["ta"]))
        near = lambda v, P: [min(abs(z - p) for p in P) for z in v] if P else []  # noqa: E731
        uni = np.random.default_rng(0).uniform(x0, x1, 4000)
        R[str(f)] = d = dict(bins=e[:-1].tolist(), time=T.round(1).tolist(), casts=C.tolist(), kills_at=KX.tolist(), still_nothing=WX.tolist(), ropes=rp, spawn_points=sp,
                             span=L.q([s[0] for s in spans]), turns=dict(collections.Counter(s[1] for s in spans)), n_stays=len(spans), x_time=L.q(b.x[on], 0), x_casts=L.q(cs, 0),
                             still_x=L.q(wx, 0), still_to_rope=L.q(near(wx, rp), 0), uniform_to_rope=L.q(near(uni, rp), 0), still_to_spawn=L.q(near(wx, sp), 0),
                             uniform_to_spawn=L.q(near(uni, sp), 0), still_s=float(len(wx) / 2), nothing_s=len(q) / 2)
        print(f"\n floor {f} ({x0:.0f}..{x1:.0f}), ropes at {rp}, spawn points {sp}")
        print("   x from    " + " ".join(f"{v:5.0f}" for v in e[:-1]))
        for nm, v in (("time %", 100 * T / T.sum()), ("casts %", 100 * C / C.sum()), ("killed %", 100 * KX / max(1, KX.sum())), ("waiting s", WX)):
            print(f"   {nm:9s} " + " ".join(f"{z:5.1f}" for z in v))
        print(f"   x of the time {L.qs(b.x[on], 0)}; of the casts {L.qs(cs, 0)}")
        print(f"   stays of 2 s or more: {len(spans)}; the share of the platform's length covered in one {L.qs([s[0] for s in spans])}; turns of 150 px inside it {dict(sorted(d['turns'].items()))}")
        print(f"   nothing shootable {len(q) / 2:.0f} s, standing still in {len(wx) / 2:.0f} s of it, at x {L.qs(wx, 0)}; to the nearest rope {L.qs(near(wx, rp), 0)} (a random place p50 "
              f"{np.median(near(uni, rp)) if rp else float('nan'):.0f}); to the nearest spawn point {L.qs(near(wx, sp), 0)} (random p50 {np.median(near(uni, sp)):.0f})")
        strips.append((f, x0, x1, y, e, T / T.sum(), C / C.sum(), KX / max(1, KX.sum()), WX / max(1, WX.sum()), rp, sp))
    out["place"] = R
    # the picture
    z = 1.9
    X0 = min(s[1] for s in strips) - 60
    im = np.full((860, int((max(s[2] for s in strips) - X0 + 60) * z), 3), 255, np.uint8)
    cv2.putText(im, "K4: share per 60 px of each platform. grey time standing, blue casts, orange killed mobs, purple waiting still with nothing shootable; | rope, dot spawn point", (10, 24), 0, .5, 0, 1, cv2.LINE_AA)
    for k, (f, x0, x1, y, e, T, C, KX, WX, rp, sp) in enumerate(sorted(strips, key=lambda s: s[3])):
        base = 400 + 420 * k
        P = lambda x: int((x - X0) * z)  # noqa: E731
        for v, col, o in ((T, (150, 150, 150), 0), (C, (200, 120, 40), 1), (KX, (40, 130, 235), 2), (WX, (170, 60, 140), 3)):
            for a, h in zip(e[:-1], v):
                cv2.rectangle(im, (P(a) + 6 + 25 * o, base - int(h * 1400)), (P(a) + 28 + 25 * o, base), col, -1)
        cv2.line(im, (P(x0), base + 4), (P(x1), base + 4), (60, 60, 60), 5)
        for r in rp:
            cv2.line(im, (P(r), base - 330), (P(r), base + 30), (60, 160, 60), 2)
        for s in sp:
            cv2.circle(im, (P(s), base + 16), 6, (40, 40, 220), -1, cv2.LINE_AA)
        cv2.putText(im, f"floor {f}", (P(x1) - 90, base + 34), 0, .55, 0, 1, cv2.LINE_AA)
    cv2.imwrite(str(L.OUT / f"platform_{b.s}.png"), im)


def outings(b, ask, out):
    runs, cur = [], []
    for s in b.S:
        if s["node"] in HOME:
            if cur:
                runs.append(cur)
            cur = []
        else:
            cur.append(s)
    if cur:
        runs.append(cur)
    # stands under 0.3 s on the way are passed over
    res = []
    ct = [c["t"] for c in b.casts]
    P = []
    for r in runs:
        k0 = b.S.index(r[0])
        x = b.X[k0 - 1] if k0 else None
        if x is None:
            continue
        n = bisect.bisect_left(ct, x["t0"]) - 1
        while n >= 0 and b.casts[n]["floor"] not in HOME:
            n -= 1
        td = min(b.casts[n]["end"], x["t0"]) if n >= 0 else x["t0"]
        nx = b.casts[n + 1] if n + 1 < len(b.casts) else None
        P.append((r, x, n, td, nx))
    S1, S2, SA = (ask.look.snaps(v) for v in ([p[3] for p in P], [p[1]["t0"] for p in P], [float(b.T[p[1]["i1"]]) for p in P]))
    for (r, x, n, td, nx), s1, s2, sa in zip(P, S1, S2, SA):
        t1 = r[-1]["tb"]
        i = L.ix(b, td)
        f = int(b.floor[i])
        if f not in HOME:
            f = x["a"]
        gone = {k["vic"][0] for k in b.kills if k["cast"] == n and k["vic"]}
        kills = [k for k in b.kills if k["cast"] is not None and x["t0"] <= b.casts[k["cast"]]["t"] <= t1 + .3]
        d = dict(t=round(td, 1), t_leave=round(x["t0"], 1), away_s=round(t1 - x["t0"], 1), src=x["a"], first=r[0]["node"], floors=[s["node"] for s in r], kind=x["kind"], casts=sum(x["t0"] <= t <= t1 for t in ct),
                 kills=len(kills), kills_on=dict(collections.Counter(int(k["vic"][4]) for k in kills if k["vic"])), next_cast=nx and int(nx["floor"]))
        for nm, s, tt in (("decision", s1, td), ("leaving", s2, x["t0"])):
            if s.blind:
                continue
            d[nm] = {str(g): sum(m[4] == g for m in s.live if m[0] not in gone) for g in (*HOME, *NEXT, 16)}
            d[nm + "_seen_before"] = {str(g): (round(s.t - s.seen[g][0], 1), s.seen[g][1]) for g in (*NEXT, 16) if g in s.seen}
            j = L.ix(b, tt)
            o, seen = ask.at(s, f, b.x[j], b.y[j], None, gone)
            d[nm + "_says"] = {k: [int(q) for q in v[:2]] for k, v in o.items()}
        d["found_on_arrival"] = None if sa.blind else sum(m[4] == r[0]["node"] for m in sa.live)
        res.append(d)
        print("  ", json.dumps(d, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    out["outings"] = res
    dst = [d["next_cast"] if d["next_cast"] not in HOME else d["first"] for d in res]
    for nm in ("decision_says", "leaving_says"):
        for p in ("seen first", "draft", "nearest"):
            a = [d[nm][p] for d in res if nm in d]
            z = [q for q, d in zip(dst, res) if nm in d]
            print(f"  {nm} {p}: that floor first {sum(o[:1] == [q] for o, q in zip(a, z))} of {len(a)}, first two {sum(q in o for o, q in zip(a, z))}, any floor off the two {sum(o[0] not in HOME for o in a)}")


def neighbours(b, ask, d, out):
    lr = longrest(b)
    W = ask.W
    ts = np.arange(b.T[0] + 2, b.T[-1] - 2, .5)
    S = ask.look.snaps(ts)
    tot = 0
    A = {f: collections.Counter() for f in NEXT}
    D = collections.defaultdict(list)
    for t, r in zip(ts, S):
        i = L.ix(b, t)
        if r.blind or int(b.floor[i]) not in HOME or lr[i] or cut(b, t):
            continue
        tot += 1
        for f in NEXT:
            ms = [m for m in r.live if m[4] == f]
            A[f]["in view half or more"] += r.share[f] >= .5
            A[f]["any of it in view"] += r.share[f] > 0
            A[f]["a live mob seen"] += len(ms) > 0
            A[f]["mobs"] += len(ms)
            A[f]["one shootable from where we stand"] += len(shootable(ms, b.x[i], b.y[i])) > 0
    vf = collections.Counter()
    for k in b.kills:
        if k["cast"] is None or not k["vic"]:
            continue
        c = b.casts[k["cast"]]
        if c["floor"] in HOME:
            vf[(int(c["floor"]), int(k["vic"][4]) if k["vic"][4] else 0)] += 1
    out["kills_from_home"] = {str(k): v for k, v in vf.items()}
    print("  kills cast from home, (from, mob's floor):", dict(vf))
    et = np.array([k["t"] for k in b.kills])
    for f in NEXT:
        a = A[f]
        cl = W.cx[ask.look.cells[f]]
        y = b.outl[f][2]
        z = [q for q in d["deaths"] if cl.min() - 40 <= q["x"] <= cl.max() + 40 and abs(q["y"] - y) <= 45]
        ours = sum(((et >= q["t"] - .9) & (et <= q["t"] + .2)).any() for q in z)
        home = [int(b.floor[L.ix(b, q["t"])]) in HOME for q in z]
        out.setdefault("neighbours", {})[str(f)] = dict({k: v / tot for k, v in a.items()}, deaths=len(z), deaths_with_our_exp=int(ours), deaths_while_we_were_home=int(sum(home)))
        print(f"  {f}: from home, half or more in view {a['in view half or more'] / tot:.0%} of the time (any of it {a['any of it in view'] / tot:.0%}); a live mob seen on it {a['a live mob seen'] / tot:.0%}, mean "
              f"{a['mobs'] / tot:.2f}; one shootable from where we stand {a['one shootable from where we stand'] / tot:.1%}; deaths seen there {len(z)}, {ours} with our EXP, {sum(home)} of them while we were home")
    # time with home empty and a neighbour holding a live mob
    c = collections.Counter()
    for t, r in zip(ts, S):
        i = L.ix(b, t)
        if r.blind or int(b.floor[i]) not in HOME or lr[i] or cut(b, t):
            continue
        h = any(m[4] in HOME for m in r.live)
        q = any(m[4] in NEXT for m in r.live)
        c["home has a live mob" if h else "home empty, a neighbour has one" if q else "both empty"] += .5
    out["home_empty"] = dict(c)
    print("  seconds:", dict(c))


def main(s):
    b = L.bundle(s)
    ask = Ask(b)
    out = {}
    print("== 1 changes")
    rows, d = changes(b, ask, out)
    print("\n== 2 the place inside a platform")
    place(b, ask, rows, out)
    print("\n== 3 outings")
    outings(b, ask, out)
    print("\n== 4 policies")
    out["policies"] = policies(b, ask, HOME)
    print("\n== 5 neighbours")
    neighbours(b, ask, d, out)
    (L.OUT / f"platform_{s}.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:2] == ["policies"]:
        res = {}
        for s in sys.argv[2:]:
            b = L.bundle(s)
            print(f"\n#### {s}")
            res[s] = policies(b, Ask(b), HOME if s == "K4" else None)
        (L.OUT / "policies.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "K4")
