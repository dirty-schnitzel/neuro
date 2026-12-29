"""N: did a character change its stars inside a recording? The log likelihood ratio of two stars over the casts in time, the best single stretch for the second one (the largest sum of a run), and how large
such a sum gets by luck alone (the numbers' order shuffled 2,000 times).

    python tools/sim/n_which_star.py JJ2 Subi Wolbi"""
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_check import D, SETS, STARS, law, points  # noqa: E402
from n_fit import PDD  # noqa: E402


def best(x):
    """(the largest sum of a run of x, from, until)"""
    c = np.concatenate([[0.0], np.cumsum(x)])
    low = np.minimum.accumulate(c)
    j = int(np.argmax(c - low))
    return float((c - low)[j]), int(np.argmin(c[:j + 1])), j


def main():
    cap, a, b = sys.argv[1:4]
    _, level, dex, gl, gd, claw, S, ap, _ = SETS[cap]
    st, dx, _, luk = points(level, dex)
    L, R = luk + gl, st + dx + gd + 2 * ap
    rows = sorted((r for r in csv.DictReader(open(D / "stars.csv", encoding="utf-8")) if r["capture"] == cap and r["clean"] == "1" and r["kind"] in PDD), key=lambda r: float(r["cast_t"]))
    f = lambda star, r: law(S * (claw + STARS[star]), L, R, PDD[r["kind"]], r["critical"] == "1")[int(r["number"])] * 0.998 + 0.002 / 400            # noqa: E731
    x = np.array([np.log(f(b, r) / f(a, r)) for r in rows])
    t = np.array([float(r["cast_t"]) for r in rows])
    m, i, j = best(x)
    rng = np.random.default_rng(3)
    luck = np.array([best(rng.permutation(x))[0] for _ in range(2000)])
    print(f"{cap}: {len(x)} stars; all {b} against all {a}: {x.sum():.0f}. The best stretch for {b}: {m:.1f}, {j - i} stars, {t[i]:.0f}-{t[j - 1]:.0f} s of {t[0]:.0f}-{t[-1]:.0f}; by luck p50 / p95 / max "
          f"{np.percentile(luck, 50):.1f} / {np.percentile(luck, 95):.1f} / {luck.max():.1f}; as much by luck in {100 * (luck >= m).mean():.1f} %")
    for q in np.array_split(np.arange(len(x)), 12):
        base = np.array([float((np.arange(1000) * law(S * (claw + STARS[a]), L, R, PDD[rows[k]["kind"]], rows[k]["critical"] == "1")).sum()) for k in q])
        v = np.array([float(rows[k]["number"]) for k in q])
        print(f"   {t[q[0]]:5.0f}-{t[q[-1]]:5.0f} s  n {len(q):3d}  mean hit {100 * (v / base).mean() - 100:+5.1f} % of {a}'s (+-{100 * (v / base).std(ddof=1) / len(q) ** 0.5:.1f}); {b} would be "
              f"{100 * (claw + STARS[b]) / (claw + STARS[a]) - 100:+.0f} %")


if __name__ == "__main__":
    main()
