"""PART A, the rest: after a hit - the throw's flight, casts made inside it, the first own act; the kinds of shot and holds; EXP by its sources, blocks of 60 s; the attack key's double taps.

    python tools/brain/stall_more.py
"""
import sys
from collections import Counter

import numpy as np

import stall_lib as Z
from stall_cycles import gaps, kind
from stall_moments import events, grid, pc

rng = np.random.default_rng(2)


def ci(v, f=np.mean):
    v = np.asarray(v, float)
    b = [f(rng.choice(v, len(v))) for _ in range(1000)]
    return f"{f(v):.2f} [{np.percentile(b, 2.5):.2f} {np.percentile(b, 97.5):.2f}]"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print("AFTER A HIT, not on a rope: n | thrown into the air | contact -> feet down p10 50 90 | next cast: made in the throw's flight, share | feet down -> next cast (those after it) p10 50 90, mean | "
          "any cast within 1.0 s | next cast mean [95 %] | hop or walk key before the cast | casts in the 3 s after, mean [95 %] | next hit within 3 s")
    for s in Z.BOTS + Z.USERS:
        z = Z.load(s)
        r, near = [], []
        for t, i in events(z)["hit"]:
            if i["rope"]:
                continue
            a = z.at(t + 0.12)
            b = a
            while b < len(z.T) - 1 and z.pl[b] == "a" and z.T[b] < t + 2:
                b += 1
            down = z.T[b] - t if z.pl[a] == "a" else None
            k = np.searchsorted(z.ct, t)
            c = z.ct[k] - t if k < len(z.ct) else 9
            r.append((down, c, ((z.ct > t) & (z.ct < t + 3)).sum(), any(t + 0.02 < h["t"] < t + 3 for h in z.hits), i["mobs"]))
            near.append(z.near)
        d = [x for x in r if x[0]]
        aft = [x[1] - x[0] for x in d if x[1] > x[0] - 0.02 and x[1] < 6]
        print(f"  {s} {len(r):3d} | {len(d) / len(r):.2f} | {pc([x[0] for x in d])} | {np.mean([x[1] < x[0] - 0.02 for x in d]):.2f} | {pc(aft)} {np.mean(aft):.2f} | {np.mean([x[1] < 1 for x in r]):.2f} | {ci([min(x[1], 6) for x in r])} | {ci([x[2] for x in r])} | {np.mean([x[3] for x in r]):.2f}")
    print("SHOTS: share of the casts by kind; the holds' second casts a minute")
    for s in Z.BOTS + Z.USERS:
        z = Z.load(s)
        c = Counter(kind(x) for x in z.C if z.inplay(x[0]))
        n = sum(c.values())
        print(f"  {s} " + " ".join(f"{k} {100 * v / n:.0f} %" for k, v in c.most_common()) + f" | held {c['hold'] / z.min:.2f} a minute")
    print("EXP: an hour [95 %, blocks of 60 s] | a cast | steps | the largest steps' shares")
    for s in Z.BOTS + Z.USERS:
        z = Z.load(s)
        ex = [(t, e) for t, e in z.exp if z.inplay(t)]
        b = {}
        w = {}
        for t, e in ex:
            b[int(t // 60)] = b.get(int(t // 60), 0) + e
        for t, d in zip(z.T[z.play], z.dt[z.play]):
            w[int(t // 60)] = w.get(int(t // 60), 0) + d
        ks = [k for k in w if w[k] > 20]
        q = np.array([(b.get(k, 0), w[k]) for k in ks])
        bs = [q[i].sum(0) for i in rng.integers(0, len(q), (1000, len(q)))]
        v = [3600 * x[0] / x[1] for x in bs]
        nc = sum(z.inplay(c[0]) for c in z.C)
        print(f"  {s} {60 * sum(e for _, e in ex) / z.min:8.0f} [{np.percentile(v, 2.5):.0f} {np.percentile(v, 97.5):.0f}] | {sum(e for _, e in ex) / nc:.2f} | {len(ex)} | {Counter(int(e) for _, e in ex).most_common(8)}")
    print("ATTACK KEY presses a cast:", {s: round(len([1 for a, b, r in Z.load(s).K if r == 'attack' and Z.load(s).inplay(a)]) / sum(Z.load(s).inplay(c[0]) for c in Z.load(s).C), 2) for s in Z.BOTS + Z.USERS})


if __name__ == "__main__":
    main()
