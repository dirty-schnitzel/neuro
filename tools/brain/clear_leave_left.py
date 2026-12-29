"""A raised platform left with a living mob seen on it: which rule made the bot go (its tick record: where.py's candidates, the mobs it lets pass, a hit), beside how the user left such ones.
Judged on the look the final way off was taken (the last change of the pick to a place off the ground before leaving)."""
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_leave_lib as L  # noqa: E402

D = L.cache()
OWN = {k: {str(n) for n, g in L.NAME.items() if g == k} for k in set(L.NAME.values())}
show = "show" in sys.argv


def first_on(z, v, m):
    """when the mob was first seen on the picture"""
    i = v["b"]
    while i > 0 and z.T[v["b"]] - z.T[i] < 30:
        if not any(x[0] == m for x in z.mobs[i]):
            j = i
            while j > 0 and z.T[i] - z.T[j] < 0.5 and not any(x[0] == m for x in z.mobs[j]):
                j -= 1
            if z.T[i] - z.T[j] >= 0.5:
                return z.T[i]
            i = j
        i -= 1
    return -1.0


def why(s, z, rows, v):
    if v["how"] == "thrown off":
        return "thrown off by a hit", 0
    if v["how"] == "shot's jump":
        return "a jump-shot carried it off", 0
    # the look the place off the platform became the pick for good
    i = v["b"]
    own = OWN[v["g"]]
    off = lambda i: (p := z.R[i]["where"].get("pick")) and p[0].split(".")[0] not in own  # noqa: E731
    if not off(i):
        i -= 1
    if not off(i):
        return "no place off it was chosen (walked or shot off)", 0
    while i > v["a"] and off(i):
        i -= 1
    t = z.T[i + 1]
    rs = [(q, z.T[z.at(q[4])]) for n, q in rows.items() if v["ta"] <= q[4] <= v["tb"] and q[4] >= t - 0.02]
    out = []
    for m in v["left_ids"]:
        if first_on(z, v, m) > t:
            out.append("it appeared after the way was chosen")
        elif any(m in (z.R[k]["where"].get("passing") or []) for k in range(i, v["b"] + 1)):
            out.append("a mob let pass (`behind`)")
        elif any(r["place"].split(".")[0] in own for q, _ in rs for r in q[0]):
            q = next(q for q, _ in rs if any(r["place"].split(".")[0] in own for r in q[0]))
            a = max((r["u"] for r in q[0] if r["place"].split(".")[0] in own))
            out.append("its place lost to another by value" if a < q[0][0]["u"] - 1e-6 else "its place was best, the other kept (margin)")
        else:
            out.append("not among the candidates: counted dead, no point shoots it, or given up")
    order = ["its place lost to another by value", "its place was best, the other kept (margin)", "a mob let pass (`behind`)", "not among the candidates: counted dead, no point shoots it, or given up", "it appeared after the way was chosen"]
    return next(o for o in order if o in out), v["tb"] - t


for name, H in (("H7+H4", ("H7", "H4")), ("H3 + N1 .. N6", ("H3",) + L.NEW)):
    c, n, mobs = Counter(), 0, Counter()
    for s in H:
        z, rows = L.load(s), pickle.load(open(L.OUT / f"rows_{s}.pkl", "rb"))
        for v in D[s]:
            n += 1
            if v["left"]:
                k, ago = why(s, z, rows, v)
                c[k] += 1
                mobs[k] += v["left"]
                if show:
                    print(s, round(v["tb"], 1), v["g"], "->", v["to"], v["how"], v["left"], k, f"chosen {ago:.1f} s before leaving; killed {v['nk']}")
    print(f"\n{name}: {n} visits, {sum(c.values())} left with a living mob ({sum(mobs.values())} mobs)")
    for k, q in c.most_common():
        print(f"  {k:78s} {q:3d} visits = {100 * q / n:.1f} % of all, {mobs[k]} mobs = {mobs[k] / n:.3f} a visit")
U = [v for s in L.USER for v in D[s]]
print(f"\nuser: {len(U)} visits, {sum(v['left'] > 0 for v in U)} left with a living mob ({sum(v['left'] for v in U)} mobs):", Counter(v["how"] for v in U if v["left"]))
