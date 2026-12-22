"""Movement plan, measurement C: the other players as a hazard on the mobs IN view (deaths tracked as "another"'s a
mob-second in view, B's data), the off-view hazard refitted by B's own replay on each part on a wider grid, the spawn
supply, and the camera (where our feet are on the screen when it is not at the map's edge).

    python tools/brain/mv_c_others.py      -> OUT/C/others.json
"""
import json

import numpy as np

from mv_b_model import Map, mean, observed, prep, replay
from mv_b_rounds import on_screen, ui_of
from mv_c_body import OUT

PARTS = [("REF", "REF", 0, 4850), ("REF1", "REF", 0, 3000), ("REF2", "REF", 3050, 4850), ("M1", "M1", 0, 455), ("M2", "M2", 0, 392)]
H = [0, .003, .006, .01, .015, .02, .025, .03, .04, .06, .08, .1, .13, .17, .22, .3]
out, D = {}, {}
for name, cap, a, b in PARTS:
    if cap not in D:
        D[cap] = prep(cap)
    d, R, rows = D[cap]
    m, o, ui, T = Map(d["map"]), observed(d, rows, R, a, b), ui_of(d), d["T"]
    msec = o["in_view"] * (b - a)
    by = {k: 0 for k in ("us", "another", "unknown")}
    for q in d["deaths"]:
        if a <= q["t"] < b:
            i = max(0, int(np.searchsorted(T, q["t"])) - 6)
            if on_screen(d, i, np.array([q["x"]]), np.array([q["y"]]), ui)[0]:
                by[q["by"]] = by.get(q["by"], 0) + 1
    fit = []
    for h in H:
        q = [replay(d, m, R, o, h, np.random.default_rng(s), a, b) for s in range(6 if b - a < 1000 else 3)]
        fit.append((h, mean(q, "births_min")[0], mean(q, "in_view")[0]))
    best = min(fit, key=lambda z: abs(z[1] - o["births_min"]))
    ok = ~np.isnan(d["cam"][:, 0]) & ~np.isnan(d["me"][:, 0])
    c, me = d["cam"][ok], d["me"][ok]
    lo, hi = np.nanmin(c, 0), np.nanmax(c, 0)
    fx, fy = (c[:, 0] > lo[0] + 60) & (c[:, 0] < hi[0] - 60), (c[:, 1] > lo[1] + 40) & (c[:, 1] < hi[1] - 40)
    out[name] = dict(by=by, h_in=by["another"] / msec, h_in_unknown=by.get("unknown", 0) / msec, h_out=best[0], births=o["births_min"], in_view=o["in_view"], grid=fit,
                     C=m.C, points=m.n, ui=[list(map(float, u)) for u in ui], cam_lo=lo.tolist(), cam_hi=hi.tolist(),
                     offx=np.percentile((me - c)[fx, 0], [10, 50, 90]).tolist(), offy=(np.percentile((me - c)[fy, 1], [10, 50, 90]).tolist() if fy.sum() > 50 else None))
    print(name, {k: v for k, v in out[name].items() if k != "grid"}, [(h, round(x, 1), round(y, 2)) for h, x, y in fit])
(OUT / "others.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
