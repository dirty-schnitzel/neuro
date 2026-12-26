"""Step 1 of the hidden name tag: every hole of 0.2 s or more, by its cause and by where we were. Needs hidden_try.py's results.

    python tools/perc/track/hidden_causes.py K1 K2 ...      -> a table a recording + OUT/causes.pkl (one record a hole: hidden_strip.py draws them)

WHERE we were: rope = on a rope at the hole's start or end (the graph's rule with up / down unknown: within 8 px of a rope's x, between its
ends, off every floor); air = off every floor at either end, or the ends more than 60 px apart in height; else floor.
THE CAUSE of a look, at the place the evidence gives (its share of the hole's lost seconds decides the hole's cause: the largest):
  below    the tag is behind the status bar or off the screen: the camera has not followed us yet
  chat     the tag shows whole, in the rectangle of the (minimized) chat, which the reader blanks
  late     the tag shows whole elsewhere: the reader looks around our LAST place, and over the whole screen 4 times a second only
  ladder   front scenery hides a fifth of the tag or more, and it is a ladder's or rope's top (its x within 45 px, its top at our feet)
  front    front scenery hides a fifth of the tag or more
  covered  the scenery hides less: something that moves is over it (the pet's or another's tag, a mob, a drop, a number)
  unknown  no place by the evidence
"""
import pickle
import sys
from collections import Counter, defaultdict

import numpy as np

import hidden_cache as H
import hidden_crops as X
import hidden_try as T

sys.path[:0] = [str(H.ROOT)]


def results(s):
    out = []
    for f in sorted((H.OUT / "try").glob(f"{s}_[0-9]*.pkl")):
        out += pickle.loads(f.read_bytes())
    return sorted(out, key=lambda q: q[0])


def main():
    from hidden_strip import holes
    from neuro.track.graph import Graph
    H.idle()
    every = {}
    for s in sys.argv[1:]:
        R, res = H.load(s)["rows"], {q[0]: q[3] for q in results(s)}
        idx, pics, _, mp = X.load(s, 1)
        g = Graph.for_map(mp, H.ROOT / "assets" / "mcw", edges=False)
        crop = {k: (ox, oy, i) for i, (k, ox, oy) in enumerate(idx)}
        ropes = [(float(a), float(b), float(c)) for a, b, c in zip(g.rope_x, g.rope_top, g.rope_bottom)]
        me = lambda r: (r["tag"][0] + r["tag"][2] / 2 + r["C"][0], r["tag"][1] - 1 + r["C"][1])                 # noqa: E731
        layer = T.layer_of(mp)

        def place(x, y):
            p = g.place(np.array([x]), np.array([y]), np.zeros(1), np.zeros(1), np.array([0]), np.array([0]), climb=np.array([True]))
            return int(p.place[0])
        from neuro.track.graph import ROPE, STAND
        recs = []
        for i, j in holes(R):
            if i == 0 or j >= len(R) or R[j]["t"] - R[i - 1]["t"] < 0.2:
                continue
            a, b = me(R[i - 1]), me(R[j])
            pa, pb = place(*a), place(*b)
            where = "rope" if ROPE in (pa, pb) else "air" if not (pa == STAND == pb) or abs(a[1] - b[1]) > 60 else "floor"
            c, L = Counter(), layer(*a)
            for k in range(i, j, 2):
                q = res.get(k)
                z = T.decide(q) if q else None
                if z is None:
                    if R[k]["map_pos"] and R[k]["C"] and R[k]["map_pos"][1] - 5 - R[k]["C"][1] > 690:
                        c["below"] += 1
                    else:
                        c["unknown"] += 1
                    continue
                x, y = z[0] - R[k]["C"][0], z[1] - R[k]["C"][1]
                ox, oy, n = crop[k]
                bits = np.asarray(pics[n])[..., 6]
                cx, cy = int(x - ox) - 28, int(y - oy)
                t = bits[max(0, cy):cy + 17, max(0, cx):cx + 56]
                hid = (((t >> 2) > L) & ((t & 2) > 0)).mean() if t.size else 1.0
                if y + 17 > 700:
                    c["below"] += 1
                elif hid >= 0.2:
                    lad = any(abs(rx - z[0]) <= 45 and top - 25 <= z[1] <= top + 40 for rx, top, _ in ropes)
                    c["ladder" if lad else "front"] += 1
                elif 285 - 28 < x < 850 + 28 and y + 17 > 630:
                    c["chat"] += 1
                elif q["N"][2] >= 0.64:
                    c["late"] += 1
                else:
                    c["covered"] += 1
            if c:
                recs.append(dict(i=i, j=j, t=R[i]["t"], dur=R[j]["t"] - R[i - 1]["t"], where=where, cause=c.most_common(1)[0][0], parts=dict(c)))
        every[s] = recs
        tot = sum(r["dur"] for r in recs)
        print(f"== {s}: {len(recs)} holes of 0.2 s or more, {tot:.1f} s")
        tab = defaultdict(lambda: [0, 0.0])
        for r in recs:
            n = sum(r["parts"].values())
            for c, v in r["parts"].items():
                tab[c, r["where"]][1] += r["dur"] * v / n
            tab[r["cause"], r["where"]][0] += 1
        for c in ("front", "ladder", "chat", "late", "below", "covered", "unknown"):
            row = {w: tab[c, w] for w in ("floor", "rope", "air")}
            if any(v[1] for v in row.values()):
                print(f"   {c:8s}" + "".join(f" | {w} {v[0]:3d} holes {v[1]:6.1f} s" for w, v in row.items()) + f" | {sum(v[1] for v in row.values()) / tot:.0%}")
    (H.OUT / "causes.pkl").write_bytes(pickle.dumps(every))


if __name__ == "__main__":
    main()
