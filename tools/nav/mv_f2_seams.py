"""Movement plan, measurement F2: seams - where two floor nodes meet within TOL px, so that they look like one ground: what the graph
has across each, what the user did there, and the graph's coverage / seconds / price with such floors joined.

    python tools/nav/mv_f2_seams.py K1 K2 REF          # captures (after mv_f2_graph.py)   -> F2/seams.json
    python tools/nav/mv_f2_seams.py --map 10003061 ... # a map's geometry alone, no capture

A SEAM is found by geometry: the end of floor `a` lies over, under or beside floor `b` (<= TOL px up or down, <= TOL px sideways).
`step` = b's surface less a's end there: + = b is lower (one walks off and drops that far), - = b is higher (a jump is needed).
JOINED floors = the groups the seams connect. ACROSS: a route from 40 px before the seam's place to 40 px after it, by NavMap.route
with config's speeds, against walking the 80 px. WALKED UNDER: the user walked on the lower floor past the upper one's low
end (20 px either side) and stayed on the lower floor - so there the ground is not one for walking.
"""
import collections
import json
import sys

import numpy as np

import mv_f2_graph as F

TOL = 20


def seams(g):
    out = []
    for a in g.platforms.values():
        for side, x, y in ((-1, a.left, a.segs[0].y1), (1, a.right, a.segs[-1].y2)):
            for b in g.platforms.values():
                if b is a or not b.left - TOL <= x <= b.right + TOL:
                    continue
                yb = b.y_at(b.clamp(x))
                if abs(yb - y) <= TOL:
                    out.append(dict(a=a.id, side=side, b=b.id, x=x, step=round(yb - y, 1)))
    return out


def groups(g, ss):
    rep = {i: i for i in g.platforms}
    for s in ss:
        ra, rb = rep[s["a"]], rep[s["b"]]
        rep = {k: min(ra, rb) if v in (ra, rb) else v for k, v in rep.items()}
    return rep


def geometry(g):
    nm, ss = g.edges.nav, seams(g)
    print(f"\n######## {g.map_id} {g.name}: {len(ss)} seams (<= {TOL} px)")
    for s in ss:
        a, b, x = g.platforms[s["a"]], g.platforms[s["b"]], s["x"]
        s["links"] = {f"{p}>{r}": [(k.kind, k.dir, round(k.lo), round(k.hi)) for k in nm.links if k.src == p and k.dst == r]
                      for p, r in ((a.id, b.id), (b.id, a.id))}
        ax, bx = a.clamp(x - s["side"] * 40), b.clamp(x + s["side"] * 40)
        s["across"] = {}
        for p, px, r, rx in ((a.id, ax, b.id, bx), (b.id, bx, a.id, ax)):
            w = nm.route(p, px, r, rx, with_cost=True)
            s["across"][f"{p}>{r}"] = (round(w[1], 2) if w else None, round(abs(px - rx) / nm.cfg.walk_speed, 2), w and [k.kind for k in w[0]])
        print(f"  end of {a.id} ({'right' if s['side'] > 0 else 'left'}, x {x:.0f}) at {b.id}, step {s['step']:+.0f} px (+ = down)")
        for k, v in s["links"].items():
            c = s["across"][k]
            print(f"      {k}: links {v or 'NONE'} | route across {c[0]} s by {c[2]}, the plain walk {c[1]} s")
    rep = groups(g, ss)
    gr = collections.defaultdict(list)
    for k, v in rep.items():
        gr[v].append(k)
    print("  joined:", [v for v in gr.values() if len(v) > 1])
    return ss, rep


def capture(cap):
    u = F.load(cap)
    g = F.Graph.for_map(u.c.stay["map"], F.ROOT / "assets" / "mcw")
    F.relabel(u, g)
    ss, rep = geometry(g)
    D = json.loads((F.OUT / f"{cap}.json").read_text(encoding="utf-8"))
    bad = F.flags(u, g)
    same = lambda s, d: s > 0 and d > 0 and rep[s] == rep[d]  # noqa: E731
    lk = F.links(u, g, g, bad)
    miss = [m for m in lk["missing"] if not m["art"]]
    steps = [s for s in u.steps if s["src"] != s["dst"] and not (s["gap"] > .35 and not s["B"]["syn"]) and id(s) not in bad]
    ins = [s for s in steps if same(s["src"], s["dst"])]
    mi = [m for m in miss if same(m["src"], m["dst"])]
    kinds = collections.defaultdict(collections.Counter)
    for s in ins:
        kinds[f"{s['src']}>{s['dst']}"][s["kind"]] += 1
    under = {}
    for s in ss:
        lo, hi = (s["b"], s["a"]) if s["step"] > 0 else (s["a"], s["b"])   # the lower floor, the upper one
        x, n = s["x"], 0
        for r in u.runs:
            if r["node"] == lo:
                xs = u.x[r["i0"]:r["i1"] + 1]
                n += int(np.any((xs[:-1] - x) * (xs[1:] - x) <= 0) and xs.min() < x - 20 and xs.max() > x + 20) if len(xs) > 1 else 0
        under[f"{lo} past {hi}'s end"] = n
    rr = lambda v: sum(z["today"] for z in v) / max(1e-9, sum(z["user"] for z in v))  # noqa: E731
    at = {r["a"]: r for r in D["price"]}
    sec = [z for z in D["seconds"] if z["today"] is not None and z["a"] in at]
    s_in = [z for z in sec if same(at[z["a"]]["src"], at[z["a"]]["dst"])]
    s_out = [z for z in sec if not same(at[z["a"]]["src"], at[z["a"]]["dst"])]
    pr = [r for r in D["price"] if r["price"] is not None and not r["art"]]
    ld = [z for z in F.landings(u, g, bad) if not z["art"] and (z["kind"] != "jump" or z["d"])]
    res = dict(steps=len(steps), linked=len(steps) - len(miss), steps_joined=len(steps) - len(ins), linked_joined=len(steps) - len(ins) - len(miss) + len(mi),
               moves=len(u.moves), across=kinds, walked_under=under)
    print(f"  {cap}: steps {len(steps)}, linked {res['linked'] / len(steps):.3f} | on a joined ground {len(ins)} (not linked {len(mi)}) | the rest "
          f"{res['steps_joined']}, linked {res['linked_joined'] / res['steps_joined']:.3f}")
    print("   not linked, the rest, by class:", dict(collections.Counter(m["cls"] for m in miss if not same(m["src"], m["dst"]))))
    print("   the user across the seams:", {k: dict(v) for k, v in kinds.items()}, "| walked under:", under)
    print(f"   graph / user seconds: all {rr(sec):.2f} (n {len(sec)}), on a joined ground {rr(s_in):.2f} (n {len(s_in)}: graph {sum(z['today'] for z in s_in):.1f} s, user "
          f"{sum(z['user'] for z in s_in):.1f} s), the rest {rr(s_out):.2f} (n {len(s_out)})")
    res["ratio"] = dict(all=rr(sec), joined_ground=rr(s_in), rest=rr(s_out))
    for k in ("ALL", "jump_up", "jump_across", "jump_off", "fall", "drop", "rope_up"):
        row = []
        for f in (lambda r: True, lambda r: not same(r["src"], r["dst"])):
            e = np.abs([r["err2"] for r in pr if k in ("ALL", r["group"]) and f(r)])
            row.append(f"{np.median(e):.3f} / {np.percentile(e, 90):.3f} (n {len(e)}, over 0.1 s {np.mean(e > .1):.2f})" if len(e) else "-")
        res[f"price {k}"] = row
        print(f"   price |error| p50 / p90 {k:11s} raw {row[0]} | joined {row[1]}")
    for k in ("fall", "jump", "drop"):
        row = []
        for f in (lambda z: True, lambda z: not same(z["src"], z["dst"])):
            v = [z for z in ld if z["kind"] == k and f(z)]
            row.append(f"n {len(v)} graph {np.mean([z['graph'] == z['dst'] for z in v]):.3f} flight {np.mean([z['arc'] == z['dst'] for z in v]):.3f}" if v else "-")
        jo = [z for z in ld if z["kind"] == k]
        row.append(f"{np.mean([rep.get(z['graph'], z['graph']) == rep[z['dst']] for z in jo]):.3f} / {np.mean([rep.get(z['arc'], z['arc']) == rep[z['dst']] for z in jo]):.3f}")
        res[f"landing {k}"] = row
        print(f"   landing {k}: raw {row[0]} | without the joined ground {row[1]} | all, right when the joined floor is right {row[2]}")
    return dict(res, seams=ss)


if __name__ == "__main__":
    out = {}
    a = sys.argv[1:]
    maps = a[a.index("--map") + 1:] if "--map" in a else []
    for c in a[:a.index("--map")] if maps else a:
        out[c] = capture(c)
    for m in maps:
        geometry(F.Graph.for_map(int(m), F.ROOT / "assets" / "mcw"))
    if out:
        (F.OUT / "seams.json").write_text(json.dumps(out, default=F.js, indent=1), encoding="utf-8")
