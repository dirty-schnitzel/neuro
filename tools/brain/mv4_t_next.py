"""MV-4 T: (a) the walk through the last kill answered again within 0.6 s: the place at its intent, at the second key, what changed; (b) what holding each decision would do
(`causes`): void / late; (c) the walk-on key to the other side: did it ever act - was it turned back before the body was free; (d) hits of the backward shots from log.txt.
   python tools/brain/mv4_t_next.py L1 HH"""
import json, re, sys
from collections import Counter
import numpy as np
import mv4_t_count as K, mv4_t_attr as A, mv4_t_causes as C
K.idle()
for n in sys.argv[1:]:
    R, D, _ = A.load(n); T = json.load(open(K.OUT / f"causes_{n}.json")); h = (R[-1]["a"] - R[0]["a"]) / 3600
    goal = lambda i: C.wt(R[min(max(i, 0), len(R) - 1)]).get("goal")
    seen = lambda i: frozenset(m[0] for m in R[min(i, len(R) - 1)]["mobs"] if m[5] in ("live", "hit") and m[6])
    c = Counter()
    for x in T:
        if x["cause"].startswith("N."):
            a, b = D[x["i"]], D[x["i"] + 1]
            ga, gb = goal(a.tick + 1), goal(b.tick - 1 if b.src != "go" else b.tick + 1)
            c[x["cause"][:6], "place kept" if ga == gb else "place changed", "mobs seen changed" if seen(a.tick + 1) != seen(b.tick) else "same mobs"] += 1
    print(n, "N:", c.most_common())
    # (c) every walk-on whose side differs from the key before
    W = [(D[i - 1], d, D[i + 1] if i + 1 < len(D) else None) for i, d in enumerate(D) if d.src == "walk-on" and i and D[i - 1].side != d.side]
    never = kept = 0; g = []
    for p, d, nx in W:
        f = R[d.tick]["terms"].get("free_at") or d.t
        g.append(f - d.t)
        up = d.up or 9e9
        if up <= f + .034: never += 1
        else: kept += 1
        if nx and nx.t < f + .3 and nx.side != d.side: c["back within 0.3 s of the free body"] += 1
    print("  walk-ons to the other side", len(W), "/h %.0f" % (len(W) / h), "key before free by s", C.q(g), "up again before the body was free", never, "| the other side again by free + 0.3 s", c["back within 0.3 s of the free body"])
    for pre in ("B", "S", "G", "N", "W", "T"):
        X = [x for x in T if x["cause"].split(".")[0] == pre]
        print("  ", pre, len(X), "void", sum(x["void"] for x in X), "total delay s %.1f" % sum(x["late"] for x in X), "p50 %.2f max %.2f" % (np.median([x["late"] for x in X]), max(x["late"] for x in X)), "| free after the first key s", C.q([x["free"] for x in X]))
    res = {}
    for l in open(K.HUNTS[n] / "log.txt", encoding="utf-8"):
        m = re.search(r"cast at [\d.]+ s: (.+?) (?:left|right) at mob \d+ -> (.+)", l)
        if m: res.setdefault(m[1], Counter())[m[2].strip().split(":")[0]] += 1
    for k, v in res.items(): print("   ", k, sum(v.values()), "hit %.2f" % (v["hit"] / sum(v.values())), dict(v))
    casts = sum(sum(v.values()) for v in res.values())
