"""Movement plan, item 0, questions 4, 5, 7: the attack speed with every held pair (walking and jumping allowed); the flying
mobs' nodes and heights; how a mob's track ends; a teleport's share that is the snap onto a rope; the hits with and
without the masked ones; the presses of keys the profile does not know; which mob tracks are short.

    python tools/brain/mv_i0_more.py          -> I0/more.json, prints
"""
import json
from collections import Counter, defaultdict

import numpy as np

import mv_i0_card as I

I.register("K1", "K2", align=False)
from amend_move_lib import C, q  # noqa: E402
from capload import Cap  # noqa: E402

CAP = {"REF": "20261210_103325_2#0", "M1": "20261126_200826_2#0", **I.CARD}
res = {}
for s in ("REF", "K1", "K2"):
    c, cp = C(s), Cap(CAP[s])
    r = res[s] = {}
    fl = [z for z in c.mpch if int(-z[2]) in (13, 16)]
    g = {True: [], False: []}
    for x, y in zip(fl, fl[1:]):
        # both falls while one press is down (the second up to 0.1 s after its release: the server's answer)
        if y[0] - x[0] < 1.2 and any(p[0] <= x[0] and p[1] >= y[0] - 0.1 for p in c.pr["space"]):
            b = c.up("booster", x[0] - 0.1), c.up("booster", y[0] - 0.1)
            if b[0] == b[1]:
                g[b[0]].append(y[0] - x[0])
    r["held pairs, booster"], r["held pairs, none"] = q(g[True]), q(g[False])
    # the model: a cast starts when the key is down and no swing runs; the swing that explains most MP falls
    r["swing fit"] = {}
    for sw in (0.50, 0.55, 0.60, 0.65, 0.70, 0.75):
        st = [z for z in c.simulate(S_fixed=sw)]
        m, used = c.match(st)
        n = sum(z[3] is not None for z in m)
        r["swing fit"][sw] = dict(starts=len(st), explained=round(len(used) / len(c.l7), 3), starts_without_fall=round(1 - n / len(st), 3))
    k = defaultdict(list)
    ends, born = Counter(), Counter()
    first, last = {}, {}
    N = Counter()
    hgt = []
    for i, ms in enumerate(cp.mobs):
        for m in ms:
            first.setdefault(m[0], i)
            last[m[0]] = (i, m)
            if i % 30 == 0 and m[5] in ("live", "hit"):
                N["none" if not m[4] else "node"] += 1
                if m[4] and m[4] in set(int(z) for z in cp.g.ids):
                    hgt.append(float(cp.g.surface_y(np.array([m[4]]), np.array([m[2]]))[0]) - m[3])
    r["live mobs with a node"] = dict(N)
    r["mob height over its node's floor"] = q(hgt, 0)
    r["last state of a track"] = dict(Counter(v[1][5] for v in last.values()))
    r["short tracks (<0.5 s): last state"] = dict(Counter(last[k][1][5] for k in first if cp.T[last[k][0]] - cp.T[first[k]] < .5))
    r["short tracks: kills' ids among them"] = None
    r["event how"] = {e: dict(Counter(x.get("how") for x in cp.events if x.get("ev") == e)) for e in ("mob_new", "mob_gone", "mob_left", "mob_died")}
    # deaths a minute against EXP steps
    ex = np.array(cp.exp, float)
    st = cp.T[1:][np.diff(ex) > 0]
    dd = np.array([e["t"] for e in cp.events if e.get("ev") == "mob_died"])
    r["EXP steps with a mob_died within -0.3..+1.2 s"] = round(float(np.mean([((dd > t - .3) & (dd < t + 1.2)).any() for t in st])), 3), len(st)
    r["chance (the steps moved by 5 s)"] = round(float(np.mean([((dd > t + 4.7) & (dd < t + 6.2)).any() for t in st])), 3)
    x, y, pl = c.me[:, 0], c.me[:, 1], c.place
    d = np.abs(np.diff(c.me, axis=0))
    t = [int(i) + 1 for i in np.flatnonzero((d[:, 0] > 8) | (d[:, 1] > 15)) if c.T[i + 1] - c.T[i] < .03]
    rope = [i for i in t if (pl[i:i + 5] == c.ROPE).any()]
    rest = [i for i in t if i not in rope]
    r["teleports"] = dict(all=len(t), onto_a_rope=len(rope), others=len(rest), others_a_min=round(len(rest) / c.dur * 60, 2),
                          cases=[(round(float(c.T[i]), 2), c.me[i - 2:i + 3].tolist(), pl[i - 2:i + 3].tolist()) for i in rest[:8]])
    kn = {"left", "right", "up", "down", "shift", "space", "1", "2", "z", "c", "delete", "end", "home"}
    r["other keys"] = {str(a): [round(p[0], 1) for p in b][:6] for a, b in c.pr.items() if a not in kn}
    m = json.loads((I.LIB / "move" / f"{s}.json").read_text(encoding="utf-8")) if s in I.CARD else None
    r["graph"] = dict(map=cp.stay["map"], floors=len([i for i in cp.g.ids if i > 0]), ropes=len(cp.g.rope_x), spawns=len(cp.g.spawn_x),
                      placed=round(float((cp.place != -1).mean()), 3), stand_on_no_node=int(((cp.place == cp.STAND) & (cp.node == 0)).sum()),
                      nodes_visited=len(set(cp.node[cp.place == cp.STAND].tolist())))
    r["clock"] = dict(first_frame=float(cp.T[0]), first_key=cp.keys[0]["t"], last_frame=float(cp.T[-1]), last_key=cp.keys[-1]["t"],
                      frames=cp.n, stay=cp.stay["n_frames"])
res = json.loads(json.dumps(res, default=float))
(I.OUT / "more.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
for k in res["REF"]:
    print("--", k)
    for s in res:
        print("   ", s, str(res[s][k])[:900])
