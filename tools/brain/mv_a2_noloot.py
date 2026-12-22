"""Movement plan, measurement A2: journeys when a loot run is no act (REF loots by hand, the card captures have a pet: a loot
stop cuts REF's journeys short), and the difference between captures tested by re-sampling 5-minute blocks.
    python tools/brain/mv_a2_noloot.py REF K1 K2     # -> A2/noloot.json, prints
`p50 95 %`: 2,000 re-samples of the capture's 5-minute blocks. `runs`: the approach runs of 0.3 s or less.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mv_a2_lib import OUT, load, q, qs  # noqa: E402
from mv_a_budget import journeys  # noqa: E402

rng, res = np.random.default_rng(0), {}


def ci(J):
    b = {}
    for j in J:
        b.setdefault(int(j["t"] // 300), []).append(j["s"])
    k = list(b.values())
    m = [np.median(np.concatenate([k[i] for i in rng.integers(0, len(k), len(k))])) for _ in range(2000)]
    return [round(float(x), 2) for x in np.percentile(m, [2.5, 97.5])]


for s in sys.argv[1:]:
    a = load(s)
    act = float(a.dt[a.cl != "rest"].sum())
    J = [j for j in journeys(a, (a.t0, a.t1 + 1)) if not j["rest"]]
    ap = [e[2] for e in a.events("approach")]
    r = dict(with_loot=dict(q([j["s"] for j in J]), ci=ci(J)))
    a.lootruns = []
    J = [j for j in journeys(a, (a.t0, a.t1 + 1)) if not j["rest"]]
    r["loot_no_act"] = dict(q([j["s"] for j in J]), ci=ci(J), pct_of_play=round(100 * sum(j["s"] for j in J) / act, 1))
    one = [j["s"] for j in J if j["hops"] == 1]
    r["loot_no_act_one_floor"] = q(one)
    for n, v in (("bound where+how", sum(max(0, j["s"] - np.percentile(one, 25)) for j in J)),):
        r[n + " %"] = round(100 * (act / (act - v) - 1), 1)
    r["approach_runs"] = dict(q(ap), pct_time_in_runs_to_03=round(100 * sum(x for x in ap if x <= .3) / sum(ap), 1), pct_runs_to_03=round(100 * np.mean(np.array(ap) <= .3), 1))
    res[s] = r
    print(s, json.dumps(r, indent=0, default=float).replace("\n", " "))
f = OUT / "noloot.json"
res = {**(json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}), **res}
f.write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
