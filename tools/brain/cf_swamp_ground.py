"""THE GROUND FLOOR OF THE SWAMP (17 = nodes 17 + 60) beside the raised floors, on the new replays (CFt, K3t).

    python tools/brain/cf_swamp_ground.py       -> careful/swamp/ground.json, prints

Per floor (joined ids; the time between two floors counts to the floor left): play minutes, kills / EXP / casts / hits a play minute (a kill, a hit: the floor
stood on last at its cast / its contact), victims not found, the shots' mix, the stays (a visit = a stay of 0.5 s or more; length, kills).
HELD = the next cast (within 4 s, same stay) thrown from within 30 px of this one's place. WALKED = px of path a second of the visit; SPAN = its x range;
TURN BACK = changes of direction with 100 px or more walked each way, a visit. GRASS = frames on the ground where the FIRST replay had no place of ours and the new one has.
"""
import collections
import json
import pickle

import cf_swamp_lib as W
import numpy as np

import cf_hits as CH

NAMES = {17: "ground", 50: "50", 96: "96", 47: "47", 37: "37", 43: "43 top"}


def q(v, n=2):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    return dict(n=len(v), **({k: round(float(x), n) for k, x in zip(("p10", "p50", "p90", "max"), np.percentile(v, (10, 50, 90, 100)))} if len(v) else {}))


def reversals(x, least=100.0):
    k = 0
    if not len(x):
        return 0
    lo = hi = x[0]
    side = 0
    for v in x:
        lo, hi = min(lo, v), max(hi, v)
        if side >= 0 and hi - v >= least:
            k += side > 0
            side, lo, hi = -1, v, v
        elif side <= 0 and v - lo >= least:
            k += side < 0
            side, lo, hi = 1, v, v
    return k


def one(s):
    h = CH.H(s)
    d, a, T = h.d, h.a, h.T
    dt = np.where(d.play, a.dt, 0.0)
    old = np.load(W.L.HERE.parent / "x") if False else np.load(rf"{W.L.PREP}\lib_aligned\move\{W.BASE[s]}.npz")
    om = old["me"][:, 0]
    assert len(om) == len(T)
    nan = np.isnan(a.cp.me[:, 0])
    out = {}
    for f in (*W.FLOORS, "raised", "all"):
        on = np.isin(a.floor, W.FLOORS[1:]) if f == "raised" else np.ones(len(T), bool) if f == "all" else a.floor == f
        fs = set(W.FLOORS[1:]) if f == "raised" else set(np.unique(a.floor)) if f == "all" else {f}
        p = float(dt[on].sum()) / 60
        C = [c for c in d.casts if c["floor"] in fs]
        K = [k for k in d.kills if k["cast"] is not None and d.casts[k["cast"]]["floor"] in fs]
        Hs = [z for z in h.hits if z["floor"] in fs]
        S = [x for x in a.S if x["node"] in fs and x["tb"] - x["ta"] >= 0.5]
        kt = np.array([d.casts[k["cast"]]["t"] for k in K])
        vis, span, path, rev, nk = [], [], [], [], []
        for x in S:
            i, j = x["ia"], x["ib"] + 1
            v = a.x[i:j]
            v = v[np.isfinite(v)]
            vis.append(x["tb"] - x["ta"])
            nk.append(int(((kt >= x["ta"] - .3) & (kt <= x["tb"] + .3)).sum()))
            if len(v) > 10:
                span.append(np.ptp(v))
                path.append(np.abs(np.diff(v[::6])).sum() / max(.5, x["tb"] - x["ta"]))
                rev.append(reversals(v[::6]))
        spot = []
        for c, e in zip(d.casts, d.casts[1:]):
            if c["floor"] in fs and e["floor"] == c["floor"] and e["t"] - c["t"] < 4:
                spot.append(abs(e["x"] - c["x"]) <= 30)
        mix = collections.Counter(c["kind"] for c in C)
        cl = collections.Counter()
        for c, w in zip(a.cl[on], dt[on]):
            cl[str(c)] += w
        out[NAMES.get(f, f)] = dict(
            play_min=round(p, 2), share=round(float(dt[on].sum() / dt.sum()), 3), kills_min=round(len(K) / p, 1), exp_min=round(sum(k["exp"] for k in K) / p), casts_min=round(len(C) / p, 1),
            hits=len(Hs), hits_h=round(60 * len(Hs) / p), hits_100kills=round(100 * len(Hs) / max(1, len(K)), 1), kills=len(K), necki=round(np.mean([k["exp"] == 39 for k in K]), 2),
            no_victim=round(np.mean([k["mob"] is None for k in K]), 3), missing_now=round(float(nan[on].mean()), 3), missing_before=round(float(np.isnan(om[on]).mean()), 3),
            mix={k: round(mix[k] / max(1, len(C)), 2) for k in ("jump", "place", "ground", "held", "move")}, held=round(float(np.mean(spot)), 2), held_n=len(spot),
            visits=len(S), visit_s=q(vis, 1), kills_visit=round(np.mean(nk), 2), none=round(np.mean([n == 0 for n in nk]), 2), span=q(span, 0), px_s=q(path, 0), turn_back=q(rev, 0),
            time={k: round(v / max(1e-9, sum(cl.values())), 3) for k, v in cl.most_common(8)}, sits=dict(collections.Counter(z["sit"] for z in Hs)))
    # in and out of the ground
    X = a.X
    ways = {}
    for side, key, oth in (("in", "b", "a"), ("out", "a", "b")):
        ways[side] = {f"{k[0]} {k[1]}": n for k, n in collections.Counter((x[oth], x["kind"]) for x in X if x[key] == W.GROUND).most_common()}
    g = a.floor == W.GROUND
    grass = g & np.isnan(om) & ~nan
    v = np.zeros(len(T))
    fx = np.interp(T, T[~nan], a.cp.me[~nan, 0])
    v[6:-6] = (fx[12:] - fx[:-12]) / np.maximum(T[12:] - T[:-12], 1e-3)
    gt = {}
    for name, m in (("grass", grass), ("open ground", g & ~grass & ~nan)):
        sec = dt[m].sum()
        cs = [c for c in d.casts if m[c["i"]]]
        hs = [z for z in h.hits if m[a.ix(z["t"] - 0.05)]]
        ks = [k for k in d.kills if k["cast"] is not None and m[d.casts[k["cast"]]["i"]]]
        gt[name] = dict(min=round(sec / 60, 2), standing=round(float(dt[m & (a.pl == a.cp.STAND) & (np.abs(v) < 20)].sum() / sec), 2), moving=round(float(dt[m & (np.abs(v) > 40)].sum() / sec), 2),
                        kills_min=round(60 * len(ks) / sec, 1), casts_min=round(60 * len(cs) / sec, 1), hits=len(hs), hits_h=round(3600 * len(hs) / sec),
                        mix={k: round(np.mean([c["kind"] == k for c in cs]), 2) for k in ("jump", "place", "ground", "held", "move")},
                        no_victim=round(np.mean([k["mob"] is None for k in ks]), 2), x=np.histogram(fx[m], bins=np.arange(-1600, 1900, 250), weights=dt[m])[0].round().tolist())
    return dict(floors=out, ways=ways, grass=gt, X=len(X), order=[(round(x["t0"], 1), x["a"], x["b"], x["kind"]) for x in X])


if __name__ == "__main__":
    R = {s: one(s) for s in ("K3t", "CFt")}
    (W.SW / "ground.json").write_text(json.dumps(R, indent=1, default=str), encoding="utf-8")
    for s in R:
        print("=====", s, "floor changes", R[s]["X"])
        for f, z in R[s]["floors"].items():
            print(f, json.dumps(z, default=str))
        print(json.dumps(R[s]["ways"]))
        print(json.dumps(R[s]["grass"]))
