"""Movement plan, measurement C: the numbers of the simulated body and of what surrounds it, measured on each capture (and
on REF's two parts) with mv_a_lib's classes. Read by mv_c_sim.py.

    python tools/brain/mv_c_body.py        -> OUT/C/body.json, and a print

key_gap   the cast key - the chord's start (the jump key), s; swing the swing after the key: a cycle = both
delay     Kaplan-Meier of the seconds from "the body is free and a mob shootable" (the later of the two) to the start
          of the next cast's chord; censored where the shootable mobs are gone, or a loot run / buff / knock / rest /
          place lost begins; a cast that killed with nothing shootable the moment before counts 0 s. By what is shootable: own1, own2+ (mobs on our floor), else (other floors only)
kill      the share of casts that gave an EXP step; loot_s = seconds of loot runs a kill; loot_v = the walk during them
speed     the share of the walk speed made good on the floor by class; swing_v = the same during a cycle on the floor
leave     the last cast's cycle end -> the first frame at half the walk speed, on stays left within 3 s of it
over      seconds of a floor -> floor move over F's price, by group (E/moves.json)
others    deaths in view that are not ours, per mob-second in view (B's data)
target    of the casts whose victim is known: was it the nearest shootable, by |dx|; on our own floor
cam       our feet on the screen when the camera is free to follow
"""
import json
import sys

import numpy as np

from mv_a_lib import A, OUT as OA

OUT = OA.parent / "C"
PARTS = [("REF", "REF", 0, 1e9), ("REF1", "REF", 0, 3000), ("REF2", "REF", 3050, 1e9), ("M1", "M1", 0, 1e9), ("M2", "M2", 0, 1e9)]
GROUND = ("shoot", "runup", "pass", "approach", "search", "loot", "wait0", "wait1")


def km(ev):
    """[(seconds, observed)] -> survival at 0.05 s steps up to 6 s"""
    t = np.array([e[0] for e in ev]); o = np.array([e[1] for e in ev], bool)
    g = np.arange(0, 6.001, .05)
    s, out = 1.0, [1.0]
    for a, b in zip(g, g[1:]):
        n = (t >= a).sum()
        d = ((t >= a) & (t < b) & o).sum()
        c = ((t >= a) & (t < b) & ~o).sum()
        n = n - c / 2
        s *= 1 - (d / n if n > 0 else 0)
        out.append(s)
    return [round(float(x), 4) for x in out]


def delays(a, t0, t1):
    T, M = a.T, a.M
    stop = np.isin(a.cl, ("rest", "knock", "loot", "buff", "lost", "redo", "unmeant")) | (a.pl == a.cp.ROPE)
    st = np.array([c["start"] for c in a.casts]); en = np.array([c["end"] for c in a.casts])
    out = {"own1": [], "own2": [], "else": []}
    step = 3
    k = 0
    begin, cls = None, None
    met = set()
    for i in range(0, a.n, step):
        t = T[i]
        if not t0 <= t < t1:
            continue
        k = int(np.searchsorted(st, t, side="right"))                # casts begun
        incyc = k > 0 and t < en[k - 1]
        newcast = k > 0 and begin is not None and st[k - 1] >= begin
        if newcast:
            out[cls].append((max(0, st[k - 1] - begin), True))
            met.add(k - 1)
            begin = None
        if incyc or stop[i]:
            if begin is not None:
                out[cls].append((t - begin, False)); begin = None
            continue
        sh = M["shoot"][i] > 0
        if not sh:
            if begin is not None:
                out[cls].append((t - begin, False)); begin = None
            continue
        c = "own2" if M["own_reach"][i] >= 2 else "own1" if M["own_reach"][i] == 1 else "else"
        if begin is None:
            begin, cls = max(t - step / 60, en[k - 1] if k and en[k - 1] > t - .06 else 0), c
    # chained casts: the next chord starts at or before the free moment -> 0 s
    for j, (x, y) in enumerate(zip(a.casts, a.casts[1:]), 1):
        if t0 <= x["t"] < t1 and y["start"] - x["end"] < .02 and j not in met:
            met.add(j)
            i = a.ix(x["end"])
            c = "own2" if M["own_reach"][i] >= 2 else "own1" if M["own_reach"][i] == 1 else "else"
            out[c].append((0.0, True))
    # casts that killed with nothing shootable the moment before (the mob was just coming in, or a little outside): 0 s
    vic = {k["cast"]: k["vic"] for k in a.kills if k["cast"] is not None}
    miss = 0
    for j, x in enumerate(a.casts):
        if t0 <= x["t"] < t1 and j not in met and x["kill_t"] is not None:
            v = vic.get(j)
            out["own1" if v and v[3] else "else"].append((0.0, True))
            miss += 1
    print("   casts:", len([1 for x in a.casts if t0 <= x["t"] < t1]), "with a waiting time", len(met), "killing with none", miss)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    moves = json.loads((OA.parent / "E" / "moves.json").read_text(encoding="utf-8"))
    res, C = {}, {}
    for name, cap, t0, t1 in PARTS:
        if cap not in C:
            C[cap] = A(cap)
        a = C[cap]
        a0 = a.t0
        t0, t1 = a0 + t0, min(a.t1, a0 + t1)
        m = (a.T >= t0) & (a.T < t1)
        casts = [c for c in a.casts if t0 <= c["t"] < t1]
        kills = [k for k in a.kills if t0 <= k["t"] < t1]
        r = dict(t0=t0 - a0, t1=t1 - a0, minutes=(t1 - t0) / 60)
        s = a.secs(m)
        play = sum(s.values()) - s["rest"]
        r["play_min"] = play / 60
        exp = sum(k["exp"] for k in kills)
        r["exp_h"], r["kills_min"], r["exp_kill"] = exp / play * 3600, len(kills) / play * 60, exp / len(kills)
        r["class_s"] = s
        r["kill"] = len(kills) / len(casts)
        r["casts_min"] = len(casts) / play * 60
        kg = [c["t"] - c["start"] for c in casts]
        r["key_gap"] = np.percentile(kg, [10, 50, 90]).tolist() + [float(np.mean(kg))]
        sw = [a.c.swing(c["t"]) for c in casts]
        r["swing"] = {str(round(k, 3)): int((np.round(sw, 3) == k).sum()) for k in np.unique(np.round(sw, 3))}
        gaps = np.diff([c["start"] for c in casts])
        r["cast_gap"] = np.percentile(gaps[gaps < 1.3], [10, 50, 90]).tolist()
        d = delays(a, t0, t1)
        r["delay"] = {k: dict(n=len(v), seen=sum(o for _, o in v), surv=km(v)) for k, v in d.items() if v}
        r["loot_s"] = s["loot"] / len(kills)
        r["tax"] = (s["knock"] + s["unmeant"] + s["redo"] + s["buff"] + s["lost"]) / play
        up = np.array([a.c.haste(t) if callable(getattr(a.c, "haste", None)) else 0 for t in a.T[m][::60]]) if hasattr(a.c, "haste") else None
        r["haste_attr"] = [x for x in dir(a.c) if not x.startswith("_")]
        v = np.zeros(a.n)
        v[3:-3] = np.abs(a.x[6:] - a.x[:-6]) / np.maximum(a.T[6:] - a.T[:-6], 1e-3)
        ws = float(a.cp.facts()["us.walk_speed"])
        st = a.pl == a.cp.STAND
        nx = ~np.isnan(v)
        r["speed"] = {k: float(np.mean(np.minimum(v, 300)[m & (a.cl == k) & nx]) / ws) for k in GROUND if (m & (a.cl == k)).any()}
        cy = m & a.cyc & (a.cl == "shoot") & nx
        r["swing_v"] = float(np.mean(np.minimum(v, 300)[cy]) / ws)
        # net displacement of a cycle, signed by the walk before it
        dx = []
        for c in casts:
            i, j = a.ix(c["start"]), a.ix(c["end"])
            if a.cl[i] == "shoot" and not np.isnan(a.x[i]) and not np.isnan(a.x[j]) and a.floor[i] == a.floor[j]:
                dx.append(abs(a.x[j] - a.x[i]) / ws / max(.1, c["end"] - c["start"]))
        r["cycle_net_v"] = np.percentile(dx, [10, 50, 90]).tolist() + [float(np.mean(dx))]
        lv = []
        ce = np.array([c["end"] for c in a.casts])
        for S in a.S[:-1]:
            if not t0 <= S["tb"] < t1:
                continue
            k = int(np.searchsorted(ce, S["tb"])) - 1
            if k >= 0 and ce[k] > S["ta"] and S["tb"] - ce[k] < 3:
                i = a.ix(ce[k])
                j = i
                while j < S["ib"] and not v[j] > .5 * ws:
                    j += 1
                lv.append(a.T[j] - ce[k])
        r["leave"] = dict(n=len(lv), p=np.percentile(lv, [10, 25, 50, 75, 90]).tolist(), mean=float(np.mean(lv)))
        X = [x for x in a.X if t0 <= x["t0"] < t1]
        r["floors_min"] = len(X) / play * 60
        r["trip_share"] = (s["trip+"] + s["trip-"]) / play
        S = [q for q in a.S if t0 <= q["ta"] < t1]
        r["visits"], r["kills_visit"] = len(S), len(kills) / len(S)
        r["zero_visits"] = None
        r["floors"] = [q["node"] for q in S]
        r["rests"] = [[max(x, t0) - t0, min(y, t1) - t0] for x, y, _ in a.rests if y > t0 and x < t1]
        r["first"] = [float(a.x[S[0]["ia"]]), int(S[0]["node"])]
        # shootable shares and live seen, outside rests
        w = m & (a.cl != "rest")
        sh = a.M["shoot"][w]
        r["shootable"] = [float(np.mean(sh == 0)), float(np.mean(sh == 1)), float(np.mean(sh == 2)), float(np.mean(sh >= 3))]
        r["live"] = float(a.M["live"][w].mean())
        # targets
        near = own = n = 0
        ds = []
        for k in kills:
            if k["vic"] is None:
                continue
            i = a.casts[k["cast"]]["i"]
            fl = int(a.floor[i])
            c = [(abs(q[2] - a.x[i]), q[0]) for q in a.cp.mobs[i] if q[5] in ("live", "hit", "tentative") and abs(q[2] - a.x[i]) <= 400 and -130 <= q[3] - a.y[i] <= 80]
            if len(c) >= 2:
                n += 1
                near += min(c)[1] == k["vic"][0]
            own += bool(k["vic"][3])
            ds.append(k["vic"][1] if np.isfinite(k["vic"][1]) else 999)
        r["target"] = dict(two_or_more=n, nearest=near / max(n, 1), own=own / len(ds), dx=np.percentile(ds, [10, 50, 90]).tolist())
        # the camera
        cam = a.cp.cam
        ok = m & ~np.isnan(cam[:, 0]) & ~np.isnan(a.x) & st
        r["cam"] = dict(offx=np.percentile((a.x - cam[:, 0])[ok], [5, 25, 50, 75, 95]).tolist(), offy=np.percentile((a.y - cam[:, 1])[ok], [5, 25, 50, 75, 95]).tolist(),
                        x=[float(np.nanmin(cam[m, 0])), float(np.nanmax(cam[m, 0]))], y=[float(np.nanmin(cam[m, 1])), float(np.nanmax(cam[m, 1]))])
        ov = {}
        for q in moves:
            if q["cap"] == cap and q["rest"] < 2 and t0 - a0 <= q["t"] < t1 - a0:
                ov.setdefault(q["group"], []).append((q["secs"], q["ideal"]))
        r["moves"] = {k: dict(n=len(z), secs=float(np.median([u[0] for u in z])), mean=float(np.mean([u[0] for u in z]))) for k, z in ov.items()}
        res[name] = r
        print("==", name, json.dumps({k: v for k, v in r.items() if k not in ("floors", "delay", "class_s", "haste_attr")}, default=float))
        for k, z in r["delay"].items():
            print("   delay", k, z["n"], z["seen"], "S(0,.1,.2,.3,.5,1,2,3)", [z["surv"][i] for i in (1, 2, 4, 6, 10, 20, 40, 60)])
    print(res["REF"]["haste_attr"])
    for cap in C:
        f = {}
        for act in ((), ("Haste",), ("Haste", "Claw Booster")):
            q = C[cap].cp.facts(active=act)
            f["+".join(act) or "none"] = {n: q[n] for n in q.names() if n.startswith("us.") and isinstance(q[n], (int, float))}
        res[cap]["facts"] = f
        print(cap, f)
    (OUT / "body.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
