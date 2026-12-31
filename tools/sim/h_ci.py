"""Letter h: intervals and what the numbers rest on. python tools/sim/h_ci.py (bootstrap over mobs, 1000 draws)"""
import collections
import numpy as np
from h_lib import idle
from h_segs import NAMES, allsegs
from h_follow import giveup, table
from h_off2 import off, end_of, periods
from h_turns import km, overs, quant, way

if __name__ == "__main__":
    idle()
    S = allsegs()
    rng = np.random.default_rng(3)
    G = {"Perion": ("JJ2", "J3", "J4"), "AT4": ("K4", "K5", "K6", "M1", "M2"), "K3": ("K3",), "N5": ("N5",), "SP": ("SP",)}
    print("on one floor: seconds watched, segments still watched and following at 2 / 4 / 8 / 15 s, gave up (2.5 s / 4 s in one go), the largest |dx| while it came at us after 2 s")
    for g, c in G.items():
        L = [s for s in S if s.cap in c]
        a, b = table(L, 2.5), table(L, 4.0)
        far = max((abs(s.mx[i] - s.x[i]) for s in L for w in [way(s)] for i in range(0, len(w), 6) if s.same[i] and s.tau[i] > 2 and w[i] == np.sign(s.mx[i] - s.x[i])), default=0)
        print("  ", g, a["seconds"], [a["S"][z][1] for z in (2, 4, 8, 15)], a["events"], b["events"], round(far))
    R = off(S)
    ids = sorted({(r["s"].cap, r["s"].id) for r in R})
    by = collections.defaultdict(list)
    for r in R:
        by[r["s"].cap, r["s"].id].append((r["left"], r["ev"]))
    B = {q: [] for q in ("S2", "S4", "S6", "S8", "med")}
    for _ in range(1000):
        L = [z for i in rng.integers(0, len(ids), len(ids)) for z in by[ids[i]]]
        K = km([z[0] for z in L], [z[1] for z in L])
        for z in (2, 4, 6, 8):
            B[f"S{z}"].append(next((S_ for u, S_, _ in reversed(K) if u <= z), 1.0))
        B["med"].append(quant(K, .5) or 99)
    print("off its floor, still following (95 %):", {k: np.round(np.percentile(v, [2.5, 50, 97.5]), 2).tolist() for k, v in B.items()}, "mobs", len(ids))
    print("gave up at:", sorted((round(r["left"], 1), round(r["hit"], 1), r["s"].cap, NAMES[r["s"].kind][0], r["s"].id, round(r["dy"])) for r in R if r["ev"]))
    print("still following at the end of the watching, the longest:", sorted(((round(r["left"], 1), r["s"].cap, NAMES[r["s"].kind][0], r["s"].id, round(r["dy"])) for r in R if not r["ev"]), reverse=True)[:12])
    O = [(o[0], o[2]) for s in S for o in overs(s)]
    q = []
    for _ in range(1000):
        L = [O[i] for i in rng.integers(0, len(O), len(O))]
        K = km([z[0] for z in L], [z[1] for z in L])
        q.append([quant(K, .25) or 9, quant(K, .5) or 9])
    print("turns back after passing, s: 25 % / 50 %, 95 %:", np.percentile(q, [2.5, 97.5], axis=0).round(2).tolist())
    # passing us: does it stop on us?
    n = st = 0
    for s in S:
        w = way(s)
        side = np.sign(s.mx - s.x)
        for i in np.flatnonzero(np.diff(side)) + 1:
            if s.same[i] and i > 5 and i + 30 < len(w):
                n += 1
                st += (w[i:i + 30] == 0).any()
    print("passes with 0.5 s watched after:", n, "a stand within it:", st)
    # it comes back after leaving: per mob
    for want in (False, True):
        rows = []
        for s in S:
            w, side, gave = way(s), np.sign(s.mx - s.x), False
            for a, b in periods(s):
                gave = gave or end_of(s, a, b) is not None
                if b < len(w) - 1 and gave == want:
                    m = [w[i] == side[i] for i in range(b + 18, len(w)) if s.same[i] and abs(s.mx[i] - s.x[i]) > 60]
                    if len(m) > 20:
                        rows.append((s.cap, NAMES[s.kind][0], s.id, round(len(m) / 60, 1), round(float(np.mean(m)), 2)))
                        break
        print("we came back, it had", "given up" if want else "not given up", len(rows), "mean share towards", round(np.mean([r[4] for r in rows]), 2), rows)
