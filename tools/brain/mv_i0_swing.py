"""Movement plan, item 0, question 4: the attack speed without held casts, and a check of the kills' deaths.

  pin        a cast on the ground (MP fall) with one walk key down from the cast's key to +0.95 s and no jump: how long the feet
             stand still (the longest run of unchanged x, +-1 px, that begins within 0.35 s of the key): the swing
  refused    an attack press D s after the last cast's key (Claw Booster running): the share that casts, by D
  deaths     EXP steps with a mob beginning to die -0.2 .. +0.9 s around them; by chance = the same with the steps moved

    python tools/brain/mv_i0_swing.py        -> I0/swing.json, prints
"""
import bisect
import json

import numpy as np

import mv_i0_card as I

I.register("K1", "K2", align=False)
from amend_move_lib import C, q  # noqa: E402
from mv_a_lib import A  # noqa: E402

out = {}
for s in ("REF", "K1", "K2"):
    c, a = C(s), A(s)
    r = out[s] = {}
    T, x, pl = c.T, c.me[:, 0], c.place
    pc = c.press_casts()
    jumps = [d for d, _ in c.pr["shift"]]
    pin = {True: [], False: []}
    for p in pc:
        if p["fall"] is None:
            continue
        d = p["d"]
        if bisect.bisect_left(jumps, d - 0.7) != bisect.bisect_left(jumps, d + 1.0):
            continue
        if not any(b0 <= d and b1 >= d + 0.95 for k in ("left", "right") for b0, b1 in c.pr[k]):
            continue
        i, j = c.at(d), c.at(d + 1.3)
        if not (pl[i:j] == c.STAND).all() or np.isnan(x[i:j]).any():
            continue
        best = 0, 0
        k = i
        while k < j:
            e = k
            while e + 1 < j and abs(x[e + 1] - x[k]) <= 1:
                e += 1
            if T[k] - d < 0.45 and e - k > best[1] - best[0]:
                best = k, e
            k = e + 1
        if T[best[1]] - T[best[0]] > 0.2:
            pin[c.up("booster", d - 0.05)].append(T[best[1]] - T[best[0]])
    r["pin, booster"], r["pin, none"] = q(pin[True]), q(pin[False])
    cast = [p["d"] for p in pc if p["fall"] is not None]
    tab = {}
    for p in pc:
        k = bisect.bisect_left(cast, p["d"]) - 1
        if k < 0 or not c.up("booster", p["d"] - .05) or pl[c.at(p["d"])] == c.ROPE:
            continue
        D = p["d"] - cast[k]
        if D < 1.0:
            b = round(np.floor(D / 0.05) * 0.05, 2)
            t = tab.setdefault(b, [0, 0])
            t[0] += 1
            t[1] += p["fall"] is not None
    r["refused by delay (n, cast)"] = {str(k): v for k, v in sorted(tab.items())}
    ft = [t for t, _ in a.first_dying]
    st = [k["t"] for k in a.kills]
    f = lambda o: round(float(np.mean([bisect.bisect_left(ft, t + o - .2) != bisect.bisect_right(ft, t + o + .9) for t in st])), 3)  # noqa: E731
    r["deaths"] = dict(n=len(st), at=f(0), moved={o: f(o) for o in (-7, -5, 5, 7)}, victim_live_at_the_cast=round(float(np.mean([k["vic"] is not None for k in a.kills])), 3))
    lag = [min((t - k for t in ft[bisect.bisect_left(ft, k - .2):bisect.bisect_right(ft, k + .9)]), key=lambda v: abs(v - .3), default=None) for k in st]
    r["EXP step -> the die pose"] = q(lag)
    ct = [a.casts[k["cast"]]["t"] for k in a.kills if k["cast"] is not None]
    r["cast key -> EXP step"] = q([k["t"] - a.casts[k["cast"]]["t"] for k in a.kills if k["cast"] is not None])
    r["cast key -> die pose"] = q([k["t"] + l - a.casts[k["cast"]]["t"] for k, l in zip(a.kills, lag) if l is not None and k["cast"] is not None])
out = json.loads(json.dumps(out, default=float))
(I.OUT / "swing.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
for k in out["REF"]:
    print("--", k)
    for s in out:
        print("   ", s, out[s][k])
