"""THE LEAVINGS THE USER DID NOT MAKE: the cast ends of CFt / K3t where the user's next cast came from the same floor and the brain's first choice is another (cf_swamp_open.py's rows).

    python tools/brain/cf_swamp_early.py [mode]     -> prints: by floor, seconds to the user's next cast, px walked to it, was that cast's target in view at the cast end, and where from
"""
import collections
import json
import sys

import cf_swamp_plan as PL
import numpy as np

mode = sys.argv[1] if len(sys.argv) > 1 else "today"
L = PL.r2()
for s in ("K3t", "CFt"):
    b = L.bundle(s)
    d = PL.W.load(s)
    root = d.root if hasattr(d, "root") else {}
    ct = np.array([min(c["end"], e["start"]) for c, e in zip(b.casts, b.casts[1:])])
    R = [r for r in json.loads((PL.SW / "open" / f"{s}_{mode}.json").read_text(encoding="utf-8"))["rows"] if r["what"] == "cast ends" and r["stays"]]
    G = collections.defaultdict(list)
    for r in R:
        k = int(np.argmin(abs(ct - r["t"])))
        c, e = b.casts[k], b.casts[k + 1]
        z = min(d.casts, key=lambda q: abs(q["t"] - e["t"]))
        i = L.ix(b, r["t"])
        cam = b.cam[i]
        f = i // L.STEP
        tg = z.get("tg")
        ms = [m for m in b.mobs[min(f, len(b.mobs) - 1)] if m[5] in L.LIVE]
        me = next((m for m in ms if root.get(m[0], m[0]) == tg), None)
        inview = me is not None and cam[0] <= me[2] <= cam[0] + 1366 and cam[1] <= me[3] <= cam[1] + 735
        G[r["from"], r["order"][:1] != [r["is"]]].append(dict(t=round(r["t"], 1), dt=e["start"] - r["t"], dx=abs(b.x[L.ix(b, e["t"])] - b.x[i]), known=me is not None, view=bool(inview), tg=tg is not None, to=r["order"][0] if r["order"] else None))
    print("=====", s, mode)
    for f in (17, 50, 47, 43, 37, 96):
        for bad in (True, False):
            v = G.get((f, bad), [])
            if v and bad:
                q = np.percentile([x["dt"] for x in v], (10, 50, 90)).round(2).tolist()
                print(f"  {f}: it goes, he stays {len(v)}: s to his next cast {q}, over 1.5 s {sum(x['dt'] > 1.5 for x in v)}; px {np.percentile([x['dx'] for x in v], (10, 50, 90)).round().tolist()}; its target seen then {sum(x['view'] for x in v)} of {sum(x['tg'] for x in v)}; "
                      f"to {dict(collections.Counter(x['to'] for x in v))}")
    A = [x for (f, bad), v in G.items() if bad for x in v]
    print("  all", len(A), "under 0.6 s", sum(x["dt"] < 0.6 for x in A), "over 1.5 s", sum(x["dt"] > 1.5 for x in A), "of these on the ground", sum(x["dt"] > 1.5 for x in G.get((17, True), [])), "| ground, over 1.5:", [(x["t"], round(x["dt"], 1), round(x["dx"]), x["view"], x["to"]) for x in G.get((17, True), []) if x["dt"] > 1.5][:25])
