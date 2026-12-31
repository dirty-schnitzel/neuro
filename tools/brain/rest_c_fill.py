"""Rest plan, part c, question 2: does play go faster after a rest (the map filled up)?
    python tools/brain/rest_c_fill.py        -> fill.json, fill.png

Windows count from the LAST CAST back and from the FIRST CAST on (the way to and from the rest is question 1's); seconds of other rests,
chat and the capture's edges are left out, a window needs half of itself left. Every rate = over the capture's play average.
Made-up rests: (j) every ordinary journey of the capture (last cast on a floor -> first cast on the next: the after window starts
at a cast there too), near a rest too (its windows leave the rest's outage out); (r) 400 random moments of play a capture.
`excess` = the real after-window less the one the made-up rests (j) with the same before-60 s rate have (a line per capture and
window, fitted on the journeys). The error = resampling the rests.
Mobs: live in view (tracker), the mean of the first / last 2 s of the stop (same place, same view), and at the last / first cast (+-0.5 s).
"""
import json

import cv2
import numpy as np

from rest_c_lib import ALL, ALONE, OUT, Cp, boot, idle, q, qs

idle()
W = ((0, 30), (30, 60), (60, 120), (120, 180), (0, 60), (0, 180))
KEYS = ("exp", "kills", "casts")
C = {s: Cp(s) for s in ALL}
rng = np.random.default_rng(3)


def around(c, lc, fc):
    o = {}
    for w1, w2 in W:
        o[f"b{w1}-{w2}"] = c.rate(lc - w2 + .02, lc - w1 + .02) if np.isfinite(lc) else None
        o[f"a{w1}-{w2}"] = c.rate(fc + w1 - .02, fc + w2 - .02) if np.isfinite(fc) else None
    return o


rows, base, rnd, res = [], {}, {}, {}
for s, c in C.items():
    J_ = c.journeys()
    base[s] = [around(c, j["lc"], j["fc"]) for j in J_]
    c.jlive = [(float(c.d["live"][c.ix(j["lc"] - .5):c.ix(j["lc"] + .5)].mean()), float(c.d["live"][c.ix(j["fc"] - .5):c.ix(j["fc"] + .5)].mean())) for j in J_]
    ok = np.flatnonzero(c.play)
    rnd[s] = [around(c, t, t) for t in c.T[rng.choice(ok, 400)]]
    lv = c.d["live"]
    mean = lambda a, b: float(lv[c.ix(a):max(c.ix(b), c.ix(a) + 1)].mean())  # noqa: E731
    c.live_play = float(lv[c.play].mean())
    for e in c.rests:
        r = dict(s=s, a=e["a"], stop=e["stop"], chat=e["chat"], **around(c, e["lc"], e["fc"]))
        longest = max(e["stops"], key=lambda z: z[1] - z[0])
        if s != "SP":
            r["live"] = dict(first2=mean(longest[0], longest[0] + 2), last2=mean(longest[1] - 2, longest[1]), play=c.live_play,
                             lc=mean(e["lc"] - .5, e["lc"] + .5) if np.isfinite(e["lc"]) else None, fc=mean(e["fc"] - .5, e["fc"] + .5) if np.isfinite(e["fc"]) else None)
            r["curve"] = [mean(longest[0] + k, longest[0] + k + 2) if longest[0] + k + 2 <= longest[1] else None for k in (0, 5, 10, 15, 20, 30, 40, 60, 90, 120)]
        rows.append(r)
val = lambda o, w, k: None if o[w] is None else o[w][k]  # noqa: E731


def line(s, w, k):
    """after-window on the before-60 rate over the journeys"""
    z = [(val(o, "b0-60", k), val(o, w, k)) for o in base[s]]
    z = np.array([x for x in z if None not in x], float)
    return np.polyfit(z[:, 0], z[:, 1], 1) if len(z) > 20 else (0.0, 1.0)


L = {(s, w, k): line(s, w, k) for s in ALL for w in [f"a{x}-{y}" for x, y in W] for k in KEYS}
for r in rows:
    for w in [f"a{x}-{y}" for x, y in W]:
        for k in KEYS:
            p, v = val(r, "b0-60", k), val(r, w, k)
            if v is not None and p is not None:
                m = L[r["s"], w, k]
                r.setdefault("excess", {}).setdefault(w, {})[k] = v - (m[0] * p + m[1])
G = {"alone": ALONE, "K4": ("K4",), "alone+JJ2+SP": ALONE + ("JJ2", "SP"), "REF": ("REF",), "K1-K3": ("K1", "K2", "K3")}
for g, names in G.items():
    R = [r for r in rows if r["s"] in names and not r["chat"]]
    res[g] = {}
    print(f"==== {g}: {len(R)} rests")
    for x, y in W:
        for k in KEYS:
            a, b = f"a{x}-{y}", f"b{x}-{y}"
            pair = [(val(r, b, k), val(r, a, k)) for r in R]
            pair = [z for z in pair if None not in z]
            d = [v - u for u, v in pair]
            J = [val(o, a, k) for s in names for o in base[s]]
            ex = [r["excess"][a][k] for r in R if a in r.get("excess", {})]
            t = dict(before=q([u for u, _ in pair]), after=q([v for _, v in pair]), diff=q(d), diff_ci=boot(d) if len(d) > 2 else None,
                     up=sum(v > 0 for v in d), journeys_after=q(J), journeys_before=q([val(o, b, k) for s in names for o in base[s]]),
                     random_after=q([val(o, a, k) for s in names for o in rnd[s]]), excess=q(ex), excess_ci=boot(ex) if len(ex) > 2 else None)
            res[g][f"{x}-{y} {k}"] = t
            print(f"  {x:3d}-{y:3d} {k:5s} before {t['before'].get('mean')} after {t['after'].get('mean')} (n {len(pair)}, up {t['up']}) diff {t['diff'].get('mean')} {t['diff_ci']}"
                  f" | journeys before {t['journeys_before']['mean']} after {t['journeys_after']['mean']} random {t['random_after']['mean']} | excess {t['excess'].get('mean')} med {t['excess'].get('p50')} {t['excess_ci']}")
    lv = [r["live"] for r in R if "live" in r]
    d = [z["last2"] - z["first2"] for z in lv]
    res[g]["live"] = dict(first2=q([z["first2"] for z in lv]), last2=q([z["last2"] for z in lv]), diff=q(d), ci=boot(d), up=sum(v > 0.25 for v in d), down=sum(v < -.25 for v in d),
                          lc=q([z["lc"] for z in lv]), fc=q([z["fc"] for z in lv]), play=q([z["play"] for z in lv]),
                          lc_to_fc=q([z["fc"] - z["lc"] for z in lv if z["fc"] is not None]), lc_to_fc_ci=boot([z["fc"] - z["lc"] for z in lv if z["fc"] is not None]),
                          journeys_lc_to_fc=q([b - a for s in names if s != "SP" for a, b in C[s].jlive]), journeys_fc=q([b for s in names if s != "SP" for a, b in C[s].jlive]))
    for k, v in res[g]["live"].items():
        print("  live", k, qs(v) if isinstance(v, dict) else v)
print("dose: excess 0-60 s against the stop's length")
for k in KEYS:
    z = np.array([(r["stop"], r["excess"]["a0-60"][k]) for r in rows if r["s"] in ALONE and "a0-60" in r.get("excess", {})])
    rk = lambda v: np.argsort(np.argsort(v))  # noqa: E731
    rho = float(np.corrcoef(rk(z[:, 0]), rk(z[:, 1]))[0, 1])
    perm = [np.corrcoef(rk(z[:, 0]), rng.permutation(len(z)))[0, 1] for _ in range(4000)]
    by = {n: q(z[(z[:, 0] >= lo) & (z[:, 0] < hi), 1]) for n, lo, hi in (("10-30", 10, 30), ("30-80", 30, 80), ("80+", 80, 1e9))}
    res["dose " + k] = dict(rho=rho, p=float(np.mean(np.abs(perm) >= abs(rho))), by=by)
    print("  ", k, round(rho, 2), "p", res["dose " + k]["p"], {n: qs(v) for n, v in by.items()})
print("mobs seen from the resting place, seconds into the stop (0 5 10 15 20 30 40 60 90 120)")
for r in rows:
    if "curve" in r:
        print("  ", r["s"], round(r["a"]), round(r["stop"]), [None if v is None else round(v, 1) for v in r["curve"]], {k: None if v is None else round(v, 1) for k, v in r["live"].items()},
              "excess0-60", {k: round(v, 2) for k, v in r.get("excess", {}).get("a0-60", {}).items()}, "b0-60", None if r["b0-60"] is None else round(r["b0-60"]["exp"], 2))
json.dump(dict(tables=res, rests=rows), open(OUT / "fill.json", "w", encoding="utf-8"), indent=1, default=float)

# picture: each rest's before / after (EXP), by window
im = np.full((520, 1240, 3), 255, np.uint8)
X = {f"b{a}-{b}": x for (a, b), x in zip(((120, 180), (60, 120), (30, 60), (0, 30)), (90, 220, 350, 480))}
X |= {f"a{a}-{b}": x for (a, b), x in zip(((0, 30), (30, 60), (60, 120), (120, 180)), (700, 830, 960, 1090))}
Y = lambda v: int(470 - 160 * min(v, 2.7))  # noqa: E731
for v in (0, .5, 1, 1.5, 2, 2.5):
    cv2.line(im, (60, Y(v)), (1200, Y(v)), (210, 210, 210) if v != 1 else (0, 0, 0), 1)
    cv2.putText(im, str(v), (20, Y(v) + 5), 0, .5, (0, 0, 0), 1)
for w, x in X.items():
    cv2.putText(im, w[1:] + " s", (x - 25, 500), 0, .5, (0, 0, 0), 1)
    for r in rows:
        v = val(r, w, "exp")
        if v is not None and r["s"] in ALONE + ("K4",) and not r["chat"]:
            cv2.circle(im, (x + int(rng.integers(-22, 22)), Y(v)), 5, (200, 90, 0) if r["s"] != "K4" else (0, 120, 240), -1)
    m = np.mean([v for v in (val(r, w, "exp") for r in rows if r["s"] in ALONE) if v is not None])
    cv2.line(im, (x - 35, Y(m)), (x + 35, Y(m)), (0, 0, 200), 3)
cv2.putText(im, "EXP a second over the capture's play average, before the last cast | after the first cast of a rest (blue: alone, orange: K4, red: mean alone)", (40, 24), 0, .5, (0, 0, 0), 1)
cv2.line(im, (590, 40), (590, 480), (0, 0, 0), 2)
cv2.imwrite(str(OUT / "fill.png"), im)
