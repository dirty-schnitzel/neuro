"""MV-4 T: every left / right turn round of a bot hunt with its CAUSE from the brain's own log.  -> t\\causes_<hunt>.json and a table
    python tools/brain/mv4_t_causes.py L1 HH
The first key's intent and the second's (mv4_t_attr) ->
  B    the backward shot's own two keys: away at the jump, the mob's side in the air
  S    a shot's own key (its turn tap, its hop, the backward shot's side key), then the way after it (the walk through the last kill, or a go) to the other side
       S.same: the place gone to before the shot is the place after it (there and back); S.new: another place; S.none: no place before
  N    the walk through the last kill, then another answer within 0.6 s: N.shot a shot / N.back a backward shot / N.step / N.go a way (same place or another)
  G    a way (or its key) left for a shot to the other side: G.shot, G.back (the backward shot's away key), G.step
  W    a way's own two keys: W.same (one trip: a corner, a re-plan), W.new (another place)
  T    a step away / an approach / a doubt / out of hiding, then anything: T.step, T.approach, T.other
Numbers of a case: the place before / after, the choice's rows (first logged up to 0.7 s after the second key's intent): u chosen, the best u whose FIRST WALK is to
the first key's side (offline Ways, Haste on), the difference in s of travel (du / (price / tau + kappa)) beside the drawn margin; when the body was free;
`late` = what holding the first side's decision until 0.6 s would delay the second key past the moment it could act; `void` = the side wanted 0.6 s after the first key is the first
key's own again (the turn answered a question already gone)."""
import json, math, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mv4_t_count as K, mv4_t_attr as A

MAPS = {"L1": (10003061, 400.0, (162.6, 129.7)), "HH": (10001011, 250.0, (150.0, 120.7))}
KAPPA = .9667

def wt(r): return r["terms"].get("where") or {}
def ways_of(n):
    from neuro.brain.utility.places import Places
    from neuro.brain.utility.mover import Ways
    from neuro.track.graph import Graph
    from neuro.nav.body import Motion
    from neuro.config import Config
    m, reach, (w, c) = MAPS[n]
    P = Places(Graph.for_map(m, K.ROOT / "assets" / "mcw", edges=False), Config().utility); P.cut(reach)
    return P, Ways(P, Motion(w, c, 555.0, 2000.0), Config())

def first_side(P, W, node, x, name, px=None):
    ks = [k for k in range(len(P)) if P.name(k) == name]
    if not ks: return None
    pts = np.flatnonzero(P.point_place == ks[0])
    if px is None:
        s = W.secs(node, x)[pts]
        p = int(pts[np.argmin(s)])
    else: p = int(pts[np.argmin(np.abs(P.px[pts] - px))])
    legs, s = W.to(node, x, int(P.point_node[p]), float(P.px[p]))
    if legs is None: return None
    d = (float(P.px[p]) if not legs else (legs[0].x if legs[0].x is not None else legs[0].link.lo)) - x
    return 0 if abs(d) < 10 else 1 if d > 0 else -1

def cause(a, b):
    s, t = a.src, b.src
    if t == "back.side": return "B"
    if s in ("shot.turn", "shot.move", "back.side") : return "S" if t in ("walk-on", "go") else "T.shot-shot"
    if s in ("step", "approach", "doubt", "out", "cross"): return "T." + s
    if s == "back.away": return "T.other"
    if s in ("walk-on", "go"):
        h = "N" if s == "walk-on" else "G"
        if t in ("shot.turn", "shot.move"): return h + ".shot"
        if t == "back.away": return h + ".back"
        if t in ("step", "approach", "doubt", "out", "cross"): return h + "." + ("step" if t == "step" else "other")
        if s == "go" and t == "walk-on": return "S"            # the way's key, a shot with no key of its own, the walk on
        if s == "walk-on": return "N.go"
        return "W"
    return "T.other"

def run(n):
    R, D, keys = A.load(n)
    P, W = ways_of(n)
    ar = np.array([r["a"] for r in R])
    look = lambda t: min(int(np.searchsorted(ar, t)), len(R) - 1)
    out = []
    ix = K.turns([(d.t, d.side) for d in D])
    for i in ix:
        a, b = D[i], D[i + 1]
        c = cause(a, b)
        g0 = wt(R[max(a.tick - 1, 0)]).get("goal")
        g1, g2 = wt(R[max(b.tick - 1, 0)]).get("goal"), wt(R[min(b.tick + 2, len(R) - 1)]).get("goal")
        r = dict(t=round(a.t, 2), dt=round(b.t - a.t, 3), held=round((a.up or b.t) - a.t, 3), side=a.side, src=[a.src, b.src], g=[g0, g1, g2], i=i)
        if c in ("S", "W", "N.go"):
            c0 = c
            before = g0 if c == "S" else g1
            r["same"] = before == g2
            c = c + "." + ("none" if before is None else "same" if before == g2 else "new") if c != "N.go" else "N.go." + ("same" if before == g2 else "new")
        r["cause"] = c
        rb = R[b.tick]
        r["x"] = rb["us"][0] if rb["us"] else None
        r["place"] = rb["us"][2] if rb["us"] else None
        fr = rb["terms"].get("free_at")
        lat = rb["a"] - rb["t"]
        r["free"] = None if fr is None else round(fr - a.t, 3)                    # (free_at and the keys: one clock)
        act = max(b.t, fr or 0)
        r["late"] = round(max(0.0, a.t + .6 - act), 3)
        d = [x for x in D if x.t <= a.t + .6]
        r["void"] = d[-1].side == a.side
        nx = D[i + 2] if i + 2 < len(D) else None
        r["next"] = None if nx is None else [round(nx.t - b.t, 2), nx.side, nx.src]
        r["prev"] = None if not i else [round(a.t - D[i - 1].t, 2), D[i - 1].side, D[i - 1].src]
        # the places: the first rows logged from the second key's intent on
        if b.src in ("walk-on", "go"):
            for q in R[max(b.tick - 1, 0): b.tick + 22]:
                rows = wt(q).get("rows")
                if not rows: continue
                if rows[0]["tier"] == "back": break
                at = wt(q).get("body", {}).get("at") or None
                node, x = (at[3], q["xc"] if q["xc"] is not None else at[0]) if at else (None, None)
                if not node or node < 0 or node not in W.map.floors: break
                den = [(z["gain"] - z["V"]) / max(z["way"] + z["clear"] + .15, .05) for z in rows]
                price = float(np.median(den))
                per = price / (4.0 * q["rho"]) + KAPPA
                goal = wt(q)["goal"]
                me = next((z for z in rows if z["place"] == goal), None)
                if me is None: break
                sides = {z["place"]: first_side(P, W, node, float(x), z["place"]) for z in rows}
                on = [z for z in rows if sides[z["place"]] == a.side]
                r["rows"] = dict(after=round(q["a"] - b.t, 2), goal=goal, tier=me["tier"], seen=me["seen"], u=me["u"], side=sides[goal], margin=wt(q)["margin"], per=round(per, 2), n=len(rows),
                                 way=me["way"], on=None if not on else [on[0]["place"], on[0]["u"], on[0]["way"], on[0]["seen"]],
                                 d_s=None if not on else round((me["u"] - on[0]["u"]) / per, 3))
                pv = next((z for z in rows if z["place"] == g0), None)
                r["rows"]["prev_s"] = None if pv is None else round((me["u"] - pv["u"]) / per, 3)
                break
        out.append(r)
    return R, D, out

def q(v):
    v = [x for x in v if x is not None]
    return "-" if not v else "n%d " % len(v) + "/".join("%.2f" % z for z in np.percentile(v, (0, 10, 50, 90, 100)))

if __name__ == "__main__":
    K.idle()
    for n in sys.argv[1:]:
        R, D, T = run(n)
        h = (R[-1]["a"] - R[0]["a"]) / 3600
        json.dump(T, open(K.OUT / f"causes_{n}.json", "w"), indent=0)
        print("==", n, len(T), "per h %.0f" % (len(T) / h))
        for c, k in Counter(x["cause"] for x in T).most_common():
            X = [x for x in T if x["cause"] == c]
            print(f"{c:14s} {k:3d} {k / h:5.0f}/h void {sum(x['void'] for x in X):3d} held {q([x['held'] for x in X])} dt {q([x['dt'] for x in X])} late {q([x['late'] for x in X])}")
            Y = [x["rows"] for x in X if x.get("rows")]
            if Y: print("       rows", len(Y), "on that side a place:", sum(y["on"] is not None for y in Y), "| behind by s", q([y["d_s"] for y in Y]), "within margin", sum(y["d_s"] is not None and y["d_s"] <= y["margin"] for y in Y), "| the place before, behind by s", q([y["prev_s"] for y in Y]), "| tier", Counter(y["tier"] for y in Y), "goal side", Counter(None if y["side"] is None else y["side"] == x["side"] for y, x in zip(Y, [z for z in X if z.get("rows")])))
