"""Like against like: the seconds after the last shot in the same cell (ground, where it goes; ground, mobs found on coming), the way on after leaving, going straight back, and the living mobs left behind
(clear_leave_lib.py)."""
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_leave_lib as L  # noqa: E402

D, M = L.cache(), L.sim_cache()
G = {"H7+H4": D["H7"] + D["H4"], "H3": D["H3"], "new 6": [v for s in L.NEW for v in D[s]], "H3+new": D["H3"] + [v for s in L.NEW for v in D[s]], "sim": [v for s, V in M.items() if s != "user" for v in V],
     "user": D["CF"] + D["K3"], "sim user": M["user"]}
rng = np.random.default_rng(1)


def matched(B, U, key, f):
    b, u = defaultdict(list), defaultdict(list)
    for v in B:
        b[key(v)].append(f(v))
    for v in U:
        u[key(v)].append(f(v))
    k = [q for q in u if len(u[q]) >= 4 and len(b[q]) >= 4]
    w = np.array([len(u[q]) for q in k], float)
    w /= w.sum()
    return sum(a * (np.mean(b[q]) - np.mean(u[q])) for a, q in zip(w, k)), len(k), sum(len(u[q]) for q in k), sum(len(b[q]) for q in k)


print("matched differences bot - user [95 %], weights = the user's visits")
for name, key in (("ground -> next", lambda v: (v["g"], v["to"])), ("ground, found 0-1 / 2 / 3 / 4+", lambda v: (v["g"], min(4, max(1, v["came"]))))):
    for w in ("H7+H4", "H3", "new 6", "H3+new", "sim"):
        u = G["user"]
        for lab, f, sel in (("after, s", lambda v: v["after"], True), ("distance, px", lambda v: abs(v["xo"] - v["xe"]), True), ("kills", lambda v: v["nk"], False)):
            B, U = ([v for v in V if v["c"] and v["how"] != "thrown off"] if sel else V for V in (G[w], u))
            d = matched(B, U, key, f)
            bs = [matched([B[i] for i in rng.integers(0, len(B), len(B))], [U[i] for i in rng.integers(0, len(U), len(U))], key, f)[0] for _ in range(200)]
            print(f"  {name:32s} {w:8s} {lab:14s} {d[0]:+.2f} [{np.percentile(bs, 2.5):+.2f}, {np.percentile(bs, 97.5):+.2f}]  ({d[1]} cells, bot {d[3]}, user {d[2]})")

print("\nfrom the last swing's end to standing on the next ground, s: mean of (on the platform, on the way) by way of leaving; and a kill, all visits with a shot")
for w, V in G.items():
    S = [v for v in V if v["c"]]
    kl = sum(v["nk"] for v in V)
    o = [f"{h} n {len(q)} {np.mean([v['after'] for v in q]):.2f} + {np.mean([min(v['tn'] - v['tb'], 30) for v in q]):.2f}" for h in L.WAYS if len(q := [v for v in S if v["how"] == h]) >= 3]
    print(f"  {w:9s} a kill {sum(v['after'] for v in S) / kl:.3f} + {sum(min(v['tn'] - v['tb'], 30) for v in V) / kl:.3f} | " + "; ".join(o))

print("\nstraight back to the ground left before (raised), and what was found")
for w, V in G.items():
    b, o = [v for v in V if v["back"]], [v for v in V if not v["back"]]
    m = lambda q, k: np.mean([v[k] for v in q])  # noqa: E731
    print(f"  {w:9s} back {100 * len(b) / len(V):.0f} % of the visits: found {m(b, 'came'):.2f}, killed {m(b, 'nk'):.2f}, no kill {100 * np.mean([v['nk'] == 0 for v in b]):.0f} % | else found {m(o, 'came'):.2f}, killed {m(o, 'nk'):.2f}, no kill {100 * np.mean([v['nk'] == 0 for v in o]):.0f} %")

print("\nvisits with nothing to shoot on coming:")
for w, V in G.items():
    z = [v for v in V if v["came"] == 0]
    print(f"  {w:9s} {100 * len(z) / len(V):.0f} %; a visit by how many were found 0/1/2/3/4+: " + " ".join(f"{100 * np.mean([min(4, v['came']) == k for v in V]):.0f}" for k in range(5)) + " | left alive, by how it was left: "
          + str(dict(Counter(v["how"] for v in V if v["left"] > 0).most_common())) + f" of {len(V)}")
