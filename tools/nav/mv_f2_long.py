"""Movement plan, measurement F2: the graph a bot will plan on between a map's long floors - every link checked by the character's own
flight, every way between the floors (the user's trips, NavMap.route's, and the alternatives), and the seconds of each by
the graph, by the REF price and by the user. After mv_f2_graph.py.

    python tools/nav/mv_f2_long.py N5 168 132 86 58 16        # top to bottom -> F2/long_N5.json

FACTS  walk: |vx| p50 where one walk key has been down 0.4 s and the feet stand; jump: the top of jumps landing level; climb: held climbs
TRIP   from the last moment on one long floor to the first on another; small floors and ropes between are its way. seconds from the
       commitment of its first move to the landing of its last (time spent on the small floors is inside: `stops`)
PRICE  walk to each take-off at the walk speed + mv_f_price's constants + the flight; a rope timed by the feet (0.394) with REF's
       distance classes (0 / +0.08 / +0.48 s at < 70 / 70-85 / >= 85 px), a take-off 60 px from the rope
"""
import collections
import json
import sys

import numpy as np

import mv_f2_graph as F
from neuro.nav.navmap import Link

cap, LONG = sys.argv[1], [int(v) for v in sys.argv[2:]]
fmt = lambda v, k=2: "-" if not len(v) else f"n{len(v)} " + "/".join(f"{x:.{k}f}" for x in (min(v), *np.percentile(v, (10, 50, 90)), max(v)))  # noqa: E731
u = F.load(cap)
g = F.Graph.for_map(u.c.stay["map"], F.ROOT / "assets" / "mcw")
F.relabel(u, g)
nm, f = g.edges.nav, u.f
VW, VJ, VC = (f[k] for k in F.FACTS)
APEX = VJ * VJ / 4000

# ---- the facts on the footage
L_, R_ = u.d.heldarr["left"], u.d.heldarr["right"]
one, w = (L_ ^ R_) & (u.lab > 0), []
run = 0
for i in range(1, u.n):
    run = run + 1 if one[i] and L_[i] == L_[i - 1] and u.lab[i] == u.lab[i - 1] and u.ok[i] else 0
    if run > 24 and run % 6 == 0:
        k = np.arange(i - 11, i + 1)
        w.append(abs(np.polyfit(u.T[k], u.x[k], 1)[0]))
tops = [s["y0"] - float(np.min(u.y[s["a"]:s["b"] + 1])) for s in u.steps if s["kind"] == "jump" and abs(s["y1"] - s["y0"]) < 3 and u.ok[s["a"]:s["b"] + 1].all()]
cl = []
for r in u.runs:
    if r["k"] == "rope" and r["i1"] - r["i0"] > 50:
        k = np.arange(r["i0"] + 12, r["i1"] - 10)
        v = -np.polyfit(u.T[k], u.y[k], 1)[0]
        if np.all(u.d.heldarr["up"][k]) and u.ok[k].all():
            cl.append(v)
print(f"FACTS {cap}: walk {VW} jump speed {VJ} (top {APEX:.1f} px) climb {VC} | footage: walk", fmt(w, 1), "| jump's top", fmt(tops, 1), "| climb", fmt(cl, 1))

# ---- every link against the flight
forbid = sorted({int(n) for n, a, b in zip(g.seg_node, g.seg_forbid, g.seg_cant) if a or b})
print("no-drop floors:", forbid, "| ropes with no floor at the top:", [-1 - i for i, r in enumerate(g.ropes) if nm._top_platform(r) is None])
bad, cnt = [], collections.Counter()
for k in nm.links:
    p = F.possible(g, k, f, (203.0, 219.0))
    cnt[k.kind] += 1
    if p is None or p >= 0.5:
        continue
    real = None
    if k.kind == "fall":
        pl = g.platforms[k.src]
        real = [F.arc(g, k.lo + k.dir, pl.y_at(pl.clamp(k.lo)), k.dir * v, 0.0, skip=k.src)[0] for v in (VW, 0.5 * VW, 30.0)]
    elif k.kind == "jump":
        pl = g.platforms[k.src]
        real = dict(collections.Counter(F.arc(g, x, pl.y_at(pl.clamp(x)), k.dir * VW, VJ)[0] for x in np.linspace(k.lo, k.hi, 9)))
    bad.append((k.kind, f"{k.src}>{k.dst}", k.dir, (round(k.lo), round(k.hi)), round(p, 2), real))
print("links:", dict(cnt), "\nLINKS WHERE UNDER HALF THE TAKE-OFFS WORK by the flight (kind, from>to, side, span, share; falls: the floor really hit at full, half, 30 px/s):")
for b in sorted(bad, key=lambda z: (z[0], z[4])):
    print("  ", b)
print("LANDINGS THE BUILDER DOES NOT HAVE: jumps (every 8 px, running) and falls by the flight, to a floor with no such link:")
have, lack = {(k.src, k.dst, k.kind) for k in nm.links}, collections.defaultdict(list)
for p in g.platforms.values():
    if p.id == 82 or not any(k.dst == p.id for k in nm.links) and p.id not in LONG:
        continue
    for d in (-1, 1):
        for x in np.arange(p.left + 1, p.right, 8):
            n = F.arc(g, x, p.y_at(x), d * VW, VJ)[0]
            if n is not None and n != p.id and (p.id, n, "jump") not in have:
                lack[("jump", p.id, n, d)].append(round(x))
        if p.open_right if d > 0 else p.open_left:
            e = p.right if d > 0 else p.left
            n = F.arc(g, e + d, p.y_at(e), d * VW, 0.0, skip=p.id)[0]
            if n is not None and (p.id, n, "fall") not in have:
                lack[("fall", p.id, n, d)].append(round(e))
for k, v in sorted(lack.items()):
    print("  ", k, "take-offs", len(v), (min(v), max(v)))


def fall_s(h):
    h1 = 670 ** 2 / 4000
    return float(np.sqrt(2 * h / 2000) if h <= h1 else 670 / 2000 + (h - h1) / 670)


def price(way, x):
    """(seconds, walked px, the least share of take-offs that work)"""
    s, pos, walked = 0.0, x, 0.0
    for i, k in enumerate(way):
        if k.src < 0:
            continue
        t = min(max(pos, k.lo), k.hi)
        p = g.platforms[k.src]
        if k.kind == "grab":
            r = g.ropes[-1 - k.dst]
            t = r.x - np.sign(r.x - pos) * min(60, abs(r.x - pos))
            t = p.clamp(t)
            s += 0.394 + max(0.0, p.y_at(t) - 78 - r.top) / VC
        y = p.y_at(p.clamp(t))
        walked += abs(t - pos)
        if k.kind == "drop":
            s += F.CONST["drop"] + fall_s(g.platforms[k.dst].y_at(g.platforms[k.dst].clamp(t)) - y)
        elif k.kind == "fall":
            s += F.CONST["fall"] + fall_s(max(0, nm.platforms[k.dst].y_at(nm.platforms[k.dst].clamp(t)) - y))
        elif k.kind == "jump":
            q_ = g.platforms[k.dst]
            dy = y - q_.y_at(q_.clamp(nm.landing(k, t)))
            s += F.CONST["jump_up" if dy > 4 else "jump_off" if dy < -4 else "jump_across"] + VJ / 2000 + fall_s(max(0, APEX - dy))
        pos = g.ropes[-1 - k.dst].x if k.dst < 0 else nm.landing(k, t)
    return s + walked / VW, walked


def name(way):
    return " > ".join(f"{k.kind}" + (f" {k.dst}" if k.dst not in LONG else "") for k in way)


# ---- the user's trips
trips, cur, last = [], None, None
for r in u.runs:
    if r["node"] in LONG:
        if last is not None and last["node"] != r["node"]:
            trips.append((last, r))
        last = r
mv = [m for m in u.moves]
out = []
for A, B in trips:
    ms = [m for m in mv if A["i1"] <= m["a"] and m["b"] <= B["i0"]]
    if not ms:
        continue
    st = []
    for m in ms:
        if m["src"] == m["dst"]:
            continue
        for s in m["steps"]:
            st.append(F.gkind(s) + (f" {s['dst']}" if s["dst"] not in LONG else ""))
    f0, tb = ms[0], u.T[B["i0"]]
    if ms[-1]["steps"][-1]["kind"] == "exit":
        rp = g.ropes[-1 - ms[-1]["steps"][-1]["src"]]
        j = next((j for j in range(max(ms[-1]["a"], B["i0"] - 40), B["i0"]) if u.y[j] - rp.top <= 0), B["i0"])
        tb = u.T[min(j + 1, B["i0"])]
    x = f0["x0"]
    out.append(dict(t=round(f0["t0"] - u.T[0], 1), a=A["node"], b=B["node"], way=" > ".join(st), secs=float(tb - f0["tc"]), x0=x, visit_x0=float(u.x[A["i0"]]),
                    rest=u.rest_in(f0["tc"], tb), n_small=len({m["dst"] for m in ms} - set(LONG)), hops=sum(m["src"] == m["dst"] for m in ms)))
print(f"\nTRIPS between the long floors: {len(out)}")
res = []
for i, a in enumerate(LONG):
    for j, b in enumerate(LONG):
        if a == b:
            continue
        v = [t for t in out if t["a"] == a and t["b"] == b]
        if not v and abs(i - j) > 1:
            continue
        p = g.platforms[a]
        print(f"\n== {a} > {b}: the user {len(v)} trips")
        by = collections.defaultdict(list)
        for t in v:
            by[t["way"]].append(t)
        for w_, z in sorted(by.items(), key=lambda q: -len(q[1])):
            print(f"   {len(z)} x {w_} | s {fmt([t['secs'] for t in z])} | from x {fmt([t['x0'] for t in z], 0)}")
        xs = [t["x0"] for t in v] or list(np.linspace(p.left + 50, p.right - 50, 9))
        pick = collections.defaultdict(list)
        for x in xs:
            w_ = nm.route(a, x, b, with_cost=True)
            if w_:
                pick[name(w_[0])].append((x, w_[1], *price(w_[0], x)))
        print("   route() from", "his take-offs" if v else "nine places along the floor", ":", "; ".join(f"{len(z)} x {k}: graph {np.median([q[1] for q in z]):.2f} s, price {np.median([q[2] for q in z]):.2f} s, walk {np.median([q[3] for q in z]):.0f} px" for k, z in pick.items()) or "NO ROUTE")
        # the other ways, from the middle of the floor
        x, avoid, ways = float(np.median(xs)), [], {}
        for _ in range(40):
            w_ = nm.route(a, x, b, avoid=avoid, with_cost=True)
            if not w_ or len(ways) >= 6:
                break
            ways.setdefault(name(w_[0]), (w_[1], *price(w_[0], x)))
            avoid.append(w_[0][0])
        print(f"   the graph's ways from x {x:.0f}:", "; ".join(f"[{k}] {z[0]:.2f} / price {z[1]:.2f}" for k, z in ways.items()))
        res.append(dict(a=a, b=b, user={k: len(z) for k, z in by.items()}, route={k: len(z) for k, z in pick.items()}, ways=ways))
        both = [(t, nm.route(a, t["x0"], b)) for t in v]
        if both:
            print("   the same way as the user:", sum(name(r) == t["way"] for t, r in both if r), "of", len(both), "| seconds, his p50", round(float(np.median([t["secs"] for t in v])), 2),
                  "| the graph's from the same x", round(float(np.median([nm.route(a, t["x0"], b, with_cost=True)[1] for t in v])), 2))
(F.OUT / f"long_{cap}.json").write_text(json.dumps(dict(trips=out, pairs=res, bad=bad, lack=[(k, v) for k, v in lack.items()]), default=F.js), encoding="utf-8")
