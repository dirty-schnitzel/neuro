"""W: the cell of w_same.py whose first runs differed (the brain's keys on AT4), with more worlds a tape: first runs, the added ones alone, all.   python tools/sim/w_more.py -> w/more.json"""
import json
import math

import numpy as np

from w_tapes import OUT


def rows(n):
    p = OUT / f"same_tape_AT4_{n}.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]


R, out = {n: rows(n) for n in ("floors", "floors+", "w16", "w16+")}, {}
for what, a, b in (("first", R["floors"], R["w16"]), ("added alone", R["floors+"], R["w16+"]), ("all", R["floors"] + R["floors+"], R["w16"] + R["w16+"]), ("today's first against today's added", R["floors"], R["floors+"])):
    out[what] = {"runs": [len(a), len(b)]}
    for q in ("kills", "exp", "casts", "found", "touches", "hits", "view"):
        x, y = (np.array([np.mean([z[q] for z in v if z["seed"] == s]) for s in range(1, 41)]) for v in (a, b))
        d = y - x
        se = d.std(ddof=1) / math.sqrt(40)
        out[what][q] = [round(float(x.mean()), 2), round(float(y.mean()), 2), round(float(d.mean()), 2), round(float(se), 2), round(float(d.mean() / se), 1)]
    print(what, out[what])
(OUT / "more.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
