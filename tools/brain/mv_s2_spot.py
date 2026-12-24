"""Movement plan, S2: DOES THE USER STAY ON THE SPOT BECAUSE OF THE MOB, THE FLOOR OR THE MAP? After a kill with a live mob left on OUR
LEVEL (its feet within 40 px of our ground) inside the reach: the share of next casts from the same spot (30 px), by what the
mobs left on the level need (1 blow only / a 2+ blow mob among them), by recording, and on K3 by floor (ground / raised);
and the kinds of shot at a 1-blow mob by whether a 2+ blow mob is in reach too.

    python tools/brain/mv_s2_spot.py [NAME ...]     -> S2/spot.json
"""
import json
import sys

import numpy as np

import mv_s2_lib as L
import mv_s2_kinds as SK
import mv_s2_tables as TB

out = {}
for s in L.names(sys.argv[1:], ("REF", "K1", "K2", "K3", "M1", "M2", "M3", "JJ2")):
    d, _, _, doomed = SK.prepare(s, False)
    a, cp, KD = d.a, d.a.cp, d.info["KD"]
    rid = lambda k: d.root.get(k, k)  # noqa: E731
    K = {}
    for i in KD:
        z = [k["sure"] for k in d.kills if k["mob"] is not None and k["chain"] and k["ekind"] == i]
        K[i] = float(np.mean(z)) if z else 1.0
    H, wide, KI = {}, {}, {}
    lens = []
    for c in d.casts:
        e = c["nx"]
        if not c["on"] or e is None or not e["ok"]:
            continue
        if c["floor"] in a.outl:
            lens.append(a.outl[c["floor"]][1] - a.outl[c["floor"]][0])
        fl = "ground floor" if TB.GROUND.get(s) == c["floor"] else "raised"
        if c["how"] in ("kill", "react") and c["tkind"] is not None and K[c["tkind"]] < 1.5 and c["kind"] != "move":
            hard = any(K[m[1]] >= 1.5 for m in cp.mobs[c["i"]] if m[5] in L.LIVE and doomed.get(rid(m[0]), 1e9) >= c["t"] and abs(m[2] - c["x"]) <= d.R
                       and -130 <= m[3] - c["gy"] <= 80)
            KI.setdefault((fl, "a 2+ blow mob in reach too" if hard else "only 1-blow mobs in reach"), []).append(c)
        if c.get("kill") is None:
            continue
        i = a.ix(min(c["t"] + c["sw"], e["t"]))
        if not np.isfinite(a.x[i]):
            continue
        lv = [m for m in cp.mobs[i] if m[5] in L.LIVE and doomed.get(rid(m[0]), 1e9) > c["t"] + 1e-6 and abs(m[2] - a.x[i]) <= d.R and abs(m[3] - c["gy"]) <= 40]
        if not lv:
            continue
        near = min(abs(m[2] - a.x[i]) for m in lv) / d.R
        z = "a 2+ blow mob" if any(K[m[1]] >= 1.5 for m in lv) else "1-blow only"
        H.setdefault((fl, z), []).append((c["spot"], c["t"] // 60, e["walk"], e["kind"] in ("ground", "held", "place"), e["kind"] == "jump"))
        H.setdefault((fl, z, "nearest under 0.5 R" if near < .5 else "nearest 0.5-1 R"), []).append((c["spot"], c["t"] // 60, e["walk"], e["kind"] in ("ground", "held", "place"), e["kind"] == "jump"))
    print(f"== {s}: floor length at a cast, px p10/50/90 {np.percentile(lens, [10, 50, 90]).round()}; blows {({KD[i]['name']: round(v, 2) for i, v in K.items()})}")
    for k in sorted(H):
        V = H[k]
        if len(V) >= 8:
            r = dict(n=len(V), spot=SK.pc(sum(v[0] for v in V), len(V)), ci=SK.ci([v[0] for v in V], [v[1] for v in V]), walk=SK.pc(sum(v[2] for v in V), len(V)),
                     standing=SK.pc(sum(v[3] for v in V), len(V)), jump=SK.pc(sum(v[4] for v in V), len(V)))
            out[f"{s} | {' | '.join(k)}"] = r
            print("  ", " | ".join(k), r)
    for k in sorted(KI):
        V = KI[k]
        if len(V) >= 10:
            r = dict(n=len(V), kinds=SK.mix(V), walk=SK.pc(sum(c["walk"] for c in V), len(V)), spot=SK.pc(sum(c["spot"] for c in V), len(V)),
                     jump_ci=SK.ci([c["kind"] == "jump" for c in V], [c["t"] // 60 for c in V]))
            out[f"{s} | shot at a 1-blow mob | {' | '.join(k)}"] = r
            print("   shot at a 1-blow mob,", " | ".join(k), r)
(L.OUT / "spot.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
