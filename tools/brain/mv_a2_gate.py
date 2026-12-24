"""Movement plan, measurement A2: THE USER'S OWN SPREAD for a short hunt's gate, and the numbers in the character's own units.

    python tools/brain/mv_a2_gate.py N5 [K1 K4 REF ...]        # -> A2/gate_<names>.json, prints

  pieces     the capture cut on its PLAY clock (rests and chat out) into pieces of 2 (and 5, 10) minutes; the last piece is kept when it is
             80 % full. A visit, a floor change belongs to the piece it begins in. `visit` = a stay on a floor, rests taken out
  spread     10-minute pieces of the long captures against one another: how far two 10-minute hunts of ONE person on
             ONE map differ: the ratio of every pair (larger over smaller): p50, p90, max
  se         N5's standard error for its whole length: the sd of its 2-minute pieces / sqrt(their number)
  units      reach (px), walk (px/s: with the buff that ran), hop (px: walk x a jump's air time), swing (s)
  by blows   each second of play goes to the mob of the cast it leads to: a cast's own cycle to its mob, everything before it (approach,
             trip, way out, wait) to the next cast's; a cast's mob = the tracker's hit 0.15-1.25 s after its key, else the
             next kill's. Loot, rests, the time after the last cast left out. The blows a kind takes: BLOWS
"""
import bisect
import collections
import itertools
import json
import sys

import numpy as np

from mv_a2_lib import I, OUT, load, q, qs
from mv_a_budget import GROUPS, journeys

BLOWS = {3: 1, 4: 1, 5: 1, 6: 2, 7: 2, 9: 2, 13: 3, 14: 1, 18: 1, 29: 3, 19: 2, 21: 2, 17: 1}
EXPB = {"N5": {4: 1, 6: 1, 8: 1, 10: 2, 12: 2, 15: 2, 26: 3}}
GR = dict(shooting=("shoot", "trip+"), travelling=("trip-", "trip+", "runup", "pass"))
ROWS = ("kills a minute", "EXP an hour", "casts a minute", "casts a kill", "floor changes a minute", "visit s, p50", "visit s, mean", "kills a visit", "visits with none %",
        "shooting %", "approach %", "travelling %", "waiting %", "waiting + stood by a mob %", "looting %", "left with a mob shootable %", "journey s, p50", "attack in the air %", "jumps a minute", "hits")


def piece(a, w0, w1, C):
    """the numbers of the play clock's [w0, w1)"""
    P = a.dt[a.cl != "rest"].sum() if w1 is None else None
    m = (a.cl != "rest") & (C >= w0) & (C < (w1 if w1 is not None else P + 1))
    act = float(a.dt[m].sum())
    at = lambda t: m[a.ix(t)]  # noqa: E731
    K = [k for k in a.kills if at(k["t"])]
    cs = [c for c in a.casts if at(c["t"])]
    X = [x for x in a.X if at(x["t0"])]
    st = [s["ia"] for s in a.S]
    kn = collections.Counter(bisect.bisect_right(st, a.ix(a.casts[k["cast"]]["start"])) - 1 for k in a.kills if k["cast"] is not None)
    S = [(i, s) for i, s in enumerate(a.S) if m[s["ia"]]]
    ln = [s["tb"] - s["ta"] - sum(max(0, min(y, s["tb"]) - max(x, s["ta"])) for x, y, _ in a.rests) for _, s in S]
    kv = [kn[i] for i, _ in S]
    lf = [a.M["shoot"][s["ib"]] > 0 for i, s in S if i + 1 < len(a.S)]
    J = [j["s"] for j in a.JJ if at(j["t"])]
    p = lambda c: round(100 * float(a.dt[m & np.isin(a.cl, c)].sum()) / act, 1)  # noqa: E731
    mn = act / 60
    air = [a.pl[c["i"]] == a.cp.AIR for c in cs]
    med = lambda v: round(float(np.median(v)), 2) if len(v) else None  # noqa: E731
    r = {"minutes": round(mn, 2), "kills a minute": round(len(K) / mn, 1), "EXP an hour": round(sum(k["exp"] for k in K) / mn * 60), "casts a minute": round(len(cs) / mn, 1),
         "casts a kill": round(len(cs) / max(1, len(K)), 2), "floor changes a minute": round(len(X) / mn, 1), "visit s, p50": med(ln), "visit s, mean": round(float(np.mean(ln)), 2) if ln else None,
         "kills a visit": round(float(np.mean(kv)), 2) if kv else None, "visits with none %": round(100 * float(np.mean(np.array(kv) == 0)), 1) if kv else None,
         "shooting %": p(("shoot",)), "approach %": p(("approach", "wait1")), "travelling %": p(("trip+", "trip-", "runup", "pass")), "waiting %": p(("wait0",)), "waiting + stood by a mob %": p(("wait0", "wait1")),
         "looting %": p(("loot",)), "left with a mob shootable %": round(100 * float(np.mean(lf)), 1) if lf else None, "journey s, p50": med(J), "attack in the air %": round(100 * float(np.mean(air)), 1) if air else None,
         "jumps a minute": round(sum(at(d) for d, _ in a.c.pr["shift"]) / mn, 1), "hits": sum(at(h["t_hud"]) for h in a.hits),
         "n": dict(kills=len(K), casts=len(cs), changes=len(X), visits=len(S), journeys=len(J))}
    return r


def pieces(a, minutes):
    C = np.cumsum(np.where(a.cl != "rest", a.dt, 0))
    tot = C[-1] / 60
    out = []
    for w in np.arange(0, tot, minutes):
        if min(tot, w + minutes) - w >= .8 * minutes:
            out.append(piece(a, w * 60, (w + minutes) * 60, C))
    return out


def units(a, s):
    f0, f1 = a.cp.facts(()), a.cp.facts(("Haste",))
    h = float(np.mean([a.c.up("haste", t) for t in a.T[a.cl != "rest"][::60]]))
    walk = f0.get("us.walk_speed") * (1 - h) + f1.get("us.walk_speed") * h
    hop = f0.get("us.hop_px") * (1 - h) + f1.get("us.hop_px") * h
    sw = float(np.median([a.c.swing(c["t"]) for c in a.casts]))
    R = float(I.THIEF[s]["reach"]) if s in I.THIEF else 400.0
    u = dict(reach_px=R, walk_px_s=round(walk, 1), hop_px=round(hop, 1), swing_s=round(sw, 2))
    both = lambda v, unit, nd=2: [q(v, nd), {k: round(z / unit, 2) for k, z in q(v, 4).items() if k in ("p10", "p50", "p90", "max")}]  # noqa: E731
    d = {}
    v = [k["vic"][1] for k in a.kills if k["vic"]]
    d["distance to the killed mob: px, reaches"] = both(v, R, 0)
    pos = [(c["t"], a.x[c["i"]], int(a.floor[c["i"]])) for c in a.casts]
    z = [abs(y[1] - x[1]) for x, y in zip(pos, pos[1:]) if x[2] == y[2] and y[0] - x[0] < 6 and np.isfinite(x[1] + y[1])]
    d["from one cast to the next on a floor: px, reaches"] = both(z, R, 0)
    dx = np.abs(np.append(np.diff(a.x), 0))
    dx = np.where(np.isnan(dx) | (dx > 15), 0, dx)
    cs = np.concatenate([[0], np.cumsum(dx)])
    J = [j for j in a.JJ]
    z = [cs[a.ix(j["t"] + j["s"])] - cs[a.ix(j["t"])] for j in J]
    d["sideways path of a journey: px, reaches"] = both(z, R, 0)
    z = [cs[s_["ib"]] - cs[s_["ia"]] for s_ in a.S]
    d["sideways path of a visit: px, reaches"] = both(z, R, 0)
    d["a floor's width, by visit: px, reaches"] = both([a.outl[s_["node"]][1] - a.outl[s_["node"]][0] for s_ in a.S], R, 0)
    ln = [s_["tb"] - s_["ta"] - sum(max(0, min(y, s_["tb"]) - max(x, s_["ta"])) for x, y, _ in a.rests) for s_ in a.S]
    d["a visit: s, swings"] = both(ln, sw)
    d["a journey: s, swings"] = both([j["s"] for j in J], sw)
    ap = [e[2] for e in a.events("approach")]
    d["an approach run: s, swings"] = both(ap, sw)
    gap = [y["t"] - x["t"] for x, y in zip(a.casts, a.casts[1:]) if y["t"] - x["t"] < 3]
    d["cast to cast under 3 s: s, swings"] = both(gap, sw)
    ch = [abs(x["dy"]) for x in a.X]
    d["height of a floor change: px, jump tops"] = both(ch, f0.get("us.apex_px"), 0)
    m = a.cl != "rest"
    act = float(a.dt[m].sum())
    d["share of play x walk speed: mean sideways speed"] = [round(float(dx[m].sum() / act), 1), round(float(dx[m].sum() / act / walk), 2)]
    for c in ("approach", "runup", "pass", "search"):
        k = a.cl == c
        t = float(a.dt[k].sum())
        d[f"speed in {c}: px/s, own walk"] = [round(float(dx[k].sum() / max(t, .1)), 1), round(float(dx[k].sum() / max(t, .1) / walk), 2)]
    d["shooting + swings: share of play in a swing"] = round(100 * float(a.dt[m & a.cyc].sum()) / act, 1)
    return u, d


def blows(a, s):
    import oldpickle
    f = I.STEP / "step5" / f"{a.cp.cap.replace('#', '_')}_events_i0.pkl"
    ev = sorted((e["t"], e.get("kind")) for e in oldpickle.loads(f.read_bytes())["events"] if e["ev"] == "mob_hit" and e.get("by") == "us")
    t = [e[0] for e in ev]
    kt = [(a.casts[k["cast"]]["t"], int(k["exp"]), k) for k in a.kills if k["cast"] is not None]
    kt.sort(key=lambda z: z[0])
    seen = 0
    for c in a.casts:
        z = ev[bisect.bisect_left(t, c["t"] + .15):bisect.bisect_right(t, c["t"] + 1.25)]
        if z:
            c["b"] = BLOWS.get(int(min(z, key=lambda e: abs(e[0] - c["t"] - .65))[1]))
            seen += 1
        else:
            i = bisect.bisect_left([k[0] for k in kt], c["t"] - .01)
            c["b"] = EXPB.get(s, {}).get(kt[i][1]) if i < len(kt) else None
    ct = [c["t"] for c in a.casts]
    own = np.zeros(a.n)
    for c in a.casts:
        own[a.ix(c["start"]):a.ix(c["end"])] = c["b"] or 0
    nx = np.searchsorted(ct, a.T)
    b = np.array([own[i] if a.cyc[i] else ((a.casts[nx[i]]["b"] or 0) if nx[i] < len(ct) else 0) for i in range(a.n)])
    m = (a.cl != "rest") & (a.cl != "loot")
    tot = float(a.dt[m].sum())
    out = {"casts with a hit seen": (seen, len(a.casts))}
    X = np.zeros(a.n, bool)
    for x in a.X:
        X[x["i0"]] = True
    st = [s_["ia"] for s_ in a.S]
    for k in (1, 2, 3):
        z = m & (b == k)
        sec = float(a.dt[z].sum())
        ks = [y for y in a.kills if EXPB.get(s, {}).get(int(y["exp"])) == k]
        cs = [c for c in a.casts if c["b"] == k]
        if not cs:
            continue
        g = {n: round(float(a.dt[z & np.isin(a.cl, c)].sum()), 1) for n, c in GROUPS.items() if n != "rests"}
        vic = [y for y in ks if y["vic"]]
        # after a kill of this kind: did the next cast come from the same spot, on the same floor
        same = []
        for y in ks:
            if y["cast"] is not None and y["cast"] + 1 < len(a.casts):
                p, n = a.casts[y["cast"]], a.casts[y["cast"] + 1]
                same.append((n["floor"] == p["floor"], abs(a.x[n["i"]] - a.x[p["i"]]) <= 30))
        out[k] = dict(kills=len(ks), casts=len(cs), seconds=round(sec, 1), pct=round(100 * sec / tot, 1), pct_by_class={n: round(100 * v / sec, 1) for n, v in g.items() if v}, s_a_kill=round(sec / max(1, len(ks)), 2),
                      shoot_s_a_kill=round(sum(c["end"] - c["start"] for c in cs) / max(1, len(ks)), 2), exp_a_second=round(sum(y["exp"] for y in ks) / sec, 2),
                      casts_in_air=round(100 * float(np.mean([a.pl[c["i"]] == a.cp.AIR for c in cs])), 1), casts_in_a_trip=round(100 * float(np.mean([a.cl[c["i"]] == "trip+" for c in cs])), 1),
                      another_floor=(sum(not y["vic"][3] for y in vic), len(vic)), distance=q([y["vic"][1] for y in vic], 0),
                      next_cast_same_floor=(sum(x for x, _ in same), len(same)), next_cast_same_spot=(sum(x and y for x, y in same), len(same)),
                      floor_changes_before_its_casts=int((X & z).sum()))
    return out


def main(names):
    sys.stdout.reconfigure(encoding="utf-8")
    js = lambda z: z.item() if hasattr(z, "item") else str(z)  # noqa: E731
    R = {}
    for s in names:
        a = load(s)
        a.JJ = [j for j in journeys(a, (a.t0, a.t1 + 1)) if j["rest"] == 0]
        C = np.cumsum(np.where(a.cl != "rest", a.dt, 0))
        R[s] = r = {"whole": piece(a, 0, None, C), **{f"{m} min": pieces(a, m) for m in (2, 5, 10)}}
        r["units"], r["own units"] = units(a, s)
        if s == "N5":
            r["by blows"] = blows(a, s)
            keep = a.casts
            w = (a.T >= 101) & (a.T < 128)
            old = a.cl.copy()
            a.cl[w] = "rest"
            r["without 101-128 s"] = piece(a, 0, None, np.cumsum(np.where(a.cl != "rest", a.dt, 0)))
            a.cl, a.casts = old, keep
    n0 = names[0]
    print(f"== {n0}: whole | its 2-minute pieces: min, max, sd, se of the whole | each")
    v0 = R[n0]
    tab = {}
    for k in ROWS:
        v = [p[k] for p in v0["2 min"]]
        x = np.array([z for z in v if z is not None], float)
        tab[k] = dict(whole=v0["whole"][k], min=x.min(), max=x.max(), sd=round(float(x.std(ddof=1)), 2), se=round(float(x.std(ddof=1) / np.sqrt(len(x))), 2), each=v)
        print(f"  {k:32s} {v0['whole'][k]!s:>8} | {x.min():8} {x.max():8} | sd {tab[k]['sd']:7} se {tab[k]['se']:6} | {v}  | without the plain throws {v0.get('without 101-128 s', {}).get(k)}")
    print("  n:", v0["whole"]["n"], "| pieces:", [(p["minutes"], p["n"]) for p in v0["2 min"]])
    R["gate table"] = tab
    print("\n== how far two hunts of one length differ: ratio larger / smaller of every pair of pieces of one capture (p50, p90, max; n pairs)")
    R["ratios"] = {}
    for m in ("2 min", "5 min", "10 min"):
        for k in ROWS:
            z, w = [], []
            for s in names:
                v = [p[k] for p in R[s][m] if p[k] is not None]
                z += [max(x, y) / min(x, y) for x, y in itertools.combinations(v, 2) if min(x, y) > 0]
                w += [abs(x - y) for x, y in itertools.combinations(v, 2)]
            if z:
                R["ratios"][f"{m} {k}"] = dict(n=len(w), ratio=[round(float(x), 2) for x in np.percentile(z, [50, 90, 100])], diff=[round(float(x), 2) for x in np.percentile(w, [50, 90, 100])])
                print(f"  {m:7s} {k:32s} n {len(w):4d} ratio {R['ratios'][f'{m} {k}']['ratio']}  difference {R['ratios'][f'{m} {k}']['diff']}")
    for s in names:
        print("\n==", s, "10-minute pieces")
        for p in R[s]["10 min"]:
            print("  ", {k: p[k] for k in ("minutes",) + ROWS[:16]})
    for s in names:
        print("\n==", s, R[s]["units"])
        for k, v in R[s]["own units"].items():
            print(f"   {k:52s} {qs(v[0]) if isinstance(v, list) and isinstance(v[0], dict) else v} {v[1] if isinstance(v, list) and isinstance(v[0], dict) else ''}")
    if "N5" in R:
        print("\n== by blows", json.dumps(R["N5"]["by blows"], indent=1, default=js))
    (OUT / f"gate_{'_'.join(names)}.json").write_text(json.dumps(R, indent=1, default=js), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
