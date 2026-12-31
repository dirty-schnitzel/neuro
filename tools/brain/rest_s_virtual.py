"""Rest brief, part S, question 3: THE RULE AGAINST THE MOBS THEMSELVES. A player who hangs at every height of every rope of a capture's map,
all the time the rope is in view: how often would a mob's body have touched him, inside and outside the rule's safe pieces?

    python tools/brain/rest_s_virtual.py      -> rest/s/virtual.json + a print

Every 3rd frame (0.05 s); a height (every 5 px) is in view when the camera shows it. A mob = live / hit / tentative; its box: jump box when its feet
are over 12 px off the ground, fly box, else the stand box when it did not move since 0.1 s before, else the move box. Ours: 55 px over the feet, no
width. A touch = an overlap; overlaps under 2 s apart (we cannot be hit again) are one. No margin here (the rule has 5 px).
"""
import collections

from rest_s_lib import NAMES, OUT, json, load, names, np
from rest_s_mobs import info
from rest_s_ropes import LIVE
from rest_s_rule import BODY, Rule

N = names()
out, sums = {}, collections.defaultdict(lambda: [0.0, 0])
for s in NAMES:
    if s == "SP":
        continue
    d = load(s)
    R = Rule(d["map"])
    g, T = R.g, d["T"]
    rows = [(r, np.arange(r["top"] + 1, r["foot"], 5)) for r in R.ropes]
    seen = [np.zeros(len(y)) for _, y in rows]
    last = [np.full(len(y), -9.0) for _, y in rows]
    n = [np.zeros(len(y), int) for _, y in rows]
    who = collections.Counter()
    before = {}
    for i in range(0, len(T), 3):
        c = d["cam"][i]
        if not np.isfinite(c[0]):
            continue
        box, pos = [], {}
        for m in d["mobs"][i]:
            if m[5] not in LIVE or m[2] is None:
                continue
            f = info(m[1])
            pos[m[0]] = m[2]
            gy = g.surface_y([m[4]], [m[2]])[0] if m[4] and m[4] > 0 else np.nan
            hop = np.isfinite(gy) and gy - m[3] > 12
            b = f["fly_box"] if f["fly"] else f["jump_box"] if hop and f["jump_box"] else f["stand_box"] if before.get(m[0]) == m[2] else f["move_box"] or f["stand_box"]
            box.append((m[2], m[3], b, N[m[1]], "hop" if hop else ""))
        before = pos
        for k, (r, y) in enumerate(rows):
            if not c[0] + 30 < r["x"] < c[0] + 1336:
                continue
            v = (y - BODY > c[1]) & (y < c[1] + 690)
            seen[k] += v * 0.05
            for mx, my, b, kd, h in box:
                if abs(mx - r["x"]) <= b[0]:
                    t = v & (my - b[1] <= y) & (y - BODY <= my - b[2])
                    if t.any():
                        new = t & (T[i] - last[k] > 2)
                        n[k] += new
                        last[k][t] = T[i]
                        safe = np.array([any(p <= q <= z for p, z in r["safe"]) for q in y])
                        for q in np.flatnonzero(new & safe):
                            who[kd, h, r["rope"], int(y[q] - r["top"])] += 1
    c = dict(ropes=[])
    tot, hp = [0.0, 0, 0.0, 0], [0.0, 0]
    bands = []
    for k, (r, y) in enumerate(rows):
        safe = np.array([any(p <= q <= z for p, z in r["safe"]) for q in y], bool)
        hop = ~safe & np.array([any(p <= q <= z for p, z in r["hop"]) for q in y], bool)
        hp[0] += seen[k][hop].sum()
        hp[1] += n[k][hop].sum()
        if hop.any() and seen[k][hop].mean() > 120:
            bands.append((r["rope"], round(float(60 * n[k][hop].sum() / seen[k][hop].sum()), 2), int(hop.sum() * 5)))
        tot[0] += seen[k][safe].sum()
        tot[1] += n[k][safe].sum()
        tot[2] += seen[k][~safe].sum()
        tot[3] += n[k][~safe].sum()
        c["ropes"].append(dict(rope=r["rope"], below=(y - r["top"]).tolist(), seen=seen[k].tolist(), touches=n[k].tolist(), safe=safe.tolist()))
    c["hop"], c["hop_ropes"] = hp, bands
    sums["safe"][0] += tot[0]
    sums["safe"][1] += tot[1]
    sums["hop"][0] += hp[0]
    sums["hop"][1] += hp[1]
    sums["rest"][0] += tot[2] - hp[0]
    sums["rest"][1] += tot[3] - hp[1]
    c["total"], c["inside_who"] = tot, [[list(map(str, a)), b] for a, b in who.most_common(12)]
    out[s] = c
    print(f"{s} {g.name}: inside {tot[0] / 60:.0f} height-minutes, {tot[1]} touches = {60 * tot[1] / max(tot[0], 1):.3f} a minute | outside {tot[2] / 60:.0f}, {tot[3]} = {60 * tot[3] / max(tot[2], 1):.2f} a minute")
    print(f"    of it only hops: {hp[0] / 60:.0f} height-minutes, {60 * hp[1] / max(hp[0], 1):.2f} a minute; (rope, a minute, px)", bands)
    print("    inside by", who.most_common(6))
    for r in c["ropes"]:
        se, to = np.array(r["seen"]), np.array(r["touches"])
        if se.max() > 60:
            print(f"    rope {r['rope']}", " ".join(f"{int(b)}{'*' if z else ''}:{60 * q / max(e, 1):.2f}" for b, z, q, e in list(zip(r["below"], r["safe"], to, se))[::3] if e > 30))
(OUT / "virtual.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
print({k: (round(v[0] / 60), v[1], round(60 * v[1] / v[0], 3)) for k, v in sums.items()}, "height-minutes, touches, a minute")
