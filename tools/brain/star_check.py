"""PLAN-utility 2b-0: checks of star_build.py's cases against the stored files (the pairs' own `rel`).

    python tools/brain/star_check.py
"""
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import star_lib as S  # noqa: E402


def main():
    cases = pickle.load(open(S.OUT / "cases.pkl", "rb"))
    by = defaultdict(list)
    for c in cases["pairs"]:
        if c["rel"] is None:
            continue
        best = None
        for o, s in c["snap"].items():
            if s is None:
                continue
            m = next((m for m in s[2] if m[0] == c["mob"]), None)
            if m is None:
                continue
            ddx = (m[2] - s[0]) * c["f"] - c["rel"][0]
            ddy = (m[3] - s[1]) - c["rel"][1]
            if best is None or abs(ddx) + abs(ddy) < best[0]:
                best = (abs(ddx) + abs(ddy), o, ddx, ddy)
        s = c["snap"].get(c["cast_lag"])
        m = next((m for m in s[2] if m[0] == c["mob"]), None) if s else None
        lagd = None if m is None else ((m[2] - s[0]) * c["f"] - c["rel"][0], (m[3] - s[1]) - c["rel"][1])
        by[c["cap"]].append((best, lagd))
    for n, v in by.items():
        lag = np.array([x[1] for x in v if x[1] is not None])
        bm = Counter(x[0][1] for x in v if x[0] is not None and x[0][0] <= 2)
        print(n, len(v), "at cast lag: |ddx| p50/p90/max", np.percentile(np.abs(lag[:, 0]), [50, 90, 100]).round(1),
              "|ddy|", np.percentile(np.abs(lag[:, 1]), [50, 90, 100]).round(1), "exact at moment:", dict(bm))


if __name__ == "__main__":
    main()
