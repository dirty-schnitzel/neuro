"""The headline differences with their 95 % intervals (events drawn again): bot (three hunts together, and H3 alone) against the user (CF, K3): the next cast after a moment with a mob to shoot,
cut at 3 s (mean) and the median.
    python tools/brain/stall_moments_ci.py"""
import json

import numpy as np

import stall_lib as Z

J = json.load(open(Z.OUT / "moments.json", encoding="utf-8"))["moments"]
Q = json.load(open(Z.OUT / "cycles.json", encoding="utf-8"))
rng = np.random.default_rng(3)
G = {"bot": Z.BOTS, "H3": ("H3",), "CF": ("CF",), "K3": ("K3",)}


def row(nm, V):
    print(nm)
    for g, v in V.items():
        v = np.asarray(v, float)
        b = rng.choice(v, (2000, len(v)))
        m, d = np.minimum(b, 3).mean(1), np.median(b, 1)
        print(f"   {g:4s} n {len(v):5d}  median {np.median(v):.3f} [{np.percentile(d, 2.5):.3f} {np.percentile(d, 97.5):.3f}]  mean cut at 3 s {np.minimum(v, 3).mean():.3f} [{np.percentile(m, 2.5):.3f} {np.percentile(m, 97.5):.3f}]  p10 {np.percentile(v, 10):.2f} p90 {np.percentile(v, 90):.2f} max {v.max():.1f}")


for nm in ("hit, all", "rope's top, a mob to shoot", "another floor, a mob to shoot", "after a jump-shot, a mob to shoot", "swing's end, a mob there", "a mob comes into reach, on the ground"):
    row(nm, {g: [x[2]["cast"] for s in ss for x in J[nm][s]] for g, ss in G.items()})
f = lambda x: x["cyc"] - max(x["sw"], x["land"] or 0)       # noqa: E731
for nm, side in (("run, the next cast the same way", True), ("run, the next cast after a turn", False)):
    row(nm, {g: [f(x) for s in ss for x in Q[s] if x["k"] == "run" and x["side"] in (side, str(side))] for g, ss in G.items()})
