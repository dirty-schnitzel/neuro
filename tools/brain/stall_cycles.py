"""PART A, the budget by the CAST CYCLE: play = the casts x (swing + the gap to the next cast). Every gap is put under the first that fits:
    break     a rest, a pause or a hole of play inside it
    rope      we were on a rope in it                 floor     we came to another floor in it, no rope
    hit       a mob's hit from this cast's key to the next (none of the above)
    buff      a buff's key in it                      empty     no mob to shoot (stall_moments.py's SHOOT) for over a third of it
    move      a walk of over 60 px in it (net or not: the ground covered beyond the hop), a mob there
    run       the rest: the next cast from about here, a mob there all the time
What if the bot's gaps of one group were the user's (their mean a gap, or their share too): casts a minute = 60 / mean cycle.

    python tools/brain/stall_cycles.py           -> stalls/cycles.txt, cycles.json
"""
import json
import sys
from collections import defaultdict

import numpy as np

import stall_lib as Z
from stall_moments import grid, pc

GROUPS = ("rope", "floor", "hit", "buff", "empty", "move", "run")


def kind(c):
    k = c[3].get("asked") or ""
    if c[3].get("user"):
        return {"held": "hold"}.get(c[3]["user"]["kind"], c[2])
    return "hold" if k.startswith("hold") else c[2]


def gaps(z):
    g, T = grid(z), z.T
    out = []
    ht = [h["t"] for h in z.hits]
    fl = [(f["t1"], f) for f in z.F]
    for a, b in zip(z.C, z.C[1:]):
        i, j = z.at(a[0]), z.at(b[0])
        s, e = np.searchsorted(g.t, a[0] + a[1]), np.searchsorted(g.t, b[0])
        q = dict(t=a[0], cyc=b[0] - a[0], sw=a[1], gap=b[0] - a[0] - a[1], a=kind(a), b=kind(b))
        if not z.play[i:j + 1].all() or (np.diff(T[i:j + 1]) > 0.5).any():
            continue
        c = g.c[s:e]
        path = float(np.abs(np.diff(z.x[z.at(a[0] + a[1]):j + 1])).sum()) if q["gap"] > 0 else 0.0
        if (z.pl[i:j] == "r").any():
            k = "rope"
        elif any(a[0] < t <= b[0] and f["a"] != f["b"] and abs(f["dy"]) > 12 for t, f in fl):
            k = "floor"
        elif any(a[0] - 0.05 <= t < b[0] for t in ht):
            k = "hit"
        elif any(a[0] <= t < b[0] for t in z.bufft):
            k = "buff"
        elif len(c) and (~g.shoot[s:e]).mean() > 1 / 3 and q["gap"] > 0.3:
            k = "empty"
        elif path > 60 + 0:
            k = "move"
        else:
            k = "run"
        q.update(k=k, path=path, dead=float(g.dead[s:e].sum() / 60), still=float(np.isin(c, ("stand+", "stand-")).sum() / 60), side=np.sign(b[3]["side"] or 0) == np.sign(a[3]["side"] or 0), gapm=float(g.gap[j]), land=None)
        f = a[3]["f"]
        if f is not None and not z.F[f]["rope"]:
            q["land"] = z.F[f]["t1"] - a[0]
        out.append(q)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    Q = {s: gaps(Z.load(s)) for s in Z.BOTS + Z.USERS}
    M = {s: sum(q["cyc"] for q in Q[s]) / 60 for s in Q}
    print("seconds a minute in the gaps (after the swing) | gaps a minute | p10 p50 p90, mean s a gap | dead s a minute")
    for k in GROUPS:
        print(k)
        for s in Q:
            v = [q for q in Q[s] if q["k"] == k]
            gp = [q["gap"] for q in v]
            print(f"   {s}  {sum(gp) / M[s]:6.2f} | {len(v) / M[s]:6.2f} | {pc(gp)}  {np.mean(gp):5.2f} | {sum(q['dead'] for q in v) / M[s]:5.2f}")
    print("casts a minute, the swings' s a minute:", {s: (round(len(Q[s]) / M[s], 1), round(sum(q["sw"] for q in Q[s]) / M[s], 1)) for s in Q})
    P = {"bot (all three)": sum((Q[s] for s in Z.BOTS), []), **{s: Q[s] for s in Z.USERS}}
    st = lambda v: {k: (len([q for q in v if q["k"] == k]) / len(v), np.mean([q["gap"] for q in v if q["k"] == k])) for k in GROUPS}   # noqa: E731
    S = {n: st(v) for n, v in P.items()}
    sw = np.mean([q["sw"] for q in P["bot (all three)"]])
    base = sw + sum(a * b for a, b in S["bot (all three)"].values())
    print(f"\nWHAT IF, casts a minute: the bot {60 / base:.2f}")
    for u in Z.USERS:
        U, X = S[u], S["bot (all three)"]
        tot = np.mean([q["sw"] for q in P[u]]) + sum(a * b for a, b in U.values())
        print(f"  the user {u}: {60 / tot:.2f}; cycle {base:.3f} against {tot:.3f} s: the difference a cast by group (share x length: of it by length at the bot's share / by share):")
        for k in GROUPS:
            d = X[k][0] * X[k][1] - U[k][0] * U[k][1]
            print(f"     {k:6s} {d:+.3f} s = {100 * d / (base - tot):+4.0f} %   length {X[k][0] * (X[k][1] - U[k][1]):+.3f}  share {(X[k][0] - U[k][0]) * U[k][1]:+.3f}   the bot with their length: {60 / (base - X[k][0] * (X[k][1] - U[k][1])):.2f} casts a minute")
        print(f"     swing  {sw - np.mean([q['sw'] for q in P[u]]):+.3f} s")
    print("\nTHE GAP INSIDE A RUN (group run) by the cast and the next one: n | p10 p50 p90 mean | from the free moment (the later of the swing's end and the landing)")
    for a, b in [(x, y) for x in ("jump", "place", "ground", "hold") for y in ("jump", "place", "ground", "hold")]:
        r = []
        for s in Q:
            v = [q for q in Q[s] if q["k"] == "run" and q["a"] == a and q["b"] == b]
            if len(v) >= 8:
                f = [q["cyc"] - max(q["sw"], q["land"] or 0) for q in v]
                r.append(f"   {s} {len(v):4d} | {pc([q['gap'] for q in v])} {np.mean([q['gap'] for q in v]):5.2f} | {pc(f)}")
        if r:
            print(f"{a} -> {b}")
            print("\n".join(r))
    json.dump(Q, open(Z.OUT / "cycles.json", "w", encoding="utf-8"), default=lambda o: o.item() if hasattr(o, "item") else str(o))


if __name__ == "__main__":
    main()
