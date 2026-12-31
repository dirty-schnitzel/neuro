"""Movement plan, measurement A2: CAN A 10-MINUTE HUNT BE HELD AGAINST 10 MINUTES OF THE USER? The proposed rule tried on the user.

    python tools/brain/mv_a2_gate2.py      # -> A2/gate2.json, prints

  main floors  the floors with 10 % of play or more. A `main visit` = the stays on one of them, short stands on other floors between
               two of its stays joined; it ends when the user stands on another main floor. Its length = first to last frame on it,
               rests out. On N5 half of all visits are steps of 100 px on the way: `visit` counts them, this does not
  the rule     a hunt passes a row when its whole-hunt value lies between the lowest and the highest of the reference's 2-minute pieces
  tried on     every 10 play minutes (steps of 2 minutes) of REF, K1, K2, K3, K4 as the reference, every other 10 minutes of ...
               same       the same capture that do not overlap it
               other day  REF against K1 (one map, one character, 12 days apart), both ways
               other map  REF / K1 against K2, K3, K4 (one character, other ways of hunting): what the rule should catch
"""
import bisect
import collections
import json
import sys

import numpy as np

import mv_a2_gate as G
from mv_a2_lib import OUT, load
from mv_a_budget import journeys

GATE = ("kills a minute", "EXP an hour", "casts a kill", "floor changes a minute", "main changes a minute", "visit s, p50", "main visit s, p50", "main visit s, mean", "kills a visit", "kills a main visit",
        "visits with none %", "main visits with none %", "shooting %", "approach %", "travelling %", "waiting %", "waiting + stood by a mob %", "left with a mob shootable %", "main left with a mob %")


def main_visits(a):
    m = a.cl != "rest"
    P = a.dt[m].sum()
    big = [f for f in set(a.floor.tolist()) if a.dt[m & (a.floor == f)].sum() / P >= .1]
    st = [s["ia"] for s in a.S]
    kn = collections.Counter(bisect.bisect_right(st, a.ix(a.casts[k["cast"]]["start"])) - 1 for k in a.kills if k["cast"] is not None)
    V = []
    for i, s in enumerate(a.S):
        if s["node"] in big and not (V and V[-1]["node"] == s["node"]):
            V.append(dict(node=s["node"], ia=s["ia"], ta=s["ta"], tb=s["tb"], ib=s["ib"], k=0))
        if V:
            V[-1]["k"] += kn[i]
            if s["node"] == V[-1]["node"]:
                V[-1]["tb"], V[-1]["ib"] = s["tb"], s["ib"]
    for v in V:
        v["s"] = v["tb"] - v["ta"] - sum(max(0, min(y, v["tb"]) - max(x, v["ta"])) for x, y, _ in a.rests)
    return big, V


def value(a, C, w0, w1):
    r = G.piece(a, w0, w1, C)
    V = [v for v in a.V if w0 <= C[v["ia"]] < w1 and a.cl[v["ia"]] != "rest"]
    mn = r["minutes"]
    r["main changes a minute"] = round(len(V) / mn, 2)
    r["main visit s, p50"], r["main visit s, mean"] = (round(float(f([v["s"] for v in V])), 2) if V else None for f in (np.median, np.mean))
    r["kills a main visit"] = round(float(np.mean([v["k"] for v in V])), 2) if V else None
    r["main visits with none %"] = round(100 * float(np.mean([v["k"] == 0 for v in V])), 1) if V else None
    r["main left with a mob %"] = round(100 * float(np.mean([a.M["shoot"][v["ib"]] > 0 for v in V])), 1) if V else None
    r["n"]["main visits"] = len(V)
    return r


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    R, W, P2, A = {}, {}, {}, {}
    for s in ("N5", "REF", "K1", "K2", "K3", "K4"):
        a = load(s)
        a.JJ = [j for j in journeys(a, (a.t0, a.t1 + 1)) if j["rest"] == 0]
        big, a.V = main_visits(a)
        C = np.cumsum(np.where(a.cl != "rest", a.dt, 0))
        tot = C[-1]
        P2[s] = [value(a, C, w, min(w + 120, tot + 1)) for w in np.arange(0, tot, 120) if min(tot, w + 120) - w >= 96]
        if s == "N5":
            whole = value(a, C, 0, tot + 1)
            wm = value(a, C, 0, tot + 1)["n"]
            print("N5 main floors", big, "n", wm)
            for k in GATE:
                v = [p[k] for p in P2[s]]
                x = np.array([z for z in v if z is not None], float)
                R[k] = dict(whole=whole[k], min=float(x.min()), max=float(x.max()), sd=round(float(x.std(ddof=1)), 2), each=v)
                print(f"  {k:30s} {whole[k]!s:>8} | {x.min():8} .. {x.max():8} | {v}")
            print("  n by piece", [p["n"] for p in P2[s]])
            print("  EXP / kills by blows a piece, floor order:", [(round(v["ta"]), v["node"], round(v["s"], 1), v["k"]) for v in a.V])
        else:
            W[s] = [(k, value(a, C, k * 120, k * 120 + 600)) for k in range(len(P2[s]) - 4) if P2[s][k + 4]["minutes"] > 1.99]
        A[s] = a
    res = {}

    def trial(name, pairs):
        t = {k: [0, 0] for k in GATE}
        allrows = []
        for (s, i, _), (_, _, h) in pairs:
            ok = []
            for k in GATE:
                b = [p[k] for p in P2[s][i:i + 5] if p[k] is not None]
                if h[k] is None or len(b) < 5:
                    continue
                g = min(b) <= h[k] <= max(b)
                t[k][0] += g
                t[k][1] += 1
                ok.append(g)
            allrows.append(sum(not z for z in ok))
        res[name] = dict(pairs=len(pairs), inside={k: round(100 * x / max(1, n)) for k, (x, n) in t.items()}, rows_outside=np.percentile(allrows, [10, 50, 90]).tolist() if allrows else None,
                         none_outside=round(100 * float(np.mean(np.array(allrows) == 0))) if allrows else None)
    pool = [(s, i, h) for s in W for i, h in W[s]]
    trial("same capture", [(x, y) for x in pool for y in pool if x[0] == y[0] and abs(x[1] - y[1]) >= 5])
    trial("other day (REF / K1)", [(x, y) for x in pool for y in pool if {x[0], y[0]} == {"REF", "K1"}])
    for o in ("K2", "K3", "K4"):
        trial(f"Line 1's band, {o}'s hunt", [(x, y) for x in pool for y in pool if x[0] in ("REF", "K1") and y[0] == o])
    print("\nthe rule 'inside the lowest..highest of five 2-minute pieces', % of hunts inside")
    print(" " * 30, " | ".join(f"{k} (n {v['pairs']})" for k, v in res.items()))
    for k in GATE:
        print(f"{k:30s}", " | ".join(f"{v['inside'][k]:>12}" for v in res.values()))
    print("rows outside of", len(GATE), {k: (v["rows_outside"], v["none_outside"]) for k, v in res.items()})
    # the same with the band widened by 10 % of its middle each side
    (OUT / "gate2.json").write_text(json.dumps(dict(N5=R, pieces=P2["N5"], trials=res), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")


if __name__ == "__main__":
    main()
