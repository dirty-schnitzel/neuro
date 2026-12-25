"""W: what the grid's step does to the results: the same seeds, keys and worlds at 5 ms, 8 ms and 1/60 s, run by run (rows of w_same.py).    python tools/sim/w_steps.py  -> w/steps.json"""
import json
import math

import numpy as np

from w_tapes import OUT

out = []
for mode in ("player", "tape"):
    for cell in ("HHG2", "L1", "AT4"):
        R = {w: [json.loads(x) for x in (OUT / f"same_{mode}_{cell}_{w}.jsonl").read_text(encoding="utf-8").splitlines()] for w in ("w5", "w8", "w16")}
        for w in ("w8", "w16"):
            r = {"mode": mode, "cell": cell, "step": w, "runs": len(R["w5"]), "runs exactly the same": sum(a["kills"] == b["kills"] and a["x"] == b["x"] and a["touches"] == b["touches"] for a, b in zip(R["w5"], R[w]))}
            for q in ("kills", "exp", "casts", "found", "touches", "hits", "view"):
                a, b = (np.array([z[q] for z in R[k]], float) for k in ("w5", w))
                d = b - a
                r[q] = [round(float(a.mean()), 2), round(float(d.mean()), 2), round(float(d.std(ddof=1) / math.sqrt(len(d))), 2)]
            out.append(r)
            print({k: v for k, v in r.items()})
(OUT / "steps.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
