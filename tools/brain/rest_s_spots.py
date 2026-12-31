"""Rest brief, part S: the rule's safe standing spots against the tracked mobs, as rest_s_virtual.py does for the ropes: a player standing every
25 px of each safe spot (and, to compare, of the floors no mob spawns on that the rule calls unsafe) while it is in view.

    python tools/brain/rest_s_spots.py      -> rest/s/spots.json + a print
"""
import collections

from rest_s_lib import OUT, json, load, np
from rest_s_mobs import info
from rest_s_ropes import LIVE
from rest_s_rule import BODY, Rule

out = {}
for s in ("REF", "K1", "K3", "K4", "N5", "JJ2", "M1", "M2", "M3"):
    d = load(s)
    T, R = d["T"], Rule(d["map"], edges=True)
    P = []
    for r in R.spots:
        if R.spawned.get(r["floor"]):
            continue
        lx = R.line[r["floor"]][0]
        for x in np.arange(lx[0] + 5, lx[-1] - 4, 25):
            P.append((r["floor"], x, R.y(r["floor"], x), any(a <= x <= b for a, b in r["safe"])))
    if not P:
        continue
    X, Y, S = np.array([p[1] for p in P]), np.array([p[2] for p in P]), np.array([p[3] for p in P])
    seen, n, last = np.zeros(len(P)), np.zeros(len(P), int), np.full(len(P), -9.0)
    for i in range(0, len(T), 3):
        c = d["cam"][i]
        if not np.isfinite(c[0]):
            continue
        v = (X > c[0] + 30) & (X < c[0] + 1336) & (Y - BODY > c[1]) & (Y < c[1] + 690)
        seen += v * 0.05
        for m in d["mobs"][i]:
            if m[5] in LIVE and m[2] is not None:
                b = info(m[1])["walk_box"]
                t = v & (np.abs(X - m[2]) <= b[0]) & (m[3] - b[1] <= Y) & (Y - BODY <= m[3] - b[2])
                n += t & (T[i] - last > 2)
                last[t] = T[i]
    o = {k: [float(seen[S == q].sum() / 60), int(n[S == q].sum())] for k, q in (("safe", True), ("empty floor, not safe", False))}
    out[s] = dict(o, floors=[[int(f), float(seen[[p[0] == f and p[3] for p in P]].sum() / 60)] for f in dict.fromkeys(p[0] for p in P if p[3])])
    print(s, {k: (round(a), b, round(b / a, 2) if a else None) for k, (a, b) in o.items()}, "point-minutes, touches, a minute")
(OUT / "spots.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
