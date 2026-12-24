"""Movement plan, measurement B: how many mobs live on the whole map at once (the capacity), from the footage alone,
three ways, against the guide's formula (mv_b_capacity.py: footholds without the walls):

 1. census: the mobs in view + for every spawn point's stretch of floor out of view the mean number of mobs found there
    when it came back into view after the same time away (the stretch = the floor nearer to that point than to any other
    point of the same platform, at most 250 px from it). Unbiased by our own clearing except where others clear.
 2. refill: births in view at a round given the deaths seen in the 7.09 s before it: K = deaths seen + others' unseen
    (Poisson, mean u) new mobs fall at random on the F free points of the map; F, u by maximum likelihood; F -> the
    capacity by the simulation of mv_b_model.py's rule (free = no live mob of its kind within 100 px).
 3. the most mobs seen alive on one screen (a lower bound).

    python tools/brain/mv_b_alive.py       -> OUT/alive.json
"""
import json
from math import comb, factorial
from collections import defaultdict

import numpy as np

from mv_b_data import CAPS, OUT, load
from mv_b_rounds import on_screen, table, ui_of

def hyper(s, F, v, k):
    return comb(v, s) * comb(F - v, k - s) / comb(F, k) if 0 <= k - s <= F - v and s <= v else 0.0


BINS = (0, 5, 10, 20, 40, 60, 90, 120, 180, 300, 1e9)


def cells(d):
    """Each point's stretch of floor: (x0, x1, y) by halves between neighbours on the platform."""
    from neuro.config import Track  # noqa: F401
    pts, out = d["pts"], []
    for p in pts:
        xs = sorted({q["x"] for q in pts if q["node"] == p["node"]})
        k = xs.index(p["x"])
        a = (xs[k - 1] + p["x"]) / 2 if k else p["x"] - 250
        b = (xs[k + 1] + p["x"]) / 2 if k + 1 < len(xs) else p["x"] + 250
        out.append((max(a, p["x"] - 250), min(b, p["x"] + 250), p["y"]))
    return out


def census(d, step=30):
    C, T, ui, pts = cells(d), d["T"], ui_of(d), d["pts"]
    n = len(pts)
    F = np.arange(0, len(T), step)
    x0, x1, y = (np.array([c[k] for c in C]) for k in range(3))
    xa, xb = np.maximum(x0, 0 * x0 - 1e9), x1
    cnt = np.zeros((len(F), n), int)
    tot = np.zeros(len(F), int)
    fx = {int(f): k for k, f in enumerate(F)}
    node_pts = defaultdict(list)
    for k, p in enumerate(pts):
        node_pts[p["node"]].append(k)
    for m, (f, mx, my, seen, st) in d["tr"].items():
        if m not in d["births"]:
            continue
        for q in np.nonzero((f % step == 0) & seen & (st != 1))[0]:
            k = fx[int(f[q])]
            tot[k] += 1
            dy = np.abs(y - my[q])
            c = np.nonzero((x0 <= mx[q]) & (mx[q] < x1) & (dy < 60))[0]
            if len(c):
                cnt[k, c[np.argmin(dy[c])]] += 1
    full = np.zeros((len(F), n), bool)
    for k, i in enumerate(F):
        if not np.isnan(d["cam"][i, 0]):
            full[k] = (on_screen(d, i, np.maximum(x0, pts_lo(d)), y, ui) & on_screen(d, i, np.minimum(x1, pts_hi(d)), y, ui))
    away = defaultdict(list)
    last = np.full(n, -1.0)
    rec = []
    for k in range(len(F)):
        t = T[F[k]]
        new = full[k] & ~(full[k - 1] if k else np.zeros(n, bool))
        for p in np.nonzero(new)[0]:
            tau = t - last[p] if last[p] >= 0 else 1e8
            if tau > 2:
                away[int(np.searchsorted(BINS, tau, side="right") - 1)].append(cnt[k, p])
                rec.append((t, int(p), float(tau), int(cnt[k, p])))
        last[full[k]] = t
    den = {b: (float(np.mean(v)), len(v)) for b, v in sorted(away.items())}
    # the map's sum, every 0.5 s
    last = np.full(n, -1.0)
    S = []
    ks = sorted(den)
    for k in range(len(F)):
        t = T[F[k]]
        last[full[k]] = t
        s = cnt[k, full[k]].sum()
        for p in np.nonzero(~full[k])[0]:
            b = int(np.searchsorted(BINS, max(0, t - last[p]) if last[p] >= 0 else 1e8, side="right") - 1)
            s += den[min(ks, key=lambda z: abs(z - b))][0]
        S.append(s)
    return den, np.array(S), tot, rec


def pts_lo(d):
    return min(p["x"] for p in d["pts"]) - 100


def pts_hi(d):
    return max(p["x"] for p in d["pts"]) + 100


def refill(d, R, rows, kinds):
    """(free in view, births, deaths seen before) a round -> F, u with their 95 % ranges."""
    pts = d["pts"]
    fr, b = defaultdict(int), defaultdict(int)
    for x in rows:
        if x["near"] >= 100:
            fr[x["r"]] += 1
            b[x["r"]] += x["spawn"]
    D = np.histogram([x["t"] for x in d["deaths"]], np.r_[-1, R])[0]
    rr = [r for r in range(1, len(R)) if fr[r] > 0]
    Fs, us = np.arange(12, 64), np.r_[np.arange(0, 8, .25)]
    L = np.zeros((len(Fs), len(us)))
    PO = np.array([[np.exp(-u) * u ** z / factorial(z) for z in range(25)] for u in us])
    for i, F in enumerate(Fs):
        tb = {}
        for r in rr:
            v = min(fr[r], F)
            key = (v, b[r], D[r])
            tb[key] = tb.get(key, 0) + 1
        for (v, s, dd), c in tb.items():
            k = np.arange(0, 25)
            K = np.minimum(dd + k, F)
            pm = np.array([hyper(s, int(F), v, int(z)) for z in K])
            L[i] += c * np.log(np.maximum(1e-12, PO @ pm))
    i, j = np.unravel_index(L.argmax(), L.shape)
    ok = np.argwhere(L > L.max() - 3.0)
    return dict(F=int(Fs[i]), u=float(us[j]), F95=[int(Fs[ok[:, 0].min()]), int(Fs[ok[:, 0].max()])],
                u95=[float(us[ok[:, 1].min()]), float(us[ok[:, 1].max()])], rounds=len(rr), logL=float(L.max()))


if __name__ == "__main__":
    out = {}
    for n in CAPS:
        d, R, view, rows = table(n)
        den, S, tot, rec = census(d)
        rf = refill(d, R, rows, None)
        q = np.percentile(S, [0, 10, 50, 90, 100]).round(1).tolist()
        print(f"== {n}: most alive on one screen {tot.max()} (p99 {np.percentile(tot, 99):.0f}); census of the map min/10/50/90/max {q} mean {S.mean():.1f}")
        print("   mobs per stretch when it comes back, by seconds away:", {f"{BINS[b]}-{BINS[b + 1]:.0f}": (round(v[0], 3), v[1]) for b, v in den.items()})
        print("   refill:", rf)
        out[n] = dict(max_screen=int(tot.max()), census=q, census_mean=float(S.mean()), back={str(BINS[b]): v for b, v in den.items()}, refill=rf)
    (OUT / "alive.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
