"""Movement plan, wave 2, measurement E2: what the user does while no mob is in reach: bare hops (the "idle moves"), walks, standing.

    python tools/nav/mv_e2_idle.py K4 REF K1 K3        # -> E2/idle_<names>.json, E2/cases/idle_<cap>.png (the first name's hops)
IN REACH = a mob alive within REACH px in x and -100 .. +50 px in y of our feet (mv_e_more's), looked at 10 times a second.
A BARE HOP = up and back on the same floor, no attack press from 0.1 s before the jump key to the landing, no mob in reach at the
take-off, and not a rope tried and missed (mv_e_fail's list). IN PLACE = 40 px or less travelled.
QUIET = a stretch of 1 s or more with no mob in reach, holes of up to 0.3 s joined; in it the shares of the time: standing still (under 20 px/s),
walking, in the air, hanging on a rope. RESTS = 2 s or more with no play key: where we were in the middle of each.
"""
import collections
import json
import sys

import numpy as np

import mv_e2_lib as Z
from mv_e2_rows import SKIP, gaps

REACH = {"N5": 250}

if __name__ == "__main__":
    names = sys.argv[1:]
    E = Z.use(names)
    import mv_e_cases as K
    from amend_move_lib import q, qs
    res = {}
    for s in names:
        u, d = E.load(s), json.loads((Z.OUT / f"rows_{s}.json").read_text(encoding="utf-8"))
        T, R = u.T, REACH.get(s, 400)
        z = SKIP.get(s, [])
        inside = lambda t: any(a <= t < b for a, b in z)  # noqa: E731
        ix = np.arange(0, u.n, 6)
        near = np.array([any(m[5] in ("live", "hit", "tentative") and abs(m[2] - u.x[i]) <= R and -100 <= m[3] - u.y[i] <= 50 for m in u.c.mobs[i]) for i in ix])
        miss = [a["t"] for a in d["attempts"] if not a["ok"]]
        hops = [h for h in d["hops"] if not h["press"] and not h["near"] and not any(abs(h["t"] - m) < .5 for m in miss)]
        allbare = [h for h in d["hops"] if not h["press"]]
        cl = []
        for h in hops:
            if cl and h["t"] - cl[-1][-1]["t"] < 5:
                cl[-1].append(h)
            else:
                cl.append([h])
        print(f"\n{s}: bare hops {len(allbare)}, of them rope misses {sum(any(abs(h['t'] - m) < .5 for m in miss) for h in allbare)}; no mob in reach {len(hops)} = one per {d['play'] * 60 / max(1, len(hops)):.0f} s of play; "
              f"in place {sum(h['dx'] <= 40 for h in hops)}; travelled px {qs(q([h['dx'] for h in hops], 0))}")
        print("   in runs (under 5 s apart):", dict(sorted(collections.Counter(len(c) for c in cl).items())), "| by 5-minute block", np.bincount([int(h["t"] // 300) for h in hops]).tolist())
        iv = sorted((a, b) for k in E.PLAY for a, b in u.pr.get(k, []))
        rests = [r for r in gaps(iv, float(T[0]), 2.0) if not inside(r[0])]
        isrest = lambda t: any(a <= t < b for a, b in rests)  # noqa: E731
        runs, a = [], None
        for j, i in enumerate(ix):
            t = float(T[i] - T[0])
            if not near[j] and a is None:
                a = t
            if a is not None and (near[j:j + 3].all() or j == len(ix) - 1):
                if t - a >= 1 and not inside(a):
                    runs.append((a, t))
                a = None
        act, tot, n_ = collections.Counter(), 0, collections.Counter()
        for a, b in runs:
            for i in range(u.at(T[0] + a), u.at(T[0] + b), 6):
                t = float(T[i] - T[0])
                k = "rest" if isrest(t) else "rope" if u.lab[i] < 0 else "air" if u.lab[i] == 0 else "still" if abs(u.vx[i]) < 20 else "walk"
                act[k] += 1
            n_["hop"] += sum(a <= h["t"] < b for h in d["hops"])
            n_["throw hop"] += sum(a <= h["t"] < b and h["press"] for h in d["hops"])
            n_["move"] += sum(a <= m["t"] < b for m in d["moves"])
        tot = sum(act.values())
        print(f"   quiet stretches of 1 s or more: {len(runs)}, {sum(b - a for a, b in runs):.0f} s, length {qs(q([b - a for a, b in runs], 1))}")
        print("      the time in them:", {k: f"{v / tot:.2f}" for k, v in act.most_common()}, "| in them:", dict(n_))
        where = collections.Counter()
        for a, b in rests:
            i = u.at(T[0] + (a + b) / 2)
            where["rope" if u.lab[i] < 0 else f"floor {u.lab[i]}" if u.lab[i] > 0 else "air"] += 1
        print(f"   rests: {len(rests)}, {sum(b - a for a, b in rests):.0f} s, length {qs(q([b - a for a, b in rests], 1))}; where: {dict(where.most_common(5))}; on a rope, s "
              f"{sum(b - a for a, b in rests if u.lab[u.at(T[0] + (a + b) / 2)] < 0):.0f}")
        nh = [r for r in rests if not near[min(len(near) - 1, u.at(T[0] + r[0]) // 6)]]
        print(f"      begun with no mob in reach: {len(nh)}")
        res[s] = dict(hops=hops, runs=[len(c) for c in cl], quiet=runs, act=act, inside=n_, rests=rests, where=where)
        if s == names[0]:
            pk = hops[::max(1, len(hops) // 16)][:16]
            K.sheet([K.tile(u, u.at(T[0] + h["t"] + .08), u.at(T[0] + h["t"] + .65), f"{i + 1}. {s} {h['t']:.1f}s floor {h['node']} {h['dx']:.0f} px", pre=1.2, post=1.2)
                     for i, h in enumerate(pk)], Z.OUT / "cases" / f"idle_{s}.png")
            at = [a["ok"] for a in d["attempts"]]
            m = np.flatnonzero(~np.array(at))
            print("   rope tries: miss after a miss", sum(not at[i + 1] for i in m if i + 1 < len(at)), "of", len(m), "| misses by 5-minute block",
                  np.bincount([int(a["t"] // 300) for a in d["attempts"] if not a["ok"]], minlength=6).tolist(), "of", np.bincount([int(a["t"] // 300) for a in d["attempts"]]).tolist())
    (Z.OUT / f"idle_{'_'.join(names)}.json").write_text(json.dumps(res, default=lambda v: v.item()), encoding="utf-8")
