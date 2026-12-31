"""Movement plan, measurement F: the graph's links and seconds against the user's own moves (tools/nav/mv_e_lib.py).

    python tools/nav/mv_f_graph.py       # -> F/missing.json, unused.json, seconds.json, landings.json, F/missing_*.png

Graphs: `today` = Graph.for_map(map) with config.Nav's defaults; `facts` = the same built from this character's facts
(track/facts.nav_of: walk, climb and jump speed; the jump's height, reach and sideways speed stay config's fitted
numbers, and the price of each move stays the fixed one of graph.ROUTE_COST).
A user's step (support -> next support) HAS A LINK when the graph holds one between the two nodes: `kind` = of the same
kind and side, `place` = also taken off inside its [lo, hi] +-8 px. drop on to one's own ladder with down held = descend.
"""
import collections
import json

import numpy as np

from mv_e_cases import sheet, tile
from mv_e_lib import CAPS, OUT, ROOT, L, load
from neuro.config import Nav
from neuro.track.facts import nav_of
from neuro.track.graph import ROUTE_COST, Graph

q, qs = L.q, L.qs
MAPS = {"Line 1": ("REF",), "Ant Tunnel IV": ("M1", "M2"), "Murky Swamp II": ("M3",)}
KIND = {"walk": "walk", "drop": "drop", "jump": "jump", "fall": "fall", "grab": "grab", "exit": "exit", "let_go": "let_go",
        "leap": "leap", "off_rope?": "leap", "jump?": "jump", "knock": "fall"}


def gkind(s):
    if s["kind"] == "step_on":
        return "descend" if s["sub"] == "top" else "grab"
    if s["kind"] == "catch":
        return "descend" if s["sub"] == "drop" else "grab"
    return KIND[s["kind"]]


def js(o):
    return o.item()


def dump(name, o):
    (OUT / "F").mkdir(parents=True, exist_ok=True)
    (OUT / "F" / name).write_text(json.dumps(o, indent=1, default=js), encoding="utf-8")


def arc(g, x, y, vx, v0, skip=None):
    """the real flight: gravity 2000, cap 670, from feet (x, y) -> (node, x, seconds) of the first surface coming down"""
    t, vy, dt = 0.0, -v0, 1 / 240
    while t < 3:
        v2 = min(670.0, vy + 2000 * dt)
        y2, x2 = y + (vy + v2) / 2 * dt, x + vx * dt
        for w in g.walls:
            if min(x, x2) < w.x1 < max(x, x2) and w.y1 < y2 < w.y2:
                x2, vx = x, 0.0
        if v2 > 0:
            k = np.flatnonzero((g.seg_x1 <= x2) & (g.seg_x2 >= x2))
            ys = g.seg_y1[k] + (x2 - g.seg_x1[k]) * (g.seg_y2[k] - g.seg_y1[k]) / (g.seg_x2[k] - g.seg_x1[k])
            hit = [(yy, int(g.seg_node[j])) for yy, j in zip(ys, k) if y - 1e-6 <= yy <= y2 and g.seg_node[j] != skip]
            if hit:
                return min(hit)[1], x2, t + dt
        x, y, vy, t = x2, y2, v2, t + dt
    return None, x, t


def possible(g, k, f, leap):
    """can this character take link k at all, by its facts: tried every 8 px of [lo, hi], running (walk speed) and, for
    dir 0, standing. -> (share of the take-offs that end on dst, what was tried)"""
    v0, vw = f["us.jump_speed"], f["us.walk_speed"]
    pts = np.linspace(k.lo, k.hi, max(2, int((k.hi - k.lo) / 8) + 1)) if k.hi > k.lo else [k.lo]
    ok = []
    if k.kind in ("jump", "fall", "drop"):
        p = g.platforms[k.src]
        for x in pts:
            y = p.y_at(p.clamp(x))
            if k.kind == "jump":
                hits = [arc(g, x, y, k.dir * vw, v0)[0]] if k.dir else [arc(g, x, y, 0.0, v0)[0]]
            elif k.kind == "fall":
                hits = [arc(g, x + k.dir, y, k.dir * vw, 0.0, skip=k.src)[0]]
            else:
                sg = [j for j in range(len(g.seg_x1)) if g.seg_node[j] == k.src and g.seg_x1[j] <= x <= g.seg_x2[j]]
                hits = [None if any(g.seg_forbid[j] or g.seg_cant[j] for j in sg) else arc(g, x, y + 2, 0.0, 0.0, skip=k.src)[0]]
            ok.append(k.dst in hits)
    elif k.kind == "grab":
        r, p = g.ropes[-1 - k.dst], g.platforms[k.src]
        for x in pts:
            y, dx = p.y_at(p.clamp(x)), abs(r.x - x)
            t0, t1 = max(0.0, (dx - 10) / vw), (dx + 10) / vw            # over the rope while running
            if k.dir == 0:
                t0, t1 = 0.0, 1.0
            ts = np.arange(t0, min(t1, 2 * v0 / 2000) + 1e-9, 1 / 60)
            yy = y - v0 * ts + 1000 * ts ** 2
            ok.append(bool(len(ts)) and bool(np.any((yy - 5 >= r.top) & (yy - 5 <= r.bottom))))
    elif k.kind == "leap":
        r = g.ropes[-1 - k.src]
        vx, vu = leap
        for y in pts:
            if k.dst < 0:
                r2 = g.ropes[-1 - k.dst]
                t = max(0.0, (abs(r2.x - r.x) - 10) / vx)
                yy = y - vu * t + 1000 * t * t
                n = arc(g, r.x, y, k.dir * vx, vu)
                ok.append(r2.top <= yy - 5 <= r2.bottom and n[2] > t)
            else:
                ok.append(arc(g, r.x, y, k.dir * vx, vu)[0] == k.dst)
    else:
        return None
    return float(np.mean(ok))


def main():
    out_missing, out_unused, out_secs, out_land = {}, {}, {}, {}
    # how the user leaves a rope by a jump: the real flight, for the test of the leap links
    vx, rise = [], []
    leaps = collections.Counter()
    for s in CAPS:
        u = load(s)
        for st in u.steps:
            if st["src"] < 0 and st["kind"] == "leap" and st["dir"]:
                leaps["rope" if st["dst"] < 0 else "floor"] += 1
                i, j = st["a"] + 2, min(st["b"], st["a"] + 14)
                if j - i > 8 and u.ok[i:j + 1].all():
                    vx.append(abs(np.polyfit(u.T[i:j + 1], u.x[i:j + 1], 1)[0]))
                    rise.append(u.y[st["a"]] - np.min(u.y[st["a"]:st["b"] + 1]))
    print("the user's jumps off a rope", dict(leaps), "| sideways px/s", qs(q(vx, 0)).replace("np.float64", ""), "| rise px",
          qs(q(rise, 0)).replace("np.float64", ""))
    leap = (float(np.median(vx)), float(np.sqrt(4000 * np.median(rise))))
    print("  -> taken for the leap test: sideways %.0f px/s, up %.0f px/s" % leap)
    dists = {k: [] for k in ("today", "facts", "facts_haste")}
    trips = {k: [] for k in ("today", "facts")}
    rows = {(r["cap"], r["a"], r["b"]): r for r in json.loads((OUT / "E" / "moves.json").read_text(encoding="utf-8"))}
    land = []
    tiles = []
    for mp, caps in MAPS.items():
        us = [load(c) for c in caps]
        u0 = us[0]
        g = Graph.for_map(u0.c.stay["map"], ROOT / "assets" / "mcw")
        gf = Graph.for_map(u0.c.stay["map"], ROOT / "assets" / "mcw", nav=nav_of(u0.f))
        gh = Graph.for_map(u0.c.stay["map"], ROOT / "assets" / "mcw", nav=nav_of(u0.fh))
        links = g.edges.nav.links
        pair = collections.defaultdict(list)
        for k in links:
            pair[(k.src, k.dst)].append(k)
        pf = collections.defaultdict(list)
        for k in gh.edges.nav.links:
            pf[(k.src, k.dst)].append(k)
        miss = collections.defaultdict(list)
        stats = collections.Counter()
        used = collections.Counter()
        for u in us:
            for s in u.steps:
                if s["src"] == s["dst"] or s["gap"] > 0.35 and not s["B"]["syn"]:
                    stats["skipped (same node, or our place lost)"] += 1
                    continue
                gk = gkind(s)
                d = s["dir"] if gk in ("jump", "fall", "leap", "grab") else 0
                pos = s["y0"] if s["src"] < 0 else s["x0"]
                ks = pair[(s["src"], s["dst"])]
                same = [k for k in ks if k.kind == gk]
                side = [k for k in same if k.dir == d or gk in ("grab", "jump") and k.dir in (0, d)]
                inside = [k for k in side if k.lo - 8 <= pos <= k.hi + 8]
                stats["steps"] += 1
                level = "no link" if not ks else "other kind" if not same else "other side" if not side else \
                    "outside its take-off" if not inside else "linked"
                stats[level] += 1
                if level == "linked":
                    used[id(inside[0])] += 1
                for k in ks:
                    if k.kind == gk:
                        used[(s["src"], s["dst"], gk)] += 1
                        break
                if level != "linked":
                    off = min([max(k.lo - pos, pos - k.hi) for k in side], default=None)
                    inf = any(k.kind == gk and (k.dir == d or k.dir == 0) and k.lo - 8 <= pos <= k.hi + 8
                              for k in pf[(s["src"], s["dst"])])
                    miss[(level, gk, s["src"], s["dst"])].append((u, s, off, inf))
                # question 4 and the arcs: where the graph says a drop / a fall / a running jump comes down
                if gk in ("drop", "fall", "jump") and s["src"] > 0 and s["dst"] > 0 and not s["hit"]:
                    nm = g.edges.nav
                    p = g.platforms[s["src"]]
                    if gk == "drop":
                        w = nm.below(s["x0"], p.y_at(p.clamp(s["x0"])) + 4)
                        px = s["x0"]
                    elif gk == "fall":
                        e = p.right if d > 0 else p.left
                        w = nm.below(e + 8 * d, (p.y_at(e)) - 4)
                        px = e + 8 * d
                    else:
                        h = nm.arc(s["x0"], p.y_at(p.clamp(s["x0"])), d) if d else None
                        w, px = (h[1], h[2]) if h else (None, None)
                        if not d:
                            w, px = nm._landing_above(s["x0"], p.y_at(p.clamp(s["x0"])), nm.cfg.jump_height, p), s["x0"]
                    v = u.walk_v(s["t0"])
                    vj = (u.fh if s["haste"] else u.f)["us.jump_speed"]
                    y0 = p.y_at(p.clamp(s["x0"]))
                    n2, x2, t2 = arc(g, s["x0"], y0 + (2 if gk == "drop" else 0), 0.0 if gk == "drop" else abs(s["vx0"]) * d if
                                     gk == "fall" else d * v, vj if gk == "jump" else 0.0, skip=None if gk == "jump" else s["src"])
                    land.append(dict(cap=u.s, t=s["t0"] - u.T[0], kind=gk, sub=s["sub"], src=s["src"], dst=s["dst"],
                                     graph=None if w is None else w.id, dx=None if px is None else abs(s["x1"] - s["x0"]) - abs(px - s["x0"]),
                                     arc=n2, arc_dx=abs(s["x1"] - s["x0"]) - abs(x2 - s["x0"]), syn=bool(s["B"]["syn"]), h=s["y1"] - s["y0"],
                                     running=abs(s["vx0"]) > 0.8 * v, secs=s["t1"] - s["t0"], arc_s=t2, d=d))
            # question 3: the seconds
            for m in u.moves:
                r = rows.get((u.s, m["a"], m["b"]))
                if r is None or r["rest"] >= 2:
                    continue
                for nm_, G in (("today", g), ("facts", gh if m["haste"] else gf)):
                    N = G.edges.nav
                    cost, ok, pos = 0.0, True, m["x0"]
                    for s in m["steps"]:
                        gk = gkind(s)
                        c = [k for k in N.links if k.src == s["src"] and k.dst == s["dst"] and k.kind == gk and
                             (k.dir in (0, s["dir"]) or gk not in ("jump", "fall", "leap", "grab"))]
                        if not c:
                            ok = False
                            break
                        here = pos if s["src"] < 0 else s["x0"]
                        # on a rope: climbed from where the graph says the grab was to where the user left it, or its end
                        want = s["y0"] if s["src"] < 0 and gk == "leap" else here
                        k = min(c, key=lambda k: abs(min(max(want, k.lo), k.hi) - want))
                        t = min(max(want, k.lo), k.hi)
                        cost += ROUTE_COST[gk] + (abs(t - pos) / N.cfg.climb_speed if s["src"] < 0 else 0.0)
                        pos = N.landing(k, t)
                    if ok:
                        dists[nm_].append((r["group"], cost, r["secs"], u.s, r["src"], r["dst"]))
                    if r["trip"] is not None and r["trip_rest"] < 2:
                        x = r["trip_x"]
                        way = N.route(m["src"], x, m["dst"], with_cost=True)
                        if way:
                            trips[nm_].append((r["group"], way[1], r["trip"], r["trip_cast"], len(way[0]), len(m["steps"]),
                                               u.s, r["src"], r["dst"]))
        print(f"\n== {mp}: {dict(stats)}")
        tab = []
        for (lv, gk, a, b), v in sorted(miss.items(), key=lambda z: -len(z[1])):
            offs = [x[2] for x in v if x[2] is not None]
            tab.append(dict(level=lv, kind=gk, src=a, dst=b, n=len(v), off=q(offs, 0), in_facts_graph=sum(x[3] for x in v),
                            others=sorted({(k.kind, k.dir) for k in pair[(a, b)]}), t=[round(x[1]["t0"] - x[0].T[0], 1) for x in v[:5]],
                            caps=[x[0].s for x in v[:5]]))
        for e in tab[:26]:
            print("  ", e["level"], e["kind"], f"{e['src']}>{e['dst']}", "n", e["n"], "px outside", qs(e["off"]).replace("np.float64", ""),
                  "| in the facts graph", e["in_facts_graph"], "| the graph has", e["others"], "|", e["caps"][0], e["t"][:3])
        out_missing[mp] = dict(stats=dict(stats), table=tab)
        for (lv, gk, a, b), v in sorted(miss.items(), key=lambda z: (z[0][0] != "no link", -len(z[1])))[:10]:
            u, s, *_ = v[len(v) // 2]
            tiles.append(tile(u, s["a"], s["b"], f"{u.s} {s['t0'] - u.T[0]:.1f}s {gk} {a}>{b} n{len(v)}: {lv}"))
        # question 2: the links between frequented nodes nobody took
        stood = collections.Counter()
        for u in us:
            for r in u.runs:
                stood[r["node"]] += (r["i1"] - r["i0"] + 1) / 60
        tot = sum(v for k, v in stood.items() if k > 0)
        freq = {k for k, v in stood.items() if (k > 0 and v / tot >= 0.02) or (k < 0 and v >= 1.0)}
        seen, un = {}, []
        for k in links:
            if k.src in freq and k.dst in freq:
                seen.setdefault((k.src, k.dst, k.kind, k.dir), []).append(k)
        leftover = collections.Counter()
        takenk = collections.Counter()
        for u in us:
            for s in u.steps:
                if s["src"] != s["dst"]:
                    takenk[(s["src"], s["dst"], gkind(s))] += 1
        for (a, b, kk, d), ks in seen.items():
            n = takenk[(a, b, kk)]
            if n:
                leftover[(kk, "used")] += 1
                continue
            ps = [possible(g, k, u0.f, leap) for k in ks]
            ph = [possible(g, k, u0.fh, leap) for k in ks]
            pb = None if ps[0] is None else max(ps)
            ph = None if ph[0] is None else max(ph)
            leftover[(kk, "never")] += 1
            if pb is not None and max(pb, ph) == 0:
                leftover[(kk, "never, and no take-off of it lands there by the facts")] += 1
            un.append(dict(kind=kk, src=a, dst=b, dir=d, spans=[(k.lo, k.hi) for k in ks], lands=pb, lands_haste=ph,
                           src_s=round(stood[a], 1), other_ways=sorted({z[2] for z in takenk if z[0] == a and z[1] == b})))
        print("  links between frequented nodes", {f"{a}: {b}": v for (a, b), v in sorted(leftover.items())})
        for e in sorted(un, key=lambda e: (1 if e["lands"] is None else e["lands"], e["kind"]))[:60]:
            if e["lands"] is not None and max(e["lands"], e["lands_haste"]) < 0.5:
                print("    ", e["kind"], f"{e['src']}>{e['dst']} dir {e['dir']}", [(round(a), round(b)) for a, b in e["spans"]],
                      "take-offs that land there: %.2f, Haste %.2f" % (e["lands"], e["lands_haste"]), "| the user went", e["other_ways"])
        # the same test on the links the user took: does it accept them
        acc = collections.defaultdict(list)
        for (a, b, kk, d), ks in seen.items():
            if takenk[(a, b, kk)] >= 2 and possible(g, ks[0], u0.f, leap) is not None:
                acc[kk].append(max(possible(g, k, u0.fh, leap) for k in ks))
        print("  the same test on links the user took twice or more (share > 0):", {k: (len(v), round(float(np.mean(np.array(v) > 0)), 2))
                                                                          for k, v in acc.items()})
        out_unused[mp] = dict(counts={f"{a}: {b}": v for (a, b), v in leftover.items()}, never=un,
                              test_on_used={k: v for k, v in acc.items()})
    sheet(tiles, OUT / "F" / "missing.png")
    print("\n== SECONDS: the graph's for the same links, from the user's own take-off, minus the user's (commitment -> standing on B)")
    for nm_ in ("today", "facts"):
        by = collections.defaultdict(list)
        for gk, c, s, cap, a, b in dists[nm_]:
            by[gk].append((c, s)); by["ALL"].append((c, s))
        for gk, v in by.items():
            e = np.array(v)
            r = dict(n=len(v), graph=q(e[:, 0], 2), user=q(e[:, 1], 2), err=q(e[:, 0] - e[:, 1], 2), mae=float(np.mean(abs(e[:, 0] - e[:, 1]))),
                     ratio=float(np.sum(e[:, 0]) / np.sum(e[:, 1])))
            out_secs[f"move {nm_} {gk}"] = r
            print(f"  {nm_:6s} {gk:12s} n {r['n']:4d} graph p50 {r['graph']['p50']} user p50 {r['user']['p50']} | error",
                  qs(r["err"]).replace("np.float64", ""), "| mean |error| %.2f | sum ratio %.2f" % (r["mae"], r["ratio"]))
    print("== TRIPS: route() from where the last throw or kill was to B, minus the user's trip")
    for nm_ in ("today", "facts"):
        by = collections.defaultdict(list)
        for gk, c, s, sc, *_ in trips[nm_]:
            by[gk].append((c, s)); by["ALL"].append((c, s))
        for gk, v in by.items():
            e = np.array(v)
            r = dict(n=len(v), graph=q(e[:, 0], 2), user=q(e[:, 1], 2), err=q(e[:, 0] - e[:, 1], 2), mae=float(np.mean(abs(e[:, 0] - e[:, 1]))),
                     med=float(np.median(abs(e[:, 0] - e[:, 1]))), ratio=float(np.sum(e[:, 0]) / np.sum(e[:, 1])),
                     corr=float(np.corrcoef(e.T)[0, 1]) if len(v) > 5 else None)
            out_secs[f"trip {nm_} {gk}"] = r
            print(f"  {nm_:6s} {gk:12s} n {r['n']:4d} graph p50 {r['graph']['p50']} user p50 {r['user']['p50']} | error",
                  qs(r["err"]).replace("np.float64", ""), "| median |error| %.2f | sum ratio %.2f | corr %s" % (r["med"], r["ratio"], r["corr"] and round(r["corr"], 2)))
        more = [(z[4], z[5]) for z in trips[nm_]]
        print("   the route has the same number of steps as the user's:", round(float(np.mean([a == b for a, b in more])), 2))
    print("\n== LANDINGS")
    for gk in ("drop", "fall", "jump"):
        for syn in (None, False):
            v = [z for z in land if z["kind"] == gk and (syn is None or z["syn"] == syn)]
            if gk == "jump":
                v = [z for z in v if z["d"]]
            if not v:
                continue
            e = dict(n=len(v), graph_right=float(np.mean([z["graph"] == z["dst"] for z in v])), arc_right=float(np.mean([z["arc"] == z["dst"] for z in v])),
                     dx=q([z["dx"] for z in v if z["graph"] == z["dst"]], 0), arc_dx=q([z["arc_dx"] for z in v if z["arc"] == z["dst"]], 0),
                     arc_s=q([z["secs"] - z["arc_s"] for z in v if z["arc"] == z["dst"]]))
            out_land[f"{gk}{'' if syn is None else ' landing seen'}"] = e
            print(f"  {gk} {'all' if syn is None else 'landing seen'}: n {e['n']} graph's floor right {e['graph_right']:.3f}, real flight's "
                  f"{e['arc_right']:.3f} | landed farther than the graph px", qs(e["dx"]).replace("np.float64", ""), "| than the flight px",
                  qs(e["arc_dx"]).replace("np.float64", ""), "| s", qs(e["arc_s"]).replace("np.float64", ""))
        wr = collections.Counter((z["cap"], z["src"], z["dst"], z["graph"], z["arc"]) for z in land if z["kind"] == gk and z["graph"] != z["dst"])
        print("    wrong (cap, from, landed, graph, flight):", wr.most_common(14))
    dump("missing.json", out_missing); dump("unused.json", out_unused); dump("seconds.json", out_secs)
    dump("landings.json", dict(summary=out_land, rows=land))


if __name__ == "__main__":
    main()
