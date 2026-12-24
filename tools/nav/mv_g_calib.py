"""Movement plan, measurement G, part 1: what the forward model needs and the facts do not hold, measured on REF's FIRST
HALF and on JJ2: the sideways speed at a take-off, air control, the fall-speed cap, the drop's first speed, a leap off
a rope, the slide after a landing, a buff cast's pin, the floor offset of our feet, whether a held jump key jumps again.

    python tools/nav/mv_g_calib.py [REF|JJ2|M1|M2|M3] [first|second|all]     -> prints; JSON in <out>/G/calib_<cap>.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "brain"))
from amend_move_lib import C, qs  # noqa: E402
from capload import Cap  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\G")


def fitv(t, x, deg=1):
    ok = np.isfinite(x)
    if ok.sum() < deg + 3:
        return None
    return np.polyfit(t[ok] - t[0], x[ok], deg)


def main():
    s = sys.argv[1] if len(sys.argv) > 1 else "REF"
    part = sys.argv[2] if len(sys.argv) > 2 else "first"
    c = C(s)
    cap = Cap(c.m["cap"])
    g = cap.g
    T, me, pl, nd = c.T, c.me, c.place, c.node
    mid = (c.t0 + c.t1) / 2
    lo, hi = {"first": (c.t0, mid), "second": (mid, c.t1), "all": (c.t0, c.t1)}[part]
    inp = lambda t: lo <= t < hi  # noqa: E731
    out = {}

    def rep(name, v):
        out[name] = [round(float(x), 3) for x in v if x is not None]
        print(f"  {name:46s} {qs(__import__('amend_move_lib').q(v, 2))}")

    print(f"== {s} {part}  haste casts {len(c.buff['haste'])}")
    st = (pl == c.STAND) & (T >= lo) & (T < hi)
    ii = np.nonzero(st)[0][::7]
    off = me[ii, 1] - g.surface_y(nd[ii], me[ii, 0])
    rep("feet y - floor, standing", off)
    J = [j for j in c.jumps() if inp(j["t"])]
    from collections import Counter
    print("  jumps", Counter(j["kind"] for j in J))
    fit = [j for j in J if j.get("fit")]
    lag = float(np.median([j["to_fit"] for j in fit]))
    rep("take-off lag (fit)", [j["to_fit"] for j in fit])
    rep("g fit", [j["g"] for j in fit])
    # the speed before the take-off: a line over the 5 frames before it
    rows = []
    for j in fit:
        if "vx" not in j:
            continue
        k = j["ik"]
        a = fitv(T[k - 5:k], me[k - 5:k, 0])
        if a is None:
            continue
        w = 162.5 if c.up("haste", j["t"]) else 150.0
        d = (1 if j["walk"] == "right" else -1 if j["walk"] == "left" else 0)
        rows.append((a[0] / w, d, j["vx"] / w, j))
    for name, f in (("still, no key", lambda v, d: d == 0 and abs(v) < .1),
                    ("moving, no key", lambda v, d: d == 0 and abs(v) > .4),
                    ("still, key", lambda v, d: d and abs(v) < .1),
                    ("slow with key", lambda v, d: d and .1 <= v * d < .8),
                    ("full with key", lambda v, d: d and v * d >= .8),
                    ("against key", lambda v, d: d and v * d < -.1)):
        sel = [r for r in rows if f(r[0], r[1])]
        rep(f"take-off vx / walk: {name}", [r[2] * (r[1] or (1 if r[0] >= 0 else -1)) for r in sel])
    # air control: a direction key pressed after the take-off, in the air >= 0.35 s before landing: speed after - before
    dv_same, dv_opp, dv_zero = [], [], []
    for v0, d0, vx, j in rows:
        for k, dk in (("left", -1), ("right", 1)):
            for a, b in c.pr.get(k, []):
                ta = a + lag
                if j["takeoff"] + 0.08 < ta < j["landing"] - 0.25:
                    i0, i1, i2 = c.at(j["takeoff"]), c.at(ta), c.at(min(j["landing"], b + lag)) - 1
                    if i2 - i1 < 9 or i1 - i0 < 5:
                        continue
                    p, q = fitv(T[i0 + 1:i1], me[i0 + 1:i1, 0]), fitv(T[i1:i2], me[i1:i2, 0])
                    if p is None or q is None:
                        continue
                    dv = (q[0] - p[0]) * dk
                    (dv_zero if abs(p[0]) < 20 else dv_same if p[0] * dk > 0 else dv_opp).append(dv)
    rep("air control dv: from still", dv_zero)
    rep("air control dv: against the flight", dv_opp)
    rep("air control dv: along it", dv_same)
    # long falls: the speed over the last 5 air frames, falls whose last speed is reached
    vend, rope_off = [], []
    drops, leaps, edges, landv, landafter = [], [], [], [], []
    i = 1
    n = c.n
    while i < n - 1:
        if pl[i] == c.AIR and pl[i - 1] in (c.STAND, c.ROPE) and inp(T[i]):
            a = i
            while i < n and pl[i] == c.AIR:
                i += 1
            b = i                                  # first non-air frame
            if b - a < 9 or b >= n or not np.isfinite(me[a - 1:b, 1]).all():
                continue
            t, x, y = T[a - 1:b], me[a - 1:b, 0], me[a - 1:b, 1]
            va = fitv(t[-6:], y[-6:])
            fall = y[-1] - y.min()
            if fall > 160:
                vend.append(va[0])
            # first speeds: a parabola on the first 12 frames
            p = fitv(t[1:13], y[1:13], 2)
            q = fitv(t[1:13], x[1:13])
            sh = any(T[a] - lag - 0.06 < d < T[a] - lag + 0.03 for d, _ in c.pr.get("shift", []))
            dn = c.held(T[a] - lag - 0.02, "down")
            if pl[a - 1] == c.STAND and sh and dn and y[:8].max() - y[0] > 5:
                drops.append((p[1], q[0], y.min() - y[0]))
            elif pl[a - 1] == c.ROPE and sh:
                leaps.append((p[1], q[0], y.min() - y[0]))
            elif pl[a - 1] == c.STAND and not sh:
                edges.append((p[1], q[0]))
            # the landing: speed before / just after with no walk key
            if pl[b] == c.STAND and b + 8 < n and not (c.heldarr["left"] | c.heldarr["right"])[b - 8:b + 8].any():
                q0, q1 = fitv(t[-8:], x[-8:]), None
                k = b
                x1 = me[min(n - 1, b + 18), 0]
                if q0 is not None and np.isfinite(x1) and abs(q0[0]) > 100:
                    landv.append((x1 - me[b, 0]) * np.sign(q0[0]))
        else:
            i += 1
    rep("fall > 160 px: last speed", vend)
    rep("drop: first vy", [d[0] for d in drops])
    rep("drop: highest rise px (neg = up)", [d[2] for d in drops])
    rep("drop: |vx|", [abs(d[1]) for d in drops])
    rep("rope leap: first vy", [d[0] for d in leaps])
    rep("rope leap: rise px", [d[2] for d in leaps])
    rep("rope leap: |vx|", [abs(d[1]) for d in leaps])
    rep("walked off / thrown: first vy", [d[0] for d in edges])
    rep("walked off / thrown: |vx|", [abs(d[1]) for d in edges])
    rep("landing slide px in 0.3 s, no key, > 100 px/s", landv)
    seg = c.climb_segments()
    for k in ("up", "down"):
        for h in (True, False):
            rep(f"climb {k} haste={h}", [abs(z["v"]) for z in seg[k] if inp(z["t"]) and c.up("haste", z["t"]) == h])
    # a held jump key: landing while shift held longer than the hop, no other press: does it jump again?
    again = []
    for j in J:
        if j.get("kind") == "jump" and j.get("to") == c.STAND and j["u"] > j["landing"] + 0.10 - lag:
            k = j["il"]
            again.append(bool((pl[k:k + 10] == c.AIR).any()))
    print("  held jump through a landing:", len(again), "jumped again", sum(again))
    # buffs: a walk key down through the cast: how long do we stand still?
    pins = []
    for name in ("haste", "booster"):
        for t in c.buff[name]:
            if not inp(t):
                continue
            i0 = c.at(t + lag)
            if pl[i0] != c.STAND:
                continue
            x = me[i0:i0 + 90, 0]
            k = next((k for k in range(12, 89) if np.isfinite(x[k]) and np.isfinite(x[k - 3]) and abs(x[k] - x[k - 3]) >= 4), None)
            y = pl[i0:i0 + 90]
            ka = next((k for k in range(3, 89) if y[k] == c.AIR), None)
            if k or ka:
                pins.append(min(v for v in (k, ka) if v) / 60)
    rep("after a buff cast standing: s to motion", pins)
    if s != "JJ2":
        print("  pins", sorted(np.round(pins, 2))[:20])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"calib_{s}_{part}.json").write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main()
