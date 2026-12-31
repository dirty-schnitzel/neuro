"""Movement plan, B2, a map of two kinds (K3, K4): the block by kind, whose number the capacity is, the mix; and the waiting
clock against a fixed beat, nothing refitted.

    python tools/brain/mv_b2_kinds.py K3        (mv_b2_belief.py first)      -> B2/kinds.json
  speeds       a kind's walk from its tracks (0.5 s steps seen)
  block        spawns / point-rounds of the waiting clock's rounds: free, own kind < 100 px, only the other kind < 100 px; all
               floors, without the half-blind floors, and only the points that have ever had the other kind near
  whose        births of a kind in view at a round against two rules: OWN = its own kind's deaths x its free points in view / its free
               points on the map; SHARED = all deaths x the same free points in view / all free points. Poisson log-likelihood
  clock        every pause (7.083 s with no known death) as in mv_b2_clock; the free run from the first birth against fixed beats
"""
import json
from collections import Counter, defaultdict

import numpy as np

import mv_b2_lib as L

BLIND = {"K3": (60,)}
EXPK = {39: 18, 58: 29}                                         # The Murky Swamp II


def kills_by_kind(d):
    from mv_b_model import A
    ex = {}
    for k in {p["kind"] for p in d["pts"]}:
        m = json.loads((A.parent / "mobs" / str(k) / "mob.json").read_text(encoding="utf-8"))
        ex[int(m["info"]["exp"])] = k
    return [(e[0], ex[int(round(e[1]))]) for e in d["exp"] if e[1] and int(round(e[1])) in ex]


def speeds(d):
    V = defaultdict(list)
    for i, (f, x, y, s, st) in d["tr"].items():
        if i in d["births"] and len(f) > 60:
            j = np.arange(0, len(f) - 30, 30)
            k = s[j] & s[j + 30] & (st[j] == 0) & (f[j + 30] - f[j] == 30)
            V[d["births"][i]["kind"]] += list(np.abs(x[j + 30] - x[j])[k] * 2)
    return {k: dict(q=L.pc(v), standing=round(float(np.mean(np.array(v) < 10)), 2), moving_p50=round(float(np.median([a for a in v if a > 40]))), n=len(v)) for k, v in V.items()}


def main():
    names = L.args(("K3",))
    from mv_b2_clock import P7, clusters, deaths, nxt, use
    use()
    from mv_b2_belief import deaths_by_kind
    from mv_b_points import uniform
    for n in names:
        d, R, view, rows = L.tab(n)
        r = dict(speeds={str(k): v for k, v in speeds(d).items()})
        blind = BLIND.get(n, ())
        f = lambda z: [int(sum(x["spawn"] for x in z)), len(z), round(float(np.mean([x["spawn"] for x in z])), 3) if z else None]  # noqa: E731
        ever = {x["p"] for x in rows if x["near_other"] < 100}
        kd = [p["kind"] for p in d["pts"]]
        groups = [("all", rows), ("without the half-blind floors", [x for x in rows if x["node"] not in blind]), ("only the points that had the other kind near", [x for x in rows if x["p"] in ever])]
        groups += [(f"points of kind {k}, seeing floors", [x for x in rows if kd[x["p"]] == k and x["node"] not in blind]) for k in sorted(set(kd))]
        for nm, G in groups:
            q = r["block: " + nm] = {}
            q["free of both"] = f([x for x in G if x["near"] >= 100 and x["near_other"] >= 100])
            q["own kind < 100"] = f([x for x in G if x["near"] < 100])
            q["own kind < 100, not the other"] = f([x for x in G if x["near"] < 100 and x["near_other"] >= 100])
            q["only the other kind < 100"] = f([x for x in G if x["near"] >= 100 and x["near_other"] < 100])
            q["only the other kind < 50"] = f([x for x in G if x["near"] >= 100 and x["near_other"] < 50])
            q["free, own earlier mob alive"] = f([x for x in G if x["near"] >= 100 and x["state"] == "alive"])
            q["free, dead < 5 s"] = f([x for x in G if x["near"] >= 100 and x["state"] == "dead" and x["age"] < 5])
            q["free, dead >= 5 s"] = f([x for x in G if x["near"] >= 100 and x["state"] == "dead" and x["age"] >= 5])
            q["draw"] = uniform(G, np.random.default_rng(1), len(d["pts"])) if len(G) > 50 else None
        r["points that had the other kind near"] = {int(p): [kd[p], f([x for x in rows if x["p"] == p and x["near"] >= 100 and x["near_other"] < 100])] for p in sorted(ever)}
        # whose number is it
        D, DK = deaths(d), deaths_by_kind(d)
        kinds = sorted(set(kd))
        fk = {int(k): v for k, v in json.loads((L.OUT2 / "belief.json").read_text(encoding="utf-8"))[n]["free points by kind (belief), p50"].items()}
        FA = sum(fk.values())
        kall = np.histogram(D, np.r_[-9, R])[0]
        for nm, bl in (("all floors", ()), ("without the half-blind floors", blind)):
            for k in kinds:
                fr, sp = np.zeros(len(R)), np.zeros(len(R))
                for x in rows:
                    if kd[x["p"]] == k and x["near"] >= 100 and x["node"] not in bl:
                        fr[x["r"]] += 1
                        sp[x["r"]] += x["spawn"]
                own = np.histogram(DK[k], np.r_[-9, R])[0]
                eo, es = own * fr / fk[k], kall * fr / FA
                ok = fr > 0
                ll = lambda e: float((sp[ok] * np.log(np.maximum(e[ok], .02)) - np.maximum(e[ok], .02)).sum())  # noqa: E731
                sc = lambda e: e * sp[ok].sum() / e[ok].sum()  # noqa: E731
                z = {}
                for a, m_ in (("no death of its kind, some of the other", (own == 0) & (kall > 0)), ("deaths of its kind only", (own > 0) & (kall == own)), ("both", (own > 0) & (kall > own))):
                    m_ = m_ & ok
                    z[a] = dict(rounds=int(m_.sum()), births=int(sp[m_].sum()), own=round(float(eo[m_].sum()), 1), shared=round(float(es[m_].sum()), 1))
                r[f"whose: kind {k}, {nm}"] = dict(births=int(sp.sum()), own=round(float(eo.sum()), 1), shared=round(float(es.sum()), 1), loglik_shared_less_own=round(ll(es) - ll(eo), 1),
                                                   the_same_scaled_to_the_total=round(ll(sc(es)) - ll(sc(eo)), 1), **z)
        # the mix, 5 minutes a block: kills, births seen, live mobs seen on the seeing floors
        T = d["T"]
        live = defaultdict(lambda: np.zeros(int(T[-1] // 300) + 1))
        for i, (fi, x, y, s, st) in d["tr"].items():
            if i in d["births"]:
                j = (fi % 30 == 0) & s & (st != 1)
                np.add.at(live[d["births"][i]["kind"]], (T[fi[j]] // 300).astype(int), 1)
        r["by 5 minutes"] = [dict(t=300 * a, kills={int(k): int(((DK[k] >= 300 * a) & (DK[k] < 300 * a + 300)).sum()) for k in kinds},
                                  births_seen={int(k): int(sum(b["kind"] == k and b["point"] is not None and 300 * a <= b["t"] < 300 * a + 300 for b in d["births"].values())) for k in kinds},
                                  live_on_screen={int(k): round(float(live[k][a] / 600), 2) for k in kinds}) for a in range(int(T[-1] // 300) + 1)]
        # after the user killed mostly one kind: the kind of the births, the kind of the free points in view then
        mix = defaultdict(lambda: np.zeros(4))
        for q in range(8, len(R)):
            w = [int(((DK[k] > R[q - 8]) & (DK[k] <= R[q])).sum()) for k in kinds]
            if sum(w) >= 6:
                a = w[-1] / sum(w)
                b = "under 1/3" if a < 1 / 3 else "over 2/3" if a > 2 / 3 else "between"
                v = [x for x in rows if x["r"] == q and x["near"] >= 100]
                mix[b] += [1, sum(x["spawn"] for x in v if kd[x["p"]] == kinds[-1]), sum(x["spawn"] for x in v), sum(x["spawn"] for x in v) * np.mean([kd[x["p"]] == kinds[-1] for x in v]) if v else 0]
        r[f"share of kind {kinds[-1]} in the kills of the last 8 rounds -> births seen"] = {k: dict(rounds=int(v[0]), births_of_it=int(v[1]), births=int(v[2]), expected_by_the_free_points_in_view=round(float(v[3]), 1)) for k, v in mix.items()}
        # the clock
        c, m = clusters(d)
        Fr, q = [], c[0]
        while q < T[-1] + 8:
            Fr.append(q)
            q = nxt(q, D)
        Fr = np.array(Fr)
        near = lambda A: np.abs(A[None] - c[:, None]).min(1)  # noqa: E731
        e = near(Fr)
        fixed = near(np.arange(c[0], T[-1] + 8, P7))
        best = max((float((near(np.arange(c[0] + o, T[-1] + 16, p) - 0) < .5).mean()), p, o) for p in np.arange(7.0, 7.2, .004) for o in np.arange(0, 7.2, .25))
        x = (c - Fr[np.abs(Fr[None] - c[:, None]).argmin(1)])
        r["free run"] = dict(clusters=len(c), rule=round(float((e < .5).mean()), 3), fixed_7083=round(float((fixed < .5).mean()), 3), best_fixed_beat_fitted_on_the_births=[round(best[0], 3), round(best[1], 3)],
                             chance=round(1 / P7, 3), stretches=[(int(a[0][0]), int(a[-1][0]), len(a), round(float(np.median([z[1] for z in a])), 2)) for a in _runs(list(zip(c, x)))])
        # cluster to the next one over a pause
        o = []
        for a, b in zip(c, c[1:]):
            q, wait = a, 0
            while True:
                q2 = nxt(q, D)
                if q2 > b + P7 / 2:
                    break
                wait += q2 - q > P7 + .5
                q = q2
            if q > a and wait:
                o.append((b - q, float((b - a + P7 / 2) % P7 - P7 / 2)))
        o = np.array(o)
        r["birth cluster to the next one, over a pause"] = dict(n=len(o), rule_within_05=int((np.abs(o[:, 0]) < .5).sum()), fixed_within_05=int((np.abs(o[:, 1]) < .5).sum()), rule_errors=[round(float(z), 2) for z in o[:, 0]], fixed_errors=[round(float(z), 2) for z in o[:, 1]])
        ks = kills_by_kind(d)
        h = (T[-1] - T[0]) / 3600
        r["kills by kind"] = {int(k): v for k, v in Counter(k for _, k in ks).items()}
        r["exp an hour"] = round(sum(e_[1] for e_ in d["exp"] if e_[1] and e_[1] > 0) / h)
        print("==", n)
        for k, v in r.items():
            print("  ", k)
            for a in (v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else [("", v)]):
                print("      ", *a)
        L.save("kinds", n, r)


def _runs(z):
    out = [[z[0]]]
    for a in z[1:]:
        if abs(a[1] - out[-1][-1][1]) > .5:
            out.append([])
        out[-1].append(a)
    return out


if __name__ == "__main__":
    main()
