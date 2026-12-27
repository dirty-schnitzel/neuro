"""WHERE THE USER MAKES THEIR STAND on a raised floor, against every other place of that floor at that moment (CF, K3).

    python tools/brain/cf_spot_place.py         -> careful/cf_spot_place.json, prints

Definitions of visit, stand, mob: cf_spot_lib.py. THE MOMENT td = 0.5 s before the stand's first frame, not before the arrival. PLACES = every 20 px of the floor.
stay = the stand's place is within 60 px of where he was at td's stay-point (the arrival for a first stand, the stand before else): he did not go anywhere;
moved = farther: he went to a place. A PERCENTILE = the share of the floor's places a score puts below the chosen one (ties half): chance 0.50.
SCORES (higher = better; mob = live, not doomed, on this floor):
  far        the body gap to the nearest mob, cut at 400        far(shoot)  the same to the nearest shootable mob on any floor
  one side   all mobs on one side of the place (or none)        gap mid     minus the distance to the middle of the widest gap (mobs and the floor's ends)
  end        minus the distance to the nearer end of the floor  back        one side AND no mob between the place and the end behind: minus the distance to that end
  reach      live mobs in the reach (any floor in the band)     work        minus |distance to the nearest shootable mob - D|, D fitted on K3 (px)
  near us    minus the distance to where we were at td          rope        minus the distance to the nearest rope's top on this floor
  habit      the density of the stands' places on that floor on the OTHER capture (kernel 40 px)
  habit own  the same from the other half (odd / even visits) of the same capture
CLOGIT     a conditional logit over the places with all scores (z-scaled), ridge 1; the gain = mean log-likelihood over the uniform guess, trained on one capture, graded on
           the other (and on odd / even visits); `without` = the gain lost when a score is taken out.
"""
import json

import numpy as np

import cf_spot_lib as Z
from cf_spot_lib import HALF, R, q

STEP = 20.0
FE = ("far", "far shoot", "one side", "gap mid", "end", "back", "reach", "work", "near us", "rope", "habit")


def scores(z, f, i, x0, hab, D):
    a, b = z.ends[f]
    P = np.arange(a + 10, b - 9, STEP)
    own = z.mobs(i, own=f)
    al = z.mobs(i)
    fy = np.interp(P, *z.a.lines[f][:2])
    ox = np.array([m[1] for m in own])
    oh = np.array([HALF[m[4]] for m in own])
    n = len(P)
    S = {}
    S["far"] = np.minimum(R, np.min(np.maximum(0, np.abs(ox[None] - P[:, None]) - oh), axis=1)) if len(own) else np.full(n, R)
    d = np.array([[abs(m[1] - p) if -130 <= m[2] - y <= 80 else 1e9 for m in al] for p, y in zip(P, fy)]) if al else np.full((n, 1), 1e9)
    nr = d.min(1)
    S["far shoot"] = np.minimum(nr, R)
    S["reach"] = (d <= R).sum(1).astype(float)
    S["work"] = -np.abs(np.minimum(nr, 2 * R) - D)
    l_, r_ = (ox[None] < P[:, None]).sum(1) if len(own) else np.zeros(n), (ox[None] >= P[:, None]).sum(1) if len(own) else np.zeros(n)
    S["one side"] = ((l_ == 0) | (r_ == 0)).astype(float)
    e = np.r_[a, np.sort(ox), b]
    k = int(np.argmax(np.diff(e)))
    S["gap mid"] = -np.abs(P - (e[k] + e[k + 1]) / 2)
    S["end"] = -np.minimum(P - a, b - P)
    S["back"] = -np.where((l_ == 0) & (r_ == 0), np.minimum(P - a, b - P), np.where(l_ == 0, P - a, np.where(r_ == 0, b - P, b - a)))
    S["near us"] = -np.abs(P - x0)
    tops = [float(x) for x, nd in zip(z.a.g.rope_x, z.a.g.rope_top_node) if z.a.rep.get(int(nd), int(nd)) == f]
    S["rope"] = -np.min([np.abs(P - t) for t in tops], axis=0) if tops else np.zeros(n)
    S["habit"] = sum(np.exp(-0.5 * ((P - h) / 40) ** 2) for h in hab[f]) / max(1, len(hab[f])) if len(hab[f]) else np.zeros(n)
    return P, S


def pct(s, k):
    return float((s < s[k]).mean() + 0.5 * ((s == s[k]).sum()) / len(s))


def rows(z, hab, D, hab_half=None):
    out = []
    for g in z.G:
        v = z.V[g["v"]]
        prev = next((h for h in z.G if h["v"] == g["v"] and h["n"] == g["n"] - 1), None)
        x0 = prev["x"] if prev else v["x"]
        i = max(v["ia"], z.ix(g["t0"] - 0.5))
        x_now = float(z.x[i])
        P, S = scores(z, g["f"], i, x_now, hab, D)
        k = int(np.argmin(np.abs(P - g["x"])))
        if hab_half:
            S["habit own"] = scores(z, g["f"], i, x_now, hab_half[g["v"] % 2], D)[1]["habit"]
        own = z.mobs(i, own=g["f"])
        sh = z.shootable(i, g["f"], g["x"])
        bg = sorted((max(0.0, abs(m[1] - g["x"]) - HALF[m[4]]), m) for m in own)
        toward = [b for b, m in bg if m[5] * np.sign(g["x"] - m[1]) > 15]
        L, R_ = sum(m[1] < g["x"] for m in own), sum(m[1] >= g["x"] for m in own)
        a, b = z.ends[g["f"]]
        tops = [float(x) for x, nd in zip(z.a.g.rope_x, z.a.g.rope_top_node) if z.a.rep.get(int(nd), int(nd)) == g["f"]]
        out.append(dict(g=g, first=g["n"] == 0, moved=abs(g["x"] - x0) > 60, P=P, S=S, k=k, i=i, n_own=len(own), n_reach=len(sh), near=bg[0][0] if bg else None, nkind=bg[0][1][4] if bg else None,
                        toward=toward[0] if toward else None, L=L, Rr=R_, end=min(g["x"] - a, b - g["x"]), endrel=min(g["x"] - a, b - g["x"]) / (b - a), rope=min(abs(g["x"] - t) for t in tops) if tops else None,
                        best_far=float(S["far"].max()), arr=v["by"], dt=g["t0"] - v["ta"], near_sh=min((abs(m[1] - g["x"]) for m in sh), default=None),
                        how=how(z, g, v)))
    return out


def how(z, g, v):
    """the last way into the stand: a jump key's flight, or on foot; `landed` = he came onto the floor there"""
    if g["i"] - v["ia"] <= 3:
        return "landed there"
    seg = z.a.pl[max(v["ia"], g["i"] - 20):g["i"] + 6]
    return "jump" if (seg == z.cp.AIR).mean() > 0.3 else "walk"


def fit(Q, fe, l2=1.0, mu=None):
    X = [np.stack([r["S"][f] for f in fe], 1) for r in Q]
    if mu is None:
        A = np.concatenate(X)
        mu = (A.mean(0), A.std(0) + 1e-9)
    X = [(x - mu[0]) / mu[1] for x in X]
    w = np.zeros(len(fe))
    for _ in range(60):
        g, H = -l2 * w, -l2 * np.eye(len(fe))
        for x, r in zip(X, Q):
            u = x @ w
            p = np.exp(u - u.max())
            p /= p.sum()
            m = p @ x
            g += x[r["k"]] - m
            H -= (x * p[:, None]).T @ x - np.outer(m, m)
        s = np.linalg.solve(H, g)
        w -= s
        if np.abs(s).max() < 1e-6:
            break
    return w, mu


def grade(Q, fe, w, mu):
    G, C = [], []
    for r in Q:
        x = (np.stack([r["S"][f] for f in fe], 1) - mu[0]) / mu[1]
        u = x @ w
        p = np.exp(u - u.max())
        p /= p.sum()
        G.append(np.log(p[r["k"]] * len(p)))
        C.append(pct(u, r["k"]))
    return float(np.mean(G)), float(np.mean(C))


def main():
    zz = {s: Z.load(s) for s in ("K3", "CF")}
    hab = {s: {f: [g["x"] for g in zz[s].G if g["f"] == f] for f in Z.RAISED} for s in zz}
    half = {s: {b: {f: [g["x"] for g in zz[s].G if g["f"] == f and g["v"] % 2 != b] for f in Z.RAISED} for b in (0, 1)} for s in zz}
    best = max(range(40, 400, 20), key=lambda D: np.mean([pct(r["S"]["work"], r["k"]) for r in rows(zz["K3"], hab["CF"], D) if r["moved"]]))
    print("work: D fitted on K3's moved stands =", best, "px")
    RW = {s: rows(zz[s], hab["CF" if s == "K3" else "K3"], best, half[s]) for s in zz}
    out = {}
    for sel, fn in (("first stand of a visit", lambda r: r["first"]), ("first, moved > 60 px from the arrival", lambda r: r["first"] and r["moved"]), ("later stands, moved", lambda r: not r["first"] and r["moved"]),
                    ("all moved", lambda r: r["moved"])):
        print(f"\n=== {sel}")
        for s in zz:
            Q = [r for r in RW[s] if fn(r)]
            n = len(Q)
            c = lambda f: Z.pc(sum(map(f, Q)), n)  # noqa: E731
            import collections
            print(f" {s} n {n}; by", dict(collections.Counter(r["how"] for r in Q)), "arrived", dict(collections.Counter(r["arr"] for r in Q)))
            print("   from the arrival s", q([r["dt"] for r in Q], 1), "| nearest mob on the floor, body gap", q([r["near"] for r in Q]), "| nearest coming toward", q([r["toward"] for r in Q]))
            print("   nearest shootable |dx|", q([r["near_sh"] for r in Q]), "| in reach", q([r["n_reach"] for r in Q]), "| best 'far' the floor had", q([r["best_far"] for r in Q]))
            print("   no mob on the floor", c(lambda r: r["n_own"] == 0), "one side only", c(lambda r: r["n_own"] > 0 and min(r["L"], r["Rr"]) == 0), "both sides", c(lambda r: min(r["L"], r["Rr"]) > 0),
                  "| end within 60 px", c(lambda r: r["end"] <= 60), "| rope top within 40 px", c(lambda r: r["rope"] is not None and r["rope"] <= 40), "| end px", q([r["end"] for r in Q]))
            res = {}
            for f in FE + ("habit own",):
                v = [pct(r["S"][f], r["k"]) for r in Q]
                w = [pct(r["S"][f], r["k"]) for r in Q if r["n_own"] >= 1]
                lo, hi = Z.boot(v, [r["g"]["t0"] // 60 for r in Q])
                res[f] = (float(np.mean(v)), float(lo), float(hi), float(np.mean(w)) if w else None)
            print("   percentile [90 %] (only with a mob on the floor):", "; ".join(f"{f} {m:.2f} [{lo:.2f}, {hi:.2f}] ({w:.2f})" for f, (m, lo, hi, w) in res.items()))
            out[f"{sel} | {s}"] = dict(n=n, pct=res)
    print("\n=== conditional logit, gain over the uniform guess (nats a stand) / percentile")
    for sel, fn in (("all stands", lambda r: True), ("moved", lambda r: r["moved"])):
        Q = {s: [r for r in RW[s] if fn(r)] for s in zz}
        for tr, te in (("K3", "CF"), ("CF", "K3"), ("K3", "K3"), ("CF", "CF")):
            if tr == te:
                A, B = [r for r in Q[tr] if r["g"]["v"] % 2], [r for r in Q[tr] if not r["g"]["v"] % 2]
            else:
                A, B = Q[tr], Q[te]
            w, mu = fit(A, FE)
            g, p = grade(B, FE, w, mu)
            alone = {f: grade(B, (f,), *fit(A, (f,)))[0] for f in FE}
            less = {f: g - grade(B, tuple(x for x in FE if x != f), *fit(A, tuple(x for x in FE if x != f)))[0] for f in FE}
            print(f" {sel}: {tr} -> {te} n {len(A)} / {len(B)}: gain {g:.2f} pct {p:.2f}; weights", {f: round(float(x), 2) for f, x in zip(FE, w)})
            print("      alone", {f: round(x, 2) for f, x in alone.items()}, "\n      lost without", {f: round(x, 2) for f, x in less.items()})
            out[f"clogit {sel} {tr}->{te}"] = dict(gain=g, pct=p, w=dict(zip(FE, map(float, w))), alone=alone, less=less)
    # the same places
    print("\n=== the stands' places by floor (20 px)")
    for f in Z.RAISED:
        for s in zz:
            x = [r["g"]["x"] for r in RW[s] if r["g"]["f"] == f]
            print(f, [round(e) for e in zz[s].ends[f]], s, "n", len(x), np.histogram(x, np.linspace(*zz[s].ends[f], 11))[0])
    json.dump(out, open(Z.L.CAREFUL / "cf_spot_place.json", "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
