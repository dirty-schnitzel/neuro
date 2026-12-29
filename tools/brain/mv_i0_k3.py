"""Movement plan, item 0, K3 (The Murky Swamp II): what this map does to the readings - our place lost in the grass, floor by
floor; the EXP steps with no death by the mob's kind and by our floor; the mobs' own name tags read as players.

    python tools/brain/mv_i0_k3.py [K3]        -> I0/more_<s>.json, prints
"""
import bisect
import json
import sys
from collections import Counter, defaultdict

import numpy as np

import mv_i0_card as I

s = (sys.argv[1:] or ["K3"])[0]
I.register(s)
import mv_i0_players as PP  # noqa: E402
from amend_move_lib import C  # noqa: E402
from mv_a_lib import A  # noqa: E402

a, c = A(s), C(s)
cp = a.cp
miss = np.isnan(c.me[:, 0])
out = {}
rows = {}
for f in sorted(set(a.floor.tolist())):
    m = a.floor == f
    if f == 0 or m.sum() < 60:
        continue
    e = np.flatnonzero(np.diff(np.r_[0, (miss & m).astype(int), 0]))
    L = (e[1::2] - e[::2]) / 60
    k = [z for z in a.kills if z["cast"] is not None and a.casts[z["cast"]]["floor"] == f]
    rows[f] = dict(x0=round(a.outl[f][0]), x1=round(a.outl[f][1]), y=round(a.outl[f][2]), time=round(float(m.mean()), 3), missing=round(float(miss[m].mean()), 3),
                   of_all_missing=round(float((miss & m).sum() / miss.sum()), 3), holes_over_1s=int((L > 1).sum()), kills=len(k),
                   no_victim=round(float(np.mean([z["vic"] is None for z in k])), 3) if k else None)
out["floors (last stood on)"] = rows
ft = [t for t, _ in a.first_dying]
by = defaultdict(list)
for k in a.kills:
    by[int(k["exp"])].append((bisect.bisect_left(ft, k["t"] - .2) != bisect.bisect_right(ft, k["t"] + .9), k["vic"] is not None))
out["EXP steps with a death, with a victim, by EXP"] = {e: (len(v), *np.round(np.mean(v, axis=0), 3).tolist()) for e, v in by.items()}
out["kills with no cast"] = [(round(k["t"], 1), k["exp"]) for k in a.kills if k["cast"] is None]
out["time our place is not known over 1 s (class lost), s"] = round(a.secs()["lost"], 1)
out["HP -30 with no Booster fall in MP"] = [round(z[1], 1) for z in c.hpch if z[2] == -30 and not any(abs(z[1] - y[1]) < 0.5 and y[2] == -30 for y in c.mpch)]
out["hits of A by size over 40"] = sum(h["size"] > 40 for h in a.hits), len(a.hits), sorted(h["size"] for h in a.hits)[:3]
r, oth, dur = PP.others(s)
w = {t["id"]: t["w"] for t in r["tracks"]}
T, n = PP.share(r, oth)
g = defaultdict(list)
for i, v in oth.items():
    g[w[i]].append((v[-1][0] - v[0][0], np.ptp([z[1] for z in v]), v[len(v) // 2][1], v[len(v) // 2][2]))
out["others() tracks by tag width: n, seconds, x range max, median place"] = {k: (len(v), round(sum(z[0] for z in v)), round(max(z[1] for z in v)),
    round(float(np.median([z[2] for z in v]))), round(float(np.median([z[3] for z in v])))) for k, v in sorted(g.items(), key=lambda q: -sum(z[0] for z in q[1]))[:10]}
print(json.dumps(out, indent=0, default=str).replace("\n", " ").replace('}, "', '},\n"').replace('], "', '],\n"'))
(I.OUT / f"more_{s}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
