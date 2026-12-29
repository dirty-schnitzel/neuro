"""THE FIRST SHOT AFTER ARRIVING, by the way we came; THE CYCLE of every kind of shot; WHERE THE MOBS STAND while none is in the band. (clear_gaps_lib.py)

    python tools/brain/clear_gaps_more.py --bot 1-40 --user user [--part arrive|cycle|none]"""
import argparse
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_cases as C  # noqa: E402
import clear_gaps_lib as G  # noqa: E402
import clear_gaps_table as T  # noqa: E402

f = lambda v: (f"n {len(v):5d} " + " ".join(f"{x:5.2f}" for x in np.percentile(v, [10, 25, 50, 75, 90])) + f" mean {np.mean(v):.3f}") if len(v) else "n     0"       # noqa: E731


def way(h, v) -> str:
    """How we came onto this ground: rope's top (hanging or let go within 0.35 s before the first stand, from below) | rope down | down (the feet come down 15 px or more from the stand before) | up | level"""
    i = G.at(h, v.ta)
    j = i
    while j > 0 and h.t[i] - h.t[j] < 3 and h.place[j - 1] != "s" or j == i and j > 0:
        j -= 1
    P = h.place[j:i]
    if "r" in P:
        k = j + int(np.flatnonzero(P == "r")[-1])
        if h.t[i] - h.t[k] < 0.35:
            return "rope's top" if h.y[k] <= h.y[i] + 25 and h.y[max(0, k - 5)] >= h.y[i] - 2 else "off a rope"
        return "off a rope"
    dy = h.y[i] - h.y[max(0, j - 1)] if len(P) else 0
    return "walked" if not len(P) else "down" if dy > 15 else "up" if dy < -15 else "level"


def arrivals(h) -> list:
    out = []
    for v in G.visits(h):
        if not v.casts:
            continue
        c = v.casts[0]
        g = dict(v=v, h=h, w=max(0.0, c["t"] - v.ta), way=way(h, v), q=c)
        g.update(G.pieces(h, v.ta, c) if c["t"] > v.ta else dict.fromkeys(("land", "none_walk", "none_still", "can_walk", "can_still", "later", "lead"), 0.0))
        out.append(g)
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--bot", default="1-40")
    a.add_argument("--user", default="user")
    a.add_argument("--part", nargs="*", default=["arrive", "cycle", "none"])
    a = a.parse_args()
    rng = np.random.default_rng(1)
    b, u = (T.Side(T.load(x), rng) for x in (a.bot, a.user))
    print(f"bot {a.bot} | user {a.user}")
    if "arrive" in a.part:
        for s in (b, u):
            s.g = [g for h in s.hunts for g in arrivals(h)]
            s.i = np.array([s.at[g["v"].hunt, g["v"].n] for g in s.g])
        print("THE FIRST SHOT AFTER ARRIVING, visits with a shot, s: p10 25 50 75 90 | s a kill: bot, user, bot - user [95 %], the same mobs")
        print(f"  {'all':12s}" + T.told(b, u, *(s.sum(lambda g: g["w"]) for s in (b, u))))
        for p in T.PIECES:
            print(f"     {p:11s}" + T.told(b, u, *(s.sum(lambda g: g[p]) for s in (b, u))))                                          # noqa: B023
        for w in ("rope's top", "off a rope", "down", "up", "level", "walked"):
            on = lambda g: g["way"] == w                                                                                         # noqa: E731,B023
            print(f"  {w:12s}" + T.told(b, u, *(s.sum(lambda g: on(g) * g["w"]) for s in (b, u))))                                 # noqa: B023
            for n, s in (("bot", b), ("user", u)):
                x = [g for g in s.g if on(g)]
                has = [g for g in x if any(G.can(g["h"], G.at(g["h"], g["v"].ta)))]
                print(f"       {n:5s}{f([g['w'] for g in x])} ({100 * len(x) / max(1, len(s.g)):.0f} % of the visits) | a mob in the band as we arrive {f([g['w'] for g in has])} | none {f([g['w'] for g in x if g not in has])} | first kinds "
                      + str({k: round(100 * m / max(1, len(x))) for k, m in Counter(g["q"]["kind"] for g in x).most_common(5)}))
        for s in (b, u):
            s.g = [g for h in s.hunts for g in G.gaps(h)]
            s.i = np.array([s.at[g["v"].hunt, g["v"].n] for g in s.g])
    if "cycle" in a.part:
        print("\nTHE CYCLE: a shot's key -> the next shot's key, no hit between, by the kind of the first; the share of the kind among all casts; how often its landing comes after the swing's end, and by how much")
        for k in T.KINDS:
            for n, s in (("bot", b), ("user", u)):
                x = [g for g in s.g if g["what"] != "hit" and g["p"]["kind"] == k]
                allc = [c for v in s.V for c in v.casts]
                late = [g["land"] for g in x if g["land"] > 0.005]
                same = [g["q"]["t"] - g["p"]["t"] for g in x if g["what"] == "same"]
                print(f"  {k:7s}{n:5s} share {100 * np.mean([c['kind'] == k for c in allc]):5.1f} %  cycle {f([g['q']['t'] - g['p']['t'] for g in x])}  same side {f(same)}  lands late {100 * len(late) / max(1, len(x)):4.1f} % by {np.mean(late or [0]):.3f}")
        print("  jump key -> attack key, and the free moment -> the jump key, of jump-shots that follow a shot on the same side within 0.6 s:")
        for n, s in (("bot", b), ("user", u)):
            x = [g for g in s.g if g["what"] == "same" and g["q"]["kind"] in ("place", "move") and g["q"]["jump"] is not None and g["w"] < 0.6]
            print(f"     {n:5s}offset {f([g['q']['t'] - g['q']['jump'] for g in x])} | free -> jump key {f([g['q']['jump'] - g['e'] for g in x])}")
        print("  what follows what, % of the gaps on the same side (bot / user), the mean gap:")
        for p in ("hold", "ground", "place", "move"):
            o = []
            for r in ("hold", "ground", "place", "move"):
                z = []
                for s in (b, u):
                    m = [g["w"] for g in s.g if g["what"] == "same" and g["p"]["kind"] == p and g["q"]["kind"] == r]
                    z.append((100 * len(m) / max(1, sum(g["what"] == "same" for g in s.g)), np.mean(m or [0])))
                o.append(f"{r} {z[0][0]:.1f}/{z[1][0]:.1f} ({z[0][1]:.2f}/{z[1][1]:.2f})")
            print(f"     {p:7s}-> " + "  ".join(o))
    if "none" in a.part:
        print("\nAT THE SWING'S END NO MOB IN THE BAND: where the nearest one that will live stands (our own height +-70 px), and what was shot at in the end")
        for n, s in (("bot", b), ("user", u)):
            x = [g for g in s.g if g["what"] != "hit" and C.case(g) in ("nothing", "walk to it", "walk off")]
            c, far = Counter(), []
            for g in x:
                i = G.at(g["h"], g["e"])
                m = G.nearest(g["h"], i)
                d = m[0][0] if m else None
                c["too near (under 65 px)" if d is not None and d < 80 else "too far (over 390)" if d is not None and d > 390 else "in reach by x, hidden or off in height" if d is not None else "none at our height"] += 1
                if d is not None and d > 390:
                    far.append(d)
            print(f"  {n:5s}n {len(x)} {dict(c)}; how far {f(far)}; the shot's mob: the same as before {100 * np.mean([g['q']['target'] == g['p']['target'] for g in x]):.0f} %")


if __name__ == "__main__":
    main()
