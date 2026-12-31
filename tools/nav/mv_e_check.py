"""Movement plan, measurement E (user): checks of the extractor.
    python tools/nav/mv_e_check.py      # -> E/check.json, E/cases/rope_1_frame.png
1. The landing carried on by gravity (used where our tag is not read at a landing), tried on landings that ARE seen:
   the fall is cut 0.1 / 0.2 s before the landing and carried on; the error in s, px and the floor.
2. The rope runs of one frame that were left out, as a sheet.
"""
import json
import numpy as np
from mv_e_cases import sheet, tile
from mv_e_lib import CAPS, OUT, L, load

q = L.q

res = {}
tiles = []
for s in CAPS:
    u = load(s)
    for cut in (6, 12):
        dt, dx, ok, n = [], [], 0, 0
        for st in u.steps:
            a, b = st["a"], st["b"]
            if st["dst"] < 0 or st["gap"] or st["B"]["syn"] or b - a < cut + 8 or st["hit"] or u.y[b] < u.y[b - 6] + 6:
                continue
            l = b - cut
            w0 = l - 5
            tt = u.T[w0:l + 1] - u.T[l]
            vx = float(np.polyfit(tt, u.x[w0:l + 1], 1)[0])
            c = np.polyfit(tt, u.y[w0:l + 1] - 1000 * tt ** 2, 1)
            vy = float(min(670, np.polyfit(tt, u.y[w0:l + 1], 1)[0] if c[0] > 640 else c[0]))
            h = u.ballistic(float(u.x[l]), float(u.y[l]), vx, vy, float(u.T[l]), float(u.T[l]) + 1.0)
            if h is None:
                continue
            n += 1
            ok += h[1] == st["dst"]
            dt.append(h[0] - st["t1"]); dx.append(h[2] - st["x1"])
        res[f"{s} cut {cut} frames"] = dict(n=n, same_floor=round(ok / max(1, n), 3), dt=q(dt), dx=q(dx, 1))
    if s == "REF":
        rf = [d for d in u.dropped if d[0] == "rope 1 frame"]
        for _, a, b in rf[::6][:16]:
            tiles.append(tile(u, a, b, f"{s} {u.T[a] - u.T[0]:.1f}s rope {u.lab[a]}", pre=0.6, post=0.6))
sheet(tiles, OUT / "E" / "cases" / "rope_1_frame.png")
(OUT / "E" / "check.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
for k, v in res.items():
    print(k, v["n"], v["same_floor"], "dt", v["dt"], "dx", v["dx"])
