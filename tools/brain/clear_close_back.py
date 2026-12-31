"""AFTER A WALK AWAY FROM A MOB, IS THE NEXT STAR BACK AT ITS SIDE: the user beside the bot, one rule for both (the clearing loop's round 5). Reads clear_close.py's files; nothing here reads the game.

    python tools/brain/clear_close_back.py [--bot ref5 true5]

A WALK AWAY = between two casts, from the body's free moment to the next star's beginning (its jump key, or its attack key from the ground): 12 px or more on the ground, no hop, no rope, no other floor, away from the nearest
living mob at our height that our stars in flight leave alive, its body within 150 px at the free moment. Told apart: that mob still lives when the next star begins, or not (then nobody could go back to it).
BACK = the next star is thrown to the mob's side. 95 %: the minutes drawn again"""
import argparse
import bisect
import glob
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_close_table as T  # noqa: E402

NEAR, LEVEL = 150.0, 60.0


def walks(h) -> list:
    T.kinds(h)
    now, C, out = [r[h.clock] for r in h.rows], h.casts, []
    at = lambda t: min(len(h.t) - 1, int(np.searchsorted(h.t, t)))                            # noqa: E731
    for p, q in zip(C, C[1:]):
        k = bisect.bisect_right(now, p["t"] + 0.03)
        if k >= len(now) or now[k] >= q["t"]:
            continue
        u = max(h.rows[k][6], p["t"] + 0.03)
        begin = q["jump"] if q["jump"] is not None and q["jump"] < q["t"] else q["t"]
        i, j = at(u), at(begin)
        r = h.rows[min(bisect.bisect_left(now, u), len(h.rows) - 1)]
        if u >= begin or r[2] is None or (h.place[i:j + 1] == "r").any() or abs(h.y[j] - h.y[i]) > 60 or any(u - 0.1 < a < begin - 0.15 for a, _ in h.keys.get("jump", [])):
            continue
        near = sorted((max(0.0, abs(m[2] - r[2]) - m[4]), m) for m in r[8] if m[5] and m[6] >= 1 and abs(m[3] - r[3]) < LEVEL)
        if not near or near[0][0] > NEAR:
            continue
        m = near[0][1]
        side = 1 if m[2] >= r[2] else -1
        if -(h.x[j] - h.x[i]) * side < T.MOVED:
            continue
        end = h.rows[min(bisect.bisect_left(now, begin), len(h.rows) - 1)]
        lives = any(w[0] == m[0] and w[5] and w[6] >= 1 for w in end[8])
        out.append(dict(minute=(h.name, int(u // 60)), back=q["side"] == side, at=q["target"] == m[0], lives=lives, kind=q["kind"], off=abs(h.x[j] - h.x[i]), wait=q["t"] - u))
    return out


def told(name: str, H: list) -> None:
    W, mins = [w for h in H for w in walks(h)], sum(h.minutes for h in H)
    for what, v in (("the mob lives", [w for w in W if w["lives"]]), ("all", W)):
        if v:
            by, rng = defaultdict(list), np.random.default_rng(1)
            for w in v:
                by[w["minute"]].append(w["back"])
            K = list(by)
            lo, hi = np.percentile([np.mean([b for k in rng.integers(0, len(K), len(K)) for b in by[K[k]]]) for _ in range(1000)], (2.5, 97.5))
            print(f"  {name:28s}{what:14s} walks away {len(v):4d} = {len(v) / mins:.2f} a minute; BACK {100 * np.mean([w['back'] for w in v]):3.0f} % [{100 * lo:.0f} {100 * hi:.0f}] = {sum(w['back'] for w in v) / mins:.2f} a minute; at that very mob {100 * np.mean([w['at'] for w in v]):.0f} %; "
                  f"backward shots {100 * np.mean([w['kind'] == 'back' for w in v]):.0f} %; px p50 {np.median([w['off'] for w in v]):.0f}, s to the star p50 {np.median([w['wait'] for w in v]):.2f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bot", nargs="*", default=["ref5", "true5"])
    a = ap.parse_args()
    U = {s: T.user(s) for s in ("CFt", "K3t", "K4", "K1", "K2", "REF", "N5")}
    told("user, the Swamp", [U["CFt"], U["K3t"]])
    told("user, Line 1", [U["K1"], U["REF"]])
    told("user, all seven", list(U.values()))
    for m, w in T.MAPS.items():
        for n in a.bot:
            F = sorted(glob.glob(str(T.OUT / f"sim_{n}_{m}_*.pkl")))
            if F:
                told(f"bot {n}, {w}", [T.sim(f) for f in F])
