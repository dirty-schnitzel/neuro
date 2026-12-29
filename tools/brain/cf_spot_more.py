"""THE COST of the careful play and the other careful habits (CF, K3).

    python tools/brain/cf_spot_more.py         -> careful/cf_spot_more.json, prints

keys check   the travelling jump-shots that were hit: did the keys say travelling too (a hit in the air throws an in-place jump 90 px and more)
policy       hits the jump-shots of one capture would have taken with the other's choice of travelling / in place in the same situation (cf_spot_shot's model and
             the pooled hit rates by d and d0)
cost         EXP a play minute = casts a minute x kills a cast x EXP a kill, and the play time by class (mv_a_lib), each class's seconds a minute; between floors: the time
             on a rope standing still (under 6 px of climb in 0.5 s) and moving. `priced` = the seconds more or less x K3's EXP a second
order        casts with 2 or more shootable mobs (surviving, in the reach) of which one is wounded (struck by one of our stars, not dead): which one the cast went for
after a hit  the contact -> the next cast, and whether our gap to that mob grew over the 1.0 s from 0.6 s after the contact
closing in   the moments (once a visit per 3 s) on a raised floor with 2 or more surviving mobs of it within 200 px of body: left the floor within 2 s?
arrival      mobs on the floor and the nearest one's gap at the first frame on it; the first cast after it
"""
import bisect
import collections
import json

import numpy as np

import cf_spot_lib as Z
import cf_spot_shot as SH
from cf_spot_lib import HALF, pc, q


def main():
    zz = {s: Z.load(s) for s in ("K3", "CF")}
    play = {s: float(z.a.dt[z.d.play].sum()) / 60 for s, z in zz.items()}
    V = {s: [r for r in SH.table(z) if r["by"] == "place"] for s, z in zz.items()}
    out = {}
    print("== keys check: hit travelling shots by what the keys say")
    for s, z in zz.items():
        ct = {round(c["t"], 4): c for c in z.d.casts}
        for nm, f in (("hit", lambda r: r["go"] and r["hit"]), ("travelling, not hit", lambda r: r["go"] and not r["hit"])):
            k = collections.Counter(ct[round(r["t"], 4)]["kkey"] for r in V[s] if f(r))
            print("  ", s, nm, dict(k))
    print("== policy")
    pool = [r for s in V for r in V[s]]
    rt = {}
    for k, (p, r_, nm) in enumerate(SH.DB):
        G = [r["hit"] for r in pool if r["go"] and p <= r["d"] < r_]
        P = [r["hit"] for r in pool if not r["go"] and p <= r["d0"] < r_]
        rt[k] = (np.mean(G) if G else 0, np.mean(P) if P else 0)
    for tr, te in (("K3", "CF"), ("CF", "K3")):
        w = SH.logit(SH.X(V[tr]), np.array([r["go"] for r in V[tr]], float))
        p = 1 / (1 + np.exp(-SH.X(V[te]) @ w))
        g = np.array([rt[SH.b_(r["d"], SH.DB)][0] for r in V[te]])
        h = np.array([rt[SH.b_(r["d0"], SH.DB)][1] for r in V[te]])
        y = np.array([r["go"] for r in V[te]], float)
        a, b = float((p * g + (1 - p) * h).sum()), float((y * g + (1 - y) * h).sum())
        print(f"   {te}'s {len(y)} jump-shots: real {sum(r['hit'] for r in V[te])}, by the rates with its own choices {b:.1f}, with {tr}'s choices {a:.1f} -> {(a - b) / play[te] * 60:+.1f} hits an hour")
    print("== for the shots the 30 px rule stops: the other ways out")
    for s, z in zz.items():
        Q = [r for r in V[s] if r["go"] and r["d"] < 30]
        n = len(Q)
        bk = []
        for r in Q:
            c = next(c for c in z.d.casts if abs(c["t"] - r["t"]) < 1e-3)
            i = z.ix(c["flight"][0])
            x = float(z.x[i]) - np.sign(c["dx_j"]) * SH.HOP
            f = r["floor"]
            ok = f in z.ends and z.ends[f][0] <= x <= z.ends[f][1] or f not in z.ends
            g = min((abs(m[1] + m[5] * SH.AIR - x) - HALF[m[4]] for m in z.mobs(i, own=f, t=c["t"] + .01)), default=999)
            bk.append(ok and g >= 30)
        print("  ", s, "n", n, "in place safe (d0 >= 30)", pc(sum(r["d0"] >= 30 for r in Q), n), "| in place not safe but a hop the other way is", pc(sum(r["d0"] < 30 and b for r, b in zip(Q, bk)), n),
              "| neither", pc(sum(r["d0"] < 30 and not b for r, b in zip(Q, bk)), n), "| hits by these", [sum(r["hit"] for r, b in zip(Q, bk) if t(r, b)) for t in (lambda r, b: r["d0"] >= 30, lambda r, b: r["d0"] < 30 and b, lambda r, b: r["d0"] < 30 and not b)])
    print("== cost")
    C = {}
    for s, z in zz.items():
        a, d = z.a, z.d
        exp = sum(k["exp"] for k in d.kills) / play[s]
        r = dict(exp=exp, casts=len(d.casts) / play[s], kpc=len(d.kills) / len(d.casts), epk=sum(k["exp"] for k in d.kills) / len(d.kills))
        for c in ("shoot", "trip+", "trip-", "approach", "search", "runup", "pass", "wait0", "wait1", "buff", "knock", "lost", "redo", "unmeant", "loot"):
            r["s " + c] = float(a.dt[(a.cl == c) & d.play].sum()) / play[s]
        rope = (a.pl == z.cp.ROPE) & d.play
        y = np.nan_to_num(a.y, nan=0)
        w = 15
        still = np.zeros(a.n, bool)
        still[w:-w] = np.abs(y[2 * w:] - y[:-2 * w]) <= 6
        r["s rope still"], r["s rope moving"] = float(a.dt[rope & still].sum()) / play[s], float(a.dt[rope & ~still].sum()) / play[s]
        r["trips a min"] = len(a.X) / play[s]
        r["s a trip"] = (r["s trip+"] + r["s trip-"]) / r["trips a min"]
        r["casts a shoot s"] = len(d.casts) / (r["s shoot"] * play[s])
        for f, nm in ((None, "all"), (17, "ground"), (1, "raised")):
            M = d.play & ((a.floor == 17) if f == 17 else (a.floor != 17) if f == 1 else True)
            e = sum(k["exp"] for k in d.kills if M[z.ix(k["t"])])
            r["exp/min " + nm] = e / (float(a.dt[M].sum()) / 60)
        C[s] = r
    for k in C["K3"]:
        x, y_ = C["K3"][k], C["CF"][k]
        pr = f"   priced {-(y_ - x) * C['K3']['exp'] / 60:+.0f} EXP a minute" if k.startswith("s ") and k != "s a trip" and k not in ("s shoot",) else ""
        print(f"   {k:16} K3 {x:8.2f}  CF {y_:8.2f}  {y_ - x:+.2f}{pr}")
    out["cost"] = C
    for s, z in zz.items():
        a, d = z.a, z.d
        print(f"== {s}")
        # order of targets
        struck = {}
        N = collections.Counter()
        for c in d.casts:
            if c["ok"] and c["how"] in ("kill", "react") and c["tg"] is not None:
                i = c["i"]
                ms = [m for m in z.mobs(i, t=c["t"] - 1e-3) if abs(m[1] - c["x"]) <= 400 and -130 <= m[2] - c["gy"] <= 80]
                tg = next((m for m in ms if m[0] == c["tg"]), None)
                if tg is not None and len(ms) >= 2:
                    ms.sort(key=lambda m: abs(m[1] - c["x"]))
                    near, wd = ms[0], [m for m in ms if m[0] in struck and c["t"] - struck[m[0]] < 20]
                    N["2+"] += 1
                    N["nearest"] += tg[0] == near[0]
                    if wd and near[0] not in [m[0] for m in wd]:
                        N["a wounded one is not the nearest"] += 1
                        N["-> the wounded"] += tg[0] in [m[0] for m in wd]
                        N["-> the nearest"] += tg[0] == near[0]
                        cl = abs(near[1] - c["x"]) - HALF[near[4]] < 100
                        N["   the nearest under 100 px"] += cl
                        N["   -> the nearest"] += cl and tg[0] == near[0]
                    L_ = [m for m in ms if (m[1] - c["x"]) > 0]
                    if L_ and len(L_) < len(ms):
                        N["on both sides"] += 1
                        N["-> the nearer side"] += np.sign(tg[1] - c["x"]) == np.sign(near[1] - c["x"])
            if c["tg"] is not None and c["how"] in ("react",):
                struck[c["tg"]] = c["t"]
        print("   order:", dict(N))
        # distance of the target, floor of the target
        G = [c for c in d.casts if c["how"] in ("kill", "react") and c["tdx"] is not None]
        o = [z.mobs(c["i"], t=c["t"] - 1e-3) for c in G]
        oth = [next((m[3] != c["floor"] for m in ms if m[0] == c["tg"]), None) for c, ms in zip(G, o)]
        ks = [x for x in oth if x is not None]
        print("   the target's distance", q([abs(c["tdx"]) for c in G]), "| on another floor", pc(sum(ks), len(ks)))
        rr = [x for x, c in zip(oth, G) if x is not None and c["floor"] != 17]
        print("      from a raised floor: on another floor", pc(sum(rr), len(rr)), np.round(Z.boot(rr, [c["t"] // 60 for x, c in zip(oth, G) if x is not None and c["floor"] != 17]), 2))
        # after a hit
        dl, aw = [], []
        for h in z.h.hits:
            k = bisect.bisect_right(z.ct, h["t"] + 0.05)
            if k < len(z.ct):
                dl.append(z.ct[k] - h["t"])
            tr = z.tr.get(h["mob"], {})
            i, j = z.ix(h["t"] + 0.6), z.ix(h["t"] + 1.6)
            ti, tj = next((tr[k] for k in range(i, i + 12) if k in tr), None), next((tr[k] for k in range(j, j - 24, -1) if k in tr), None)
            if ti and tj:
                aw.append(abs(tj[0] - z.x[j]) - abs(ti[0] - z.x[i]))
        print("   after a hit: the next cast s", q(dl, 2), "| the gap's change 0.6 -> 1.6 s after", q(aw), "grew by 30+", pc(sum(x > 30 for x in aw), len(aw)))
        # closing in
        mom, left, k2 = 0, 0, collections.Counter()
        for v in z.V:
            last = -9
            for i in range(v["ia"], v["ib"], 6):
                t = float(z.T[i])
                if t - last < 3:
                    continue
                ms = [m for m in z.mobs(i, own=v["f"]) if abs(m[1] - z.x[i]) - HALF[m[4]] <= 200]
                if len(ms) >= 2:
                    last = t
                    sd = len({np.sign(m[1] - z.x[i]) for m in ms}) == 2
                    lf = v["tb"] - t <= 2.0
                    k2[("both sides" if sd else "one side", "left" if lf else "stayed")] += 1
        print("   two or more within 200 px:", {a_: pc(k2[(a_, "left")], k2[(a_, "left")] + k2[(a_, "stayed")]) for a_ in ("one side", "both sides")}, f"moments an hour {sum(k2.values()) / play[s] * 60:.0f}")
        # arrival
        for by in ("rope up", "other ways"):
            A = [v for v in z.V if (v["by"] == "rope up") == (by == "rope up")]
            nm = [z.mobs(v["ia"], own=v["f"]) for v in A]
            gp = [min((abs(m[1] - v["x"]) - HALF[m[4]] for m in ms), default=None) for v, ms in zip(A, nm)]
            fc = [z.ct[v["casts"][0]] - v["ta"] for v in A if v["casts"]]
            print(f"   arrival by {by}: n {len(A)}; mobs on the floor mean {np.mean([len(m) for m in nm]):.2f}, none {pc(sum(not m for m in nm), len(A))}; nearest gap {q([max(0, g) for g in gp if g is not None])}, under 60 px {pc(sum(g is not None and g < 60 for g in gp), len(A))}; first cast s {q(fc, 2)}")
            mv = [any(g["v"] == k and g["n"] == 0 and abs(g["x"] - v["x"]) <= 60 for g in z.G) for k, v in enumerate(z.V) if v in A]
            print("      made the first stand where he arrived", pc(sum(mv), len(mv)))
        # a hop with no shot
        f = [x for x in z.h.fl if not x["shot"]]
        print(f"   same-floor hops without a shot {len(f)} = {len(f) / play[s]:.2f} a minute; casts by kind on raised floors", {k: pc(n, sum(c['floor'] != 17 for c in d.casts)) for k, n in collections.Counter(c["kind"] for c in d.casts if c["floor"] != 17).most_common()})
        nm = [g for g in z.G if g["n"] == 0]
        print("   moved > 60 px from the arrival to the first stand", pc(sum(abs(g["x"] - z.V[g["v"]]["x"]) > 60 for g in nm), len(nm)), np.round(Z.boot([abs(g["x"] - z.V[g["v"]]["x"]) > 60 for g in nm], [g["t0"] // 60 for g in nm]), 2),
              "| stands a visit", round(len(z.G) / len(nm), 2))
    json.dump(out, open(Z.L.CAREFUL / "cf_spot_more.json", "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
