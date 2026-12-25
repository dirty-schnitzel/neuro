"""T: M1 AND M2 WERE PLAYED AT LEVEL 33 (HUD maxima 1210 / 1004, stay.json), not 32: n_check.py's likelihood of the star with the points of level 33,
and Lucky Seven 20 at 140 % (before the patch of 2026-12-09, the user) beside 130 %. One thread.
    python tools/sim/t_m1.py      printed only (n_check's own output file is not touched)"""
import csv, sys  # noqa: E401
from collections import defaultdict
sys.path.insert(0, "tools/sim")
import numpy as np  # noqa: E402
from n_check import D, PDD, STARS, law, points  # noqa: E402
rows = [r for r in csv.DictReader(open(D / "stars.csv", encoding="utf-8")) if r["clean"] == "1" and r["kind"] in PDD]
for cap in ("M1", "M2"):
    v = defaultdict(list)
    for r in rows:
        if r["capture"] == cap:
            v[r["kind"], r["critical"] == "1"].append(int(r["number"]))
    print(cap, {k[0]: len(q) for k, q in v.items() if not k[1]})
    res = []
    for level, dex, ap in ((32, 25, 5), (33, 25, 5), (33, 25, 8), (33, 30, 5), (33, 30, 8)):
        st, dx, _, luk = points(level, dex)
        for ls, star, a in [(x, n, b) for x in (1.3, 1.4) for n, b in STARS.items()]:
            q = sum(float(np.log(np.maximum(law(ls * (19 + a), luk + 9, st + dx + 2 + 2 * ap, PDD[k], c)[np.array(n)] * 0.998 + 0.002 / 400, 1e-12)).sum()) for (k, c), n in v.items())
            res.append((round(q, 1), level, dex, ap, ls, star))
    for r in sorted(res, reverse=True)[:8]:
        print("   loglik, level, DEX, Claw Mastery AP, Lucky Seven, star:", r)
