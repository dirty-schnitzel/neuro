"""Movement plan, S2: A RECORDING NOTHING WAS FITTED OR CHOSEN ON (N5), and which mob is shot first.

    python tools/brain/mv_s2_fresh.py stay [N5]      the FROZEN staying rules (S2/stay_frozen_K4.json, the K4 report's numbers) on it
    python tools/brain/mv_s2_fresh.py kinds [N5]     the kind of shot fitted on the others, with and without JJ2; by the target's blows
    python tools/brain/mv_s2_fresh.py choice [N5 K3 K4]   which mob first

choice  the moments: a cast that hit, nothing wounded alive in reach, two or more live free mobs in the band within reach.
        1 which SIDE (mobs on both): is it the side of the nearest / the richest / the fewest blows / the most EXP a blow / the
          side already faced (the last walk key 0.6 s before the cast's key, or the jump's)
        2 IN FRONT, among the mobs on the side shot at: is the target the nearest there? (the game may pick this one)
        3 a conditional logit over all the mobs in reach: distance (reaches), behind the side faced, blows, EXP, EXP a blow; each
          alone beside distance + behind; 90 % by redrawing 60-second blocks. Only moments with two kinds of different blows.
"""
import collections
import json
import sys

import numpy as np

import mv_s2_kinds as SK
import mv_s2_lib as L
import mv_s2_rule as RU
import mv_s2_stay as ST

OUT = {}


def stay(s):
    Z = json.loads((L.OUT / "stay_frozen_K4.json").read_text(encoding="utf-8"))
    R = ST.moments(s)
    W = {"geo": (), "geo+tough": ("tough",), "geo+blows": ("blows",), "geo+kmax": ("kmax",)}
    for pop, ok in (("every hit", lambda r: True), ("kill", lambda r: not r["lives"]), ("lives", lambda r: r["lives"])):
        fit = "kill" if pop == "kill" else "every hit"
        for lab, f in (("all", lambda r: True), ("toughest left: 1 blow", lambda r: np.exp(r["kmax"]) < 1.5), ("toughest left: 2 blows", lambda r: 1.5 <= np.exp(r["kmax"]) < 2.4),
                       ("toughest left: 3 blows", lambda r: np.exp(r["kmax"]) >= 2.4), ("floors under 1000 px", lambda r: np.exp(r["len"]) * 600 < 1000),
                       ("floors over 1000 px", lambda r: np.exp(r["len"]) * 600 >= 1000), ("1 mob on the level", lambda r: r["n"] == 1), ("2+ mobs", lambda r: r["n"] >= 2)):
            V = [r for r in R if ok(r) and f(r)]
            if len(V) < 8:
                print(f"{pop:9s} {lab:24s} n {len(V)}")
                continue
            y = np.array([r["y"] for r in V])
            o = dict(n=len(V), real=round(100 * y.mean(), 1), ci=SK.ci(y, [r["blk"] for r in V]), bare=round(ST.loss(np.full(len(y), y.mean()), y), 3))
            for k, w in W.items():
                b = np.array(list(Z[f"{fit} all {k}"].values()))
                p = ST.prob(ST.X(V, w), b)
                o[k] = (round(100 * float(p.mean()), 1), round(ST.loss(p, y), 3))
            OUT[f"stay {s} {pop} {lab}"] = o
            print(f"{pop:9s} {lab:24s} " + " ".join(f"{k} {v}" for k, v in o.items()))
    d, _, _, _ = SK.prepare(s, False)
    # the same share with the spot in the character's own units
    for px in (15, 19, 25, 30, 40):
        z = [c for c in d.casts if c["on"] and c["nx"] is not None and c["nx"]["ok"] and c.get("kill") is None and c["how"] == "react"]
        print("spot within", px, "px, target lives:", SK.pc(sum(abs(c["nx"]["x"] - c["x"]) <= px and abs(c["nx"]["gy"] - c["gy"]) <= 30 for c in z), len(z)), "n", len(z))


def kinds(s):
    S = ["REF", "K1", "K2", "K3", "K4", "M1", "M2", "M3", "JJ2"]
    D = {z: RU.rows(z, True) for z in S + [s]}
    R = D[s]
    y = np.array([r["y"] for r in R])
    blk = np.array([r["blk"] for r in R])
    sel = {"all": lambda r: True, "1 blow": lambda r: r["K"] < 1.5, "2 blows": lambda r: 1.5 <= r["K"] < 2.4, "3 blows": lambda r: r["K"] >= 2.4,
           "2+ blows": lambda r: r["K"] >= 1.5}
    for title, tr in (("without N5", S), ("without N5 and JJ2", S[:-1]), ("K1-K4 only", ["K1", "K2", "K3", "K4"])):
        T = [(r, len(D[z])) for z in tr for r in D[z]]
        w = np.array([1 / np.sqrt(n) for _, n in T])
        Rt = [r for r, _ in T]
        yt = np.array([r["y"] for r in Rt])
        P = {k: RU.fit(RU.X(Rt, k), yt, w)(RU.X(R, k)) for k in ("hab", "+K", "+near")}
        fold = {k: i % 5 for i, k in enumerate(np.random.default_rng(0).permutation(np.unique(blk)))}
        f = np.array([fold[k] for k in blk])
        for nm in ("own", "flat"):
            p = np.zeros((len(y), 5))
            for i in range(5):
                a = f != i
                p[~a] = RU.fit(RU.X([r for r, u in zip(R, a) if u], "+K"), y[a])(RU.X([r for r, u in zip(R, a) if not u], "+K")) if nm == "own" \
                    else np.bincount(y[a], minlength=5) / a.sum()
            P[nm] = p
        for lab, fn in sel.items():
            m = np.array([fn(r) for r in R])
            if m.sum() < 10:
                continue
            print(f"-- fitted {title}; {lab}: n {m.sum()}, real {'/'.join(f'{100 * v:.0f}' for v in np.bincount(y[m], minlength=5)[:4] / m.sum())}")
            for k, p in P.items():
                z = RU.score(p[m], y[m])
                OUT[f"kinds {s} {title} {lab} {k}"] = dict(z, n=int(m.sum()))
                print(f"     {k:6s} loss {z['loss']:.3f} TV {z['TV']:.3f} predicts {'/'.join(f'{v:.0f}' for v in z['pred'][:4])}")


def clogit(M, feats, l2=0.3):
    b = np.zeros(len(feats))
    for _ in range(60):
        g, H = -l2 * b, l2 * np.eye(len(b))
        for m in M:
            X = m["X"][:, feats]
            p = np.exp(X @ b - (X @ b).max())
            p /= p.sum()
            mu = p @ X
            g += X[m["y"]] - mu
            H += (X * p[:, None]).T @ X - np.outer(mu, mu)
        b += np.linalg.solve(H, g)
    ll = 0
    for m in M:
        v = m["X"][:, feats] @ b
        ll -= v[m["y"]] - np.log(np.exp(v - v.max()).sum()) - v.max()
    return b, ll / len(M)


def choice(s):
    d, _, _, doomed = SK.prepare(s, False)
    a, KD = d.a, d.info["KD"]
    rid = lambda k: d.root.get(k, k)  # noqa: E731
    K = {}
    for i in KD:
        z = [k["sure"] for k in d.kills if k["mob"] is not None and k["chain"] and k["ekind"] == i]
        K[i] = float(np.mean(z)) if z else 1.0
    wd = sorted((t, 1 if k == "right" else -1) for k in ("left", "right") for t, _ in a.c.pr.get(k, []))
    ws = [z[0] for z in wd]
    mid = {m[0] for ms in a.cp.mobs[::30] for m in ms}
    M = []
    for c in d.casts:
        if not c["on"] or c["how"] not in ("kill", "react"):
            continue
        C = [m for m in a.cp.mobs[c["i"]] if m[5] in L.LIVE and doomed.get(rid(m[0]), 1e9) >= c["t"] - 1e-6 and abs(m[2] - c["x"]) <= d.R * 1.08
             and -130 <= m[3] - c["gy"] <= 80]
        ids = [rid(m[0]) for m in C]
        if len(C) < 2 or c["tg"] not in ids or any(i in c["wounded_before"] for i in ids):
            continue
        j = np.searchsorted(ws, c["t"] - 0.6) - 1
        f0 = wd[j][1] if j >= 0 else c["f"]
        dx = np.array([m[2] - c["x"] for m in C])
        k, ex = np.array([K[m[1]] for m in C]), np.array([KD[m[1]]["exp"] for m in C], float)
        X = np.stack([np.abs(dx) / d.R, dx * f0 < 0, np.log(k), np.log(ex), np.log(ex / k), np.abs([m[3] - c["gy"] for m in C]) > 40], 1).astype(float)
        M.append(dict(X=X, y=ids.index(c["tg"]), dx=dx, k=k, ex=ex, blk=int(c["t"] // 60), f0=f0, t=c["t"]))
    print(f"\n== {s}: first shots with 2+ unwounded mobs in reach: {len(M)}; kinds {({KD[i]['name']: (round(K[i], 1), KD[i]['exp']) for i in KD})}")
    mixed = [m for m in M if m["k"].max() - m["k"].min() >= 0.6]
    print("   with kinds of different blows:", len(mixed))
    r = dict(n=len(M), mixed=len(mixed))
    for lab, MM in (("all", M), ("mixed", mixed)):
        if len(MM) < 8:
            continue
        T = collections.Counter()
        both = [m for m in MM if (m["dx"] > 0).any() and (m["dx"] < 0).any()]
        for m in both:
            sd = np.sign(m["dx"])
            g = sd[m["y"]]
            best = {"nearest": np.argmin(np.abs(m["dx"])), "most EXP": None, "most EXP a blow": None, "fewest blows": None}
            for nm, v in (("most EXP", m["ex"]), ("most EXP a blow", m["ex"] / m["k"]), ("fewest blows", -m["k"])):
                top = {sd[i] for i in range(len(v)) if v[i] >= v.max() - 1e-9}
                if len(top) == 1:
                    T[nm, "n"] += 1
                    T[nm, "yes"] += g in top
            cnt = {x: (sd == x).sum() for x in (1, -1)}
            if cnt[1] != cnt[-1]:
                T["more mobs", "n"] += 1
                T["more mobs", "yes"] += cnt[g] > cnt[-g]
            T["nearest", "n"] += 1
            T["nearest", "yes"] += sd[best["nearest"]] == g
            T["faced", "n"] += 1
            T["faced", "yes"] += m["f0"] == g
        print(f"   {lab}: mobs on both sides {len(both)}; the side shot is the side of: " + ", ".join(f"{k} {T[k, 'yes']}/{T[k, 'n']} = {SK.pc(T[k, 'yes'], T[k, 'n'])} %"
                                                                                                    for k in ("nearest", "faced", "more mobs", "most EXP", "most EXP a blow", "fewest blows")))
        r[f"{lab} sides"] = {k: [T[k, "yes"], T[k, "n"]] for k in ("nearest", "faced", "more mobs", "most EXP", "most EXP a blow", "fewest blows")}
        fr = [(m, [i for i in range(len(m["dx"])) if m["dx"][i] * m["dx"][m["y"]] > 0]) for m in MM]
        fr = [(m, i) for m, i in fr if len(i) >= 2]
        if fr:
            near = sum(min(i, key=lambda j: abs(m["dx"][j])) == m["y"] for m, i in fr)
            gap = [abs(m["dx"][m["y"]]) - min(abs(m["dx"][j]) for j in i) for m, i in fr]
            print(f"   {lab}: 2+ mobs on the side shot at {len(fr)}: the nearest there {near} = {SK.pc(near, len(fr))} %; when not, it is farther by px {L.qs(L.q([g for g in gap if g > 0], 0))}")
            r[f"{lab} front nearest"] = [near, len(fr)]
        if len(MM) < 20:
            continue
        names = ["distance", "behind", "log blows", "log EXP", "log EXP/blow", "another height"]
        rng = np.random.default_rng(0)
        for f in ([0, 1], [0, 1, 2], [0, 1, 3], [0, 1, 4], [0, 1, 2, 3]):
            if lab == "all" and s in ("K1", "K2", "REF") and len(f) > 2:
                continue
            b, ll = clogit(MM, f)
            by = collections.defaultdict(list)
            for m in MM:
                by[m["blk"]].append(m)
            B = list(by.values())
            bs = [clogit([m for i in rng.integers(0, len(B), len(B)) for m in B[i]], f)[0] for _ in range(200)]
            lo, hi = np.percentile(bs, [5, 95], axis=0)
            print(f"   {lab} logit loss {ll:.3f}: " + ", ".join(f"{names[i]} {v:+.2f} [{x:+.2f}, {z:+.2f}]" for i, v, x, z in zip(f, b, lo, hi)))
            r[f"{lab} logit {' + '.join(names[i] for i in f)}"] = dict(loss=round(ll, 3), b=np.round(b, 2).tolist(), lo=np.round(lo, 2).tolist(), hi=np.round(hi, 2).tolist())
    OUT[f"choice {s}"] = r


if __name__ == "__main__":
    what = sys.argv[1]
    for s in sys.argv[2:] or ["N5"]:
        {"stay": stay, "kinds": kinds, "choice": choice}[what](s)
    (L.OUT / f"fresh_{what}.json").write_text(json.dumps(OUT, indent=1, default=float), encoding="utf-8")
