"""Movement plan, measurement F2 question 6 and the causes behind questions 1, 4, 5: a map's graph itself, and what each
repair of the link builder would give. Run mv_f2_graph.py on the captures first.

    python tools/nav/mv_f2_shape.py K2 REF          # prints, -> F2/shape_<CAP>.json

A  the floors: ends, height, slope, spawn points, the user's seconds on them, links in / out; pairs that cross, or whose end
   lies on another floor (within 8 px); floors nothing leads to; ropes with no floor at the top or under them
B  NavMap.arc's search: every take-off sample (4 px) of every floor, both sides, at 3 rounds (the builder's), at 25, and at 25 with
   an end asked when the first guess overshoots (mv_f2_graph.arc_n): how many samples change their landing floor, which links
C  the real missing steps: would the builder have the link with (1) the arc's search run to its end, (2) also no depth
   limit on a jump, (3) also a fall by its flight at the walk speed, (4) also a rope caught by the flight; one after another
D  jumps whose feet touched a floor on the way and were not seen standing: the falling speed drops by > 250 px/s in 3 frames
E  the rope price's error against the distance jumped from
"""
import collections
import json
import sys

import numpy as np

import mv_f2_graph as F
from neuro.nav.navmap import Link, _samples

OUT, q = F.OUT, F.q


def arc_rounds(nm, x, y, d, n):
    c = nm.cfg
    v, gr, vx, best = c.jump_speed, c.gravity, c.jump_vx, None
    for p in nm.platforms.values():
        yb = p.y_at(min(max(x + d * vx * v / gr * 2, p.left), p.right))
        for _ in range(n):
            disc = v * v - 2 * gr * (y - yb)
            if disc < 0:
                break
            t = (v + np.sqrt(disc)) / gr
            y2 = p.y_at(x + d * vx * t)
            if y2 is None:
                break
            if abs(y2 - yb) < 0.5:
                if best is None or t < best[0]:
                    best = (t, p, x + d * vx * t)
                break
            yb = y2
    return best


def shape(cap):
    u = F.load(cap)
    g = F.Graph.for_map(u.c.stay["map"], F.ROOT / "assets" / "mcw")
    F.relabel(u, g)
    nm, D = g.edges.nav, json.loads((OUT / f"{cap}.json").read_text(encoding="utf-8"))
    st, out = D["unused"]["stood"], {}
    print(f"\n######## {cap} {g.name}: {len(g.platforms)} floors, {len(g.ropes)} ropes, {len(nm.links)} links, {len(g.spawn_x)} spawn points,"
          f" walls {len(g.walls)}, one-floor joints {len(g.floor_joints)}")
    lin, lout = collections.defaultdict(set), collections.defaultdict(set)
    for k in nm.links:
        lin[k.dst].add(k.src); lout[k.src].add(k.dst)
    sp = collections.Counter(int(v) for v in g.spawn_node)
    print("A. floor: x left..right (width), y left > right, max slope | spawns, user s | nodes in, out")
    fl = {}
    for i, p in g.platforms.items():
        sl = max(abs(s.y2 - s.y1) / (s.x2 - s.x1) for s in p.segs)
        fl[i] = dict(x=(p.left, p.right), y=(p.segs[0].y1, p.segs[-1].y2), slope=round(sl, 2), spawns=sp[i], user_s=st.get(str(i), 0), n_in=len(lin[i]), n_out=len(lout[i]))
        print(f"   {i:4d} {p.left:6.0f}..{p.right:<6.0f}({p.right - p.left:4.0f}) y {p.segs[0].y1:5.0f} > {p.segs[-1].y2:5.0f} slope {sl:.2f} | {sp[i]:2d} {st.get(str(i), 0):6.1f} | {len(lin[i])} {len(lout[i])}"
              + ("   NOTHING LEADS HERE" if not lin[i] else ""))
    for j, r in enumerate(g.ropes):
        top, und = nm._top_platform(r), nm.below(r.x, r.bottom)
        reach = sorted({k.src for k in nm.links if k.dst == -1 - j and k.kind == "grab"})
        print(f"   rope {-1 - j:3d} x {r.x:6.0f} y {r.top:5.0f}..{r.bottom:<5.0f} ({r.bottom - r.top:3.0f}) {'ladder' if r.ladder else 'rope'} top on {top and top.id} "
              f"under it {und and und.id} ({und and round(und.y_at(r.x) - r.bottom)} px) grabbed from {reach} user s {st.get(str(-1 - j), 0)}")
    cross = []
    ps = list(g.platforms.values())
    for a in ps:
        for b in ps:
            if a.id >= b.id:
                continue
            lo, hi = max(a.left, b.left), min(a.right, b.right)
            if lo > hi:
                continue
            dy = [a.y_at(x) - b.y_at(x) for x in np.linspace(lo, hi, 60)]
            if min(dy) < 0 < max(dy) or min(np.abs(dy)) <= 8:
                cross.append((a.id, b.id, "cross" if min(dy) < 0 < max(dy) else "touch", round(float(min(np.abs(dy))), 1), (lo, hi)))
    print("   crossing or touching floors:", cross)
    out.update(floors=fl, crossing=cross)

    ch = collections.Counter()
    for p in ps:
        for x in _samples(p.left, p.right):
            y = p.y_at(x)
            for d in (-1, 1):
                a, b, c = arc_rounds(nm, x, y, d, 3), arc_rounds(nm, x, y, d, 25), F.arc_n(nm, x, y, d)
                ia, ib, ic = (z and z[1].id for z in (a, b, c))
                ch["samples"] += 1
                if ia != ib:
                    ch["changed by more rounds"] += 1
                if ia != ic:
                    ch["changed by both"] += 1
                    ch[f"{p.id} dir {d}: {ia} is really {ic}"] += 1
    print("B. the jump arc's search:", ch.most_common(25))
    out["arc"] = ch

    fix, left = collections.Counter(), []
    miss = [m for m in D["links"]["missing"] if not m["art"]]
    for m in miss:
        k, name = m["kind"], None
        if m["src"] > 0:
            p = g.platforms[m["src"]]
            y0, d = p.y_at(p.clamp(m["x0"])), m["dir"]
            if k == "jump" and d:
                h = F.arc_n(nm, m["x0"], y0, d)
                if h and h[1].id == m["dst"]:
                    name = "1 the arc's search to its end" if m["dy"] <= 140 else "2 no depth limit"
                elif any(F.arc(g, m["x0"], y0, d * v, u.fh["us.jump_speed"])[0] == m["dst"] for v in (162.5, 150.0, abs(m["vx0"]))):
                    name = "2b a jump by the real walk speed"
            elif k == "fall" and F.arc(g, m["x0"], y0, abs(m["vx0"]) * d, 0.0, skip=m["src"])[0] == m["dst"]:
                name = "3 a fall by its flight"
            elif k == "grab" and max(F.possible(g, Link("grab", m["src"], m["dst"], m["x0"], m["x0"], dd), u.fh, None) for dd in (d, -1, 1)) > 0:
                name = "4 a rope by the flight"
            elif k == "descend" and m["to_rope"] <= 20:
                name = "5 a rope's top caught from up to 20 px"
        fix[name or "still missing"] += 1
        if name is None:
            left.append((m["kind"], m["cls"], f"{m['src']}>{m['dst']}", m["t"], m["dx"], m["dy"], m["to_rope"]))
    n0 = D["links"]["clean"]
    print(f"C. {n0['linked']} of {n0['steps']} linked; the {len(miss)} real missing ones repaired by:", dict(sorted(fix.items())))
    print("   still missing (kind, class, from > to, t, dx, dy, px to the rope):", left)
    out["repairs"], out["still"] = fix, left

    td = []
    for s in u.steps:
        if F.gkind(s) != "jump" or s["src"] == s["dst"] or s["b"] - s["a"] < 20:
            continue
        a, b = s["a"] + 6, s["b"] - 4
        v = u.vy[a:b]
        for i in range(3, len(v) - 3):
            if v[i - 3] > 250 and v[i] < v[i - 3] - 250 and u.ok[a + i - 6:a + i + 3].all():
                near = g.nearest([u.x[a + i - 1]], [u.y[a + i - 1]], 8.0)[0][0]
                td.append((round(s["t0"] - u.T[0], 1), s["src"], s["dst"], int(near), round(s["air"], 2)))
                break
    print("D. jumps that touched a floor on the way (t, from, to, the floor touched, air s):", len(td), td[:25])
    out["touched"] = td

    ro = [r for r in D["price"] if r["price"] is not None and r["group"] == "rope_up"]
    print("E. rope up, price - user by px from the rope:")
    for lo, hi in ((-50, 30), (30, 70), (70, 85), (85, 100), (100, 200)):
        v = [r for r in ro if lo <= abs(r["to_rope"]) < hi]
        if v:
            print(f"   {lo}..{hi}: err", F.L.qs(q([r["err"] for r in v])).replace("np.float64", ""), "| rise", F.L.qs(q([r["grab_rise"] for r in v], 0)).replace("np.float64", ""))
    print("   off by more than 0.1 s: rise under 68", sum(abs(r["err"]) > .1 and r["grab_rise"] < 68 for r in ro), ", an up key > 0.3 s after the jump",
          sum(abs(r["err"]) > .1 and (r["up_key"] or 0) > 0.3 for r in ro), ", climb not at its speed (> 0.1 s lost)",
          sum(abs(r["err"]) > .1 and r["rope_s"] - r["climb_px"] / r["climb_v"] > 0.1 for r in ro), ", of", sum(abs(r["err"]) > .1 for r in ro))
    (OUT / f"shape_{cap}.json").write_text(json.dumps(out, default=F.js), encoding="utf-8")


if __name__ == "__main__":
    for c in sys.argv[1:]:
        shape(c)
