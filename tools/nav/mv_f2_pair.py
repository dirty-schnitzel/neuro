"""Movement plan, measurement F2: two floors the user goes between - the ways in the graph, the ways he took, the price's error on
each, and what NavMap.route would have chosen from where his trip began (the last throw or kill on the floor; none: where
the visit began). After mv_f2_graph.py.

    python tools/nav/mv_f2_pair.py K4 194 231        # -> F2/pair_K4.json

graph px = the take-off the route picks, as px walked from the trip's start and (a rope) px from the rope; the user's beside it.
real cost = the REF price of that take-off with the walk to it at the character's speed (rope: by the px-from-rope class of
the user's own median error, so that a far catch costs what it cost him).
"""
import collections
import json
import sys

import numpy as np

import mv_f2_graph as F

fmt = lambda v, k=2: "-" if not len(v) else f"n{len(v)} " + "/".join(f"{x:.{k}f}" for x in (min(v), *np.percentile(v, (10, 50, 90)), max(v)))  # noqa: E731
cap, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
u = F.load(cap)
g = F.Graph.for_map(u.c.stay["map"], F.ROOT / "assets" / "mcw")
F.relabel(u, g)
nm = g.edges.nav
D = json.loads((F.OUT / f"{cap}.json").read_text(encoding="utf-8"))
P = {(r["a"], r["b"]): r for r in D["price"]}
out = {}
print("links on the ways between them:")
ropes = {k.dst for k in nm.links if k.src in (A, B) and k.dst < 0} & {k.src for k in nm.links if k.dst in (A, B) and k.src < 0}
for k in nm.links:
    if (k.src in (A, B) or k.src in ropes) and (k.dst in (A, B) or k.dst in ropes):
        print("  ", k.kind, f"{k.src}>{k.dst}", "dir", k.dir, (round(k.lo), round(k.hi)))
for a, b in ((A, B), (B, A)):
    mv = [m for m in u.moves if m["src"] == a and m["dst"] == b]
    ways, rows = collections.defaultdict(list), []
    for m in mv:
        r = P.get((m["a"], m["b"]))
        w = " > ".join(f"{F.gkind(s)}{'' if s['dst'] > 0 else ' ' + str(s['dst'])}" for s in m["steps"])
        if r is None:
            ways[w].append(None)
            continue
        ways[w].append(r)
        x = r.get("trip_x") if r.get("trip_x") is not None else r["trip_all_x"]
        rt = nm.route(a, x, b, with_cost=True)
        k = rt[0][0]
        t = min(max(x, k.lo), k.hi)
        rows.append(dict(t=r["t"], way=w, start=x, route=[z.kind for z in rt[0]], cost=rt[1], take=t, walked_graph=abs(t - x), walked_user=abs(r["x0"] - x),
                         rope_graph=abs(g.ropes[-1 - k.dst].x - t) if k.dst < 0 else None, rope_user=abs(r.get("to_rope")) if r.get("to_rope") is not None else None,
                         trip=r["trip"] if r["trip"] is not None else r["trip_all"], secs=r["secs"], x0=r["x0"]))
    print(f"\n{a} > {b}: {len(mv)} moves")
    for w, v in sorted(ways.items(), key=lambda z: -len(z[1])):
        v = [r for r in v if r]
        e = [r["err2"] for r in v if r["price"] is not None]
        print(f"   the user: {w}: {len(ways[w])} | seconds {fmt([r['secs'] for r in v])} | price - user {fmt(e, 3)} | |error| p50 {np.median(np.abs(e)):.3f} p90 {np.percentile(np.abs(e), 90):.3f}" if e else
              f"   the user: {w}: {len(ways[w])} | seconds {fmt([r['secs'] for r in v])}")
    print("   the route's choice:", dict(collections.Counter(" > ".join(r["route"]) for r in rows)), "| same way as the user", np.mean([
        [s.split(" ")[0] for s in r["way"].split(" > ")] == r["route"] for r in rows]).round(2))
    print("   px from the trip's start to the take-off, graph", fmt([r["walked_graph"] for r in rows], 0), "| user", fmt([r["walked_user"] for r in rows], 0))
    print("   seconds of the trip, graph", fmt([r["cost"] for r in rows]), "| user", fmt([r["trip"] for r in rows]))
    z = [r for r in rows if r["rope_graph"] is not None and r["rope_user"] is not None]
    if z:
        print("   px from the rope at the take-off, graph", fmt([r["rope_graph"] for r in z], 0), "| user", fmt([r["rope_user"] for r in z], 0))
        print("   the route jumps from 80 px or more:", np.mean([r["rope_graph"] >= 80 for r in z]).round(2), "| the user", np.mean([r["rope_user"] >= 80 for r in z]).round(2))
        for lo, hi in ((0, 50), (50, 60), (60, 70), (70, 80), (80, 120)):
            s = [r["secs"] for r in z if lo <= r["rope_user"] < hi]
            if s:
                v = u.fh["us.walk_speed"]
                print(f"      from {lo}-{hi} px: the user's seconds {fmt(s)}, with the walk from 85 px in added {np.median([r['secs'] + max(0, 85 - r['rope_user']) / v for r in z if lo <= r['rope_user'] < hi]):.2f}")
    print("   take-off x on the floor, user", fmt([r["x0"] for r in rows], 0))
    out[f"{a}>{b}"] = rows
print("\nroutes home from the outings:")
for n in sorted({m["dst"] for m in u.moves} - {A, B}):
    p = g.platforms[n]
    for b in (A, B):
        w = nm.route(n, (p.left + p.right) / 2, b, with_cost=True)
        print(f"   {n} > {b}:", w and (round(w[1], 2), [f"{k.kind} {k.src}>{k.dst}" for k in w[0]]))
seq = [m for m in u.moves if m["src"] != m["dst"]]
print("the user's outings (time, floors):")
cur = []
for m in seq:
    if m["src"] in (A, B) and m["dst"] not in (A, B):
        cur = [round(m["t0"] - u.T[0]), m["src"], m["dst"]]
    elif cur:
        cur.append(m["dst"])
        if m["dst"] in (A, B):
            print("   ", cur)
            cur = []
(F.OUT / f"pair_{cap}.json").write_text(json.dumps(out, default=F.js), encoding="utf-8")
