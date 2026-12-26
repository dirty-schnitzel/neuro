"""PLAN-movement MV-4, measurement C, part 6: THE LOOP CLOSED - the kinds of shot and the staying of the bot's own hunts through the card (today's
brain), from their logs, beside the user's recording of the same map. The kind = the one the brain ASKED for (the log's cast line); the spot = the next
cast within 30 px and 30 px of height of this one (our place on the tick nearest to the cast), as mv_s2_kinds.

    python tools/brain/mv4_c_live.py     -> mv4/c/live.json     (hunts with 40 casts or more under runs/card_hunt)
"""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv4\c")
ROOT = Path(__file__).resolve().parents[2] / "runs" / "card_hunt"
K = {"moving jump-shot": 0, "jump-shot in place": 1, "ground shot": 2, "hold": 3, "backward jump-shot": 4}
USER = {10003061: "K1", 10003062: "K2", 10003111: "K3", 10005063: "K4", 10001011: "N5"}

pool, rows = defaultdict(list), {}
for d in sorted(ROOT.glob("*card_hunt*")):
    log = (d / "log.txt").read_text(encoding="utf-8", errors="replace")
    m = re.search(r"on map (\d+)", log)
    C = [(float(a), k, s, r) for a, k, s, r in re.findall(r"cast at ([\d.]+) s: (moving jump-shot|jump-shot in place|ground shot|hold|backward jump-shot)\S* ?(\w*)[^\n]*-> ([^\n]*)", log)]
    if m is None or len(C) < 40:
        continue
    T, X = [], []
    with open(d / "ticks.jsonl", encoding="utf-8") as fh:
        for ln in fh:
            try:
                o = json.loads(ln).get("obs") or {}
            except ValueError:
                continue
            if o.get("me_map"):
                T.append(o["t"])
                X.append(o["me_map"])
    T, X = np.array(T), np.array(X, float)
    C.sort()
    i = np.clip(np.searchsorted(T, [c[0] for c in C]), 0, len(T) - 1)
    ok = np.abs(T[i] - [c[0] for c in C]) < 0.15
    P = X[i]
    spot = [(bool(np.all(np.abs(P[j + 1] - P[j]) <= 30)), K[C[j][1]]) for j in range(len(C) - 1) if ok[j] and ok[j + 1]]
    n = Counter(K[c[1]] for c in C)
    who = "Beeperz" if "Beeperz" in log[:3000] else "Neuralz"
    marks = "marks" if re.search(r"the area: (?!the whole map)", log) else "whole map"
    r = dict(map=int(m.group(1)), who=who, area=marks, casts=len(C), kinds=[n[j] for j in range(5)], spot=[sum(s for s, _ in spot), len(spot)],
             after_stand=[sum(s for s, k in spot if k in (1, 2, 3)), sum(k in (1, 2, 3) for _, k in spot)])
    rows[d.name] = r
    pool[r["map"], who, marks].append(r)
    print(d.name, r)
out = {}
for key, R in pool.items():
    k = np.sum([r["kinds"] for r in R], 0)
    s, a = np.sum([r["spot"] for r in R], 0), np.sum([r["after_stand"] for r in R], 0)
    out[" ".join(map(str, key))] = z = dict(user=USER.get(key[0]), hunts=len(R), casts=int(k.sum()), kinds=(100 * k / k.sum()).round(1).tolist(), spot=round(100 * s[0] / s[1], 1),
                                           spot_after_standing=round(100 * a[0] / max(1, a[1]), 1))
    print(key, z)
(OUT / "live.json").write_text(json.dumps(dict(hunts=rows, pooled=out), indent=1), encoding="utf-8")
