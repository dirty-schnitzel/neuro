"""Movement plan, measurement G: the forward model (mv_g_model.py) graded against the tracker and against the events
(mv_g_events.py). Thresholds are fitted on REF's first half; the second half, JJ2 and M1-M3 grade them.

    python tools/nav/mv_g_eval.py gap        the gap in normal motion by state, for each way of looking; the open loop
    python tools/nav/mv_g_eval.py fit        false flags a minute and hits caught, limit x runs, REF's first half
    python tools/nav/mv_g_eval.py grade      the chosen thresholds on every part
    python tools/nav/mv_g_eval.py keys       a key ignored, a key lost (made up), a rope missed: the time to the flag
    python tools/nav/mv_g_eval.py false      what the false flags are
    python tools/nav/mv_g_eval.py miss       the missed ropes, told at the take-off

Ways of looking: `60` every frame; `30` every second frame; `30late` every second frame, the picture 0.050-0.080 s late:
the bot takes the middle (0.065 s) off, so each tick's time is wrong by up to +-0.015 s, drawn per tick; `30raw` the
same delay not taken off at all. A flag's time in a late way = the picture's; the wall clock adds 0.065 s.
Normal play = every tick more than 1.0 s after and 0.1 s before a knockback's onset (0.75 s before a hit whose throw was
not seen).
"""
import json
import sys
from collections import Counter

import numpy as np

import mv_g_model as M
from mv_g_model import A, OUT, R, S, Track1, observe

PARTS = [("REF", 0, 0.5), ("REF", 0.5, 1), ("JJ2", 0, 1), ("M1", 0, 1), ("M2", 0, 1), ("M3", 0, 1)]
WAYS = ("60", "30", "30late", "30raw")
NAME = {S: "standing / walking", A: "air", R: "rope"}
LATE = 0.065
CH = {"60": (8.0, 2), "30": (10.0, 2), "30late": (10.0, 2), "30raw": (16.0, 3)}      # chosen by `fit`
CACHE = {}


def track(s):
    if s not in CACHE:
        tr = Track1(s)
        e = json.loads((OUT / f"events_{s}.json").read_text(encoding="utf-8"))
        CACHE[s] = (tr, e)
    return CACHE[s]


def look(tr, way, a=0.0, b=1.0, seed=0, **kw):
    lo, hi = tr.T[0] + a * (tr.T[-1] - tr.T[0]), tr.T[0] + b * (tr.T[-1] - tr.T[0]) + 1e-3
    lo, hi = kw.pop("lo", lo), kw.pop("hi", hi)
    i0, i1 = np.searchsorted(tr.T, lo), np.searchsorted(tr.T, hi)
    idx = np.arange(i0, i1, 1 if way == "60" else 2)
    if way == "30late":
        kw["noise"] = np.random.default_rng(seed).uniform(-0.015, 0.015, len(idx))
        kw.setdefault("spread", 0.028)
    if way == "30raw":
        kw["noise"] = np.random.default_rng(seed).uniform(0.05, 0.08, len(idx))
        kw.setdefault("spread", 0.017)
    return observe(tr, idx=idx, **kw)


def normal(tr, e, t):
    ok = np.ones(len(t), bool)
    for k in e["knock"]:
        on = k["t"] if k["t"] else k["hp_t"] - 0.75
        ok &= ~((t > on - 0.1) & (t < on + (1.0 if k["t"] else 1.75)))
    return ok


def pc(v):
    v = np.asarray(v, float)
    if not len(v):
        return dict(n=0)
    p = np.percentile(v, [0, 10, 50, 90, 95, 99, 99.9, 100])
    return dict(n=len(v), **{k: round(float(x), 2) for k, x in
                             zip(("min", "p10", "p50", "p90", "p95", "p99", "p99.9", "max"), p)})


def txt(d):
    return "n 0" if not d["n"] else f"n {d['n']}: " + " ".join(f"{k} {v}" for k, v in d.items() if k != "n")


def substate(tr, r):
    """standing still / walking / jump / fall / hanging / climbing, by the tracker's place and speeds"""
    i = r["idx"]
    vx, vy = np.abs(tr.cap.vx[i]), tr.cap.vy[i]
    m = r["mode"]
    out = np.full(len(i), "", object)
    out[(m == S) & (vx < 15)], out[(m == S) & (vx >= 15)] = "standing", "walking"
    out[(m == A) & (vy < 0)], out[(m == A) & (vy >= 0)] = "jump, going up", "falling"
    out[(m == R) & (np.abs(vy) < 15)], out[(m == R) & (np.abs(vy) >= 15)] = "hanging", "climbing"
    return out


def cmd_gap():
    res = {}
    for s, a, b in PARTS[:3]:
        tr, e = track(s)
        for way in WAYS:
            lim, runs = CH[way]
            r = look(tr, way, a, b, limit=lim, runs=runs)
            ok = normal(tr, e, r["t"]) & np.isfinite(r["gap"])
            sub = substate(tr, r)
            tag = f"{s} {a}-{b} {way}"
            print(f"== {tag}")
            for name in ("standing", "walking", "jump, going up", "falling", "hanging", "climbing"):
                q = ok & (sub == name)
                g, w = pc(r["gap"][q]), pc(r["raw"][q])
                res[f"{tag} {name}"] = dict(gap=g, one_copy=w)
                print(f"   {name:16s} {txt(g)}   | one copy p50 {w.get('p50')} p90 {w.get('p90')} p99 {w.get('p99')}")
        # the open loop
        r0 = look(tr, "60", a, b, limit=8.0)
        js = [j for j in range(60, len(r0["t"]) - 80, 23)]
        snaps = {j: None for j in js}
        r0 = look(tr, "60", a, b, limit=8.0, snaps=snaps)
        ok = normal(tr, e, r0["t"])
        sub = substate(tr, r0)
        acc = {}
        for j, body in snaps.items():
            if body is None or not np.isfinite(r0["gap"][j]):
                continue
            t0 = r0["t"][j]
            i = int(r0["idx"][j])
            last, at, name = t0, 0, sub[j]
            for h in (0.1, 0.25, 0.5, 1.0):
                k = i + int(round(h * 60))
                if k >= tr.n:
                    break
                body.run(last, tr.T[k])
                last = tr.T[k]
                if not ok[j:j + int(h * 60) + 1].all():
                    break
                if tr.place[k] < 0:
                    continue
                d = max(abs(tr.me[k, 0] - body.x), abs(tr.me[k, 1] - tr.off - body.y))
                acc.setdefault((name, h), []).append(d)
        print(f"== {s} {a}-{b} open loop: the true keys, no correction, px off after")
        for (name, h), v in sorted(acc.items()):
            p = pc(v)
            res[f"{s} {a}-{b} open {name} {h}"] = p | {"over 8 px": round(float(np.mean(np.array(v) > 8)), 4)}
            print(f"   {name:16s} {h:4} s  {txt(p)}  > 8 px {np.mean(np.array(v) > 8):.3f}")
        # what a jump will do, told at its take-off: the floor or rope it ends on
        c = tr.c
        want = {}
        for d, u in c.pr["shift"]:
            i = c.at(d + tr.lag)
            k = next((q for q in range(i, min(tr.n, i + 6)) if tr.place[q] == A), None)
            if k is None or tr.place[max(0, i - 1)] not in (S, R):
                continue
            j = k + 1 - int(r0["idx"][0])
            if 0 <= j < len(r0["t"]) and ok[j]:
                want[j] = None
        look(tr, "60", a, b, limit=8.0, snaps=want)
        right = {"floor": [0, 0], "rope": [0, 0]}
        wrong, dt = [], []
        for j, body in want.items():
            if body is None or body.mode != A:
                continue
            i = int(r0["idx"][j])
            k = i
            while k < tr.n - 1 and tr.place[k] in (A, -1) and tr.T[k] - tr.T[i] < 2.0:
                k += 1
            if any(tr.T[i] < d + tr.lag < tr.T[k] for d, _ in c.pr["shift"]):
                continue                                     # a second jump key in the flight: two flights in one
            if tr.place[k] not in (S, R) or not ok[j:j + k - i].all():
                continue
            last = tr.T[i]
            while body.mode == A and last < tr.T[i] + 2.0:
                body.run(last, last + 1 / 60)
                last += 1 / 60
            kind = "rope" if tr.place[k] == R else "floor"
            right[kind][1] += 1
            same = (body.mode == R) == (tr.place[k] == R) and (body.node == tr.node[k] or kind == "floor" and
                                                               abs(body.y - tr.me[k, 1] + tr.off) <= 5)
            right[kind][0] += same
            if same:
                dt.append(last - tr.T[k])
            else:
                wrong.append((round(float(tr.T[i]), 2), kind, int(body.mode), int(body.node), int(tr.node[k]),
                              round(float(body.x - tr.me[k, 0]))))
        print("   told at the take-off with the true keys, ends where it does:", right, "the moment, s off", txt(pc(dt)))
        print("   wrong:", wrong[:12])
        res[f"{s} {a}-{b} jump ends"] = dict(right=right, dt=pc(dt), wrong=wrong)
    (OUT / "gap.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


def judge(tr, e, r, a=0.0, b=1.0):
    """-> false flags a minute of normal play, per throw seen the time to its flag (None: not flagged in 0.6 s)"""
    ok = normal(tr, e, r["t"])
    F = np.nonzero(r["flag"])[0]
    dtm = np.diff(r["t"], append=r["t"][-1])
    mins = float(dtm[ok].sum()) / 60
    lags, hid = [], []
    lo, hi = r["t"][0], r["t"][-1]
    for k in e["knock"]:
        if not k["t"] or not lo < k["t"] < hi - 1:
            continue
        f = [r["t"][x] - k["t"] for x in F if -0.03 <= r["t"][x] - k["t"] <= 0.6 + k.get("hole", 0)]
        (hid if k.get("hole", 0) > 0.04 else lags).append(f[0] if f else None)
    return float(ok[F].sum()) / mins, mins, lags, hid


def say(lags):
    v = [x for x in lags if x is not None]
    return f"{len(v)}/{len(lags)}" + (f" p50 {np.median(v):.3f} p90 {np.percentile(v, 90):.3f} max {max(v):.3f}" if v else "")


def cmd_fit():
    tr, e = track("REF")
    res = []
    for way in sys.argv[2:] or WAYS:
        for lim in (4, 5, 6, 8, 10, 13, 16):
            for runs in (1, 2, 3):
                r = look(tr, way, 0, 0.5, limit=lim, runs=runs)
                fa, mins, lags, hid = judge(tr, e, r)
                res.append(dict(way=way, limit=lim, runs=runs, false_min=round(fa, 2), lags=lags, hid=hid))
                print(f"{way:7s} limit {lim:3d} px runs {runs}: false {fa:6.2f}/min  thrown in sight {say(lags)}  "
                      f"hidden {say(hid)}")
    (OUT / f"fit_{'_'.join(sys.argv[2:]) or 'all'}.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


def cmd_grade():
    res = []
    for way in WAYS:
        lim, runs = CH[way]
        for s, a, b in PARTS:
            tr, e = track(s)
            r = look(tr, way, a, b, limit=lim, runs=runs)
            fa, mins, lags, hid = judge(tr, e, r)
            res.append(dict(way=way, part=f"{s} {a}-{b}", limit=lim, runs=runs, false_min=fa, mins=mins, lags=lags,
                            hid=hid))
            print(f"{way:7s} {s} {a}-{b} limit {lim} runs {runs}: false {fa:5.2f}/min over {mins:.1f} min; thrown in "
                  f"sight {say(lags)}; hidden {say(hid)}")
    (OUT / "grade.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


def first_flag(tr, way, t, on, seed, **kw):
    """a short run from 1.2 s before t; -> the first flag's time after `on`, or None"""
    lim, runs = CH[way]
    r = look(tr, way, lo=t - 1.2, hi=on + 1.0, limit=lim, runs=runs, seed=seed, **kw)
    f = [x for x in r["t"][r["flag"]] if x >= on - 0.02]
    early = [x for x in r["t"][r["flag"]] if x < on - 0.02]
    return "blind" if early and early[-1] > on - 0.3 else (f[0] - on if f else None)


def cmd_keys():
    res = {}

    def rep(name, v):
        n = len([x for x in v if x != "blind"])
        w = [x for x in v if x not in (None, "blind")]
        res[name] = dict(n=n, flagged=len(w), lag=pc(w))
        print(f"  {name:64s} flagged {len(w)}/{n}  {txt(pc(w))}")

    rng = np.random.default_rng(0)
    for s in ("REF", "JJ2"):
        tr, e = track(s)
        c = tr.c
        for way in ("60", "30", "30late"):
            half = (tr.T[-1] / 2 if s == "REF" else 0)              # graded on the second half
            print(f"== {s} {way}")
            ig = [k for k in e["ignored"] if k["t"] > half and k["keys" if "keys" in k else "kind"] != "down"]
            rep(f"{s} {way}: a jump key in a swing, the model believing it",
                [first_flag(tr, way, k["t"], k["t"], q, naive=k["t"] - 0.03) for q, k in enumerate(ig)
                 if k["kind"] == "jump" and k["why"] == "swing"])
            rep(f"{s} {way}: a walk key in a swing, the model believing it",
                [first_flag(tr, way, k["t"], k["t"], q, naive=k["t"]) for q, k in enumerate(ig)
                 if k["kind"] == "walk" and k["why"] == "swing"][:80])
            rep(f"{s} {way}: a rope missed, the model believing the catch",
                [first_flag(tr, way, k["t"], k["t"], q, naive=k["t"] - 0.01) for q, k in enumerate(e["missed"])
                 if k["t"] > half or s != "REF"])
            # a made-up lost key: the model is not told of a press that worked (the same gap, mirrored)
            jumps = [j for j in c.jumps() if j["kind"] == "jump" and j["t"] > half and j["ud"] is False]
            jumps = [jumps[i] for i in rng.permutation(len(jumps))[:150]]
            rep(f"{s} {way}: a jump key lost (made up)",
                [first_flag(tr, way, j["t"] + tr.lag, j["t"] + tr.lag, q, skip=("shift", j["t"], j["u"]))
                 for q, j in enumerate(jumps)])
            walks = [(a, b, k) for k in ("left", "right") for a, b in c.pr[k] if a > half and b - a > 0.4
                     and tr.place[c.at(a + tr.lag)] == S and tr.place[c.at(a + tr.lag + 0.3)] == S
                     and not tr.pinned(a) and not tr.pinned(a + 0.3)]
            walks = [walks[i] for i in rng.permutation(len(walks))[:150]]
            rep(f"{s} {way}: a walk key-down lost (made up)",
                [first_flag(tr, way, a + tr.lag, a + tr.lag, q, skip=(k, a, a)) for q, (a, b, k) in enumerate(walks)])
            stops = [(a, b, k) for k in ("left", "right") for a, b in c.pr[k] if b > half and b - a > 0.4
                     and all(tr.place[c.at(b + tr.lag + z)] == S for z in (0, 0.1, 0.25)) and not tr.pinned(b)
                     and not tr.pinned(b + 0.15) and not c.held(b + 0.2, "left") and not c.held(b + 0.2, "right")]
            stops = [stops[i] for i in rng.permutation(len(stops))[:150]]
            rep(f"{s} {way}: a walk key-up lost (made up)",
                [first_flag(tr, way, b + tr.lag, b + tr.lag, q, skip=(k, b, b)) for q, (a, b, k) in enumerate(stops)])
            ups = []
            for a, b in c.pr["up"]:
                i = c.at(a + tr.lag)
                k = next((q for q in range(i, min(tr.n - 9, i + 60)) if tr.place[q] == R), None)
                if a > half and k is not None and tr.place[i] == A and (tr.place[k:k + 8] == R).all():
                    ups.append((a, b, float(tr.T[k])))
            ups = [ups[i] for i in rng.permutation(len(ups))[:150]]
            rep(f"{s} {way}: an up key lost before a catch (made up; from the catch)",
                [first_flag(tr, way, t, t, q, skip=("up", a, b)) for q, (a, b, t) in enumerate(ups)])
        # today's: the speed rule of moves.knocked on the throws, and the landing after a missed rope
        if s == "REF":
            up, land = [], []
            for k in e["knock"]:
                if not k["t"]:
                    continue
                i = c.at(k["t"])
                if tr.place[max(0, i - 2)] == S:
                    q = next((q for q in range(i, min(tr.n, i + 60)) if tr.place[q] == A and tr.cap.vy[q] < -60), None)
                    up.append(None if q is None else tr.T[q] - k["t"])
                else:
                    q = next((q for q in range(i, min(tr.n, i + 150)) if tr.place[q] in (S, R)), None)
                    land.append(None if q is None else tr.T[q] - k["t"])
            rep("today: thrown from the floor, moves.knocked's vy < -60", up)
            rep("today: thrown in the air, the landing", land)
        rep(f"today: {s} a missed rope, the landing", [k["ti"] - k["t"] for k in e["missed"]])
    (OUT / "keys.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


def cmd_miss():
    """the missed ropes: does the model, run on from 2 frames after the take-off with the true keys, say so there?"""
    res = []
    for s in ("REF", "JJ2", "M1", "M2"):
        tr, e = track(s)
        for k in e["missed"]:
            i = int(np.searchsorted(tr.T, k["t"]))
            while i > 0 and tr.place[i - 1] in (A, R) and tr.T[int(np.searchsorted(tr.T, k["t"]))] - tr.T[i] < 0.7:
                i -= 1
            i0 = int(np.searchsorted(tr.T, tr.T[i] - 1.5))
            j = i + 2 - i0
            snaps = {j: None}
            look(tr, "60", lo=tr.T[i0], hi=tr.T[i] + 0.3, limit=8.0, snaps=snaps)
            b = snaps[j]
            if b is None or b.mode != A:
                res.append((s, k["t"], k["why"], "not started"))
                continue
            t = tr.T[i + 2]
            while b.mode == A and t < tr.T[i] + 2:
                b.run(t, t + 1 / 60)
                t += 1 / 60
            res.append((s, round(k["t"], 2), k["why"], "says CATCH" if b.mode == R else "says no catch",
                        round(k["ti"] - tr.T[i + 2], 2)))
    for r in res:
        print("  ", *r)
    (OUT / "miss.json").write_text(json.dumps(res), encoding="utf-8")


def cmd_false():
    out = {}
    for s, a, b in PARTS[:3]:
        tr, e = track(s)
        r = look(tr, "60", a, b, limit=8.0, runs=2)
        ok = normal(tr, e, r["t"])
        F = [f for f in np.nonzero(r["flag"])[0] if ok[f]]
        rows = [(NAME.get(int(r["mode"][f]), "?"), r["why"][f], NAME.get(int(tr.place[r["idx"][f]]), "?"),
                 round(float(r["t"][f]), 2), round(float(r["gx"][f])), round(float(r["gy"][f]))) for f in F]
        out[f"{s} {a}-{b}"] = rows
        print(f"== {s} {a}-{b}: {len(F)}")
        for k, n in Counter((x[0], x[1], x[2]) for x in rows).most_common(20):
            print("  ", n, "the model:", k[0], "after", k[1], "| the tracker:", k[2],
                  [x[3:] for x in rows if (x[0], x[1], x[2]) == k][:6])
    (OUT / "false.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    {"gap": cmd_gap, "fit": cmd_fit, "grade": cmd_grade, "keys": cmd_keys, "false": cmd_false, "miss": cmd_miss}[sys.argv[1]]()
