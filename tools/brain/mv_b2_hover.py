"""Movement plan, B2, question 5, a map of flyers: where they live. By eye (flyers_K2.png) a flyer leaves its point in a
straight line, settles in a flat band over a platform and flies left and right in it. Measured here:
  band      over a floor: x within its ends +- 20, height over its ground -80..+45 px (mv_a2_lib's joined floors)
  settled   2 s and more in one band; an arrival = the band entered (first settled moment; flights joined as in mv_b2_flyers)
  whose     is the band our own floor's? ours = the floor we stood on last, at the START of the flight and at the arrival;
            chance = our floor at times shifted round the recording (200 shifts)

    python tools/brain/mv_b2_hover.py K2       -> B2/hover.json, B2/hover_<cap>.png (where flyers older than 4 s are seen, by us being there or not)
"""
from collections import Counter, defaultdict

import numpy as np

import mv_b2_lib as L

NAMES = L.args(("K2",))
import mv_b_data as B  # noqa: E402
from mv_a2_lib import load  # noqa: E402

rng = np.random.default_rng(5)
for n in NAMES:
    d, a2 = B.load(n), load(n)
    T = d["T"]
    F = sorted({a2.rep.get(k, k) for k in a2.lines})
    us = np.array(a2.nd)                                   # our joined node, every frame (0 / none in the air)
    good = np.isin(us, F)
    ix = np.maximum.accumulate(np.where(good, np.arange(len(us)), 0))
    us = us[ix]
    pop = []                                               # (t, floor or 0, id, flight start)
    ev, stay_time, any_time = [], Counter(), 0
    for i, (f, x, y, s, st) in d["tr"].items():
        if i not in d["births"]:
            continue
        j = np.nonzero(s & (st != 1) & (f % 15 == 0))[0]
        if len(j) < 4:
            continue
        lab = np.zeros(len(j), int)
        best = np.full(len(j), 1e9)
        for q in F:
            lx, ly = a2.lines[q]
            h = y[j] - np.interp(x[j], lx, ly)
            ok = (x[j] >= lx[0] - 20) & (x[j] <= lx[-1] + 20) & (h > -80) & (h < 45) & (np.abs(h + 18) < best)
            lab[ok], best[ok] = q, np.abs(h + 18)[ok]
        t = T[f[j]]
        a = 0
        prev_end, prev = t[0], None
        for b in range(1, len(j) + 1):
            if b == len(j) or lab[b] != lab[a] or t[b] - t[b - 1] > 1:
                if lab[a] and t[b - 1] - t[a] >= 2:
                    stay_time[int(lab[a])] += t[b - 1] - t[a]
                    known = d["births"][i]["how"] == "faded in" or prev is not None
                    if known and prev != lab[a] and a > 0:
                        ev.append((float(prev_end), float(t[a]), int(lab[a]), prev, i))
                    prev, prev_end = int(lab[a]), t[b - 1]
                a = b
        any_time += t[-1] - t[0]
    idx = lambda t: np.searchsorted(T, t).clip(0, len(T) - 1)  # noqa: E731
    E0, E1, G = np.array([e[0] for e in ev]), np.array([e[1] for e in ev]), np.array([e[2] for e in ev])
    r = dict(mob_seconds=round(float(any_time)), settled_share=round(sum(stay_time.values()) / any_time, 3), arrivals=len(ev), flight_s=L.pc(E1 - E0),
             settled_seconds_by_floor={int(k): (round(v), [round(float(z)) for z in (a2.lines[k][0][0], a2.lines[k][0][-1], np.median(a2.lines[k][1]))]) for k, v in stay_time.most_common()})
    ut = Counter(us.tolist())
    r["our time by floor, %"] = {int(k): round(100 * v / len(us), 1) for k, v in ut.most_common(14)}
    for nm, t in (("at the flight's start", E0), ("at the arrival", E1), ("2 s before the flight", E0 - 2), ("2 s after the arrival", E1 + 2)):
        same = us[idx(t)] == G
        ch = [np.mean(us[idx((t + z) % T[-1])] == G) for z in rng.uniform(60, T[-1] - 60, 200)]
        r["the band is our floor " + nm] = dict(seen=round(float(same.mean()), 3), chance=round(float(np.mean(ch)), 3), chance_max=round(float(max(ch)), 3))
    r["from where"] = dict(first_after_the_spawn=sum(e[3] is None for e in ev), from_another_band=sum(e[3] is not None for e in ev))
    # which band does a new flyer take: by its point's floor; and is it the nearest band to the point?
    main = [k for k, v in stay_time.items() if v > 0.03 * sum(stay_time.values())]
    pt = {p["i"]: p for p in d["pts"]}
    tab, near = defaultdict(Counter), []
    for e in ev:
        b = d["births"][e[4]]
        if e[3] is None and b["point"] is not None:
            p = pt[b["point"]]
            tab[int(a2.rep.get(p["node"], p["node"]))][e[2]] += 1
            D = {k: np.hypot(max(a2.lines[k][0][0] - p["x"], 0, p["x"] - a2.lines[k][0][-1]), np.median(a2.lines[k][1]) - p["y"]) for k in main}
            near.append(sorted(D, key=D.get).index(e[2]) if e[2] in D else -1)
    r["points a floor"] = dict(Counter(int(a2.rep.get(p["node"], p["node"])) for p in d["pts"]))
    r["bands taken by the floor of the spawn point"] = {k: dict(v.most_common()) for k, v in tab.items()}
    r["the band taken is the nearest / 2nd / 3rd ... of the main ones to the point"] = dict(Counter(near).most_common())
    r["main bands"] = main
    r["events"] = [(round(a, 2), round(b, 2), c, e, i) for a, b, c, e, i in ev]
    print("==", n)
    for k, v in r.items():
        print("  ", k, str(v)[:900])
    L.save("hover", n, r)
    import cv2
    x0, x1, y0, y1 = -600, 1400, -820, 1420
    I_ = np.full(((y1 - y0) // 2, (x1 - x0) // 2, 3), 255, np.uint8)
    for i, (f, x, y, s, st) in d["tr"].items():
        if i in d["births"]:
            for k in np.nonzero(s & (st != 1) & (f % 30 == 0) & (T[f] - d["births"][i]["t"] > 4))[0]:
                cv2.circle(I_, (int(x[k] - x0) // 2, int(y[k] - y0) // 2), 2, (0, 0, 220), -1)
    for q in F:
        lx, ly = a2.lines[q]
        cv2.polylines(I_, [np.array([((a - x0) / 2, (b - y0) / 2) for a, b in zip(lx, ly)], np.int32)], False, (0, 0, 0), 2)
        cv2.putText(I_, str(q), (int(lx[0] - x0) // 2 - 30, int(ly[0] - y0) // 2), 0, .5, (0, 0, 0), 1)
    cv2.imwrite(str(L.OUT2 / f"hover_{n}.png"), I_)
