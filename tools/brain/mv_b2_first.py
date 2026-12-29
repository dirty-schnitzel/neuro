"""Movement plan, B2: the first wave's own tables (mv_b_rounds / points / alive / extra, unchanged definitions) on any
capture. Question 1 (period and phase), 2 (a free point's chance by the deaths before), 5 (cooldown, refill, draw).

    python tools/brain/mv_b2_first.py REF K1 K2       -> B2/first.json (the even beat, as the first wave)
    ... rule                                          -> B2/first_rule.json (the rounds of mv_b2_clock)
"""
import sys

import numpy as np

import mv_b2_lib as L

NAMES = L.args(("REF", "K1", "K2"))
RULE = "rule" in sys.argv
if RULE:
    from mv_b2_clock import use
    use()
from mv_b_alive import BINS, census, refill  # noqa: E402
from mv_b_points import km, spread, uniform, waits  # noqa: E402


def phase(d):
    """The best period in 4-12 s and 6.5-7.6 s over the faded-in births, and the residual to a straight line."""
    t = np.sort([b["t"] for b in d["births"].values() if b["how"] == "faded in"])
    R = lambda p, z=t: abs(np.exp(2j * np.pi * z / p).mean())  # noqa: E731
    g = np.arange(6.5, 7.6, .0005)
    v = np.array([R(p) for p in g])
    P = float(g[v.argmax()])
    w = np.arange(4, 13, .002)
    vw = np.array([R(p) for p in w])
    bl = []
    for a in np.arange(0, d["T"][-1] - 60, 300):
        z = t[(t >= a) & (t < a + 300)]
        if len(z) > 5:
            u = np.array([R(p, z) for p in g])
            m = np.exp(2j * np.pi * z / P).mean()
            bl.append((int(a), len(z), round(float(g[u.argmax()]), 3), round(float(u.max()), 3), round(float(np.angle(m) / 2 / np.pi * P), 2)))
    # rounds as clusters: births' start against the line through them
    cl = np.split(t, np.where(np.diff(t) > 1.5)[0] + 1)
    s = np.array([np.median(c) for c in cl])
    dt = np.diff(s)
    one = dt[(dt > 5) & (dt < 9)]
    k = np.r_[0, np.cumsum(np.maximum(1, np.round(dt / 7.09)))]
    fit = np.polyfit(k, s, 1)
    res = s - np.polyval(fit, k)
    return dict(n=len(t), P=P, R=float(v.max()), best_4_13=[float(w[vw.argmax()]), float(vw.max())], R10=float(R(10.0)),
                blocks_300s=bl, gaps_of_one_round=[len(one), L.pc(one)], line_period=float(fit[0]), rounds_seen=len(s),
                line_residual=L.pc(res), bad_gaps=int((np.abs(dt / 7.09 - np.round(dt / 7.09)) > .15).sum()),
                spread_in_round=L.pc([c[-1] - c[0] for c in cl if len(c) > 1]))


for n in NAMES:
    d, R, view, rows = L.tab(n)
    r = dict(minutes=(d["T"][-1] - d["T"][0]) / 60, points=len(d["pts"]), phase=phase(d))
    f = lambda z: [int(sum(x["spawn"] for x in z)), len(z), round(float(np.mean([x["spawn"] for x in z])), 3) if z else None]  # noqa: E731
    fr = [x for x in rows if x["near"] >= 100]
    r["free"], r["own kind < 100"] = f([x for x in fr if x["near_other"] >= 100]), f([x for x in rows if x["near"] < 100])
    for a, b in ((0, 25), (25, 50), (50, 75), (75, 100), (100, 125), (125, 150), (150, 200), (200, 300)):
        r[f"nearest own kind {a}-{b}"] = f([x for x in rows if a <= x["near"] < b])
    r["only another kind < 100"] = f([x for x in fr if x["near_other"] < 100])
    r["free, own earlier mob alive"] = f([x for x in fr if x["state"] == "alive"])
    r["free, dead < 5 s"] = f([x for x in fr if x["state"] == "dead" and x["age"] < 5])
    r["free, dead >= 5 s"] = f([x for x in fr if x["state"] == "dead" and x["age"] >= 5])
    te = np.repeat([k[0] for k in d["kills"]], [k[1] for k in d["kills"]])
    D = {"deaths seen": np.histogram([x["t"] for x in d["deaths"]], np.r_[-1, R])[0], "our kills": np.histogram(te, np.r_[-1, R])[0]}
    for nm, D1 in D.items():
        r["a free point's chance by the " + nm] = {f"{a}-{b - 1}": f([x for x in fr if a <= D1[x["r"]] < b])
                                                   for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 6), (6, 30))}
        q = np.array([D1[max(0, k - 4):k + 1].sum() == 0 for k in range(len(R))])
        r[f"5 rounds without {nm}"] = f([x for x in fr if q[x["r"]]])
    w = waits(d, R, view, rows)
    r["waits"] = dict(n=len(w), seen=sum(b for _, b in w), km=km(w))
    r["uniform"] = uniform(rows, np.random.default_rng(1), len(d["pts"]))
    r["spread_x"] = spread(d)
    den, S, tot, rec = census(d)
    r["census"] = dict(q=L.pc(S), mean=float(S.mean()), max_screen=int(tot.max()), back={str(BINS[b]): v for b, v in den.items()})
    r["refill_ml"] = refill(d, R, rows, None)
    r["deaths seen"], r["our kills (EXP)"], r["others' deaths seen"] = len(d["deaths"]), len(te), len(d["other"])
    r["births faded in / traced"] = [sum(b["how"] == "faded in" for b in d["births"].values()), sum(b["point"] is not None for b in d["births"].values())]
    r["points in view a round"] = L.pc(view.sum(1))
    print("==", n)
    for k, v in r.items():
        print("  ", k, v)
    L.save("first_rule" if RULE else "first", n, r)
