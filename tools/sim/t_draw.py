"""T: is the draw of a hit's damage U uniform in 0..1 (attack x (1.2 + 0.2 U))? Every whole number's expected share against the seen, pooled over the kinds: chi-square with bins of at least 5. One thread.
    python tools/sim/t_draw.py"""
import json, sys  # noqa: E401
from collections import Counter, defaultdict
sys.path[:0] = ["tools/sim", "."]
import numpy as np  # noqa: E402
import t_lib as TL  # noqa: E402
d = defaultdict(list)
for r in json.loads((TL.OUT / "hits.json").read_text(encoding="utf-8")):
    if r["what"] == "hit" and isinstance(r["kind"], int) and r["s"] not in ("A1", "A2"):
        d[r["who"], r["kind"]].append(r["size"])
U = []
for (w, k), v in sorted(d.items()):
    s = TL.stats(w)
    x = TL.taken(float(TL.mob(k)["PADamage"]), np.linspace(0, 1, 20001), s["DEF"], s["level"])
    v = [q for q in v if x[0] <= q <= x[-1]]
    if len(v) < 9:
        continue
    u = [float((np.mean(x < q) + np.mean(x <= q)) / 2) for q in v]
    U += u
    sd = float(x.std())
    noD = TL.taken(float(TL.mob(k)["PADamage"]), np.linspace(0, 1, 101), s["DEF"] - gear, s["level"]) if (gear := 14) else None
    print(w, TL.mob(k)["name"], len(v), f"mean seen {np.mean(v):.2f} calculated {x.mean():.2f} ({(np.mean(v) - x.mean()) / (sd / len(v) ** .5):+.1f} se); with 14 less defence the range is {noD[0]:.0f}-{noD[-1]:.0f}")
print("all", len(U), "mean of U", round(np.mean(U), 3), "+-", round(0.289 / len(U) ** .5, 3), "thirds", np.histogram(U, [0, .2, .4, .6, .8, 1.0001])[0])
