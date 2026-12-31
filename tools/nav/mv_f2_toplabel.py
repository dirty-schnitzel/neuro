"""Movement plan, measurement F2: the "pause at a rope's top" is the label, not the user. At a rope's top the feet reach the floor in
one step (1-4 px over the rope's end) and the place turns to `stand` at once - or stays `rope` for about 0.13 s more although the
feet do nothing different and walk off just as soon (on K4 our tag is lost in those frames; on K3 it is not: why is open). Here every rope up ends on the
first frame its feet are at or above the rope's end (+ 1 frame, where the undisturbed ones turn to stand), and the REF price is
graded again, its constants unchanged and fitted anew on REF beside it.

    python tools/nav/mv_f2_toplabel.py REF K1 K2 K3 K4 M1 M2 M3      # after mv_f2_graph.py -> F2/toplabel.json
"""
import json
import sys

import numpy as np

import mv_f2_graph as F

names = sys.argv[1:]
res, rows = {}, {}
for c in names:
    u = F.load(c)
    F.relabel(u, F.Graph.for_map(u.c.stay["map"], F.ROOT / "assets" / "mcw", edges=False))
    D = json.loads((F.OUT / f"{c}.json").read_text(encoding="utf-8"))
    mv = {(m["a"], m["b"]): m for m in u.moves}
    rows[c] = []
    for r in D["price"]:
        if r["group"] != "rope_up" or r["price"] is None or r["art"]:
            continue
        m = mv[(r["a"], r["b"])]
        rp, b, i0 = u.g.ropes[-1 - r["ropes"][0]], m["b"], m["steps"][0]["b"]
        first = next((j for j in range(max(i0, b - 40), b + 1) if u.y[j] - rp.top <= 0), b)
        cut = max(0.0, float(u.T[b] - u.T[min(first + 1, b)]))
        lost = bool((~u.ok[first:b + 1]).any())
        go = next((j for j in range(first + 1, min(first + 90, u.n)) if abs(u.x[j] - u.x[first]) > 3 and u.ok[j]), None)
        jk = next((float(d - u.T[first]) for d in u.jd if u.T[first] - 0.05 <= d <= u.T[first] + 1), None)
        rows[c].append(dict(t=r["t"], far=abs(r["to_rope"]), cut=cut, lost=lost, err=r["err2"], err_new=r["err2"] + cut, secs=r["secs"],
                            go=None if go is None else float(u.T[go] - u.T[first]), jump=jk))
ref = float(np.median([z["err_new"] for z in rows["REF"]])) if "REF" in rows else 0.0
print("REF's constant would move by %+.3f s" % -ref)
z3 = lambda v: "%.3f / %.3f, over 0.1 s %.2f" % (np.median(np.abs(v)), np.percentile(np.abs(v), 90), np.mean(np.abs(v) > .1))  # noqa: E731
for c, w in rows.items():
    late = [z["cut"] > 0.05 for z in w]
    print(f"\n{c}: n {len(w)}, the label late by > 0.05 s in {sum(late)} ({np.mean(late):.2f}), late by p50 {np.median([z['cut'] for z, k in zip(w, late) if k] or [0]):.3f} s;"
          f" our tag lost there: {sum(z['lost'] for z, k in zip(w, late) if k)} of the late ones, {sum(z['lost'] for z, k in zip(w, late) if not k)} of the others")
    for nm, k in (("late", True), ("others", False)):
        g = [z["jump"] for z, x in zip(w, late) if x == k and z["jump"] is not None]
        s = [z["go"] for z, x in zip(w, late) if x == k and z["go"] is not None]
        if len(g) > 3 and len(s) > 3:
            print(f"   {nm}: feet at the top -> the next jump key p10/p50 {np.percentile(g, 10):.3f} / {np.median(g):.3f} (n {len(g)}), -> 3 px aside {np.percentile(s, 10):.3f} / {np.median(s):.3f} (n {len(s)})")
    res[c] = {}
    for nm, lo, hi in (("all", 0, 1e9), ("< 70 px", 0, 70), ("70-85 px", 70, 85), (">= 85 px", 85, 1e9)):
        v = [z for z in w if lo <= z["far"] < hi]
        if v:
            o, n, f = ([z["err"] for z in v], [z["err_new"] for z in v], [z["err_new"] - ref for z in v])
            res[c][nm] = dict(n=len(v), old=np.abs(o).tolist(), new=np.abs(n).tolist())
            print(f"   {nm:9s} n {len(v):3d} as labelled {z3(o)} | by the feet {z3(n)}, signed p50 {np.median(n):+.3f}")
(F.OUT / "toplabel.json").write_text(json.dumps(dict(shift=-ref, rows=rows), default=F.js), encoding="utf-8")
