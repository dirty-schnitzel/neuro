"""THE ROPE AND THE LANDING, the counts around the main tables (their JSON first: cf_rope_climbs, cf_rope_path, cf_land_ways).

    python tools/brain/cf_rope_more.py        -> careful/rope_more.txt (prints)

1 the climbs by what going straight on would have met (rope_path's `straight on`: a body over the rope on the real tracks), and what the user did and got
2 at the go: on which side of the rope the mob was - the floor's longer or shorter side - and walking which way; first walk key after the exit
3 leaps off a climb: the gap at the leap, casts within 3 s after, the next climb of the rope
4 ways down by floor pair and kind, touched   5 down a rope: stops, how far down, was the landing in view and free at the leap
6 down a rope and back up again ("a look"): what was under it      7 waits at a floor's end over 10 s before a way down, whole stay on the last 100 px
"""
import collections
import json

import cf_rope_lib as R
import numpy as np

OUT = []


def pr(*a):
    print(*a)
    OUT.append(" ".join(str(x) for x in a))


def main():
    P = json.loads((R.L.CAREFUL / "rope_path.json").read_text(encoding="utf-8"))
    C = json.loads((R.L.CAREFUL / "rope_climbs.json").read_text(encoding="utf-8"))
    Y = json.loads((R.L.CAREFUL / "land_ways.json").read_text(encoding="utf-8"))
    for s in ("CF", "K3"):
        w = R.W(s)
        T, cp, a = w.T, w.cp, w.a
        Z = [z for z in C[s] if not z["rest"]]
        ct = [c["t"] for c in w.d.casts]
        pr(f"\n== {s}")
        base = dict(zip(P[f"{s} straight on"]["t0"], P[f"{s} straight on"]["gap"]))
        for nm, f in (("a body there if straight on", lambda g: g <= 0), ("within 40 px", lambda g: 0 < g <= 40), ("free", lambda g: g > 40)):
            v = [z for z in Z if z["t0"] in base and f(base[z["t0"]])]
            for h in (True, False):
                x = [z for z in v if z["held"] == h]
                e = [w.touched(z["t1"] - 0.7, z["t1"] + 0.4) for z in x]
                pr(f" 1 {nm:28} {'waited  ' if h else 'straight'} n {len(x):3} touched at the exit {sum(k[0] for k in e):3} hit {sum(k[1] for k in e):3}; hit up to 1 s after {sum(z['hit'] for z in x)}")
        H = [z for z in Z if z["held"] and z["end"] == "top" and z["near"]]
        side = collections.Counter()
        for z in H:
            f = z["next"]
            if f in w.ends and z.get("side_go") is not None:
                l, r = w.ends[f]
                inner = 1 if r - z["rx"] > z["rx"] - l else -1
                side[("long side" if z["side_go"] * inner > 0 else "short side", "away" if z.get("away") else "not away", "touched" if z["touched"] else "clean")] += 1
        pr(" 2 the nearest mob at the go:", dict(side))
        L_ = [z for z in Z if z["end"] == "leap"]
        for z in L_:
            nx = next((y["t0"] - z["t1"] for y in Z if y["t0"] > z["t1"] and y["r"] == z["r"]), None)
            pr(f" 3 leap {z['t0']:.1f} rope {z['r']} at {z['u1']:.0f} px under; gap least {z['gmin']} at the leap {z['gend']}; casts in 3 s {sum(z['t1'] - 0.2 <= t <= z['t1'] + 3 for t in ct)}; same rope again after {None if nx is None else round(nx, 1)} s; touched {z['touched']}")
        g = collections.defaultdict(list)
        for z in Y[s]:
            g[(z["a"], z["b"], "rope" if z["rope"] else "air")].append(z)
        for k, v in sorted(g.items(), key=lambda q: -len(q[1])):
            pr(f" 4 {k}: n {len(v)} touched {sum(z['touched'] for z in v)} hit {sum(z['hit'] for z in v)}; seconds take-off to landing p50 {np.median([z['land'] - z['t0'] for z in v]):.2f}; unseen at the take-off {sum(z['unseen'] for z in v)}")
        on = (a.pl == cp.ROPE)
        for z in Y[s]:
            if not z["rope"]:
                continue
            k = np.flatnonzero(on[z["i0"]:z["j"] + 1]) + z["i0"]
            q = int(k[-1])
            y = w.y[k[0]:q + 1]
            t = T[k[0]:q + 1]
            v = np.gradient(y, t)
            seen = np.flatnonzero(z["yl"] - cp.cam[k[0]:q + 1, 1] <= 700)
            pr(f" 5 {z['t0']:.1f} {z['a']}-{z['b']} on the rope {T[q] - T[k[0]]:.2f} s, went {y[-1] - y[0]:.0f} px down of {z['dy']}; slow {np.diff(t)[np.abs(v[1:]) < 40].sum():.2f} s; landing in view {'never' if not len(seen) else f'{T[q] - t[seen[0]]:.2f} s before the leap'};"
               f" gap of the landing at the leap {w.gap(q, z['xl'], z['yl']):.0f}, at the landing {z['g1']:.0f}; right under the rope {w.gap(q, w.rx.get(int(a.nd[q]), z['xl']), z['yl']):.0f}; touched {z['touched']}")
        e = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0]))
        for p, q in zip(e[::2], e[1::2]):
            r = int(a.nd[q - 1])
            if q >= len(T) or T[q - 1] - T[p] < 0.3 or r not in w.tops or w.y[p] - w.tops[r] > 25 or w.y[q - 1] - w.tops[r] > 25:
                continue
            u = w.y[p:q] - w.tops[r]
            m = p + int(np.argmax(u))
            below = [f"{w.mobs[k].kind}@{w.mobs[k].x[n] - w.rx[r]:+.0f},{w.mobs[k].y[n] - w.tops[r]:+.0f}" for k, n in w.at_frame[m] if w.mobs[k].y[n] - w.tops[r] > 60 and abs(w.mobs[k].x[n] - w.rx[r]) < 250]
            up = w.gap(p, w.rx[r], w.tops[r])
            pr(f" 6 {T[p]:.1f} rope {r} {T[q] - T[p]:.1f} s, {u.max():.0f} px down and back; nearest body at the top when it began {up:.0f}, at the end {w.gap(q - 1, w.rx[r], w.tops[r]):.0f}; below:", below)
        for z in Y[s]:
            if z["rope"] or z["unseen"] or z["a"] != 43:
                continue
            i = z["i0"]
            while i > 0 and a.floor[i - 1] in (43, -1, 0) and abs(w.x[i - 1] - z["x0"]) < 100 and z["t0"] - T[i] < 20:
                i -= 1
            n = [w.gap(k, z["xl"], z["yl"]) for k in range(i, z["i0"] + 1, 6)]
            pr(f" 7 {z['t0']:.1f} to {z['b']}: in the last 100 px {z['t0'] - T[i]:.1f} s, casts there {sum(T[i] <= t <= z['t0'] for t in ct)}; the landing point covered (gap <= 15) {np.mean(np.array(n) <= 15):.0%} of it; at the go {z['g0']:.0f}; {'touched' if z['touched'] else ''}")
    (R.L.CAREFUL / "rope_more.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
