"""Movement plan, item 0, N5: HOW FAR A THROW REALLY REACHES, from the footage: does the profile's reach hold?

    python tools/brain/mv_i0_reach.py N5 REF K1 JJ2        -> I0/reach_<names>.json, prints

A cast (its MP fall) at the key, our place and the mobs read LAG s later (the picture of the key's moment: the capture's own
jump lag). Facing = the walk key last down. The mob HIT = the tracker's mob_hit by us 0.2-1.4 s after the key, not taken by another cast (the
nearest cast 0.75 s before). dx = its body's middle - our x, along the facing.
  hits      dx of the mobs hit, all casts / those made standing on the ground with no walk key
  by dx     the FIRST live mob ahead within the throw's heights (-75..+110 px of our feet, us.throw_box): its dx in bins of 25 px -> the
            share of casts that hit any mob; the reach is where the share falls to nothing
"""
import bisect
import json
import sys
from collections import Counter

import numpy as np

import mv_i0_card as I

names = sys.argv[1:] or ["N5", "REF", "K1"]
I.register(*[s for s in names if s in I.CARD])
from amend_move_lib import C, CAPS, q  # noqa: E402
from capload import Cap  # noqa: E402
import oldpickle  # noqa: E402

out = {}
for s in names:
    c, cp = C(s), Cap(CAPS[s])
    T = c.T
    lag = float(np.median([j["to_fit"] for j in c.jumps() if j.get("fit") and j["to_fit"] > -.02]))
    base = CAPS[s].replace("#", "_")
    p = (I.STEP / "step5" / f"{base}_events_i0.pkl") if s in I.CARD else I.WORK / "track-plan" / "step5" / f"{base}_events_2b1.pkl"
    E = oldpickle.loads(p.read_bytes())["events"]
    hits = sorted((e["t"], e["id"]) for e in E if e["ev"] == "mob_hit" and e["by"] == "us")
    cast = [z["d"] for z in c.press_casts() if z["fall"] is not None]
    walk = sorted((d, k) for k in ("left", "right") for d, _ in c.pr[k])
    wd = [d for d, _ in walk]
    ht, used, own = [t for t, _ in hits], set(), {}
    for t, i in hits:
        k = min(range(bisect.bisect_left(cast, t - 1.4), bisect.bisect_right(cast, t - .2)), key=lambda k: abs(t - cast[k] - .75), default=None)
        if k is not None:
            own.setdefault(k, []).append(i)
    dxs, still, bins, late = [], [], {}, []
    for k, d in enumerate(cast):
        i = c.at(d + lag)
        j = bisect.bisect_right(wd, d) - 1
        if j < 0 or np.isnan(c.me[i, 0]) or c.place[i] < 0:
            continue
        f = 1 if walk[j][1] == "right" else -1
        x, y = c.me[i]
        ms = {m[0]: m for m in cp.mobs[i] if m[5] in ("live", "hit")}
        quiet = c.place[i] == c.STAND and not c.held(d, "left") and not c.held(d, "right")
        for m in [ms[z] for z in own.get(k, []) if z in ms]:
            v = (m[2] - x) * f
            dxs.append(v)
            if quiet:
                still.append(v)
            if v > cp.facts().get("us.throw_px") + 40:
                late.append((round(d, 1), round(float(v)), int(m[3] - y), int(c.place[i])))
        ahead = sorted((m[2] - x) * f for m in ms.values() if (m[2] - x) * f > 0 and -110 <= m[3] - y <= 75)
        b = int(ahead[0] // 25 * 25) if ahead else -1
        z = bins.setdefault(b, [0, 0])
        z[0] += 1
        z[1] += k in own
    r = out[s] = {"facts' reach": cp.facts().get("us.throw_px"), "lag": round(lag, 3), "casts": len(cast), "casts with a hit": len(own)}
    v = np.array(dxs)
    r["dx of the mobs hit: n, p50, p90, p95, p99, max"] = [len(v)] + [round(float(z)) for z in np.percentile(v, [50, 90, 95, 99, 100])]
    r["the same, standing, no walk key"] = [len(still)] + ([round(float(z)) for z in np.percentile(still, [50, 90, 95, 99, 100])] if still else [])
    r["behind us"] = int((v < 0).sum())
    r["first mob ahead: dx bin (casts, casts that hit)"] = {k: tuple(z) for k, z in sorted(bins.items())}
    r["farther than the reach + 40: t, dx, dy, place"] = late[:12]
out = json.loads(json.dumps(out, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
(I.OUT / f"reach_{'_'.join(names)}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
for s in out:
    print("=====", s)
    for k, v in out[s].items():
        print("  ", k, "|", str(v)[:1100])
