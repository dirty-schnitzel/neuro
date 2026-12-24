"""Rest plan, part c, question 1: the time around a rest against an ordinary change of floor.
    python tools/brain/rest_c_edges.py        -> edges.json   (definitions: rest_c_lib.py)"""
import json

import numpy as np

from rest_c_lib import ALL, ALONE, OUT, Cp, boot, idle, q, qs

idle()
C = {s: Cp(s) for s in ALL}
res = dict(rests=[], journeys={}, caps={})
for s, c in C.items():
    J = c.journeys()
    d = c.d
    res["journeys"][s] = dict(lc_fc=q([j["s"] for j in J]), lc_fx=q([j["fx"] for j in J]), gap_all=q(np.diff(c.ck)))
    res["caps"][s] = dict(minutes=round((c.t1 - c.t0) / 60, 1), play_min=round(c.play_s / 60, 1), R={k: round(v, 1) for k, v in c.R.items()},
                          stops=len(c.stops), stop_s=round(sum(b - a for a, b in c.stops), 1), rests=len(c.rests), rest_s=round(sum(e["stop"] for e in c.rests), 1),
                          share_all=round(sum(b - a for a, b in c.stops) / (c.t1 - c.t0), 3), share_10=round(sum(e["stop"] for e in c.rests) / (c.t1 - c.t0), 3))
    print(s, res["caps"][s])
    print("   journeys: last cast -> first cast", qs(res["journeys"][s]["lc_fc"]), "| -> first EXP", qs(res["journeys"][s]["lc_fx"]))
    med = np.median([j["s"] for j in J])
    for e in c.rests:
        r = {k: (round(v, 1) if isinstance(v, float) else v) for k, v in e.items() if k not in ("kl", "kf", "stops")}
        r["to_exp"], r["over_journey"] = round(e["fx"] - e["b"], 1), round(e["overhead"] - med, 1)
        if d["cl"] is not None:
            for nm, x, y in (("before", e["lc"], e["a"]), ("after", e["b"], e["fc"])):
                if np.isfinite(x) and np.isfinite(y):
                    i, j = c.ix(x), c.ix(y)
                    r[nm] = {k: round(float(d["dt"][i:j][d["cl"][i:j] == k].sum()), 1) for k in np.unique(d["cl"][i:j])}
        res["rests"].append(r)
        print("  ", {k: r[k] for k in ("a", "b", "stop", "n", "to_s", "between", "from_s", "to_exp", "overhead", "over_journey", "chat")}, r.get("before"), r.get("after"))
for nm, g in (("alone", ALONE), ("K4", ("K4",)), ("JJ2+SP", ("JJ2", "SP")), ("all", ALL)):
    R = [r for r in res["rests"] if r["s"] in g and np.isfinite(r["overhead"]) and not r["chat"]]
    res[nm] = {k: q([r[k] for r in R], 1) for k in ("to_s", "between", "from_s", "to_exp", "overhead", "over_journey")}
    res[nm]["over_journey_ci_mean"], res[nm]["over_journey_ci_median"] = boot([r["over_journey"] for r in R]), boot([r["over_journey"] for r in R], np.median)
    print(nm)
    for k, v in res[nm].items():
        print("   ", k, qs(v) if isinstance(v, dict) else v)
(OUT / "edges.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
