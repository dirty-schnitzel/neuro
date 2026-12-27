"""THE LANDING on CF and K3, part B: every way down to a lower floor - what was at the landing, was it on the screen, what the user did before, and a rule.

    python tools/brain/cf_land_ways.py       -> careful/land_ways.json, land_ways.txt (prints)

WAY     mv_a2_lib's floor changes to a lower floor (joined floors), no rope: walk off, jump off, drop; `by rope` = down a rope and off it, apart. Landing time: seen,
        or the take-off + the game's own fall when it is hidden by the grass or a fight was counted in (cf_hits_eye's way).
GAP     nearest live body on the landing's floor less half a body to the landing x (feet within 40 px of its height): g0 at the take-off, g1 at the landing.
UNSEEN  the landing point under y 700 of the picture at the take-off (the game's bar starts there; the ground is not drawn into it). `shown` = s before the landing at
        which it came over y 700.
BEFORE  on the floor left, the last 4 s, or from the end of the last cast's swing if later: `linger` = that time; still = under 20 px/s; turns = changes of walking
        direction; stretch = px walked less the straight distance.
AIR     a walk key pressed or changed later than 0.10 s after the take-off and 0.10 s before the landing; pushed = our x at the landing less the straight line
        of the first 0.10 s (px).
THE RULE  "do not take off when a live body will be within d px of the landing at the landing time": foretold (walk: on at its speed, turning at the floor's ends) from
        the frame of the jump key (0.1 s before the take-off), or `stay`. Blocked = wait where we stand, asked 30 times a second, at most 10 s; the landing keeps its distance from us. Judged
        on the mobs' real tracks: contact = a body over the landing x from the landing - 0.10 s to + 0.30 s. `aside` = the nearest other take-off point of the same kind, by the
        landing x's this floor pair allows (their range over both captures), that was free at that moment.
"""
import collections
import json

import cf_rope_lib as R
import numpy as np

import cf_hits as CH

OUT = []


def pr(*a):
    print(*a)
    OUT.append(" ".join(str(x) for x in a))


def q(v, n=2):
    v = np.asarray([x for x in v if x is not None], float)
    return f"n {len(v)} p10/50/90/max " + " / ".join(f"{x:.{n}f}" for x in np.percentile(v, [10, 50, 90, 100])) if len(v) else "n 0"


def ways(w):
    a, T, cp = w.a, w.T, w.cp
    out = []
    ct = [(c["t"], c["t"] + c["sw"]) for c in w.d.casts]
    for x in a.X:
        i0, i1 = x["i0"], x["i1"]
        dy = float(w.y[i1] - w.y[i0])
        if dy <= 5 or x["kind"] == "other":
            continue
        t0, land = float(x["t0"]), float(x["t1"])
        if not x["ropes"] and (x["b"] == R.L.GROUND or x["s"] > 1.4):
            land = min(land, t0 + CH.flight_s(dy, x["kind"].startswith("jump")) + 0.05)
        j = cp.at(land)
        xl, yl = float(w.x[j]), float(w.y[i1])
        cam = cp.cam[i0]
        z = dict(t0=t0, land=land, i0=int(i0), j=int(j), a=int(x["a"]), b=int(x["b"]), kind=x["kind"], rope=bool(x["ropes"]), dy=round(dy), x0=float(w.x[i0]), xl=xl, yl=yl,
                 off=xl - float(w.x[i0]), scr=float(yl - cam[1]), fl=land - t0)
        z["unseen"] = bool(z["scr"] > 700)
        k = np.flatnonzero(yl - cp.cam[i0:j + 1, 1] <= 700)
        z["shown"] = round(float(land - T[i0 + k[0]]), 2) if len(k) else 0.0
        z["g0"], z["g1"] = w.gap(i0, xl, yl), w.gap(j, xl, yl)
        z["touched"], z["hit"] = w.touched(land - 0.4, land + 0.5)
        # before
        e = max([s1 for s0, s1 in ct if s0 < t0] + [t0 - 4.0])
        s = max(e, t0 - 4.0, T[0])
        p = i0
        while p > 0 and T[p] > s and a.floor[p - 1] in (x["a"], -1, 0):
            p -= 1
        z["linger"] = round(float(t0 - T[p]), 2)
        xx, tt = w.x[p:i0 + 1:6], T[p:i0 + 1:6]
        if len(xx) > 2:
            v = np.diff(xx) / np.maximum(np.diff(tt), 1e-3)
            st = np.abs(v) < 20
            z["still"] = round(float(np.diff(tt)[st].sum()), 2)
            sg = np.sign(v[~st])
            z["turns"] = int((np.diff(sg) != 0).sum())
            z["stretch"] = round(float(np.abs(np.diff(xx)).sum() - abs(xx[-1] - xx[0])))
        else:
            z.update(still=0.0, turns=0, stretch=0)
        ev = sorted((t, k, d) for k in ("left", "right") for p0, p1 in cp.pr.get(k, []) for t, d in ((p0, 1), (p1 or 1e9, 0)) if t0 + 0.10 < t < land - 0.10)
        z["air"] = [(round(float(t - t0), 2), k, d) for t, k, d in ev]
        i2 = cp.at(t0 + 0.10)
        if j - i2 > 6 and w.ok[i0:i2 + 7].all() and w.ok[j]:
            vx = (w.x[i2 + 6] - w.x[i0]) / (T[i2 + 6] - T[i0])
            z["pushed"] = round(float(xl - (w.x[i0] + vx * (land - t0))))
        else:
            z["pushed"] = None
        out.append(z)
    return out


def fore(w, i, x, y, s, how):
    return w.gap(i, x, y, s=s, how=how)


def contact(w, tl, x, y):
    a, b = w.cp.at(tl - 0.10), w.cp.at(tl + 0.30)
    return min(w.gap(i, x, y) for i in range(a, b + 1, 2))


def tab(nm, v):
    n = len(v)
    if n:
        pr(f"   {nm:44} n {n:3}  touched {sum(z['touched'] for z in v):3} ({sum(z['touched'] for z in v) / n:4.0%})  hit {sum(z['hit'] for z in v):3}")


def main():
    res = {}
    WS = {s: R.W(s) for s in ("CF", "K3")}
    D = {s: ways(w) for s, w in WS.items()}
    rng = {}
    for v in D.values():
        for z in v:
            if not z["rope"] and z["a"] == 43:
                k = (z["b"], z["kind"])
                lo, hi = rng.get(k, (1e9, -1e9))
                rng[k] = (min(lo, z["xl"]), max(hi, z["xl"]))
    pr("landing x's from floor 43 (both captures):", {str(k): (round(a), round(b)) for k, (a, b) in rng.items()})
    for s, w in WS.items():
        V = D[s]
        N = [z for z in V if not z["rope"]]
        pr(f"\n== {s}: ways down {len(V)} ({len(V) / w.play_h / 60:.2f} a play minute), by rope {len(V) - len(N)}; from-to", dict(collections.Counter(f"{z['a']}-{z['b']}{'r' if z['rope'] else ''}" for z in V).most_common()))
        tab("all, no rope", N)
        tab("by rope", [z for z in V if z["rope"]])
        tab("landing unseen at the take-off", [z for z in N if z["unseen"]])
        tab("landing in view", [z for z in N if not z["unseen"]])
        for f in (43, 47, 37, 50, 96):
            v = [z for z in N if z["a"] == f]
            if v:
                pr(f"     from {f}: unseen {sum(z['unseen'] for z in v)} of {len(v)}; the landing's y on the screen {q([z['scr'] for z in v], 0)}; came into view before the landing, s {q([z['shown'] for z in v])}; touched {sum(z['touched'] for z in v)}")
        M = [z for z in N if not z["unseen"]]
        tab("in view, g0 <= 15 (a body on the landing at the take-off)", [z for z in M if z["g0"] <= 15])
        tab("in view, g0 15..60", [z for z in M if 15 < z["g0"] <= 60])
        tab("in view, g0 > 60", [z for z in M if z["g0"] > 60])
        tab("in view, g1 <= 15 (at the landing)", [z for z in M if z["g1"] <= 15])
        tab("in view, on it at the take-off, off at the landing", [z for z in M if z["g0"] <= 15 < z["g1"]])
        tab("in view, off at the take-off, on it at the landing", [z for z in M if z["g1"] <= 15 < z["g0"]])
        for nm, v in (("in view, a body within 60 px 0.1 s before", [z for z in M if z["g0"] <= 60]), ("in view, free", [z for z in M if z["g0"] > 60]), ("unseen", [z for z in N if z["unseen"]]),
                      ("by rope", [z for z in V if z["rope"]])):
            pr(f"   BEFORE {nm:42} linger {q([z['linger'] for z in v])} | still {q([z['still'] for z in v])} | turned round {sum(z['turns'] > 0 for z in v)} | extra px {q([z['stretch'] for z in v], 0)}")
            pr(f"      AIR a walk key changed {sum(bool(z['air']) for z in v)} of {len(v)}, pushed px {q([abs(z['pushed']) for z in v if z['pushed'] is not None], 0)}")
        for z in M:
            pr(f"      {z['t0']:.1f} {z['a']}-{z['b']} {z['kind']:9} g0 {z['g0']:.0f} g1 {z['g1']:.0f} linger {z['linger']} still {z['still']} turns {z['turns']} air {z['air']} {'HIT' if z['hit'] else 'miss' if z['touched'] else ''}")
        # ---- the rule, on the ways whose landing is in view
        real = [contact(w, z["land"], z["xl"], z["yl"]) <= 0 for z in M]
        pr(f"   THE RULE, {len(M)} ways with the landing in view; real: contact {sum(real)}, touched {sum(z['touched'] for z in M)}, both {sum(r and z['touched'] for r, z in zip(real, M))}")
        for how in ("walk", "stay"):
            for d in (-10, 0, 10, 20, 30, 40):
                blk = tch = con = capd = 0
                wait, side, free = [], [], []
                for z in M:
                    i = w.cp.at(z["t0"] - 0.10)
                    h = z["fl"] + 0.10
                    t = float(w.T[i])
                    if fore(w, i, z["xl"], z["yl"], h, how) > d:
                        con += contact(w, z["land"], z["xl"], z["yl"]) <= 0
                        continue
                    blk += 1
                    tch += z["touched"]
                    lo, hi = rng.get((z["b"], z["kind"]), (z["xl"], z["xl"]))
                    c = [x for x in np.arange(lo, hi + 1, 5) if fore(w, i, x, z["yl"], h, how) > d]
                    side.append(min((abs(x - z["xl"]) for x in c), default=None))
                    k = i
                    while w.T[k] - t < 10 and fore(w, k, z["xl"], z["yl"], h, how) <= d:
                        k += 2
                    dt = float(w.T[k] - t)
                    capd += dt >= 9.9
                    wait.append(dt)
                    if not z["touched"]:
                        free.append(dt)
                    con += contact(w, z["land"] + dt, z["xl"], z["yl"]) <= 0
                pr(f"     {how} {d:3}: blocks {blk:3}, of the {sum(z['touched'] for z in M)} touched {tch:2}, clean ones {len(free):2}; contact after {con:2}; waits s {q(wait)}; clean {q(free)}; to 10 s {capd}; a free point aside in {sum(x is not None for x in side)} of {blk}, px {q(side, 0)}")
        res[s] = V
    (R.L.CAREFUL / "land_ways.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    (R.L.CAREFUL / "land_ways.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
