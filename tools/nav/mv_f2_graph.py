"""Movement plan, measurement F2: the graph's links, seconds, landings and the REF-fitted price against the user's own
moves, one capture at a time (the first wave's mv_f_graph.py / mv_f_price.py, whose definitions are kept: gkind, arc,
possible are imported from it, the steps and moves are mv_e_lib's through the card adapter mv_i0_card.py).

    python tools/nav/mv_f2_graph.py REF M1 M2 M3 K1 K2          # -> F2/<CAP>.json, F2/missing_map_<CAP>.png (the map with every
                                                       #    step the graph has no link for), F2/missing_cases_<CAP>.png,
                                                       #    F2/price_cases_<CAP>.png (the moves the price misses by > 0.1 s)
    python tools/nav/mv_f2_tables.py REF K1 K2         # the columns side by side

A card capture must be known to mv_i0_card.CARD (the planner adds and prepares it); any other name is a host capture.

LINKED (as in mv_f_graph): the graph holds a link between the two nodes, of the same kind and side, and the take-off lies in
its [lo, hi] +- 8 px. Steps on to the same node, and steps with our place lost > 0.35 s, are left out.
CLASS of a step that is not linked - the first that fits:
  far jump off      a jump that lands > 2 x Nav.jump_height (140 px) under its take-off
  fall across       a fall off the floor's end to another floor than the graph's fall lands on
  rope beyond reach a jump caught on a rope > Nav.jump_reach (85 px) away
  rope out of air   a rope caught in a fall or a drop with no jump of its own (the graph has no such move)
  rope above/below  a jump caught on a rope the graph holds out of reach in height (rope_grab, or its top < 10 px over us)
  leap              a jump off a rope: another landing, or outside the link's heights
  other             the rest, by its kind
THE PRICE: mv_f_price's constants as they stand in F/price.json (fitted on REF) + the flight / the climb by the facts of
the moment (Haste or not). Nothing is refitted.
"""
import collections
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "brain"))
sys.path.insert(0, str(HERE))
import mv_i0_card as I  # noqa: E402

I.register(*[s for s in sys.argv[1:] if s in I.CARD])          # before the first wave's libraries are used
import mv_e_moves as EM  # noqa: E402
from mv_e_cases import FONT, sheet, tile  # noqa: E402
from mv_e_lib import L, load  # noqa: E402
import mv_f_graph as FG  # noqa: E402
from mv_f_graph import gkind, possible  # noqa: E402
from neuro.track.facts import nav_of  # noqa: E402
from neuro.track.graph import ROUTE_COST, Graph  # noqa: E402

ROOT = HERE.parents[1]
MP = Path(r"F:\dev\maple-corpus\work\movement-plan")
OUT = MP / "F2"
q = L.q
BLIND = {10003111: (60, 17)}               # map: floors where grass hides our tag (the brief, K3.3)
CONST = {k.split(" ")[0]: v["const"] for k, v in json.loads((MP / "F" / "price.json").read_text(encoding="utf-8")).items()
         if "REF" in k}
FACTS = ("us.walk_speed", "us.jump_speed", "us.climb_speed")
COL = {"far jump off": (60, 60, 255), "fall across": (0, 200, 255), "rope beyond reach": (255, 120, 40),
       "rope out of air": (255, 0, 200), "rope above/below": (200, 160, 0), "leap": (80, 220, 80), "other": (230, 230, 230)}


def relabel(u, g):
    """three steps mv_e_lib names wrongly, seen on K4's case sheet (before anything else reads u.steps / u.moves):
    a DROP whose small hop rose over 12 px was called a jump: down held at the jump key, lands > 20 px lower, < 15 px aside
    an EXIT at a rope's top with a jump key pressed as we got there was called a leap: lands level with the top, < 15 px aside
    a FALL's side was read from where it landed, not from the end it left: the nearer end, when we are within 12 px of it"""
    n = collections.Counter()
    for s in u.steps:
        dx, dy = abs(s["x1"] - s["x0"]), s["y1"] - s["y0"]
        if s["kind"] == "jump" and s["src"] > 0 and s["dst"] > 0 and s["down"] and dy > 20 and dx < 15:
            s["kind"], s["sub"] = "drop", "hop"
            n["a drop called a jump"] += 1
        elif s["kind"] == "leap" and s["src"] < 0 < s["dst"] and dx < 15:
            top = g.ropes[-1 - s["src"]].top
            if abs(s["y1"] - top) <= 10 and s["y0"] <= top + 14:
                s["kind"], s["sub"] = "exit", "jump key"
                n["an exit called a leap"] += 1
        elif s["kind"] == "fall" and s["src"] > 0:
            p = g.platforms[s["src"]]
            d = 1 if abs(p.right - s["x0"]) < abs(s["x0"] - p.left) else -1
            if min(abs(p.right - s["x0"]), abs(s["x0"] - p.left)) <= 12 and d != s["dir"]:
                s["dir"] = d
                n["a fall's side"] += 1
    for i, m in enumerate(u.moves):
        u.moves[i] = u._move(m["steps"])
    return n


def _open_air(g, *a, _arc=FG.arc, **k):
    """mv_f_graph's flight stopped at every wall: the client's 25 px stubs under each floor's ends too. The user flies through them (N5:
    16 landings one of graph and flight had wrong, 12 right by the flight without the stubs), so only the map's two outer walls stay."""
    walls, g.walls = g.walls, [w for w in g.walls if w.x1 in (min(g.walls, key=lambda z: z.x1).x1, max(g.walls, key=lambda z: z.x1).x1)]
    try:
        return _arc(g, *a, **k)
    finally:
        g.walls = walls


arc = FG.arc = _open_air                                    # possible() uses it too


def js(o):
    return o.item() if hasattr(o, "item") else str(o)


def klass(g, s, gk):
    c = g.edges.nav.cfg
    if gk == "jump" and s["y1"] - s["y0"] > 2 * c.jump_height:
        return "far jump off"
    if gk == "fall":
        p, d = g.platforms[s["src"]], s["dir"]
        e = p.right if d > 0 else p.left
        w = g.edges.nav.below(e + 8 * d, p.y_at(e) - 4)
        return "fall across" if w is None or w.id != s["dst"] else "other"
    if gk == "leap":
        return "leap"
    if gk == "grab" and s["dst"] < 0:
        if s["kind"] == "catch":
            return "rope out of air"
        r = g.ropes[-1 - s["dst"]]
        if abs(r.x - s["x0"]) > c.jump_reach:
            return "rope beyond reach"
        if r.bottom < s["y0"] - c.rope_grab or r.top > s["y0"] - 10:
            return "rope above/below"
    return "other"


def flags(u, g):
    """steps that are the extractor's (or the tracker's) mistake, not the user's move: {id(step): reason}
    unseen landing wrong  a landing filled in by gravity while our place was lost, from which the next step cannot be:
                          a walk over > 20 px of height or a jump > 90 px up (both steps are flagged)
    rope's foot           down + jump standing at a rope's foot, read as on the rope for < 0.3 s: a plain drop (both steps)
    blind floor           it starts or ends on a floor of BLIND and our place was not read there within 3 frames of the
                          leaving / landing frame, or the landing was filled in: where and when is a guess
    too short             a jump whose feet were in the air for under half its flight (a slope's end or a crossing read as
                          a landing while we rise or fall past it), a jump that rises > 90 px"""
    out, blind = {}, BLIND.get(g.map_id, ())
    for i, s in enumerate(u.steps):
        n = u.steps[i + 1] if i + 1 < len(u.steps) else None
        gk, dy = gkind(s), s["y1"] - s["y0"]
        prev_y = u.steps[i - 1]["y1"] if i else s["y0"]
        if n is not None and s["B"]["syn"] and n["A"] is s["B"] and s["dst"] > 0:
            h = lambda k, x: g.platforms[k].y_at(g.platforms[k].clamp(x)) if k > 0 else 0.0  # noqa: E731
            rise = h(s["dst"], s["x1"]) - h(n["dst"], n["x1"])
            if n["dst"] > 0 and (gkind(n) == "jump" and rise > 90 or n["kind"] == "walk" and abs(rise) > 20):
                out[id(s)] = out[id(n)] = "unseen landing wrong"
        if gk == "descend" and n is not None and n["src"] == s["dst"] and s["y0"] > g.ropes[-1 - s["dst"]].bottom - 25 \
                and n["t0"] - s["t1"] < 0.3 and n["dst"] > 0:
            out[id(s)] = out[id(n)] = "rope's foot"
        if gk == "jump" and s["src"] > 0 and s["dst"] > 0 and id(s) not in out:
            v = u.f["us.jump_speed"]
            apex = v * v / 4000
            if -dy > 90 or dy > -apex and s["air"] < 0.5 * (v / 2000 + np.sqrt(2 * (apex + dy) / 2000)):
                out[id(s)] = "too short"
        if s["src"] > 0 and abs(prev_y - s["y0"]) > 60 and s["A"]["i1"] - s["A"]["i0"] < 30 and id(s) not in out:
            out[id(s)] = "unseen landing wrong"
        a, b = s["a"], s["b"]
        if id(s) not in out and (s["src"] in blind and not u.ok[max(0, a - 3):a + 4].all() or
                                 s["dst"] in blind and (s["B"]["syn"] or not u.ok[max(0, b - 3):b + 4].all())):
            out[id(s)] = "blind floor"
    return out


def arc_n(nm, x, y, d, n=25):
    """NavMap.arc word for word, but `n` rounds where it has 3, and a surface that ends before the first guess is asked at its
    end instead of given up: what the link builder would find if its search ran to the end"""
    c = nm.cfg
    v, gr, vx, best = c.jump_speed, c.gravity, c.jump_vx, None
    for p in nm.platforms.values():
        yb = p.y_at(min(max(x + d * vx * v / gr * 2, p.left), p.right))
        for i in range(n):
            disc = v * v - 2 * gr * (y - yb)
            if disc < 0:
                break
            t = (v + np.sqrt(disc)) / gr
            xl = x + d * vx * t
            y2 = p.y_at(xl)
            if y2 is None:
                if i > n - 3:
                    break
                yb = p.y_at(p.clamp(xl)) if i == 0 else yb + 1e9
                if yb > 1e8:
                    break
                continue
            if abs(y2 - yb) < 0.5:
                if best is None or t < best[0]:
                    best = (t, p, xl)
                break
            yb = y2
    return best


def links(u, g, gh, bad):
    clean = collections.Counter()
    pair, pf = collections.defaultdict(list), collections.defaultdict(list)
    for k in g.edges.nav.links:
        pair[(k.src, k.dst)].append(k)
    for k in gh.edges.nav.links:
        pf[(k.src, k.dst)].append(k)
    st, by, miss = collections.Counter(), collections.defaultdict(collections.Counter), []
    for s in u.steps:
        if s["src"] == s["dst"] or s["gap"] > 0.35 and not s["B"]["syn"]:
            st["skipped, same node" if s["src"] == s["dst"] else "skipped, our place lost"] += 1
            continue
        gk = gkind(s)
        d = s["dir"] if gk in ("jump", "fall", "leap", "grab") else 0
        pos = s["y0"] if s["src"] < 0 else s["x0"]
        ks = pair[(s["src"], s["dst"])]
        same = [k for k in ks if k.kind == gk]
        side = [k for k in same if k.dir == d or gk in ("grab", "jump") and k.dir in (0, d)]
        inside = [k for k in side if k.lo - 8 <= pos <= k.hi + 8]
        lv = "no link" if not ks else "other kind" if not same else "other side" if not side else \
            "outside its take-off" if not inside else "linked"
        st["steps"] += 1
        st[lv] += 1
        by[gk][lv] += 1
        art = bad.get(id(s))
        if art is None:
            clean["steps"] += 1
            clean["linked"] += lv == "linked"
        if lv != "linked":
            r = g.ropes[-1 - s["dst"]] if s["dst"] < 0 else None
            miss.append(dict(art=art, t=round(s["t0"] - u.T[0], 2), cls=klass(g, s, gk), level=lv, kind=gk, sub=s["sub"], ekind=s["kind"],
                             src=s["src"], dst=s["dst"], dir=d, a=s["a"], b=s["b"], x0=s["x0"], y0=s["y0"], x1=s["x1"], y1=s["y1"],
                             vx0=round(s["vx0"]), hit=s["hit"], gap=round(s["gap"], 2), syn=bool(s["B"]["syn"]),
                             dx=round(abs(s["x1"] - s["x0"])), dy=round(s["y1"] - s["y0"]), to_rope=r and round(abs(r.x - s["x0"])),
                             off=min([max(k.lo - pos, pos - k.hi) for k in side], default=None),
                             facts_graph=any(k.kind == gk and k.dir in (d, 0) and k.lo - 8 <= pos <= k.hi + 8
                                             for k in pf[(s["src"], s["dst"])]),
                             has=sorted({(k.kind, k.dir) for k in ks})))
    return dict(stats=st, by_kind=by, missing=miss, clean=clean, art=collections.Counter(m["art"] for m in miss if m["art"]),
                real=collections.Counter(m["cls"] for m in miss if not m["art"]), classes=collections.Counter(m["cls"] for m in miss))


def unused(u, g, leap):
    """links between floors the user stood on that no step took. `frequented` = the first wave's: >= 2 % of the floor
    time, a rope >= 1 s; `visited` = stood / hung on at all"""
    stood = collections.Counter()
    for r in u.runs:
        stood[r["node"]] += (r["i1"] - r["i0"] + 1) / 60
    tot = sum(v for k, v in stood.items() if k > 0)
    freq = {k for k, v in stood.items() if (k > 0 and v / tot >= 0.02) or (k < 0 and v >= 1.0)}
    taken, ways = collections.Counter(), collections.defaultdict(set)
    for s in u.steps:
        if s["src"] != s["dst"]:
            taken[(s["src"], s["dst"], gkind(s))] += 1
            ways[(s["src"], s["dst"])].add(gkind(s))
    seen = {}
    for k in g.edges.nav.links:
        if k.src in stood and k.dst in stood:
            seen.setdefault((k.src, k.dst, k.kind, k.dir), []).append(k)
    cnt = {n: collections.defaultdict(collections.Counter) for n in ("frequented", "visited")}
    never = []
    for (a, b, kk, d), ks in seen.items():
        use = bool(taken[(a, b, kk)])
        ps = [] if use else [max(possible(g, k, f, leap) or 0 for f in (u.f, u.fh)) for k in ks
                             if possible(g, k, u.f, leap) is not None]
        dead = bool(ps) and max(ps) == 0
        for n, z in (("frequented", freq), ("visited", stood)):
            if a in z and b in z:
                cnt[n][kk]["used" if use else "never"] += 1
                cnt[n][kk]["never, and no take-off lands there by the facts"] += dead
        if not use:
            never.append(dict(kind=kk, src=a, dst=b, dir=d, spans=[(round(k.lo), round(k.hi)) for k in ks], lands=max(ps) if ps else None,
                              frequented=a in freq and b in freq, src_s=round(stood[a], 1), other_ways=sorted(ways[(a, b)])))
    return dict(counts=cnt, never=never, stood={str(k): round(v, 1) for k, v in stood.most_common()})


def landings(u, g, bad):
    out, nm = [], g.edges.nav
    for s in u.steps:
        gk = gkind(s)
        if s["src"] == s["dst"] or s["gap"] > 0.35 and not s["B"]["syn"] or gk not in ("drop", "fall", "jump") or \
                s["src"] < 0 or s["dst"] < 0 or s["hit"]:
            continue
        more = None
        p, d = g.platforms[s["src"]], s["dir"]
        y0 = p.y_at(p.clamp(s["x0"]))
        if gk == "drop":
            w, px = nm.below(s["x0"], y0 + 4), s["x0"]
        elif gk == "fall":
            e = p.right if d > 0 else p.left
            w, px = nm.below(e + 8 * d, p.y_at(e) - 4), e + 8 * d
        elif d:
            h = nm.arc(s["x0"], y0, d)
            w, px = (h[1], h[2]) if h else (None, None)
            h = arc_n(nm, s["x0"], y0, d)
            more = h[1].id if h else None
        else:
            w, px = nm._landing_above(s["x0"], y0, nm.cfg.jump_height, p), s["x0"]
        v = u.walk_v(s["t0"])
        vj = (u.fh if s["haste"] else u.f)["us.jump_speed"]
        n2, x2, t2 = arc(g, s["x0"], y0 + (2 if gk == "drop" else 0), 0.0 if gk == "drop" else abs(s["vx0"]) * d if gk == "fall" else d * v,
                         vj if gk == "jump" else 0.0, skip=None if gk == "jump" else s["src"])
        out.append(dict(t=round(s["t0"] - u.T[0], 2), kind=gk, sub=s["sub"], src=s["src"], dst=s["dst"], d=d, art=bad.get(id(s)), more=more, graph=None if w is None else w.id,
                        dx=None if px is None else abs(s["x1"] - s["x0"]) - abs(px - s["x0"]), arc=n2, a=s["a"], b=s["b"],
                        arc_dx=abs(s["x1"] - s["x0"]) - abs(x2 - s["x0"]), syn=bool(s["B"]["syn"]), dy=round(s["y1"] - s["y0"]),
                        past=round((s["x1"] - (p.right if d > 0 else p.left)) * d) if gk == "fall" else None,
                        run=round(abs(s["vx0"]) / v, 2)))
    return out


def seconds(u, rows, G):
    """the graph's price of each move from the user's own take-off against the user's (mv_f_graph question 3)"""
    at = {(r["a"], r["b"]): r for r in rows}
    out = []
    for m in u.moves:
        r = at.get((m["a"], m["b"]))
        if r is None or r["rest"] >= 2:
            continue
        e = dict(group=r["group"], user=r["secs"], a=m["a"])
        for nm_, gr in (("today", G["today"]), ("facts", G["haste" if m["haste"] else "plain"])):
            N, cost, ok, pos = gr.edges.nav, 0.0, True, m["x0"]
            for s in m["steps"]:
                gk = gkind(s)
                c = [k for k in N.links if k.src == s["src"] and k.dst == s["dst"] and k.kind == gk and
                     (k.dir in (0, s["dir"]) or gk not in ("jump", "fall", "leap", "grab"))]
                if not c:
                    ok = False
                    break
                here = pos if s["src"] < 0 else s["x0"]
                want = s["y0"] if s["src"] < 0 and gk == "leap" else here
                k = min(c, key=lambda k: abs(min(max(want, k.lo), k.hi) - want))
                t = min(max(want, k.lo), k.hi)
                cost += ROUTE_COST[gk] + (abs(t - pos) / N.cfg.climb_speed if s["src"] < 0 else 0.0)
                pos = N.landing(k, t)
            e[nm_] = cost if ok else None
        out.append(e)
    return out


def price(u, g, rows, bad):
    out, art = [], {(m["a"], m["b"]): next((bad[id(s)] for s in m["steps"] if id(s) in bad), None) for m in u.moves}
    for r in rows:
        if r["rest"] >= 2:
            continue
        f, base = (u.fh if r["haste"] else u.f), None
        if r["group"] == "rope_up" and r["kind"].startswith("rope:jump") and len(r["ropes"]) == 1:
            base = max(0.0, r["y0"] - 78 - g.ropes[-1 - r["ropes"][0]].top) / f["us.climb_speed"]
        elif r["group"] in ("jump_up", "jump_across", "jump_off", "drop", "fall"):
            base = r["ideal"]
        if base is None:
            out.append(dict(r, price=None))
            continue
        p, secs = CONST[r["group"]] + base, r["secs"]
        # the jump key tapped twice: mv_e_lib takes the last tap before the feet leave; the first one made the move
        late = r["key_to_air"] is not None and r["key_to_air"] < 0.04
        if late:
            t0 = u.T[r["a"]]
            k = [d for d in u.between(u.jd, t0 - 0.2, t0 + 0.05)]
            if len(k) and t0 - k[0] > 0.04:
                secs = float(u.T[r["b"]] - k[0])
        e = dict(r, price=round(p, 3), err=round(p - r["secs"], 3), twice=late and secs != r["secs"], err2=round(p - secs, 3),
                 art=art[(r["a"], r["b"])])
        if abs(e["err"]) > 0.1:
            e["why"] = why(e, g, f)
        out.append(e)
    return out


def why(r, g, f):
    """the first cause that holds for a move the price misses by more than 0.1 s"""
    if r["group"] == "rope_up":
        rope = g.ropes[-1 - r["ropes"][0]]
        ex = {"caught late (key to rope)": r["to_grab"] - 0.37,
              "caught lower than 78 px up": max(0.0, (78 - r["grab_rise"]) / f["us.climb_speed"]) if r["y0"] - 78 > rope.top else 0.0,
              "hung before climbing": (r["grab_wait"] or 0) - 0.05,
              "slower or broken climb": r["rope_s"] - max(0.0, r["climb_px"]) / f["us.climb_speed"] - max(0.0, (r["grab_wait"] or 0)),
              "slow off the top": r["leave_s"] - 0.02}
        return max(ex, key=ex.get) if r["err"] < 0 else "faster than the price"
    if r["art"]:
        return "not a real move: " + r["art"]
    if r["twice"] and abs(r["err2"]) <= 0.1:
        return "jump key tapped twice, the first tap made it"
    if r["hit"]:
        return "hit on the way"
    if r["jumps"] > 1:
        return "a second jump key inside the move"
    if r["syn"] or r["gap"] > 0.1:
        return "the landing was not seen (our place lost)"
    if r["key_to_air"] is not None and r["key_to_air"] > 0.2:
        return "the jump key long before the feet left"
    if r["group"].startswith("jump") and r["key_to_air"] is not None and r["key_to_air"] < 0:
        return "the key after the feet left"
    return "not explained"


def draw_map(u, g, miss, path):
    """floors grey (node ids), ropes brown, spawn points as dots; each missing step's path in its class's colour"""
    x0, x1 = min(g.left) - 60, max(g.right) + 60
    y0, y1 = min(g.seg_y1.min(), min([r.top for r in g.ropes], default=9e9)) - 110, g.seg_y2.max() + 60
    s = min(2400 / (x1 - x0), 2000 / (y1 - y0), 1.5)
    img = np.full((int((y1 - y0) * s) + 40, int((x1 - x0) * s), 3), 24, np.uint8)

    def P(x, y):
        return int((x - x0) * s), int((y - y0) * s) + 40
    for r_i, r in enumerate(g.ropes):
        cv2.line(img, P(r.x, r.top), P(r.x, r.bottom), (60, 90, 140), 4)
        cv2.putText(img, str(-1 - r_i), (P(r.x, 0)[0] + 5, P(0, (r.top + r.bottom) / 2)[1]), FONT, 0.42, (110, 150, 210), 1, cv2.LINE_AA)
    for k in range(len(g.seg_x1)):
        cv2.line(img, P(g.seg_x1[k], g.seg_y1[k]), P(g.seg_x2[k], g.seg_y2[k]), (130, 130, 130), 2)
    for x, y in zip(g.spawn_x, g.spawn_y):
        cv2.circle(img, P(x, y), 3, (90, 60, 160), -1)
    for i, p in g.platforms.items():
        xx = (p.left + p.right) / 2
        cv2.putText(img, str(i), (P(xx, 0)[0] - 10, P(0, p.y_at(xx))[1] + 15), FONT, 0.42, (190, 190, 190), 1, cv2.LINE_AA)
    for m in miss:
        pts = np.array([P(u.x[i], u.y[i]) for i in range(m["a"], m["b"] + 1)], np.int32)
        cv2.polylines(img, [pts], False, COL[m["cls"]], 1, cv2.LINE_AA)
        cv2.circle(img, tuple(int(v) for v in pts[0]), 4, COL[m["cls"]], 1, cv2.LINE_AA)
        cv2.circle(img, tuple(int(v) for v in pts[-1]), 4, COL[m["cls"]], -1, cv2.LINE_AA)
    n, x = collections.Counter(m["cls"] for m in miss), 10
    cv2.putText(img, f"{u.s} {g.name}: {len(miss)} steps without a link", (x, 15), FONT, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    for k, c in COL.items():
        t = f"{k} {n[k]}"
        cv2.putText(img, t, (x, 33), FONT, 0.45, c, 1, cv2.LINE_AA)
        x += 9 * len(t) + 14
    cv2.imwrite(str(path), img)


def run(cap):
    u = load(cap)
    m = u.c.stay["map"]
    G = {n: Graph.for_map(m, ROOT / "assets" / "mcw", nav=v) for n, v in (("today", None), ("plain", nav_of(u.f)), ("haste", nav_of(u.fh)))}
    g = G["today"]
    ren = relabel(u, g)
    rows = EM.rows(u)
    for r in rows:
        i = EM.ideal(r, u.fh if r["haste"] else u.f)
        r["ideal"] = None if i is None else float(i)
    bad = flags(u, g)
    lk = links(u, g, G["haste"], bad)
    vx, rise = [], []                                       # the user's leaps off a rope: the flight for possible()'s test
    for st in u.steps:
        if st["src"] < 0 and st["kind"] == "leap" and st["dir"]:
            i, j = st["a"] + 2, min(st["b"], st["a"] + 14)
            if j - i > 8 and u.ok[i:j + 1].all():
                vx.append(abs(np.polyfit(u.T[i:j + 1], u.x[i:j + 1], 1)[0]))
                rise.append(u.y[st["a"]] - np.min(u.y[st["a"]:st["b"] + 1]))
    leap = (float(np.median(vx)), float(np.sqrt(4000 * np.median(rise)))) if len(vx) >= 5 else (203.0, 370.0)
    pr = price(u, g, rows, bad)
    ld = landings(u, g, bad)
    d = dict(cap=cap, relabelled=ren, map=m, name=g.name, minutes=u.c.dur / 60, facts={k: (u.f[k], u.fh[k]) for k in FACTS}, const=CONST,
             leaps=dict(n=len(vx), vx=q(vx, 0), rise=q(rise, 0), used=leap, from_capture=len(vx) >= 5), links=lk,
             unused=unused(u, g, leap), landings=ld, seconds=seconds(u, rows, G), price=pr)
    (OUT / f"{cap}.json").write_text(json.dumps(d, default=js), encoding="utf-8")
    draw_map(u, g, lk["missing"], OUT / f"missing_map_{cap}.png")
    pick, per = [], collections.Counter()
    for z in sorted(lk["missing"], key=lambda z: z["art"] is not None):
        if per[z["art"] or z["cls"]] < (6 if z["art"] or z["cls"] != "other" else 14):
            per[z["art"] or z["cls"]] += 1
            pick.append(z)
    sheet([tile(u, z["a"], z["b"], f"{cap} {z['t']}s {z['art'] or z['cls']} {z['kind']} {z['src']}>{z['dst']}") for z in pick] or
          [np.zeros((334, 430, 3), np.uint8)], OUT / f"missing_cases_{cap}.png")
    big = [r for r in pr if abs(r.get("err") or 0) > 0.1]
    step = max(1, len(big) // 24)
    sheet([tile(u, r["a"], r["b"], f"{r['t']}s {r['group']} {r['src']}>{r['dst']} err {r['err']:+.2f} {r['why'][:26]}") for r in big[::step][:28]]
          or [np.zeros((334, 430, 3), np.uint8)], OUT / f"price_cases_{cap}.png")
    print(cap, g.name, "relabelled", dict(ren), dict(lk["stats"]), dict(lk["real"]), "artefacts", dict(lk["art"]), "clean", dict(lk["clean"]), "moves", len(rows))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for c in sys.argv[1:]:
        run(c)
