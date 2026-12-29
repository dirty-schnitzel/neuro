"""Movement plan, item 0, K4 (Ant Tunnel IV): WHICH FLOORS THE USER STOOD ON, who else was there, and which platform ids the
captures use.

    python tools/brain/mv_i0_floors.py K4 [M1 M2 ...]        -> I0/floors_<names>.json, prints

  play        every frame outside the rests; its floor = the one last stood on (a jump or a rope belongs to the floor left)
  nodes       the graph's floors as mv_a_lib joins them; joined = mv_a2_lib's (nodes walked between with no air)
  top         the floors with >= 15 % of the play, joined; off = the play on any other; an outing = leaving them until
              standing on one of them again
  players     mv_i0_players.others; a track's floor = the node it was seen on most, its frames standing or not
  no EXP      deaths paired with no EXP step (mv_i0_head's rule), with the place of the death
"""
import bisect
import json
import sys
from collections import Counter

import numpy as np

import mv_i0_card as I

names = sys.argv[1:] or ["K4"]
I.register(*[s for s in names if s in I.CARD])
I.steps5()
import mv_b_data as B  # noqa: E402
import mv_i0_players as PP  # noqa: E402
import mv_a2_lib as A2L  # noqa: E402

OLD_NEW = {214: 194, 258: 231, 262: 235, 454: 468, 463: 477, 168: 148, 364: 408, 399: 435}
res = {}
for s in names:
    a = A2L.load(s)
    plain = A2L.A2(s, seams=False, hidden=False)
    cp, c, r = a.cp, a.c, {}
    res[s] = r
    ids = {int(i) for i in cp.g.ids}
    ours, mobs = {int(x) for x in np.unique(cp.node)} - {0}, {int(m[4]) for f in cp.mobs[::50] for m in f if m[4]}
    gone, new = {k for k in OLD_NEW if k not in ids}, set(OLD_NEW.values())
    r["ids"] = dict(graph=sorted(i for i in ids if i > 0), old_ids_in_the_graph=sorted(set(OLD_NEW) & ids), our_nodes_not_in_the_graph=sorted(ours - ids),
                    mob_nodes_not_in_the_graph=sorted(mobs - ids), ours_new=sorted(ours & new), ours_old=sorted(ours & gone),
                    mobs_new=sorted(mobs & new), mobs_old=sorted(mobs & gone))
    miss = np.isnan(cp.me[:, 0])
    for nm, z in (("nodes", plain), ("joined", a)):
        play = z.cl != "rest"
        P = z.dt[play].sum()
        t = {}
        for f in sorted(set(z.floor.tolist()) - {0}):
            m = play & (z.floor == f)
            k = [x for x in z.kills if x["cast"] is not None and z.casts[x["cast"]]["floor"] == f]
            if m.sum() < 30 and not k:
                continue
            t[f] = dict(x0=round(z.outl[f][0]), x1=round(z.outl[f][1]), y=round(z.outl[f][2]), play=round(float(z.dt[m].sum() / P), 4),
                        seconds=round(float(z.dt[m].sum())), kills=len(k), of_kills=round(len(k) / len(z.kills), 3),
                        casts=sum(x["floor"] == f for x in z.casts), stays=sum(x["node"] == f for x in z.S), missing=round(float(miss[z.floor == f].mean()), 3))
        r[nm] = dict(sorted(t.items(), key=lambda q: -q[1]["play"]))
    r["merged"] = a.merged
    top = [f for f, v in r["joined"].items() if v["play"] >= 0.15]
    r["top"] = top
    play = a.cl != "rest"
    off = play & ~np.isin(a.floor, top)
    r["off the top, share of play"] = round(float(a.dt[off].sum() / a.dt[play].sum()), 4)
    outs, cur = [], None
    for x in a.X:
        if x["a"] in top and x["b"] not in top:
            cur = (x["t0"], x["a"], x["b"])
        elif x["b"] in top and cur is not None:
            outs.append(dict(t=round(cur[0], 1), s=round(x["t1"] - cur[0], 2), frm=cur[1], to=cur[2], back=x["b"],
                             kills=sum(cur[0] < k["t"] < x["t1"] for k in a.kills)))
            cur = None
    L = [o["s"] for o in outs]
    r["outings"] = dict(n=len(outs), a_play_minute=round(len(outs) / (a.dt[play].sum() / 60), 2), seconds=A2L.q(L, 1), with_a_kill=sum(o["kills"] > 0 for o in outs),
                        first_floor=Counter(o["to"] for o in outs).most_common(6), long=[o for o in outs if o["s"] > 15][:10])
    r["changes between the top floors"] = Counter(f"{x['a']}>{x['b']}" for x in a.X if x["a"] in top and x["b"] in top).most_common(12)
    r["rests"] = [(round(x, 1), round(y - x, 1), int(a.floor[a.ix(x + .5)])) for x, y, _ in a.rests]
    # ---- the players
    rr, by, _ = PP.others(s)
    T, n = PP.share(rr, by)
    fl = lambda i: a.rep.get(int(i), int(i))  # noqa: E731
    det = []
    for i, v in by.items():
        nd = Counter(fl(z[4]) for z in v if z[4] and z[4] > 0)
        rope = np.mean([z[3] == "r" for z in v])
        det.append(dict(id=i, t=round(v[0][0], 1), s=round(v[-1][0] - v[0][0], 1), floor=nd.most_common(1)[0][0] if nd else 0, x=round(float(np.median([z[1] for z in v]))),
                        y=round(float(np.median([z[2] for z in v]))), xr=round(float(np.ptp([z[1] for z in v]))), rope=round(float(rope), 2),
                        w=next(q["w"] for q in rr["tracks"] if q["id"] == i)))
    mv = {d["id"] for d in det if d["xr"] > 60}
    _, m = PP.share(rr, {i: v for i, v in by.items() if i in mv})
    tp = {d["id"] for d in det if d["floor"] in top}
    _, mt = PP.share(rr, {i: v for i, v in by.items() if i in tp})
    _, mtm = PP.share(rr, {i: v for i, v in by.items() if i in tp & mv})
    blk = lambda z: [round(float((z[(T >= b * 300) & (T < b * 300 + 300)] > 0).mean()), 2) for b in range(int(np.ceil(T[-1] / 300)))]  # noqa: E731
    fs = Counter()
    for d in det:
        fs[d["floor"]] += d["s"]
    r["players"] = dict(tracks=len(by), names_by_tag_width=len({d["w"] for d in det if d["s"] >= 3}), any=round(float((n > 0).mean()), 3), two=round(float((n > 1).mean()), 3),
                        moving=round(float((m > 0).mean()), 3), on_the_top_floors=round(float((mt > 0).mean()), 3), moving_there=round(float((mtm > 0).mean()), 3),
                        any_5min=blk(n), moving_5min=blk(m), top_5min=blk(mt), seconds_by_floor={k: round(v) for k, v in fs.most_common(10)},
                        by_width={k: (len(v), round(sum(d["s"] for d in v)), max(d["xr"] for d in v), Counter(d["floor"] for d in v).most_common(3))
                                  for k in {d["w"] for d in det} for v in [[d for d in det if d["w"] == k]] if sum(d["s"] for d in v) >= 8})
    # ---- the deaths
    d = B.load(s)
    ext, de = sorted(t for t, *_ in d["exp"]), sorted(d["deaths"], key=lambda z: z["t"])
    dt, used = [z["t"] for z in de], set()
    for t in ext:
        z = [i for i in range(bisect.bisect_left(dt, t - .2), bisect.bisect_right(dt, t + .9)) if i not in used]
        if z:
            used.add(min(z, key=lambda i: abs(dt[i] - t - .35)))
    no = [z for i, z in enumerate(de) if i not in used]

    def under(z):
        best = None
        for f in a.lines:
            x, y = a.lines[f]
            if x[0] - 10 <= z["x"] <= x[-1] + 10:
                e = abs(np.interp(z["x"], x, y) - z["y"])
                if e < 40 and (best is None or e < best[0]):
                    best = e, f
        return best[1] if best else 0
    nb = int(np.ceil(T[-1] / 300))
    r["deaths"] = dict(n=len(de), no_exp=len(no), share=round(len(no) / len(de), 3), per_5min=[(sum(z["t"] // 300 == b for z in no), sum(z["t"] // 300 == b for z in de)) for b in range(nb)],
                       no_exp_by_floor=Counter(under(z) for z in no).most_common(8), all_by_floor=Counter(under(z) for z in de).most_common(8),
                       with_a_player_in_view=round(float(np.mean([n[min(len(n) - 1, np.searchsorted(T, z["t"]))] > 0 for z in no])), 3) if no else None)
    r["kills a play minute per 5 min"] = [round(sum(k["t"] // 300 == b for k in a.kills) / max(.1, a.dt[play & (a.T // 300 == b)].sum() / 60), 1) for b in range(nb)]
    M = a.M
    st = play & (a.T >= 0)
    r["nothing shootable, share of play per 5 min"] = [round(float((M["shoot"][st & (a.T // 300 == b)] == 0).mean()), 3) for b in range(nb)]
    r["no live mob in view, share of play per 5 min"] = [round(float((M["live"][st & (a.T // 300 == b)] == 0).mean()), 3) for b in range(nb)]
res = json.loads(json.dumps({s: {k: ({str(a): b for a, b in v.items()} if isinstance(v, dict) else v) for k, v in r.items()} for s, r in res.items()},
                            default=lambda o: o.item() if hasattr(o, "item") else str(o)))
(I.OUT / f"floors_{'_'.join(names)}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
for s in res:
    print("=====", s)
    for k, v in res[s].items():
        if k in ("nodes", "joined"):
            print("--", k)
            for f, z in v.items():
                print("    ", f, z)
        elif isinstance(v, dict):
            print("--", k)
            for f, z in v.items():
                print("    ", f, str(z)[:1100])
        else:
            print("--", k, str(v)[:900])
