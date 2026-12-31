"""HOLDING THE PLACE on a raised floor (CF, K3): how long a stand lasts, what ends it, what he does when a mob walks at him, and the hits there.

    python tools/brain/cf_spot_hold.py         -> careful/cf_spot_hold.json, prints

Stand, mob, body gap: cf_spot_lib.py. THE END te = 0.25 s before he leaves the 50 px window (the choice, not its result). What ended it, the first that fits:
  hit          a hit's contact in the stand's last 0.4 s or the 0.3 s after it
  left floor   the stand is the visit's last and no other cast follows on the floor; split by what the floor still held at te:
               `empty` = no surviving mob on it, `mob left` = one or more
  nothing      no surviving mob in the reach at te (band -130..+80 px)
  away / over / toward   the nearest surviving mob of the floor, body gap <= 200 px at te: over the next 1.0 s our distance to where it stood grew
               by 30 px or more / we changed sides / shrank by 30 or more
  other        the rest (a move with no mob within 200 px)
COME AT US   an episode: a mob of our floor in front or behind, body gap falling under G0 = 150 px, walking toward us at 15 px/s or more over 0.3 s while we moved under 40 px/s
             (its walk closes the gap, not ours). Up to 8 s, the first that happens:
  shot         the key of the cast that kills it      touched     a number or MISS over us, its body within 40 px
  over         we changed sides in the air            stepped     our feet 40 px or more farther from it than at the start (moved by a key, not by a hit)
  turned       it walks away by itself (1.2 s or more after a star struck it: that throws it back), or the gap is over 200   left       we left the floor         timeout
  gap at the answer = the body gap when it happened (stepped, over: 0.25 s before, the choice); lead = that gap / its speed over us, s to the touch had we stood still
"""
import bisect
import collections
import json

import numpy as np

import cf_spot_lib as Z
from cf_spot_lib import HALF, NAME, pc, q


def ends(z):
    hits = [h["t"] for h in z.h.hits]
    out = []
    for g in z.G:
        v = z.V[g["v"]]
        te = max(g["t0"], g["t1"] - 0.25)
        i = z.ix(te)
        x = float(z.x[i])
        own = sorted((max(0.0, abs(m[1] - x) - HALF[m[4]]), m) for m in z.mobs(i, own=g["f"]))
        sh = z.shootable(i, g["f"], x)
        nh = sum(g["t0"] <= t <= g["t1"] + 0.05 for t in hits)
        more = bool(v["casts"]) and v["casts"][-1] > g["casts"][-1]
        near = own[0] if own else None
        if any(g["t1"] - 0.4 <= t <= g["t1"] + 0.3 for t in hits):
            why = "hit"
        elif not more:
            why = "left floor, empty" if not own else "left floor, mob left"
        elif not sh:
            why = "nothing in reach"
        elif near and near[0] <= 200:
            m = near[1]
            j = z.ix(min(te + 1.0, v["tb"]))
            d0, d1 = x - m[1], float(z.x[j]) - m[1]
            why = "over" if d0 * d1 < 0 and abs(d1) > 15 else "away" if abs(d1) - abs(d0) >= 30 else "toward" if abs(d1) - abs(d0) <= -30 else "other"
        else:
            why = "other"
        kj = bisect.bisect_right(z.ct, te) - 1
        out.append(dict(g=g, why=why, dur=g["t1"] - g["t0"], n=len(g["casts"]), hits=nh, near=near[0] if near else None, nkind=near[1][4] if near else None, reach=len(sh),
                        left=[m[4] for _, m in own], killed=z.d.casts[kj].get("kill") is not None if kj >= 0 else None))
    return out


def episodes(z, G0=150.0):
    T, x = z.T, z.x
    tch = sorted((e["t"], e["kind"]) for e in z.h.touch if e["kind"] in ("hit", "miss"))
    tch += [(h["t"], "hit") for h in z.h.hits if h["by"] != "number"]
    out = []
    for r, tr in z.tr.items():
        js = sorted(tr)
        dm = z.doomed.get(r, 1e9)
        busy = -1.0
        was = None
        for j in js:
            mx, my, fl, st, kind = tr[j]
            t = float(T[j])
            f = int(z.a.floor[j])
            if st not in Z.LIVE or t >= dm or f not in Z.RAISED or fl != f or z.a.pl[j] == z.cp.ROPE:
                was = None
                continue
            gap = max(0.0, abs(mx - x[j]) - HALF[kind])
            prev, was = was, gap
            if t < busy or gap >= G0 or prev is None or prev < G0:
                continue
            k = next((k for k in range(j - 20, j - 12) if k in tr), None)
            if k is None:
                continue
            dt = t - T[k]
            side = np.sign(mx - x[j])
            vm, vu = -(mx - tr[k][0]) / dt * side, (x[j] - x[k]) / dt * side
            if vm < 15 or abs(vu) > 40:
                continue
            e = dict(t=t, root=int(r), kind=kind, f=f, vm=float(vm), gap0=gap, x0=float(x[j]), side=float(side), end=None)
            mn = gap
            for i in range(j, min(z.a.n, j + 480)):
                ti = float(T[i])
                p = tr.get(i)
                if ti >= dm:
                    e.update(end="shot", te=ti, gap=mn_last)
                    break
                h = next((h for h in tch if ti - 0.02 <= h[0] < ti + 0.02), None)
                if p is None:
                    continue
                gi = max(0.0, abs(p[0] - x[i]) - HALF[kind])
                mn_last = gi
                mn = min(mn, gi)
                if h and gi <= 40 and abs(p[1] - z.y[i]) < 110:
                    e.update(end="touched", te=ti, gap=gi, hit=h[1] == "hit")
                    break
                if int(z.a.floor[i]) != f or z.a.pl[i] == z.cp.ROPE:
                    e.update(end="left", te=ti, gap=gi)
                    break
                if np.sign(p[0] - x[i]) != side and abs(p[0] - x[i]) > 5:
                    e.update(end="over", te=ti)
                elif (x[i] - e["x0"]) * -side >= 40:
                    e.update(end="stepped", te=ti)
                if e["end"]:
                    b = z.ix(ti - 0.25 if e["end"] == "stepped" else ti - 0.35)
                    pb = tr.get(b, p)
                    e["gap"] = max(0.0, abs(pb[0] - x[b]) - HALF[kind])
                    break
                b = tr.get(i - 30)
                if p[3] == "hit":
                    e["struck"] = ti
                if gi > 200 or (ti - e.get("struck", -9) > 1.2 and i > j + 30 and b is not None and (p[0] - b[0]) * side > 8):
                    e.update(end="turned", te=ti, gap=gi)
                    break
            else:
                e.update(end="timeout", te=float(T[min(z.a.n - 1, j + 479)]), gap=was)
            if e["end"] is None:
                e.update(end="lost", te=ti, gap=mn)
            e["dur"] = e["te"] - t
            e["min"] = mn
            e["casts"] = bisect.bisect_right(z.ct, e["te"]) - bisect.bisect_left(z.ct, t)
            e["at_it"] = sum(z.d.casts[c].get("tg") == r for c in range(bisect.bisect_left(z.ct, t), bisect.bisect_right(z.ct, e["te"])))
            e["lead"] = e["gap"] / max(15.0, e["vm"])
            # a touch in the 1.5 s after the answer, by anything
            e["after"] = any(e["te"] < a <= e["te"] + 1.5 for a, _ in tch)
            busy = e["te"]
            out.append(e)
    return sorted(out, key=lambda e: e["t"])


def main():
    out = {}
    for s in ("K3", "CF"):
        z = Z.load(s)
        E = ends(z)
        n = len(E)
        print(f"\n=== {s}: {n} stands")
        for nm, Q in (("all", E), ("the visit's first", [e for e in E if e["g"]["n"] == 0])):
            print(f"  {nm}: length s", q([e["dur"] for e in Q], 1), "mean", round(np.mean([e["dur"] for e in Q]), 2), np.round(Z.boot([e["dur"] for e in Q], [e["g"]["t0"] // 60 for e in Q]), 2),
                  "| casts", q([e["n"] for e in Q]), "mean", round(np.mean([e["n"] for e in Q]), 2), np.round(Z.boot([e["n"] for e in Q], [e["g"]["t0"] // 60 for e in Q]), 2))
        W = collections.Counter(e["why"] for e in E)
        for w, k in W.most_common():
            Q = [e for e in E if e["why"] == w]
            print(f"  {w:22}{pc(k, n):>14}  length", q([e["dur"] for e in Q], 1), "| nearest gap", q([e["near"] for e in Q]), "| the last cast killed", pc(sum(bool(e["killed"]) for e in Q), len(Q)))
        for kd in (29, 18):
            for w in ("away", "over", "toward"):
                Q = [e for e in E if e["nkind"] == kd and e["why"] == w]
                print(f"  {NAME[kd]:10}{w:8} gap at the choice", q([e["near"] for e in Q]))
        ml = [e for e in E if e["why"] == "left floor, mob left"]
        print("  left with mobs on the floor: kinds", collections.Counter(tuple(sorted(e["left"])) for e in ml).most_common(6), "gap", q([e["near"] for e in ml]))
        # hits a minute of stand, of moving on the floor
        a, T = z.a, z.T
        st = np.zeros(a.n, bool)
        vs = np.zeros(a.n, bool)
        for g in z.G:
            st[g["i"]:g["j"] + 1] = True
        for v in z.V:
            vs[v["ia"]:v["ib"] + 1] = True
        al = [(h["t"], h) for h in z.h.hits]
        tch = [e["t"] for e in z.h.touch if e["kind"] in ("hit", "miss")]
        r = {}
        for nm, M in (("in a stand", st), ("elsewhere on the floor", vs & ~st)):
            sec = float(a.dt[M & z.d.play].sum())
            nh = sum(bool(M[z.ix(t - 0.05)]) for t, _ in al)
            nt = sum(bool(M[z.ix(t - 0.05)]) for t in tch)
            # exposure: seconds with a surviving mob of the floor within 60 px of body
            near = 0.0
            for i in range(0, a.n, 6):
                if M[i] and z.d.play[i]:
                    near += 0.1 * any(abs(m[1] - z.x[i]) - HALF[m[4]] <= 60 for m in z.mobs(i, own=int(a.floor[i])))
            r[nm] = dict(s=sec, hits=nh, touches=nt, near=near)
            print(f"  {nm:24} {sec:5.0f} s  hits {nh} = {nh / sec * 60:.2f} a minute, touches {nt} = {nt / sec * 60:.2f}; a mob within 60 px {near / sec:.0%} of it, touches a near-minute {nt / near * 60:.1f}")
        # by the nearest mob's gap when the stand was taken
        tb = collections.defaultdict(list)
        for e in E:
            g = e["g"]
            own = [abs(m[1] - g["x"]) - HALF[m[4]] for m in z.mobs(g["i"], own=g["f"])]
            m = min(own, default=999)
            b = "<30" if m < 30 else "30-80" if m < 80 else "80-150" if m < 150 else "150+"
            tb[b].append((e["dur"], e["hits"], sum(g["t0"] <= t <= g["t1"] + .05 for t in tch)))
        print("  by the gap to the nearest mob when taken:", {b: f"n {len(v)} ({len(v) / n:.0%}), {sum(x[0] for x in v):.0f} s, hits {sum(x[1] for x in v)}, touches {sum(x[2] for x in v)} = {sum(x[2] for x in v) / sum(x[0] for x in v) * 60:.1f}/min"
                                                            for b, v in sorted(tb.items())})
        P = episodes(z)
        out[s] = dict(stands=[{k: v for k, v in e.items() if k != "g"} | dict(t0=e["g"]["t0"], t1=e["g"]["t1"], x=e["g"]["x"], f=e["g"]["f"]) for e in E], rates=r, episodes=P)
        for kd in (29, 18):
            Q = [e for e in P if e["kind"] == kd]
            m = len(Q)
            print(f"  {NAME[kd]} walks at him from 150 px: {m} times; its speed", q([e["vm"] for e in Q]))
            for w, k in collections.Counter(e["end"] for e in Q).most_common():
                V = [e for e in Q if e["end"] == w]
                print(f"     {w:9}{pc(k, m):>13}  gap at it", q([e["gap"] for e in V]), "| lead s", q([e["lead"] for e in V], 1), "| after s", q([e["dur"] for e in V], 1), "| casts at it", round(np.mean([e["at_it"] for e in V]), 1),
                      "of", round(np.mean([e["casts"] for e in V]), 1), "| touched within 1.5 s after", pc(sum(e["after"] for e in V), k))
    json.dump(out, open(Z.L.CAREFUL / "cf_spot_hold.json", "w", encoding="utf-8"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))


if __name__ == "__main__":
    main()
