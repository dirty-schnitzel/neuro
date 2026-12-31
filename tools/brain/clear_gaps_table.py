"""THE GAPS BETWEEN TWO SHOTS, bot beside user: how long, of what kind, and which piece of them is longer (clear_gaps_lib.py says what a gap and its pieces are).

    python tools/brain/clear_gaps_table.py [--bot 1-40] [--user user]           the simulated ones
    python tools/brain/clear_gaps_table.py --bot H7,H4,H3 --user CF,K3          live
95 %: the visits drawn again (2,000 times), each side by itself. "same mobs": the bot's visits weighed so that they meet as many mobs at arrival as the user's (clear_parts.as_met)."""
import argparse
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_lib as G  # noqa: E402

PIECES = ("land", "none_walk", "none_still", "can_walk", "can_still", "later", "lead")
WHAT = ("same", "other", "hit")
BINS = (0.0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0, 1.5, 2.0, 99.0)
KINDS = ("hold", "ground", "place", "move", "back", "fall")


def load(spec: str) -> list:
    out = []
    for s in spec.split(","):
        lo, _, hi = s.partition("-")
        out += [str(i) for i in range(int(lo), int(hi) + 1)] if lo.isdigit() and hi.isdigit() else [s]
    return [G.sim(n) if n == "user" or n.isdigit() else G.live(n) for n in out]


class Side:
    def __init__(self, hunts, rng):
        self.hunts, self.V = hunts, [v for h in hunts for v in G.visits(h)]
        self.at = {(v.hunt, v.n): i for i, v in enumerate(self.V)}
        self.kills = np.array([v.kills for v in self.V], float)
        self.shots = np.array([len(v.casts) for v in self.V], float)
        self.cls = np.minimum([v.mobs for v in self.V], 4).astype(int)
        self.g = [g for h in hunts for g in G.gaps(h)]
        self.i = np.array([self.at[g["v"].hunt, g["v"].n] for g in self.g])
        n = len(self.V)
        self.draw = rng.multinomial(n, np.full(n, 1 / n), size=2000).astype(float)

    def sum(self, value) -> np.ndarray:
        """a number a gap -> its sum a visit"""
        return np.bincount(self.i, np.array([float(value(g)) for g in self.g]), len(self.V))


def told(b, u, xb, xu, per="kills") -> str:
    """bot, user and the difference of the sums xb, xu (a visit) a kill or a shot, and the same with the user's mobs."""
    db, du = getattr(b, per), getattr(u, per)
    r = lambda s, x, d, w: (w @ x) / (w @ d)                                                       # noqa: E731
    one = lambda s: np.ones(len(s.V))                                                              # noqa: E731
    B, U = r(b, xb, db, one(b)), r(u, xu, du, one(u))
    D = r(b, xb, db, b.draw) - r(u, xu, du, u.draw)

    def met(wb, wu):
        nb, nu = (np.stack([(w * (s.cls == j)).sum(-1) for j in range(5)], -1) for w, s in ((wb, b), (wu, u)))
        with np.errstate(divide="ignore", invalid="ignore"):
            f = np.where(nb > 0, nu / nb, 0.0)
        return wb * f[..., b.cls]
    M = r(b, xb, db, met(one(b), one(u))) - U
    DM = r(b, xb, db, met(b.draw, u.draw)) - r(u, xu, du, u.draw)
    q, m = np.percentile(D, [2.5, 97.5]), np.percentile(DM, [2.5, 97.5])
    return f"{B:7.3f}{U:7.3f}  {B - U:+.3f} [{q[0]:+.3f}, {q[1]:+.3f}]{'*' if q[0] * q[1] > 0 else ' '}  {M:+.3f} [{m[0]:+.3f}, {m[1]:+.3f}]{'*' if m[0] * m[1] > 0 else ' '}"


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--bot", default="1-40")
    a.add_argument("--user", default="user")
    a = a.parse_args()
    rng = np.random.default_rng(1)
    b, u = Side(load(a.bot), rng), Side(load(a.user), rng)
    for n, s in (("bot", b), ("user", u)):
        print(f"{n}: hunts {len(s.hunts)}, visits {len(s.V)}, kills {s.kills.sum():.0f}, shots {s.shots.sum():.0f}, gaps {len(s.g)}: " + ", ".join(f"{k} {v}" for k, v in Counter(g["what"] for g in s.g).items()))
    print(f"\n{'SECONDS A KILL':34s}{'bot':>7s}{'user':>7s}  bot - user [95 %]           the same mobs")
    for w in WHAT:
        on = lambda g: g["what"] == w                                                              # noqa: E731,B023
        print(f"{w:34s}" + told(b, u, *(s.sum(lambda g: on(g) * g["w"]) for s in (b, u))))         # noqa: B023
        print(f"{'  gaps a kill':34s}" + told(b, u, *(s.sum(on) for s in (b, u))))                 # noqa: B023
        for p in PIECES:
            print(f"{'  ' + p:34s}" + told(b, u, *(s.sum(lambda g: on(g) * g[p]) for s in (b, u))))   # noqa: B023
        for lo, hi in ((0, 0.1), (0.1, 0.3), (0.3, 0.5), (0.5, 1.0), (1.0, 2.0), (2.0, 99)):
            print(f"{f'  gaps of {lo}-{hi} s':34s}" + told(b, u, *(s.sum(lambda g: on(g) * (lo <= g["w"] < hi) * g["w"]) for s in (b, u))))   # noqa: B023
    print("\nTHE GAPS' LENGTHS, s: n, p10 p25 p50 p75 p90 p95 p99, the mean, the longest; share under 0.03 / 0.1 / 0.2 / 0.3, over 0.5 / 1 s")
    for w in (*WHAT, "all without a hit"):
        for n, s in (("bot", b), ("user", u)):
            x = np.array([g["w"] for g in s.g if g["what"] == w or w[0] == "a" and g["what"] != "hit"])
            print(f"{w:18s}{n:5s}{len(x):6d} " + " ".join(f"{q:.2f}" for q in np.percentile(x, [10, 25, 50, 75, 90, 95, 99])) + f"  {x.mean():.3f}  {x.max():.2f}   " + " ".join(f"{100 * np.mean(x < q):.0f}" for q in (0.03, 0.1, 0.2, 0.3)) + "  " + " ".join(f"{100 * np.mean(x >= q):.1f}" for q in (0.5, 1.0)))
    print("\nTHE KIND OF THE NEXT SHOT, gaps without a hit: share of the gaps %, the gap's mean and p50, by its side; a kill")
    for w in ("same", "other"):
        for k in KINDS:
            o = []
            for s in (b, u):
                q = [g for g in s.g if g["what"] == w]
                x = np.array([g["w"] for g in q if g["q"]["kind"] == k])
                o.append(f"n {len(x):5d} {100 * len(x) / max(1, len(q)):5.1f} %  mean {x.mean() if len(x) else 0:.3f} p50 {np.median(x) if len(x) else 0:.3f}")
            print(f"  {w:6s}{k:8s}bot {o[0]}   user {o[1]}   s a kill " + told(b, u, *(s.sum(lambda g: (g["what"] == w and g["q"]["kind"] == k) * g["w"]) for s in (b, u))))      # noqa: B023


if __name__ == "__main__":
    main()
