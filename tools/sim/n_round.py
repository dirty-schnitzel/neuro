"""N: the last few per cent of the damage formula. (1) November (before the patch of 2026-12-09, v3.0.0) with Lucky Seven's old table (140 % at 20). (2) How the game makes a hit whole: cut,
rounded, or rounded up; by the likelihood of all numbers read after the patch, the stars as the user named them (Beeperz Wolbi, the thieves Subi). Nothing else is free.

    python tools/sim/n_round.py"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_check import D, LEVEL_UP_REF, SETS, points  # noqa: E402
from n_fit import PDD, M, W, cdf  # noqa: E402

STAR = {"JJ2": 15, "N5": 15}
OLD = {"M1": 1.40, "M2": 1.40}                                      # the table of the export of 2026-11-28


def law(K, L, R, pdd, crit, shift):
    """P(the number is n), n = 0..999; shift 0: cut, 0.5: to the nearest, 1: up."""
    s = K * 100 / (100 + pdd) * (1.2 if crit else 1.0)
    x = np.arange(1001.0) - shift
    return np.diff(cdf(x, s * (0.8 + R / 100), s * (1 + R / 100), s * W * M * L / 100, s * W * L / 100))


def main():
    rows = [r for r in csv.DictReader(open(D / "stars.csv", encoding="utf-8")) if r["clean"] == "1" and r["kind"] in PDD]
    total = defaultdict(float)
    for who, (cap, level, dex, gl, gd, claw, S, ap, chance) in SETS.items():
        st, dx, _, luk = points(level, dex)
        L, R, K = luk + gl, st + dx + gd + 2 * ap, OLD.get(cap, S) * (claw + STAR.get(cap, 17))
        mine = [r for r in rows if r["capture"] == cap and (cap != "REF" or (float(r["cast_t"]) < LEVEL_UP_REF) == (level == 33))]
        line = []
        for name, shift in (("cut", 0.0), ("nearest", 0.5), ("up", 1.0)):
            ll, seen, calc, var, n = 0.0, 0.0, 0.0, 0.0, 0
            for r in mine:
                pass
            by = defaultdict(list)
            for r in mine:
                by[r["kind"], r["critical"] == "1"].append(int(r["number"]))
            for (kind, crit), v in by.items():
                p = law(K, L, R, PDD[kind], crit, shift)
                v = np.array(v)
                ll += float(np.log(np.maximum(p[v] * 0.998 + 0.002 / 400, 1e-12)).sum())
                if not crit:
                    x = np.arange(1000)
                    m = float((x * p).sum())
                    sd = float(np.sqrt((x * x * p).sum() - m * m))
                    w = len(v) / m                                  # (each kind's mean as a share of its own calculated mean)
                    seen, calc, var, n = seen + v.sum() / m, calc + len(v), var + len(v) * (sd / m) ** 2, n + len(v)
            line.append(f"{name}: {100 * (seen / calc - 1):+.1f} % (+-{100 * np.sqrt(var) / n:.1f}), log likelihood {ll:.0f}")
            if cap not in OLD:
                total[name] += ll
        print(f"{who:15s} attack {claw + STAR.get(cap, 17)}, {100 * OLD.get(cap, S):.0f} %, n {n:4d}   " + "   ".join(line))
    print("after the patch, all together: " + ", ".join(f"{k} {v - max(total.values()):.0f}" for k, v in total.items()), "(0 = the best)")


if __name__ == "__main__":
    main()
