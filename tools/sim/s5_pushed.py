"""PLAN-simulator STEP 5: IS A MOB THROWN BACK BY A STAR UNDER ITS `pushed`? JenkinsJob2's stars at Dark Stumps (`pushed` 25, a star 19 to 36), and at Stumps (1) beside them: the numbers read
off the recording (n/stars.csv), and whether the tracker saw the mob's hit pose in the 0.35 s after the first number. Kept replay only: no game, no GPU.

    python tools/sim/s5_pushed.py"""
import collections
import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import c_windows as W  # noqa: E402

STARS = Path(r"F:\dev\maple-corpus\work\simulator-plan\n\stars.csv")


def main():
    tape, by = W.Tape("JJ2"), collections.defaultdict(list)
    for r in csv.DictReader(open(STARS, encoding="utf-8")):
        if r["capture"] == "JJ2" and r["number"].isdigit() and r["kind"] in ("Dark Stump", "Stump"):
            by[r["cast_t"], tape.rid(int(r["mob"])), r["kind"]].append((float(r["t0"]), int(r["number"])))
    C = collections.defaultdict(lambda: [0, 0, []])
    for (_, mob, kind), stars in by.items():
        v = tape.tr.get(mob)
        if v is None or len(stars) != 2:
            continue
        t0, best = min(stars)[0], max(n for _, n in stars)
        if v.died is not None and v.died < t0 + 0.9:                            # (its last cast)
            continue
        T = tape.T[v.f]
        a, b = np.searchsorted(T, (t0 - 0.05, t0 + 0.35))
        if b - a < 10:
            continue
        x = v.x[a:b]
        key = kind, "both stars under 25" if best < 25 else "one of 25 or more"
        C[key][0] += any(s == "hit" for s in v.s[a:b])
        C[key][1] += 1
        C[key][2].append(float(np.abs(x - x[0]).max()))
    for k, (hit, n, dx) in sorted(C.items()):
        print(k, f"hit pose seen {hit} of {n}; it moved, px, median {np.median(dx):.0f}")


if __name__ == "__main__":
    main()
