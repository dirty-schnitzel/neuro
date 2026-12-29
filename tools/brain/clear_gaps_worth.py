"""THE STEP BACK: what its parts cost beside the user's, with intervals, and whether it keeps the mobs off. (clear_gaps_lib.py; the cases: clear_gaps_cases.py)

    python tools/brain/clear_gaps_worth.py BOT USER         e.g. H7,H4,H3 CF,K3 | 1-40 user"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_cases as C  # noqa: E402
import clear_gaps_lib as G  # noqa: E402
import clear_gaps_table as T  # noqa: E402

BANDS = ((0, 30), (30, 60), (60, 100), (100, 150), (150, 300), (300, 9999))


def turned(g) -> tuple | None:
    """(the key toward the mob down, the key away up) of a step back"""
    D, A = (g["h"].keys.get(k, []) for k in (("right", "left") if g["q"]["side"] > 0 else ("left", "right")))
    t = [a for a, _ in D if g["e"] - 0.1 < a <= g["q"]["t"] + 0.01]
    u = [b for a, b in A if g["p"]["t"] < b <= g["q"]["t"] + 0.05 and a < g["q"]["t"]]
    return (t[-1], u[-1]) if t and u else None


def stand(g) -> float:
    if g["what"] == "hit" or C.case(g) != "step back" or g["q"]["kind"] == "back" or (x := turned(g)) is None:
        return 0.0
    return x[0] - max(x[1], g["e"]) if x[1] > g["e"] else x[0] - g["e"] if x[0] > g["e"] else 0.0


def band(g) -> int:
    m = G.nearest(g["h"], G.at(g["h"], max(g["e"], g.get("landed", 0) or 0)))
    d = m[0][0] if m else 999
    return next(i for i, (a, b) in enumerate(BANDS) if a <= d < b)


rng = np.random.default_rng(1)
b, u = (T.Side(T.load(x), rng) for x in sys.argv[1:3])
print(f"bot {sys.argv[1]} | user {sys.argv[2]}: s a kill, bot, user, bot - user [95 %], the same mobs")
print("steps back a kill                       ", T.told(b, u, *(s.sum(lambda g: g["what"] != "hit" and C.case(g) == "step back") for s in (b, u))))
print("the key away up -> the key back down, s ", T.told(b, u, *(s.sum(stand) for s in (b, u))))
other = {}
for i in range(6):
    v = [g["w"] for g in b.g if g["what"] != "hit" and C.case(g) != "step back" and band(g) == i]
    other[i] = float(np.mean(v)) if v else 0.0
print("a step's gap over another's as near, s  ", T.told(b, u, *(s.sum(lambda g: (g["w"] - other[band(g)]) if g["what"] != "hit" and C.case(g) == "step back" else 0.0) for s in (b, u))))
for n, s in (("bot", b), ("user", u)):
    g = [x for x in s.g if x["what"] != "hit" and C.case(x) not in ("hold", "buff", "rope")]
    y = np.array([bool(((x["h"].hits > x["e"]) & (x["h"].hits < x["e"] + 2.6)).any()) for x in g])
    c, st, k = np.array([band(x) for x in g]), np.array([C.case(x) == "step back" for x in g]), np.array([x["q"]["kind"] for x in g])

    def diff(i):
        """hit within 2.6 s of the swing's end: a step's share less another shot's, by the bands under 150 px, weighed by the steps"""
        o = w = 0.0
        for j in range(4):
            a, z = y[i][(c[i] == j) & st[i]], y[i][(c[i] == j) & ~st[i]]
            if len(a) and len(z):
                o, w = o + len(a) * (a.mean() - z.mean()), w + len(a)
        return o / w if w else np.nan
    d = [diff(rng.integers(0, len(g), len(g))) for _ in range(1000)]
    near = c < 4
    print(f"{n}: a hit on us within 2.6 s of the swing's end, a mob within 150 px: after a step back {100 * y[near & st].mean():.0f} % (n {(near & st).sum()}), else {100 * y[near & ~st].mean():.0f} % (n {(near & ~st).sum()}); "
          f"as near {100 * diff(np.arange(len(g))):+.0f} [{100 * np.nanpercentile(d, 2.5):+.0f}, {100 * np.nanpercentile(d, 97.5):+.0f}] points; the shot after the step a moving jump {100 * y[near & st & (k == 'move')].mean():.0f} % (n {(near & st & (k == 'move')).sum()}), another {100 * y[near & st & (k != 'move')].mean():.0f} % (n {(near & st & (k != 'move')).sum()})")
