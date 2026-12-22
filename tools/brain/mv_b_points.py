"""Movement plan, measurement B, questions 1, 3, 5: per spawn point the time from a death to the next spawn seen there
(Kaplan-Meier: a point that left the view at a round is censored at its last watched round), whether the points of a
round are a random subset of the free ones, how far mobs get from their point and whether they leave their platform, and
the kills of other players.

    python tools/brain/mv_b_points.py          -> OUT/points.json
"""
import json
from collections import Counter, defaultdict

import numpy as np

from mv_b_data import CAPS, OUT, load
from mv_b_rounds import table


def pc(v, q=(0, 10, 25, 50, 75, 90, 100)):
    return np.percentile(v, q).round(1).tolist() if len(v) else None


def waits(d, R, view, rows):
    """[(seconds death -> the next spawn there, or to the last watched round; True = seen)]."""
    st = {(x["r"], x["p"]): x for x in rows}
    out = []
    num = {p["i"]: k for k, p in enumerate(d["pts"])}
    for x in d["deaths"]:
        b = d["births"].get(x["id"])
        if b is None or b["point"] is None:
            continue
        p, r = num[b["point"]], int(np.searchsorted(R, x["t"]))
        last = None
        while r < len(R) and view[r, p]:
            last = r
            if st[r, p]["spawn"]:
                break
            r += 1
        if last is not None:
            out.append((R[last] - x["t"], bool(st[last, p]["spawn"])))
    return out


def km(w):
    t = np.array([a for a, _ in w])
    e = np.array([b for _, b in w])
    S, res = 1.0, {}
    for u in np.sort(np.unique(t[e])):
        S *= 1 - ((t == u) & e).sum() / (t >= u).sum()
        res[u] = S
    k = np.array(list(res)), np.array(list(res.values()))
    q = {}
    for lv in (.9, .75, .5, .25, .1):
        i = np.nonzero(k[1] <= lv)[0]
        q[f"{100 - int(lv * 100)} % refilled by"] = round(float(k[0][i[0]]), 1) if len(i) else None
    return q


def uniform(rows, rng, npts):
    """Are the points a round fills a random subset of the free ones in view? Each point's spawns against the sum of
    (spawns in the round / free points in view), and 2,000 random draws of the same rounds."""
    by = defaultdict(list)
    for x in rows:
        if x["near"] >= 100:
            by[x["r"]].append((x["p"], x["spawn"]))
    def stat(o, e):
        m = e > 0
        return float(((o[m] - e[m]) ** 2 / e[m]).sum())
    o, e = np.zeros(npts), np.zeros(npts)
    L = []
    for v in by.values():
        p = np.array([a for a, _ in v])
        k = sum(b for _, b in v)
        e[p] += k / len(p)
        o[p[[b for _, b in v]]] += 1
        if k:
            L.append((p, k))
    s0 = stat(o, e)
    sims = []
    for _ in range(2000):
        q = np.zeros(npts)
        for p, k in L:
            q[rng.choice(p, k, replace=False)] += 1
        sims.append(stat(q, e))
    ratio = {int(i): (int(o[i]), round(float(e[i]), 1)) for i in np.argsort(-(o - e) ** 2 / np.maximum(e, .5))[:6]}
    # rank by index: do low indices go first? the mean index rank of the filled among the free
    rk = [np.mean([np.argsort(np.argsort(a))[j] / max(1, len(a) - 1) for j in range(len(a)) if b[j]])
          for a, b in (([p for p, _ in v], [s for _, s in v]) for v in by.values()) if any(b) and len(b) > 1]
    return dict(chi2=s0, sim_p50_p95=np.percentile(sims, [50, 95]).round(1).tolist(), p=float(np.mean(np.array(sims) >= s0)),
                odd_points=ratio, mean_index_rank=(round(float(np.mean(rk)), 3), len(rk)))


def spread(d):
    """|x - the point's x| of the mobs born in view at a known point, by their age, up to 0.6 s before their death."""
    P = {p["i"]: p for p in d["pts"]}
    dt = {x["id"]: x["t"] for x in d["deaths"]}
    out = defaultdict(list)
    sp = []
    for b in d["births"].values():
        if b["point"] is None:
            continue
        f, x, y, s, st = d["tr"][b["id"]]
        t = d["T"][f] - b["t"]
        end = dt.get(b["id"], 1e9) - b["t"] - .6
        for a in (1, 3, 7, 14, 21, 30, 45, 60, 90):
            k = int(np.searchsorted(t, a))
            if k < len(t) and a < end and s[k]:
                out[a].append(abs(x[k] - P[b["point"]]["x"]))
    return {a: dict(n=len(v), p=pc(v), within100=round(float(np.mean(np.array(v) < 100)), 2)) for a, v in out.items()}


def leaves(cap):
    """Tracks (the kept replay's own, with the tracker's node) that stand >= 1 s on two platforms."""
    import capload
    c = capload.Cap(cap)
    if not any(c.mobs):
        return None
    L = defaultdict(list)
    for i, m in enumerate(c.mobs):
        for z in m:
            if z[5] in ("live", "hit") and z[4]:
                q = L[z[0]]
                if q and q[-1][0] == z[4]:
                    q[-1][1] += 1
                    q[-1][3:] = [z[2], z[3]]
                else:
                    q.append([z[4], 1, c.T[i], z[2], z[3]])
    cases, n, secs = [], 0, 0
    for m, q in L.items():
        q = [a for a in q if a[1] >= 60]
        if not q:
            continue
        n += 1
        secs += sum(a[1] for a in q) / 60
        for a, b in zip(q, q[1:]):
            if a[0] != b[0]:
                cases.append((m, round(float(b[2]), 2), int(a[0]), int(b[0]), round(a[3]), round(a[4]), round(b[3]), round(b[4])))
    return dict(tracks=n, mob_seconds=round(secs), changes=len(cases), cases=cases[:40])


def others(d):
    """The deaths by who, a 5-minute block; other players' tags in view."""
    T, res = d["T"], []
    has = np.array([len(p) > 0 for p in d["pl"]]) if d["pl"] and any(d["pl"]) else None
    for a in np.arange(0, T[-1], 300):
        c = Counter(x["by"] for x in d["deaths"] if a <= x["t"] < a + 300)
        m = (T >= a) & (T < a + 300)
        res.append(dict(t=float(a), us=c["us"], another=c["another"], unknown=c["unknown"],
                        player_tag_share=round(float(has[m].mean()), 2) if has is not None else None))
    return res


if __name__ == "__main__":
    rng, out, pool = np.random.default_rng(1), {}, defaultdict(list)
    for n in CAPS:
        d, R, view, rows = table(n)
        w = waits(d, R, view, rows)
        pool["Ant" if n[0] == "M" else "Line 1"] += w
        u = uniform(rows, rng, len(d["pts"]))
        s, l, o = spread(d), leaves(d["cap"]), others(d)
        seen = [a for a, b in w if b]
        out[n] = dict(deaths_with_point=len(w), refills_seen=len(seen), seen_waits=pc(seen), km=km(w), uniform=u, spread=s,
                      leaves=l, others=o)
        print(f"== {n}: {len(w)} deaths with a known point watched >= 1 round, {len(seen)} refills seen; seen waits {pc(seen)}; KM {km(w)}")
        print("   random subset?", u)
        print("   spread", {a: (v["n"], v["p"][3], v["p"][5], v["p"][6], v["within100"]) for a, v in s.items()})
        print("   leaves", l and {k: v for k, v in l.items() if k != "cases"}, (l or {}).get("cases", [])[:12])
        print("   who kills (us/another/unknown, tag share)", [(z["us"], z["another"], z["unknown"], z["player_tag_share"]) for z in o])
    for k, w in pool.items():
        out["pooled " + k] = dict(n=len(w), seen=sum(b for _, b in w), km=km(w))
        print(k, len(w), sum(b for _, b in w), km(w))
    (OUT / "points.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
