"""Letter h: HOW A FOLLOWING MOB MOVES on our floor, cut into LEGS. python tools/sim/h_turns.py
A LEG = an unbroken walk one way or stand, of the mob's 0.25 s speed: walking |v| > 0.35 of its kind's speed; pieces under 0.15 s are joined to the piece before.
overshoot: from the moment the mob's x passes ours (or ours passes it) while it walks, both on one floor, until it walks towards us again;
  censored where the segment ends, a floor is left or we cross back before.
first: from the end of the hit pose to the first walking towards us (we over 30 px off).
"""
import collections, json, sys
import numpy as np
from h_lib import OUT, idle, load
from h_segs import MAIN, NAMES, allsegs, make


def legs(s, lo=0.35, mn=0.15):
    """[(i0, i1, way)] way -1 / 0 / +1"""
    w = np.where(np.abs(s.v) > lo * s.vw, np.sign(s.v), 0).astype(int)
    e = np.flatnonzero(np.diff(w)) + 1
    L = [[a, b, w[a]] for a, b in zip(np.r_[0, e], np.r_[e, len(w)])]
    out = []
    for a, b, k in L:
        if out and (s.tau[min(b, len(w) - 1)] - s.tau[a] < mn or out[-1][2] == k):
            out[-1][1] = b
        else:
            out.append([a, b, k])
    return out


def way(s):
    w = np.zeros(len(s.tau), int)
    for a, b, k in legs(s):
        w[a:b] = k
    return w


def overs(s):
    """[(lag s, px, event?, who, i)]"""
    w, out = way(s), []
    side = np.sign(s.mx - s.x)
    side[side == 0] = 1
    for i in np.flatnonzero(np.diff(side)) + 1:
        if not s.same[i] or w[i] == 0 or w[i] == side[i]:
            continue
        j = i
        while j < len(w) and s.same[j] and side[j] == side[i] and w[j] != side[i]:
            j += 1
        ev = j < len(w) and s.same[j] and side[j] == side[i]
        j = min(j, len(w) - 1)
        still = bool((w[i:j] == 0).any())
        out.append((s.tau[j] - s.tau[i], abs(s.x[j] - s.x[i]), ev, still, i, abs(s.x[j] - s.mx[j])))
    return out


def km(t, e):
    """[(time, S, at risk)] at the events"""
    t, e = np.asarray(t, float), np.asarray(e, bool)
    S, out = 1.0, []
    for u in np.unique(t[e]):
        r = (t >= u - 1e-9).sum()
        S *= 1 - ((t == u) & e).sum() / r
        out.append((round(float(u), 3), round(float(S), 4), int(r)))
    return out


def quant(k, q):
    return next((u for u, S, r in k if S <= 1 - q), None)


if __name__ == "__main__":
    idle()
    S = allsegs()
    by = collections.defaultdict(list)
    fl = collections.defaultdict(list)
    for s in S:
        for o in overs(s):
            by[NAMES[s.kind][0]].append(o)
            by["ALL"].append(o)
        if abs(s.mx[0] - s.x[0]) > 30 and s.same[0]:
            w = way(s)
            side = np.sign(s.mx - s.x)
            j = 0
            while j < len(w) and s.same[j] and side[j] == side[0] and w[j] != side[0]:
                j += 1
            fl[NAMES[s.kind][0]].append((s.tau[min(j, len(w) - 1)], j < len(w) and s.same[j] and side[j] == side[0]))
            fl["ALL"].append(fl[NAMES[s.kind][0]][-1])
    print("OVERSHOOT: from passing us to walking back at us, s (KM quantiles), px at the events, speed")
    for k, v in sorted(by.items(), key=lambda z: -len(z[1])):
        K = km([o[0] for o in v], [o[2] for o in v])
        px = [o[1] for o in v if o[2]]
        print(f"{k:16s} n {len(v)} events {sum(o[2] for o in v)} still in {sum(o[3] for o in v if o[2])}", "s p10-50-90-97", [quant(K, q) for q in (.1, .25, .5, .75, .9, .97)],
              "px", np.round(np.percentile(px, [10, 50, 90, 100])) if px else None)
    print("FIRST walk towards us after the hit pose")
    for k, v in sorted(fl.items(), key=lambda z: -len(z[1])):
        K = km([o[0] for o in v], [o[1] for o in v])
        print(f"{k:16s} n {len(v)} events {sum(o[1] for o in v)}", [quant(K, q) for q in (.1, .25, .5, .75, .9, .95, .97, .99)], "S(0.05)", next((z[1] for z in reversed(K) if z[0] <= .05), 1))
