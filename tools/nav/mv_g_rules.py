"""Movement plan, measurement G: the game's movement rules that the forward model stands on, each counted on every
capture (not fitted here): when a rope is caught, a jump key pressed in a swing, a leap with down held, the sideways
speed of a take-off against the direction walked.

    python tools/nav/mv_g_rules.py      -> a print + <out>/G/rules.json
"""
import json

import numpy as np

from mv_g_events import slope
from mv_g_model import A, OUT, R, S, Track1


def main():
    res = {}
    for s in ("REF", "JJ2", "M1", "M2", "M3"):
        tr = Track1(s)
        c, T, me, pl, n = tr.c, tr.T, tr.me, tr.place, tr.n
        # catches from a flight with up down: the vertical speed and the distance where the pull begins
        vys, dxs, rising, other = [], [], [], 0
        for i in range(10, n - 10):
            if not (pl[i] == R and pl[i - 1] == A and (pl[i:i + 8] == R).all() and (pl[i - 6:i] == A).all()):
                continue
            rx = tr.ropes[-1 - tr.node[i]][0] + 1
            v = slope(T, me[:, 0], i - 9, i - 4)
            if v is None:
                continue
            # the pull: the first step toward the rope 2.5 px or more off the flight's own; none in the last frames =
            # caught while crossing its x, where the tracker says `rope` (its 7 px + the key) before the game holds us
            k = next((k for k in range(i - 3, i + 5) if abs((me[k, 0] - me[k - 1, 0]) - v / 60) > 2.5
                      and abs(me[k - 1, 0] - rx) > 4 and abs(me[k, 0] - rx) < abs(me[k - 1, 0] - rx)), None)
            if k is None or not np.isfinite(me[k - 2:k + 1, 1]).all():
                other += 1
                continue
            vys.append((me[k - 1, 1] - me[k - 3, 1]) / 2 * 60 + 1947 / 60)      # at the last free frame
            dxs.append(abs(me[k - 1, 0] - rx))
            if vys[-1] < -90:
                rising.append((round(float(T[i]), 2), round(vys[-1])))
        # a jump key pressed on the ground while a swing runs
        early, held, edge = [0, 0], [0, 0], [0, 0]
        for d, u in c.pr["shift"]:
            if not tr.pinned(d):
                continue
            i = c.at(d + tr.lag)
            if i + 40 > n or not (pl[i - 2:i + 1] == S).all():
                continue
            p = max(p for p in tr.pins if p[0] <= d)
            end = p[1]
            j0, j1 = c.at(end + tr.lag - 0.03), c.at(end + tr.lag + 0.07)
            again = any(end - 0.05 < a <= end + 0.08 and a != d for a, _ in c.pr["shift"])
            if again or d - p[0] < 0.034:
                continue
            took = bool((pl[j0:j1 + 1] == A).any() or (pl[i:j1 + 1] == A).any())
            q = edge if end - d < 0.034 else held if u > end + 0.02 else early
            q[1] += 1
            q[0] += took
        # leaps: a jump key with a side held on a rope
        leap = {"down held": [0, 0], "down not held": [0, 0]}
        for d, u in c.pr["shift"]:
            i = c.at(d + tr.lag)
            if i + 10 > n or pl[i] != R or not (c.held(d, "left") ^ c.held(d, "right")):
                continue
            if me[i, 1] - tr.ropes[-1 - tr.node[i]][1] < 6:
                continue                                # at its top: climbing out
            q = leap["down held" if c.held(d, "down") else "down not held"]
            q[1] += 1
            q[0] += bool((pl[i:i + 9] == A).any())
        v = np.array(vys)
        res[s] = dict(catches=len(v), caught_crossing=other, vy=[round(float(x)) for x in np.percentile(v, [0, 2, 10, 50, 90, 100])],
                      rising=rising, dx=[round(float(x), 1) for x in np.percentile(dxs, [0, 10, 50, 90, 98, 100])],
                      jump_early_released=early, jump_held_past_end=held, jump_last_two_frames=edge, leap=leap)
        r = res[s]
        print(f"{s}: rope catches from the air with a pull {r['catches']} (+ {other} without one): vy at the catch (px/s, + = falling) min/p2/p10/p50/p90/max "
              f"{r['vy']}; rising faster than 90 px/s: {len(rising)} {rising[:6]}; dx min/p10/p50/p90/p98/max {r['dx']}")
        print(f"   a jump key pressed in a swing (over 2 frames before its end) [jumped, n]: let go before the end "
              f"{early}, held past the end {held}; pressed in its last 2 frames {edge}; leaps [left the rope, n] {leap}")
    (OUT / "rules.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
