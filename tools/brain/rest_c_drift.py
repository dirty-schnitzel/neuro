"""Rest plan, part c, question 5: does the play change with the time since the start, or since the last rest?
    python tools/brain/rest_c_drift.py       -> drift.json, drift_REF.png
Blocks of 60 s of the capture with 40 s of play or more. pauses = stretches of 0.5-2 s without a play key (hanging still on a rope counts) a
minute of play; pause_s = their seconds a minute. Slope a 10 minutes, each capture's own level taken out (rates over the capture's play average,
pauses as they are); p = 4,000 circular shifts of the blocks within each capture (it keeps the blocks' likeness to their neighbours).
since_rest = minutes since the last rest's first cast (the time since the start before the first rest).
before = the 60 / 180 s before the last cast of a rest against the capture's play average."""
import json

import cv2
import numpy as np

from rest_c_lib import OUT, Cp, boot, idle, q, qs

idle()
rng = np.random.default_rng(5)
KEYS = ("exp", "kills", "casts", "pauses", "pause_s")
res, D = {}, {}
for s in ("REF", "K1", "K2", "K3", "K4", "SP", "JJ2"):
    c = Cp(s)
    P = np.array([(a, b) for a, b, _ in c.d["runs"] if .5 <= b - a < 2])
    f = lambda t: c.play[np.clip(np.searchsorted(c.T, t), 0, len(c.T) - 1)]  # noqa: E731,B023
    P = P[f(P[:, 0])]

    def m(a, b, need=2 / 3):
        r = c.rate(a, b, need)
        if r is None:
            return None
        w = c.cum[c.ix(b)] - c.cum[c.ix(a)]
        k = (P[:, 0] >= a) & (P[:, 0] < b)
        return [r["exp"], r["kills"], r["casts"], k.sum() / w * 60, float((P[k, 1] - P[k, 0]).sum()) / w * 60]
    rows = []
    for t in np.arange(0, c.t1 - 59, 60):
        z = m(t, t + 60)
        if z:
            last = [e["fc"] for e in c.rests if e["fc"] <= t + 30]
            rows.append([(t + 30) / 60, (t + 30 - (last[-1] if last else 0)) / 60] + z)
    D[s] = np.array(rows, float)
    lvl = D[s][:, 5:7].mean(0)
    res[s] = dict(blocks=len(rows), pauses=q(D[s][:, 5]), pause_s=q(D[s][:, 6]), play_between_rests_min=[round((b - a) / 60, 1) for a, b in zip([c.t0] + [e["fc"] for e in c.rests], [e["lc"] for e in c.rests] + [c.t1])],
                  before={w: [dict(zip(KEYS, z)) for e in c.rests if (z := m(e["lc"] - w, e["lc"] + .02, .5))] for w in (60, 180)}, level=dict(zip(KEYS[3:], lvl)))
    print(s, len(rows), "blocks; pauses a minute", qs(res[s]["pauses"]), "| play between rests (min)", res[s]["play_between_rests_min"])


def slope(names, xi, yi, shift=False):
    X, Y = [], []
    for s in names:
        x, y = D[s][:, xi], D[s][:, yi]
        if shift:
            y = np.roll(y, rng.integers(0, len(y)))
        X.append(x - x.mean())
        Y.append(y - y.mean())
    X, Y = np.concatenate(X), np.concatenate(Y)
    return float((X * Y).sum() / (X * X).sum() * 10)


G = {"REF": ("REF",), "K1": ("K1",), "K2": ("K2",), "K3": ("K3",), "K4": ("K4",), "SP": ("SP",), "alone REF+K1-K3": ("REF", "K1", "K2", "K3"), "all seven": tuple(D)}
for g, names in G.items():
    for xi, xn in ((0, "since_start"), (1, "since_rest")):
        o = {}
        for k, yi in zip(KEYS, range(2, 7)):
            v = slope(names, xi, yi)
            sh = np.array([slope(names, xi, yi, True) for _ in range(4000)])
            o[k] = dict(slope10=round(v, 3), p=round(float(np.mean(np.abs(sh) >= abs(v))), 3), noise95=round(float(np.percentile(np.abs(sh), 95)), 3))
        res[f"{g} {xn}"] = o
        print(f"{g:16s} {xn:11s}", {k: (v["slope10"], "p", v["p"], "+-", v["noise95"]) for k, v in o.items()})
for w in (60, 180):
    Z = {k: [] for k in KEYS}
    for s in D:
        for r in res[s]["before"][w]:
            for k in KEYS:
                Z[k].append(r[k] - (res[s]["level"][k] if k in KEYS[3:] else 1))
    res[f"before {w}"] = {k: dict(q(v), ci=boot(v)) for k, v in Z.items()}
    print("before a rest,", w, "s, less the capture's level:", {k: (qs(v), v["ci"]) for k, v in res[f"before {w}"].items()})
json.dump(res, open(OUT / "drift.json", "w", encoding="utf-8"), indent=1, default=float)

d, c = D["REF"], Cp("REF")
im = np.full((560, 1300, 3), 255, np.uint8)
X = lambda m_: int(60 + m_ * 15)  # noqa: E731
for j, (k, yi, top) in enumerate((("EXP / play average", 2, 2), ("casts / play average", 4, 2), ("pauses 0.5-2 s a minute", 5, 12))):
    y0 = 180 + j * 175
    cv2.line(im, (60, y0), (1275, y0), (0, 0, 0), 1)
    cv2.putText(im, f"{k} (full height = {top})", (64, y0 - 150), 0, .5, (0, 0, 0), 1)
    for e in c.rests:
        cv2.rectangle(im, (X(e["a"] / 60), y0 - 140), (max(X(e["b"] / 60), X(e["a"] / 60) + 1), y0), (205, 205, 205), -1)
    pt = [(X(z[0]), int(y0 - 140 * min(z[yi], top) / top)) for z in d]
    for a in pt:
        cv2.circle(im, a, 4, (200, 90, 0), -1)
for m_ in range(0, 81, 10):
    cv2.putText(im, f"{m_} min", (X(m_) - 15, 550), 0, .45, (0, 0, 0), 1)
cv2.imwrite(str(OUT / "drift_REF.png"), im)
