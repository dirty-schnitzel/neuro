"""Movement plan, measurement F2: what today's route() would do between a map's long floors, step by step against the flight: from
every 10 px of each long floor to every other, the first link that does not do what the graph says, and where it really puts
us. Also the stair links' windows and how much room they leave. No capture is needed but its facts.

    python tools/nav/mv_f2_traps.py N5 168 132 86 58 16 [--inside]   # -> F2/traps_N5.json
"""
import collections
import json
import sys

import numpy as np

import mv_f2_graph as F
from neuro.nav.navmap import Link

INSIDE = "--inside" in sys.argv                            # the take-off drawn inside a window: here its middle 60 %
cap, LONG = sys.argv[1], [int(v) for v in sys.argv[2:] if v != "--inside"]
u = F.load(cap)
g = F.Graph.for_map(u.c.stay["map"], F.ROOT / "assets" / "mcw")
nm, VW, VJ = g.edges.nav, u.f["us.walk_speed"], u.f["us.jump_speed"]


def really(k, t):
    """the floor / rope link k really ends on when taken at t"""
    if k.src < 0 or k.kind in ("descend", "walk"):
        return k.dst
    p = g.platforms[k.src]
    y = p.y_at(p.clamp(t))
    if k.kind == "fall":
        return F.arc(g, t + k.dir, y, k.dir * VW, 0.0, skip=k.src)[0]
    if k.kind == "drop":
        return k.dst if F.possible(g, Link("drop", k.src, k.dst, t, t), u.f, None) else None
    if k.kind == "jump":
        return F.arc(g, t, y, k.dir * VW, VJ)[0]
    return k.dst if F.possible(g, Link("grab", k.src, k.dst, t, t, k.dir), u.f, None) else None


out, tot = [], collections.Counter()
for a in LONG:
    for b in LONG:
        if a == b:
            continue
        p, bad, n, edge, use = g.platforms[a], collections.defaultdict(list), 0, 0, collections.Counter()
        for x in np.arange(p.left + 5, p.right - 4, 10):
            way = nm.route(a, x, b)
            n += 1
            if way is None:
                bad["NO ROUTE"].append(x)
                continue
            use[" > ".join(k.kind + (f" {k.dst}" if k.dst not in LONG else "") for k in way)] += 1
            pos, atedge = x, False
            for k in way:
                m = 0.2 * (k.hi - k.lo) if INSIDE and k.kind in ("grab", "jump") else 0.0
                t = min(max(pos, k.lo + m), k.hi - m)
                r = really(k, t)
                if k.kind in ("grab", "jump") and t in (k.lo, k.hi) and k.hi - k.lo > 8:
                    atedge = True
                if r != k.dst:
                    bad[f"{k.kind} {k.src}>{k.dst} really {r}"].append(x)
                    break
                pos = nm.landing(k, t)
            edge += atedge
        tot["n"] += n
        tot["bad"] += sum(len(v) for v in bad.values())
        tot["edge"] += edge
        out.append(dict(a=a, b=b, n=n, bad={k: (len(v), min(v), max(v)) for k, v in bad.items()}, edge=edge, ways=use))
        print(f"{a} > {b}: {n} starts, a step that ends elsewhere in {sum(len(v) for v in bad.values())}: "
              + "; ".join(f"{k} (x {min(v):.0f}..{max(v):.0f}, n {len(v)})" for k, v in bad.items()) + f" | taken at a window's edge {edge} | ways {dict(use.most_common(4))}")
print("all pairs:", dict(tot))
print("\nlinks of the stairs and ropes: window, share of its take-offs that work, the working part by the flight:")
for k in sorted(nm.links, key=lambda k: (k.src, k.dst, k.kind)):
    if k.kind == "jump" and (k.dst not in LONG or k.src not in LONG) or k.kind == "grab":
        if g.platforms[k.src].y_at(g.platforms[k.src].clamp((k.lo + k.hi) / 2)) < (g.platforms[k.dst].y_at(g.platforms[k.dst].left) if k.dst > 0 else -9e9):
            continue                                                                       # downwards
        xs = np.arange(k.lo, k.hi + 0.1, 2)
        ok = [x for x in xs if really(k, x) == k.dst]
        print(f"   {k.kind} {k.src}>{k.dst} dir {k.dir}: {k.lo:.0f}..{k.hi:.0f} ({k.hi - k.lo:.0f} px) works {len(ok) / max(1, len(xs)):.2f}" + (f" on {min(ok):.0f}..{max(ok):.0f}" if ok and len(ok) < len(xs) else ""))
(F.OUT / f"traps_{cap}{'_inside' if INSIDE else ''}.json").write_text(json.dumps(out, default=F.js), encoding="utf-8")
