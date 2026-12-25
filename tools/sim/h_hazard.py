"""Letter h: WHAT MAKES A FOLLOWING MOB TURN after it has passed us: the hazard of turning by the distance and by the time since passing.
python tools/sim/h_hazard.py  (one floor; mobs walking away from us after a pass; our tag's x against the mob's feet x)"""
import collections
import numpy as np
from h_lib import idle
from h_segs import NAMES, allsegs
from h_turns import overs, way

if __name__ == "__main__":
    idle()
    S = allsegs()
    HD, HT, H2 = (collections.defaultdict(lambda: [0.0, 0]) for _ in range(3))
    dxs, fr = collections.defaultdict(list), []
    first = collections.defaultdict(list)
    for s in S:
        w, side = way(s), np.sign(s.mx - s.x)
        for lag, px, ev, still, i, dx in overs(s):
            j = i
            while j < len(w) and s.same[j] and side[j] == side[i] and w[j] != side[i]:
                d, t = abs(s.mx[j] - s.x[j]), s.tau[j] - s.tau[i]
                a, b = min(int(d // 40) * 40, 240), min(int(t / .4) * .4, 2.4)
                HD[a][0] += 1 / 60
                HT[round(b, 1)][0] += 1 / 60
                H2[(d >= 80, round(b, 1))][0] += 1 / 60
                j += 1
            if ev:
                HD[a][1] += 1
                HT[round(b, 1)][1] += 1
                H2[(d >= 80, round(b, 1))][1] += 1
                dxs[NAMES[s.kind][0]].append(dx)
        # wrong way from the hit pose's end
        if s.same[0] and w[0] == -side[0] and abs(s.mx[0] - s.x[0]) > 5:
            j = 0
            while j < len(w) and s.same[j] and side[j] == side[0] and w[j] != side[0]:
                j += 1
            ev = j < len(w) and s.same[j] and side[j] == side[0]
            first[NAMES[s.kind][0]].append((round(s.tau[min(j, len(w) - 1)], 2), ev))
    print("by |dx| px: seconds, turns, a second", {k: (round(v[0], 1), v[1], round(v[1] / v[0], 2)) for k, v in sorted(HD.items())})
    print("by s since passing", {k: (round(v[0], 1), v[1], round(v[1] / v[0], 2)) for k, v in sorted(HT.items())})
    print("both", {k: (round(v[0], 1), v[1], round(v[1] / v[0], 2)) for k, v in sorted(H2.items())})
    for k, v in dxs.items():
        print("|dx| at the turn", k, len(v), np.round(np.sort(v)).astype(int).tolist())
    from h_turns import km, quant
    for k, v in first.items():
        K = km([z[0] for z in v], [z[1] for z in v])
        print("begins the wrong way:", k, "n", len(v), "turned", sum(z[1] for z in v), "s at 10/25/50/75/90 %", [quant(K, q) for q in (.1, .25, .5, .75, .9)])
    n = sum(1 for s in S if s.same[0] and abs(s.mx[0] - s.x[0]) > 5)
    print("begins the wrong way in", sum(len(v) for v in first.values()), "of", n)
