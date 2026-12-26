"""MV-4 T: the keys-only classes (mv4_t_keys) of the simulated Line 1 hunts (movement-plan\\sim\\runs\\mv3_line1_roam_*.zip), beside the live hunt.  -> t\\sim.json"""
import json, sys, zipfile
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv4_t_count as K, mv4_t_keys as Y
K.idle(); rows = []; H = []; HB = []
for f in sorted(Path(r"F:\dev\maple-corpus\work\movement-plan\sim\runs").glob((sys.argv[1] if len(sys.argv) > 1 else "mv3_line1_roam") + "_*.zip")):
    z = zipfile.ZipFile(f)
    ks = [json.loads(x) for x in z.read("keys.jsonl").decode().splitlines()]
    pr, held = {k: [] for k in ("left", "right", "up", "down", "space", "shift")}, {}
    for e in ks:
        k, d, t = e["key"], e["down"], e["t"]
        if k not in pr: continue
        if d and k not in held: held[k] = t
        elif not d and k in held: pr[k].append((held.pop(k), t))
    pr = {k: sorted(v) for k, v in pr.items()}
    dur = ks[-1]["t"] - ks[0]["t"]; T = Y.sort_turns(pr); c = Counter(x["cls"] for x in T); h = dur / 3600
    v = sorted([(p[0], k) for k in ("left", "right") for p in pr[k]])
    ch = K.chains(K.turns(v))
    rows.append([len(T) / h] + [c[k] / h for k in Y.CLS] + [len(pr["space"]) / h / 60, len(K.turns(v, 2.)) / h, sum(x > 1 for x in ch) / h])
    H += [x["held"] for x in T if x["cls"] == "after shot"]
a = np.array(rows)
for i, k in enumerate(("all",) + Y.CLS + ("attack presses/min", "window 2 s", "chains 2+")):
    print(f"{k:20s} n{len(a)} mean {a[:, i].mean():.0f}  min/p10/p50/p90/max", "/".join("%.0f" % x for x in np.percentile(a[:, i], (0, 10, 50, 90, 100))))
json.dump(a.tolist(), open(K.OUT / ("sim_%s.json" % (sys.argv[1] if len(sys.argv) > 1 else "line1")), "w"))
