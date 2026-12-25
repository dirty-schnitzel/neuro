"""Simulator plan, measurement C, part 1: WHY the simulated star did not take the real target although our body and the mobs stood where the tracker had them (variant `both`, the
casts of the first 2 s of a window, seed 0): each mismatch put in one class by the geometry at the world's own moment (the key + the capture's delay). -> c/causes.json

    python tools/sim/c_causes.py [CAPTURE ...]

no cast      no simulated cast within 0.12 s of the real one (a press the world does not take, or takes later)
unknown      our place or the target not seen at that moment, or the target over 150 px in height away (a wrong target in the casts pickle)
tie          both in the band, the simulated target nearer by <= 20 px (body middles)
nearer       both in the band, the simulated target nearer by more
gone         the simulated target dying or not tracked any more in reality at that moment
beyond / near / low / high   the real target's body outside the band: past the reach, before its 65 px, under it, over it (px out, p50, in `out`)
lip          hidden by the lip rule;   else  the real target in the band and no reason found"""
import collections
import json
import sys

import numpy as np

import c_windows as W

res = {}
for s in sys.argv[1:] or ["REF", "K1", "K4", "M1", "M2", "N5", "JJ2", "H1", "H2"]:
    tp = W.Tape(s)
    w = W.World(s, tp.map_id)
    x0, x1, up, half, wid = w.reg["us.throw_band"]
    n, C, out = 0, collections.Counter(), collections.defaultdict(list)
    done = set()
    for r in (json.loads(q) for q in open(W.OUT / f"win_{s}_both.jsonl", encoding="utf-8")):
        if r["seed"]:
            continue
        for q in r["rcasts"]:
            if q[0] >= 2 or q[1] is None:
                continue
            n += 1
            z = min(r["scasts"], key=lambda k: abs(k[0] - q[0]), default=None)
            if z is not None and abs(z[0] - q[0]) <= 0.12 and z[1] == q[1]:
                C["same"] += 1
                continue
            if z is None or abs(z[0] - q[0]) > 0.12:
                C["no cast"] += 1
                continue
            t = r["t0"] + q[0] + tp.r.lag
            i = min(int(np.searchsorted(tp.T, t)), len(tp.T) - 1)
            v = tp.tr.get(q[1])
            k = None if v is None else int(np.searchsorted(v.f, i))
            if v is None or k >= len(v.f) or abs(v.f[k] - i) > 2 or not v.live[k] or z[4] is None or tp.r.place[i] < 0 or not np.isfinite(tp.r.x[i]):
                C["unknown"] += 1
                continue
            f, m = z[6], w._mob(0, v.kind, float(v.x[k]), float(v.y[k]), next(iter(w.nav.platforms)), 1, 1)
            ux, uy = float(tp.r.x[i]), float(tp.r.y[i] - tp.r.off)
            d, dy = (v.x[k] - ux) * f, float(v.y[k]) - uy
            if abs(dy) > 150:
                C["unknown"] += 1
                continue
            L, top, R = m["body"]
            lo, hi = (d + L, d + R) if f > 0 else (d - R, d - L)
            h = half + wid * (min(hi, x1) - x0)
            if lo > x1:
                C["beyond"] += 1; out["beyond"].append(lo - x1)
            elif hi < x0:
                C["near"] += 1; out["near"].append(x0 - hi)
            elif dy + top > -up + h:
                C["low"] += 1; out["low"].append(dy + top + up - h)
            elif dy < -up - h:
                C["high"] += 1; out["high"].append(-up - h - dy)
            elif z[1] is None:
                C["else"] += 1
            else:
                u = tp.tr.get(z[1])
                j = None if u is None else int(np.searchsorted(u.f, i))
                if u is None or j >= len(u.f) or not u.live[j] or abs(u.f[j] - i) > 2:
                    C["gone"] += 1
                else:
                    g = d - (u.x[j] - ux) * f
                    C["tie" if 0 <= g <= 20 else "nearer" if g > 20 else "else"] += 1
    res[s] = dict(n=n, **C, out={k: [len(v), round(float(np.median(v))), round(float(max(v)))] for k, v in out.items()})
    print(s, res[s], flush=True)
(W.OUT / "causes.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
