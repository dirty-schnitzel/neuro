"""Movement plan, G2: the forward model as our position THROUGH a hole of the tracker (our tag hidden).

    python tools/nav/mv_g2_holes.py K3 [K1 K2 REF ...] [--plain]      -> G2/holes.json (--plain: the first wave's model, holes_plain.json)

REAL holes: at 30 looks, from the last sighting to the first one after it, >= 0.2 s. The body is the one the model had after its correction at
the last sighting (30 looks, 10 px flag), then run open loop with the user's true keys. BLANKED: made-up holes of 0.35 / 0.75 / 1.5 / 2.5 s in stretches where we were seen
at both ends, 400 drawn of each length (seed 0), so that there are enough and none is chosen by where grass grows; a hit inside is left in and split.
Compared at the first sighting after: dx, dy px (|model - tracker|); right = the same rope, the same floor (or its height within 5 px), or both
in the air within 20 px. Beside it: `still` the last position held; `speed` the last velocity carried on (a line over the last 4
sightings; standing: along x only, the height kept; right floor asks that x is still on it).
What we were doing, the first that fits: hit (the throw, or the HP number less 0.45 s, inside the hole), jump (a jump key-down that took off or a flight
already on at its start), cast (a swing running in it, no jump), rope (on one at its start), walk, still.
"""
import sys

import numpy as np

import mv_g2_better
from mv_g2_lib import A, R, S, V, args, pc, save, track

BIN = ((0.2, 0.5), (0.5, 1.0), (1.0, 2.0), (2.0, 99.0))
KINDS = ("hit", "jump", "cast", "rope", "walk", "still")


def do(tr, e, idx, r, snaps, jobs, hits):
    c, T, pl, me = tr.c, tr.T, tr.place, tr.me
    rows, none = [], 0
    for ja, jb in jobs:
        a, b = int(idx[ja]), int(idx[jb])
        t0, t1 = float(T[a]), float(T[b])
        body = snaps.get(ja)
        if body is None:
            none += 1
        k0, k1 = t0 - tr.lag, t1 - tr.lag
        if ((hits > t0 - 0.03) & (hits < t1 + 0.02)).any():
            kind = "hit"
        elif pl[a] == A or any(k0 - 0.02 < d < k1 - 0.03 and not tr.pinned(d) for d, _ in c.pr["shift"]):
            kind = "jump"
        elif any(p[0] < k1 and p[1] > k0 for p in tr.pins):
            kind = "cast"
        elif pl[a] == R:
            kind = "rope"
        elif any(d < k1 and u > k0 for k in ("left", "right") for d, u in c.pr[k]):
            kind = "walk"
        else:
            kind = "still"
        x1, y1, p1, n1 = me[b, 0], me[b, 1] - tr.off, int(pl[b]), int(tr.node[b])

        def right(p, n, x, y):
            if p1 == S:
                return p == S and (n == n1 or abs(y - y1) <= 5)
            if p1 == R:
                return p == R and n == n1
            return p == A and max(abs(x - x1), abs(y - y1)) <= 20
        row = dict(t=round(t0, 2), dur=round(t1 - t0, 3), kind=kind, start=int(pl[a]), end=p1, node0=int(tr.node[a]), node1=n1)
        if body is not None:
            q = V.M.clone(body)
            q.run(t0, t1)
            row["model"] = [abs(q.x - x1), abs(q.y - y1), bool(right(q.mode, q.node, q.x, q.y))]
        x0, y0, p0, n0 = me[a, 0], me[a, 1] - tr.off, int(pl[a]), int(tr.node[a])
        row["held still"] = [abs(x0 - x1), abs(y0 - y1), bool(right(p0, n0, x0, y0))]
        h = [i for i in range(a, max(0, a - 8), -1) if np.isfinite(me[i, 0]) and pl[i] == p0][:7]
        vx = vy = 0.0
        if len(h) >= 4:
            tt = T[h] - np.mean(T[h])
            vx, vy = float((tt * me[h, 0]).sum() / (tt * tt).sum()), float((tt * me[h, 1]).sum() / (tt * tt).sum())
        if p0 == S:
            vy = 0.0
        x, y = x0 + vx * (t1 - t0), y0 + vy * (t1 - t0)
        ok = right(p0, n0, x, y)
        if ok and p0 == S and n0 in tr.byid:
            ok = tr.byid[n0][1] - 5 <= x <= tr.byid[n0][2] + 5
        row["speed"] = [abs(x - x1), abs(y - y1), bool(ok)]
        rows.append(row)
    return rows, none


def table(rows):
    out = dict(n=len(rows))
    for m in ("model", "held still", "speed"):
        z = [r[m] for r in rows if m in r]
        if z:
            out[m] = dict(n=len(z), dx=pc([v[0] for v in z], 1), dy=pc([v[1] for v in z], 1), right=round(float(np.mean([v[2] for v in z])), 3),
                          use10=round(float(np.mean([v[2] and v[0] <= 10 for v in z])), 3), use20=round(float(np.mean([v[2] and v[0] <= 20 for v in z])), 3))
    return out


def line(name, t):
    print(f"  {name:34s} n {t['n']:4d}", end="")
    for m in ("model", "held still", "speed"):
        if m in t:
            z = t[m]
            print(f" | {m} dx {z['dx']['p50']}/{z['dx']['p90']}/{z['dx']['max']} dy {z['dy']['p50']}/{z['dy']['p90']}/{z['dy']['max']} right {z['right']:.2f} "
                  f"+<=10px {z['use10']:.2f} <=20px {z['use20']:.2f}", end="")
    print()


def main():
    plain = "--plain" in sys.argv
    mv_g2_better.apply("" if plain else "abce")
    for s in args(("K3",)):
        tr, e = track(s)
        idx = np.arange(0, tr.n, 2)
        T, seen = tr.T, tr.place[idx] >= 0
        hits = np.array(sorted([k["t"] if k["t"] else k["hp_t"] - 0.45 for k in e["knock"]]))
        g = np.flatnonzero(np.diff(np.concatenate([[1], seen.astype(int), [1]])))
        real = [(int(p) - 1, int(q)) for p, q in zip(g[::2], g[1::2]) if p > 5 and q < len(idx) - 1 and T[idx[q]] - T[idx[p - 1]] >= 0.2]
        rng = np.random.default_rng(0)
        blank = {}
        for d in (0.35, 0.75, 1.5, 2.5):
            k, z = int(round(d * 30)), []
            for j in rng.permutation(np.arange(60, len(idx) - k - 5)):
                if seen[j] and seen[j - 3:j].all() and seen[j + k] and T[idx[j + k]] - T[idx[j]] < d + 0.1:
                    z.append((int(j), int(j) + k))
                if len(z) == 400:
                    break
            blank[d] = z
        snaps = {ja: None for z in [real, *blank.values()] for ja, _ in z}
        r = V.look(tr, "30", limit=10.0, runs=2, snaps=snaps)
        res = {}
        rows, none = do(tr, e, idx, r, snaps, real, hits)
        print(f"== {s} {'the first wave model' if plain else 'corrected a b c e'}: REAL holes >= 0.2 s {len(rows)}; the model not running at the last sighting {none}")
        big = [("all maps' floors", lambda r: True)]
        if s == "K3":
            big += [("start on node 60", lambda r: r["node0"] == 60), ("not on node 60", lambda r: r["node0"] != 60)]
        for nm, f in big:
            for a, b in BIN:
                z = [x for x in rows if f(x) and a <= x["dur"] < b]
                if z:
                    res[f"real, {nm}, {a}-{b} s"] = t = table(z)
                    line(f"{nm}, {a}-{b} s", t)
        for kind in KINDS:
            for a, b in ((0.2, 0.5), (0.5, 99)):
                z = [x for x in rows if x["kind"] == kind and a <= x["dur"] < b]
                if z:
                    res[f"real, {kind}, {a}-{b} s"] = t = table(z)
                    line(f"{kind}, {a}-{b} s", t)
        for a, b in ((0.2, 0.5), (0.5, 1), (1, 2), (2, 99)):
            z = [x for x in rows if x["kind"] != "hit" and a <= x["dur"] < b]
            if z:
                res[f"real, no hit, {a}-{b} s"] = t = table(z)
                line(f"NO HIT, {a}-{b} s", t)
        z = sorted([x for x in rows if "model" in x and not x["model"][2] or "model" in x and x["model"][0] > 20], key=lambda x: x["dur"])
        print("  the model wrong (floor, or > 20 px):", [(x["t"], x["dur"], x["kind"], x["node0"], x["node1"], round(x["model"][0]), round(x["model"][1])) for x in z])
        res["real rows"] = rows
        for d, jobs in blank.items():
            rr, none = do(tr, e, idx, r, snaps, jobs, hits)
            print(f"  -- BLANKED {d} s: {len(rr)}, not running {none}")
            for nm, z in [("all", rr), ("no hit", [x for x in rr if x["kind"] != "hit"])] + [(k, [x for x in rr if x["kind"] == k]) for k in KINDS]:
                if len(z) >= 5:
                    res[f"blanked {d} s, {nm}"] = t = table(z)
                    line(nm, t)
        save("holes_plain" if plain else "holes", s, res)


if __name__ == "__main__":
    main()
