"""Movement plan, measurement F2: would a rope's price follow the user better if the catch came from the flight?  A NEW fit
(one constant, the median on REF), graded on the other captures; mv_f_price's rope price (always caught 78 px up) beside it.

    python tools/nav/mv_f2_rope.py REF K1 K2 [...]     # after mv_f2_graph.py; -> F2/rope_price.json

seconds = constant + t + climb: t = the later of the jump's top (v / 2000) and the px to the rope less the 12 px snap / the walk speed;
climb = from the feet's height at t up to the rope's top, at the facts' climb speed (Haste or not).
Also prints the links never taken between frequented floors, each capture.
"""
import json
import sys

import numpy as np

import mv_f2_graph as F

D = {c: json.loads((F.OUT / f"{c}.json").read_text(encoding="utf-8")) for c in ["REF"] + [c for c in sys.argv[1:] if c != "REF"]}
rows, SNAP = {}, 12               # the game snaps us on to a rope from 9-14 px (item 0)
for c, d in D.items():
    g = F.load(c).g
    for r in d["price"]:
        if r["group"] == "rope_up" and r["price"] is not None and not r["art"]:
            vw, vj, vc = (d["facts"][k][int(r["haste"])] for k in F.FACTS)
            t = max(vj / 2000, (abs(r["to_rope"]) - SNAP) / vw)
            climb = max(0.0, r["y0"] - (vj * t - 1000 * t * t) - g.ropes[-1 - r["ropes"][0]].top) / vc
            rows.setdefault(c, []).append((t + climb, r["secs"], r["err"], abs(r["to_rope"])))
k = float(np.median([s - b for b, s, *_ in rows["REF"]]))
out = {"constant": k}
print("constant %.3f (median on REF)" % k)
for c, v in rows.items():
    a = np.array(v)
    for nm, m in (("all", a[:, 3] >= 0), ("< 70 px", a[:, 3] < 70), ("70-85 px", (a[:, 3] >= 70) & (a[:, 3] < 85)), (">= 85 px", a[:, 3] >= 85)):
        if m.any():
            e, o = np.abs(k + a[m, 0] - a[m, 1]), np.abs(a[m, 2])
            out[f"{c} {nm}"] = z = dict(n=int(m.sum()), new=[float(np.median(e)), float(np.percentile(e, 90)), float(np.mean(e > .1))],
                                        old=[float(np.median(o)), float(np.percentile(o, 90)), float(np.mean(o > .1))],
                                        ratio=float((k + a[m, 0]).sum() / a[m, 1].sum()))
            print(c, nm, "n", z["n"], "| flight: p50 %.3f p90 %.3f over 0.1 s %.2f" % tuple(z["new"]), "| 78 px: %.3f %.3f %.2f" % tuple(z["old"]), "| sum ratio %.3f" % z["ratio"])
(F.OUT / "rope_price.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
for c, d in D.items():
    print(c, "never taken, both floors frequented (kind from>to dir, spans, share of take-offs that land there, other ways):")
    print("  ", [(e["kind"], f"{e['src']}>{e['dst']}", e["dir"], e["spans"], e["lands"] is not None and round(e["lands"], 2), e["other_ways"])
                 for e in d["unused"]["never"] if e["frequented"] and e["kind"] not in ("let_go", "leap")])
