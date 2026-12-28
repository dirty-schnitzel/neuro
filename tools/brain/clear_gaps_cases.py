"""THE GAPS WITHOUT A HIT BY WHAT WE DID IN THEM, one rule for the bot and the user, live and simulated (clear_gaps_lib.py: the gaps). Nothing of the brain's log is read.

    python tools/brain/clear_gaps_cases.py [--bot 1-40] [--user user]
A gap, by the first line that fits:
  hold          the key kept down: the next cast at the swing's end
  buff          a buff's action in it
  rope          we hung on a rope in it, and came back onto the ground we had left (a visit's gaps have both their shots on one ground)
  nothing       at the swing's end no mob could be shot at (clear_gaps_lib `can`), and we walked under 25 px before the shot: it came to us, came into being, or our star had not killed it after all
  walk to it    the same, and we walked 25 px or more toward the side of the next shot
  walk off      ... or away from it
  step back     a mob could be shot at, and we moved 12 px or more away from the side of the next shot between the swing's end and its key (the next shot turns back, or is a backward one)
  walk on       ... 60 px or more toward it, a mob in reach
  turn          ... less than that, the next shot to the other side
  quick, slow   ... the same side: up to 0.3 s; more
95 %: the visits drawn again."""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_lib as G  # noqa: E402
import clear_gaps_table as T  # noqa: E402

CASES = ("hold", "buff", "rope", "nothing", "walk to it", "walk off", "step back", "walk on", "turn", "quick", "slow")


def case(g) -> str:
    if "case" in g:
        return g["case"]
    h, q, e = g["h"], g["q"], g["e"]
    key = q["jump"] if q["jump"] is not None and q["jump"] < q["t"] else q["t"]
    i, j = G.at(h, e), G.at(h, max(e, key))
    dx = (h.x[j] - h.x[i]) * q["side"]
    b = [a for r, v in h.keys.items() if r.startswith("buff") for a, _ in v if g["p"]["t"] < a < q["t"]]
    if q["held"]:
        c = "hold"
    elif b and g["w"] > 0.5:
        c = "buff"
    elif (h.place[i:j + 1] == "r").any():
        c = "rope"
    elif not any(any(G.can(h, k)) for k in range(max(0, i - 1), min(len(h.t) - 1, i + 3))):
        c = "nothing" if abs(dx) < 25 else "walk to it" if dx > 0 else "walk off"
    elif dx <= -12:
        c = "step back"
    elif dx >= 60:
        c = "walk on"
    elif g["what"] == "other":
        c = "turn"
    else:
        c = "quick" if g["w"] <= 0.3 else "slow"
    g["case"], g["dx"] = c, float(dx)
    return c


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--bot", default="1-40")
    a.add_argument("--user", default="user")
    a = a.parse_args()
    rng = np.random.default_rng(1)
    b, u = (T.Side(T.load(x), rng) for x in (a.bot, a.user))
    print(f"bot {a.bot}: shots {b.shots.sum():.0f}, kills {b.kills.sum():.0f}; user {a.user}: shots {u.shots.sum():.0f}, kills {u.kills.sum():.0f}")
    print(f"{'the gaps without a hit':14s}{'n bot':>7s}{'user':>6s} {'% of the gaps':>14s} {'mean s, p50':>25s}      {'s a kill: bot, user, bot - user [95 %], the same mobs'}")
    nb, nu = (sum(g["what"] != "hit" for g in s.g) for s in (b, u))
    for c in CASES:
        X = [np.array([g["w"] for g in s.g if g["what"] != "hit" and case(g) == c]) for s in (b, u)]
        m = [f"{x.mean():.2f} {np.median(x):.2f}" if len(x) else "   -     " for x in X]
        print(f"{c:14s}{len(X[0]):7d}{len(X[1]):6d} {100 * len(X[0]) / nb:6.1f}{100 * len(X[1]) / nu:7.1f}    {m[0]:>11s} {m[1]:>11s}     " + T.told(b, u, *(s.sum(lambda g: (g["what"] != "hit" and case(g) == c) * g["w"]) for s in (b, u))))   # noqa: B023
    print("all           " + " " * 53 + T.told(b, u, *(s.sum(lambda g: (g["what"] != "hit") * g["w"]) for s in (b, u))))
    print("\na shot instead of a kill")
    for c in CASES:
        print(f"{c:14s}" + T.told(b, u, *(s.sum(lambda g: (g["what"] != "hit" and case(g) == c) * g["w"]) for s in (b, u)), per="shots"))                 # noqa: B023


if __name__ == "__main__":
    main()
