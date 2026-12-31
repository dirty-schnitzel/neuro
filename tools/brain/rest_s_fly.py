"""Rest brief, part S: WHERE THE FLYERS FLY (K2, Transfer Area, Stirges). No video.

    python tools/brain/rest_s_fly.py     -> rest/s/fly.json + a print

away = a live Stirge's distance (sideways, up / down) from the nearest flyer spawn point of the map; and for every rope of the map, by
50 px bands of its height: the seconds the band was in view and the bodies (box +-23 px, 19-62 px over the feet; ours 50 px) that would
have touched a hanging player there, per minute.
"""
import collections

from rest_s_lib import MCW, OUT, json, load, np
from rest_s_ropes import LIVE
from neuro.track.graph import Graph

d = load("K2")
T, g = d["T"], Graph.for_map(d["map"], MCW, edges=False)
sx, sy = g.spawn_x, g.spawn_sy
P, own, tr = [], collections.defaultdict(list), collections.defaultdict(list)
for i in range(0, len(T), 3):
    for m in d["mobs"][i]:
        if m[5] == "live" and m[2] is not None:
            P.append((m[2], m[3]))
            tr[m[0]].append((T[i], m[2], m[3]))
P = np.array(P)
dx, dy = np.abs(P[:, None, 0] - sx), P[:, None, 1] - sy
k = np.hypot(dx, dy).argmin(1)
a = np.arange(len(P))
print("live Stirge positions", len(P), "away sideways", np.round(np.percentile(dx[a, k], [50, 90, 99, 99.9, 100])), "up/down (signed, + = below)",
      np.round(np.percentile(dy[a, k], [0, 1, 10, 50, 90, 99, 100])))
print("x range", P[:, 0].min(), P[:, 0].max(), "y range", P[:, 1].min(), P[:, 1].max(), "spawns x", sx.min(), sx.max(), "y", sy.min(), sy.max(), "map", g.bounds)
rg = [(np.ptp([z[1] for z in v]), np.ptp([z[2] for z in v]), v[-1][0] - v[0][0]) for v in tr.values() if v[-1][0] - v[0][0] > 10]
print("tracks over 10 s", len(rg), "travel sideways / up-down p50 p90 max", np.round(np.percentile([r[0] for r in rg], [50, 90, 100])), np.round(np.percentile([r[1] for r in rg], [50, 90, 100])))
out = dict(tracks=rg, ropes={})
free = []
for r in range(len(g.rope_x)):
    x, top, bot = g.rope_x[r], g.rope_top[r], g.rope_bottom[r]
    ys = np.arange(top, bot + 1, 25)
    seen, touch = np.zeros(len(ys)), [[] for _ in ys]
    for i in range(0, len(T), 3):
        c = d["cam"][i]
        if not np.isfinite(c[0]) or not (c[0] + 30 < x < c[0] + 1336):
            continue
        v = (ys - 50 > c[1]) & (ys < c[1] + 690)
        seen += v / 20
        for m in d["mobs"][i]:
            if m[5] in LIVE and m[2] is not None and abs(m[2] - x) <= 23:
                for j in np.flatnonzero(v & (m[3] - 62 <= ys) & (ys - 50 <= m[3] - 19)):
                    if not touch[j] or T[i] - touch[j][-1] > 2:
                        touch[j].append(T[i])
                    else:
                        touch[j][-1] = T[i]
    n = np.array([len(z) for z in touch])
    rate = [round(60 * n[j] / seen[j], 2) if seen[j] > 60 else None for j in range(len(ys))]
    out["ropes"][r] = dict(x=float(x), top=float(top), bottom=float(bot), y=ys.tolist(), seen_s=seen.tolist(), touches=n.tolist(), per_min=rate)
    free += [z for z in rate if z is not None]
    print(f"rope {-1 - r} x {x:.0f} {top:.0f}..{bot:.0f}: touches a minute from top to foot {rate}")
print("bands", len(free), "min p10 p50 p90 max touches a minute", np.percentile(free, [0, 10, 50, 90, 100]).round(2), "bands with none", sum(z == 0 for z in free))
(OUT / "fly.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
