"""Movement plan, measurement B, the small checks behind the report: the 100 px block by kind and capture; births
against the deaths of the round before; the quiet spans (nobody seen killing); platform changes of mobs that are not a
walk along the same floor; other players in view against their kills.

    python tools/brain/mv_b_extra.py       -> OUT/extra.json
"""
import json
from collections import defaultdict

import numpy as np

from mv_b_data import CAPS, OUT
from mv_b_rounds import table


def main():
    out = {}
    for n in CAPS:
        d, R, view, rows = table(n)
        T, r = d["T"], {}
        f = lambda z: [int(sum(x["spawn"] for x in z)), len(z), round(float(np.mean([x["spawn"] for x in z])), 3) if z else None]
        r["free"] = f([x for x in rows if x["near"] >= 100 and x["near_other"] >= 100])
        r["own kind < 100"] = f([x for x in rows if x["near"] < 100])
        r["only another kind < 100"] = f([x for x in rows if x["near"] >= 100 and x["near_other"] < 100])
        r["free, own earlier mob alive"] = f([x for x in rows if x["near"] >= 100 and x["state"] == "alive"])
        r["free, dead < 5 s"] = f([x for x in rows if x["near"] >= 100 and x["state"] == "dead" and x["age"] < 5])
        r["free, dead >= 5 s"] = f([x for x in rows if x["near"] >= 100 and x["state"] == "dead" and x["age"] >= 5])
        D = np.histogram([x["t"] for x in d["deaths"]], np.r_[-1, R])[0]
        fr = [x for x in rows if x["near"] >= 100]
        r["spawns a free point by the deaths seen in the 7 s before"] = {
            f"{a}-{b - 1}": f([x for x in fr if a <= D[x["r"]] < b]) for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 6), (6, 30))}
        q = np.array([D[max(0, k - 4):k + 1].sum() == 0 for k in range(len(R))])
        r["no death seen for 5 rounds"] = f([x for x in fr if q[x["r"]]])
        seen, run = [], 0
        for k in range(len(R)):
            run = run + 1 if D[k] == 0 else 0
            seen.append(run)
        r["longest run of rounds with no death seen"] = max(seen)
        # other players' tags
        op, spans = {}, []
        for e in d["players"]:
            if e["ev"] == "player_new":
                op[e["id"]] = e["t"]
            elif e["id"] in op:
                spans.append((op.pop(e["id"]), e["t"]))
        spans += [(a, T[-1]) for a in op.values()]
        has = np.zeros(len(T), bool)
        for a, b in spans:
            if b - a > 1:
                has[np.searchsorted(T, a):np.searchsorted(T, b)] = True
        dd = [x for x in d["deaths"] if x["by"] == "another"]
        r["another player's tag in view, share of time"] = round(float(has.mean()), 3)
        r["deaths by another with a tag in view then"] = [sum(bool(has[max(0, min(len(T) - 1, int(np.searchsorted(T, x["t"]))) - 30)]) for x in dd), len(dd)]
        us = sum(x["by"] == "us" for x in d["deaths"])
        h = (T[-1] - T[0]) / 3600
        r["our kills an hour"], r["others' kills in view an hour"] = round(us / h), round(len(dd) / h)
        w = d["births"].values()
        r["faded in / traced"] = [sum(b["how"] == "faded in" for b in w), sum(b["point"] is not None for b in w)]
        pts = json.loads((OUT / "points.json").read_text(encoding="utf-8"))[n]["leaves"]
        if pts:
            r["platform changes > 60 px up or down between the two stands"] = sum(abs(c[7] - c[5]) > 60 for c in pts["cases"])
            r["of the first cases listed"] = len(pts["cases"])
        out[n] = r
        print("==", n)
        for k, v in r.items():
            print("  ", k, v)
    (OUT / "extra.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


main()
