"""THE ROPE on CF and K3, part A1 / A3: every climb toward a floor - the mobs near its exit, where the user stopped, for how long, what ended it.

    python tools/brain/cf_rope_climbs.py        -> careful/rope_climbs.json, rope_climbs.txt (prints)

CLIMB   cf_rope_lib's. A second one on the same rope within 3 s of a leap off it is its own climb.
STOP    our height changes by under 40 px/s for 0.15 s or more, our feet 40 px or more under the top (nearer the floor a hang is the exit's
        own). The climb's WAIT = its stops' sum; `held` = a wait of 0.25 s or more. over 10 s = a rest, counted apart.
GAP     from the rope's x to the nearest edge of the nearest live mob's body on the exit's floor (feet within 40 px of its height): the mob's x less
        half its body (Ligator 43, Jr. Necki 14); under 0 = the body lies over the rope. `mob near` = a gap of 60 px or less at some moment of the climb
        up to the end of its last stop, or up to 0.75 s before the end when there is no stop.
"""
import collections
import json

import cf_rope_lib as R
import numpy as np

OUT = []


def pr(*a):
    print(*a)
    OUT.append(" ".join(str(x) for x in a))


def q(v, n=2):
    v = np.asarray([x for x in v if x is not None], float)
    return f"n {len(v)} p10/50/90/max " + " / ".join(f"{x:.{n}f}" for x in np.percentile(v, [10, 50, 90, 100])) if len(v) else "n 0"


def stops(w, c):
    """[(i of start, i of end, px under the top)] of the climb"""
    i0, i1, k = c["i0"], c["i1"], 5
    y, t = w.y[i0:i1], w.T[i0:i1]
    if len(y) <= 2 * k + 1:
        return []
    v = np.zeros(len(y))
    v[k:-k] = -(y[2 * k:] - y[:-2 * k]) / (t[2 * k:] - t[:-2 * k])
    v[:k], v[-k:] = v[k], v[-k - 1]
    e = np.flatnonzero(np.diff(np.r_[0, (np.abs(v) < 40).astype(int), 0]))
    out = [[int(i0 + a), int(i0 + b - 1), float(np.median(y[a:b]) - c["top"])] for a, b in zip(e[::2], e[1::2]) if t[b - 1] - t[a] >= 0.15]
    return [z for z in out if z[2] >= 40]


def first_act(w, t):
    """the first play key pressed or down after the exit"""
    pr_ = w.cp.pr
    down = [k for k in ("left", "right") if w.cp.held(t, k)]
    ev = sorted((a, k) for k in ("left", "right", "shift", "space", "c", "down", "up") for a, _ in pr_.get(k, []) if t - 0.05 <= a <= t + 1.5)
    nm = {"shift": "jump", "space": "shoot", "c": "shoot", "left": "walk", "right": "walk", "down": "down", "up": "up"}
    if down:
        return "walk", 0.0
    return (nm[ev[0][1]], round(ev[0][0] - t, 2)) if ev else ("none", None)


def one(w, c):
    T, x, top = w.T, c["rx"], c["top"]
    S = stops(w, c)
    wait = float(sum(T[b] - T[a] for a, b, _ in S))
    z = dict(c, s=w.s, stops=[(round(float(T[a]), 2), round(float(T[b] - T[a]), 2), round(u)) for a, b, u in S], wait=round(wait, 2),
             held=wait >= 0.25, rest=wait > 10)
    e = S[-1][1] if S else max(c["i0"], w.cp.at(c["t1"] - 0.75))
    g = [(w.near(i, x, top) or [(999.0, None, None, None)])[0] for i in range(c["i0"], e + 1, 3)]
    gm = min(g, key=lambda v: v[0])
    z["gmin"] = round(gm[0], 1)
    z["near"] = gm[0] <= 60
    z["gend"] = round(w.gap(max(c["i0"], c["i1"] - 1), x, top), 1)
    z["touched"], z["hit"] = w.touched(c["t0"], c["t1"] + 1.0)
    z["act"] = first_act(w, c["t1"]) if c["end"] == "top" else None
    if S:
        a, b, u = S[0]
        n0 = (w.near(a, x, top) or [(999.0, None, None, None)])[0]
        n1 = (w.near(b, x, top) or [(999.0, None, None, None)])[0]
        z.update(g_stop=round(n0[0], 1), g_go=round((w.near(S[-1][1], x, top) or [(999.0,)])[0][0], 1), u_stop=round(S[-1][2]), u_first=round(u))
        if n0[1] is not None:
            m = w.mobs[n0[1]]
            v = w.v(n0[1], n0[3])
            z.update(kind=m.kind, v_stop=round(v), toward=bool(v * (x - n0[2]) > 0 and abs(v) > 15), over=n0[0] <= 0, mob=n0[1],
                     side=round(n0[2] - x))
            # seen on the floor how long before the stop: the first moment its gap was under 60
            k = np.flatnonzero((m.t <= T[a]) & (np.abs(m.x - x) - R.HALF[m.kind] <= 60) & (np.abs(m.y - top) < 40))
            z["known"] = round(float(T[a] - m.t[k[0]]), 2) if len(k) else None
        last = (w.near(S[-1][1], x, top) or [(999.0, None, None, None)])[0]
        if last[1] is not None:
            m = w.mobs[last[1]]
            v = w.v(last[1], last[3])
            z.update(v_go=round(v), away=bool(v * (last[2] - x) > 0 and abs(v) > 15), side_go=round(last[2] - x), kind_go=m.kind)
    return z


def main():
    res = {}
    for s in ("CF", "K3"):
        w = R.W(s)
        Z = [one(w, c) for c in w.climbs]
        res[s] = Z
        A = [z for z in Z if not z["rest"]]
        pr(f"\n== {s}: {len(Z)} climbs ({len(Z) / w.play_h / 60:.2f} a play minute), rests over 10 s {sum(z['rest'] for z in Z)}; ends", dict(collections.Counter(z["end"] for z in A)))
        for nm, v in (("mob near", [z for z in A if z["near"]]), ("none near", [z for z in A if not z["near"]])):
            H, N = [z for z in v if z["held"]], [z for z in v if not z["held"]]
            pr(f" {nm:10} n {len(v)}: held {len(H)} (touched {sum(z['touched'] for z in H)}, hit {sum(z['hit'] for z in H)}), straight {len(N)} (touched {sum(z['touched'] for z in N)}, hit {sum(z['hit'] for z in N)})")
            pr("     wait, s:", q([z["wait"] for z in H]), "| ends held", dict(collections.Counter(z["end"] for z in H)), "straight", dict(collections.Counter(z["end"] for z in N)))
        for lo, hi in ((-99, 0), (0, 15), (15, 40), (40, 80), (80, 150), (150, 998), (998, 1e4)):
            v = [z for z in A if lo < z["gmin"] <= hi or (lo == -99 and z["gmin"] == -99)]
            pr(f"   nearest gap {lo:4}..{hi:<6} n {len(v):3} held {sum(z['held'] for z in v):3}  touched {sum(z['touched'] for z in v):3}  leapt off {sum(z['end'] == 'leap' for z in v)}")
        H = [z for z in A if z["held"]]
        pr(" stops: number a held climb", q([len(z["stops"]) for z in H], 0), "| each", q([t[1] for z in H for t in z["stops"]]))
        pr("  px under the top, first stop", q([z["u_first"] for z in H], 0), "| last stop", q([z["u_stop"] for z in H], 0))
        pr("  gap at the first stop", q([z["g_stop"] for z in H if z["g_stop"] < 900], 0), " at the go", q([z["g_go"] for z in H if z["g_go"] < 900], 0), "nobody on the floor at the go", sum(z["g_go"] > 900 for z in H))
        pr("  mob known at the exit before the stop, s", q([z.get("known") for z in H]))
        pr("  at the go: nearest walks away", sum(bool(z.get("away")) for z in H), "toward or stands", sum(z.get("away") is False for z in H), "kinds", dict(collections.Counter(z.get("kind") for z in H)))
        pr("  first act on the floor: held", dict(collections.Counter(z["act"][0] for z in H if z["act"])), "straight", dict(collections.Counter(z["act"][0] for z in A if z["act"] and not z["held"])),
           "| after s", q([z["act"][1] for z in A if z["act"]]))
        tu = [(round(t, 2), z["end"], round(float(w.y[w.cp.at(t)] - z["top"])), round(t - z["t1"], 2)) for z in A for t, k in w.tch if z["t0"] <= t <= z["t1"] + 1.0]
        pr("  touches: (t, end, px under the top, s from the exit)", tu)
        pr("  held, one by one: t, rope, end, wait, stops, gap min/stop/go, side at go, v go, touched")
        for z in H:
            pr("   ", round(z["t0"], 1), z["r"], z["end"], z["wait"], [t[1:] for t in z["stops"]], z["gmin"], z["g_stop"], z["g_go"], z.get("side_go"), z.get("v_go"),
               "HIT" if z["hit"] else "miss" if z["touched"] else "")
        # by blocks
        pr("  by 5 minutes, near: held / all", [f"{sum(z['held'] for z in b)}/{len(b)}" for b in ([z for z in A if z["near"] and k * 300 <= z["t0"] < (k + 1) * 300] for k in range(6))])
    (R.L.CAREFUL / "rope_climbs.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    (R.L.CAREFUL / "rope_climbs.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
