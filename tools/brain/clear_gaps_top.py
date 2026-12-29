"""THE FIRST SHOT AT A ROPE'S TOP AND AFTER A LANDING, live, against the brain's log: when it was handed over, with what anchor, and what had been on offer before.

    python tools/brain/clear_gaps_top.py H7,H4,H3 | N3,N1,N2"""
import bisect
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_brain as B  # noqa: E402
import clear_gaps_lib as G  # noqa: E402
import clear_gaps_more as M  # noqa: E402
import clear_gaps_why as W  # noqa: E402

q = lambda v: "n %4d  " % len(v) + (" ".join(f"{x:5.2f}" for x in np.percentile(v, [10, 25, 50, 75, 90])) + f"  mean {np.mean(v):.3f}" if len(v) else "")      # noqa: E731
kills, D = 0, defaultdict(list)
for n in sys.argv[1].split(","):
    h, R = G.live(n), [r for r in B.ticks(n) if r["t"] is not None]
    T = [r["t"] for r in R]
    kills += sum(v.kills for v in G.visits(h))
    for g in M.arrivals(h):
        t0, t1 = g["v"].ta, g["q"]["t"]
        a, b = bisect.bisect_left(T, t0 - 0.6), bisect.bisect_right(T, t1)
        i = next((i for i in range(b - 1, a - 1, -1) if any(x["act"] in W.SHOTS for x in R[i]["acts"])), None)
        if i is None:
            D[g["way"], "?"].append((g["w"], 0, 0, 0, g))
            continue
        x = next(x for x in R[i]["acts"] if x["act"] in W.SHOTS)
        first = next((T[j] for j in range(bisect.bisect_left(T, t0 - 0.05), i + 1) if any(W.is_shot(o["name"]) for o in R[j]["options"])), T[i])
        turn = R[i]["facing"] and x["side"] != R[i]["facing"]
        D[g["way"], x.get("anchor")].append((g["w"], first - t0, T[i] - first, t1 - T[i], g, turn, Counter(W.cause(R[j]) for j in range(bisect.bisect_left(T, t0), i))))
print(sys.argv[1], "kills", kills)
for k, v in sorted(D.items(), key=lambda z: -len(z[1])):
    print(f"{k[0]}, anchor {k[1]}: {sum(x[0] for x in v) / kills:.3f} s a kill, turns {sum(bool(x[5]) for x in v if len(x) > 5)}\n    all {q([x[0] for x in v])}\n    until a shot is on offer {q([x[1] for x in v])}\n    from there to the hand-over {q([x[2] for x in v])}\n    from there to the key {q([x[3] for x in v])}")
    c = Counter()
    for x in v:
        if len(x) > 6:
            c.update(x[6])
    print("    looks before it:", {a: round(m / 30 / kills, 4) for a, m in c.most_common(6)}, "s a kill")
