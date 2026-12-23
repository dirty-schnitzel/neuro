"""Movement plan, wave 2, measurement E2: how one human repeats one move - one link of a capture, try after try.

    python tools/nav/mv_e2_repeat.py K4 194 231 rope_up   |   K4 231 194 drop       # -> E2/repeat_<cap>_<a>_<b>_<kind>.json / .png
A SERIES = the tries of the link in time order that are the same movement: a rope with its side (dir), a drop as one.
Per number: spread; drift = Spearman's rank correlation with the time and the medians of the three thirds; SERIAL = lag-1
correlation of the series after a straight line in time is taken out, its p by 5,000 shuffles, and the median |try - next try| over the
median |try - any other try| (1.0 = the next try is no nearer than any other one; under 1 = the hand repeats itself).
"""
import collections
import json
import sys

import cv2
import numpy as np

import mv_e2_lib as Z

RNG = np.random.default_rng(3)


def rank(v):
    return np.argsort(np.argsort(v, kind="stable"), kind="stable").astype(float)


def series(t, v, nd):
    t, v = np.asarray(t, float), np.asarray(v, float)
    n = len(v)
    p = np.percentile(v, [0, 10, 25, 50, 75, 90, 100])
    out = dict(n=n, p10=p[1], p50=p[3], p90=p[5], min=p[0], max=p[6], sd=v.std(), iqr=p[4] - p[2])
    s = f"n {n}: {p[1]:.{nd}f} / {p[3]:.{nd}f} / {p[5]:.{nd}f} ({p[0]:.{nd}f}..{p[6]:.{nd}f}), SD {v.std():.{nd}f}, IQR {p[4] - p[2]:.{nd}f}"
    if n >= 10 and v.std() > 0:
        rt, rv = rank(t), rank(v) + RNG.random(n) * 1e-6
        rho = np.corrcoef(rt, rv)[0, 1]
        prho = np.mean([abs(np.corrcoef(rt, RNG.permutation(rv))[0, 1]) >= abs(rho) for _ in range(3000)])
        th = [float(np.median(z)) for z in np.array_split(v[np.argsort(t)], 3)]
        o = np.argsort(t)
        z = v[o] - np.polyval(np.polyfit(t[o], v[o], 1), t[o])
        r1 = np.corrcoef(z[:-1], z[1:])[0, 1]
        sh = [np.corrcoef(w[:-1], w[1:])[0, 1] for w in (RNG.permutation(z) for _ in range(5000))]
        near = np.median(np.abs(np.diff(v[o]))) / max(1e-9, np.median(np.abs(v[:, None] - v[None])[np.triu_indices(n, 1)]))
        out.update(rho=rho, p_rho=float(prho), thirds=th, lag1=r1, p_lag1=float(np.mean(np.abs(sh) >= abs(r1))), near=near)
        s += (f"\n        drift rho {rho:+.2f} (p {prho:.2f}), thirds {' / '.join(f'{x:.{nd}f}' for x in th)}; next try: lag-1 {r1:+.2f} (p {out['p_lag1']:.2f}), "
              f"|next| / |any| {near:.2f}")
    return out, s


if __name__ == "__main__":
    s, a, b, k = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    d = json.loads((Z.OUT / f"rows_{s}.json").read_text(encoding="utf-8"))
    R = sorted((r for r in d["moves"] if r["src"] == a and r["dst"] == b and r["group2"] == k and r["rest"] < 2), key=lambda r: r["t"])
    res = {}
    print(f"{s} {a}>{b} {k}: {len(R)} tries; ropes and sides {dict(collections.Counter((tuple(r['ropes']), r['dir']) for r in R))}")
    seq = [(tuple(r["ropes"]), r["dir"]) for r in R]
    same = np.mean([x == y for x, y in zip(seq, seq[1:])])
    ex = np.mean([np.mean([x == y for x, y in zip(w, w[1:])]) for w in ([seq[i] for i in RNG.permutation(len(seq))] for _ in range(1000))])
    print(f"   the same rope and side as the try before: {same:.2f}, by chance {ex:.2f}")
    res["same as before"], res["by chance"] = float(same), float(ex)
    COL = [("x0", "take-off x, px", 0), ("to_rope", "px before the rope", 0), ("vx", "speed at the commitment / walk", 2), ("up_key", "up key after the jump key, s", 3),
           ("to_grab", "jump key to catch, s", 3), ("grab_rise", "caught px over the floor", 0), ("climb_px", "climbed px", 0), ("rope_s", "on the rope, s", 2),
           ("secs", "seconds", 3), ("ideal2", "seconds over the flight", 3), ("trip_x", "x of the last throw / kill before", 0), ("trip_px", "px from it to the take-off", 0),
           ("trip", "seconds from it to standing on the next", 2), ("still", "standing still before, s", 2), ("visit", "stay on the platform before, s", 1), ("x1", "x of the landing", 0),
           ("after", "landing to the next action, s", 2)]
    groups = {"all": R}
    if k.startswith("rope"):
        for g, n in collections.Counter(seq).most_common():
            if n >= 10:
                groups[f"rope {g[0]} dir {g[1]:+d}"] = [r for r, q in zip(R, seq) if q == g]
    for g, v in groups.items():
        print(f"\n  {g} ({len(v)})")
        for c, nm, nd in COL:
            w = [(r["t"], r["secs"] - r["ideal"] if c == "ideal2" and r["ideal"] is not None else r.get(c)) for r in v]
            w = [(t, x) for t, x in w if x is not None and not (c == "to_rope" and not 0 < x <= 160)]
            if len(w) < 5:
                continue
            res[f"{g} {c}"], txt = series([t for t, _ in w], [x for _, x in w], nd)
            print(f"     {nm}: {txt}")
        if k.startswith("rope"):
            w = [r for r in v if r["up_key"] is not None and 0 < r["to_rope"] <= 160]
            X = np.array([[r["to_rope"], r["up_key"], r["vx"], r["grab_rise"]] for r in w], float)
            y = np.array([r["secs"] for r in w])
            print("     correlation with the seconds: px before the rope, up key, speed, catch height:", np.round([np.corrcoef(X[:, i], y)[0, 1] for i in range(4)], 2),
                  "| px and speed", round(np.corrcoef(X[:, 0], X[:, 2])[0, 1], 2), "| px and up key", round(np.corrcoef(X[:, 0], X[:, 1])[0, 1], 2))
    nm = f"repeat_{s}_{a}_{b}_{k}"
    (Z.OUT / f"{nm}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    # the picture: each number against the time, a dot a try, coloured by rope and side
    cols = [("to_rope", 0, 160), ("up_key", 0, .4), ("x0", None, None), ("secs", None, None)] if k.startswith("rope") else [("x0", None, None), ("x1", None, None), ("secs", None, None)]
    img = np.full((170 * len(cols) + 20, 1100, 3), 30, np.uint8)
    pal = [(90, 200, 255), (255, 170, 80), (120, 230, 120), (200, 120, 255), (200, 200, 200), (80, 80, 255)]
    key = {g: pal[min(i, 5)] for i, (g, _) in enumerate(collections.Counter(seq).most_common())}
    for i, (c, lo, hi) in enumerate(cols):
        v = np.array([np.nan if r.get(c) is None else r[c] for r in R], float)
        lo, hi = (np.nanmin(v), np.nanmax(v)) if lo is None else (lo, hi)
        y0 = 20 + 170 * i
        cv2.rectangle(img, (60, y0), (1090, y0 + 145), (70, 70, 70), 1)
        cv2.putText(img, f"{c}  {lo:.2f} .. {hi:.2f}", (64, y0 - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (230, 230, 230), 1, cv2.LINE_AA)
        for r, x, q_ in zip(R, v, seq):
            if np.isfinite(x):
                cv2.circle(img, (int(60 + 1030 * r["t"] / (d["min"] * 60)), int(y0 + 145 - 145 * (np.clip(x, lo, hi) - lo) / max(1e-9, hi - lo))), 3, key[q_], -1, cv2.LINE_AA)
    cv2.imwrite(str(Z.OUT / "cases" / f"{nm}.png"), img)
