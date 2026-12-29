"""How much of the difference in seconds a kill after the last shot is distance, delay, round trips on a rope, visits without a shot, kills a visit (clear_leave_lib.py).
  after / kill = (share of visits with a shot) x (distance / walk speed + round trips + the rest) / (kills a visit): each part's share is its Shapley value - its effect averaged over every order
  the parts can be changed in from the user's to the bot's. 95 %: visits drawn again.
  Distance: |x at the swing's end - x at leaving| = to the nearest point anybody left this ground by + the detour for the destination chosen + the detour for the exit chosen to it."""
import sys
from collections import defaultdict
from itertools import permutations
from math import factorial
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_leave_lib as L  # noqa: E402

D, M = L.cache(), L.sim_cache()
G = {"H7+H4": D["H7"] + D["H4"], "H3": D["H3"], "3 hunts": D["H7"] + D["H4"] + D["H3"], "new 6": [v for s in L.NEW for v in D[s]], "sim": [v for s, V in M.items() if s != "user" for v in V],
     "user": D["CF"] + D["K3"], "sim user": M["user"]}
SPEED = 175.0
OUTS = defaultdict(list)
for V in [G["3 hunts"], G["new 6"], G["user"]]:
    for v in V:
        if v["how"] != "thrown off":
            OUTS[v["g"]].append((v["xo"], v["to"]))
OUTS = {k: (np.array([x for x, _ in q]), np.array([t for _, t in q])) for k, q in OUTS.items()}
PART = ["distance", "rope and back", "the rest", "share with a shot", "kills a visit"]


def row(v):
    if not v["c"]:
        return (0, 0, 0, 0, v["nk"])
    need = abs(v["xo"] - v["xe"]) / SPEED
    r = v["P"]["rope and back"]
    return (need, r, v["after"] - need - r, 1, v["nk"])


def parts(A):
    s = A[:, 3].sum()
    return A[:, 0].sum() / s, A[:, 1].sum() / s, A[:, 2].sum() / s, s / len(A), A[:, 4].mean()


def val(p):
    return p[3] * (p[0] + p[1] + p[2]) / p[4]


def shap(b, u):
    out = np.zeros(5)
    for o in permutations(range(5)):
        p = list(u)
        for i in o:
            q = val(p)
            p[i] = b[i]
            out[i] += val(p) - q
    return out / factorial(5)


rng = np.random.default_rng(1)
for bot, user in (("3 hunts", "user"), ("H7+H4", "user"), ("H3", "user"), ("new 6", "user"), ("sim", "sim user"), ("sim", "user")):
    B, U = np.array([row(v) for v in G[bot]], float), np.array([row(v) for v in G[user]], float)
    s = shap(parts(B), parts(U))
    d = np.array([shap(parts(B[rng.integers(0, len(B), len(B))]), parts(U[rng.integers(0, len(U), len(U))])) for _ in range(200)])
    lo, hi = np.percentile(np.c_[d, d.sum(1)], [2.5, 97.5], axis=0)
    print(f"\n{bot} against {user}: {val(parts(B)):.3f} - {val(parts(U)):.3f} = {s.sum():+.3f} [{lo[-1]:+.3f}, {hi[-1]:+.3f}] s a kill | " + "; ".join(f"{n} {x:+.3f} [{a:+.3f}, {b:+.3f}]" for n, x, a, b in zip(PART, s, lo, hi)))
    print("   parts:", "bot", np.round(parts(B), 3), "user", np.round(parts(U), 3))

print("\nthe distance, px, visits with a shot (thrown off left out): mean (median)")
print(f"{'':10s}{'n':>5s} {'taken':>12s} {'at the key':>12s} {'nearest out':>12s} {'+destination':>12s} {'+exit':>12s} | moved toward it in the last swing, mean | shots from the air % | walk speed p50 p90 of 'walk on' looks | need/taken time")
for w, V in G.items():
    S = [v for v in V if v["c"] and v["how"] != "thrown off"]
    q = []
    for v in S:
        xs, to = OUTS[v["g"]]
        same = xs[to == v["to"]]
        a = np.abs(xs - v["xe"]).min()
        b = np.abs(same - v["xe"]).min() if len(same) else abs(v["xo"] - v["xe"])
        q.append((abs(v["xo"] - v["xe"]), a, b - a, abs(v["xo"] - v["xe"]) - b))
    q = np.array(q)
    f = lambda k: f"{q[:, k].mean():6.0f} ({np.median(q[:, k]):3.0f})"  # noqa: E731
    lng = np.array([v["after"] for v in S])
    print(f"{w:10s}{len(S):5d} {f(0)} {np.mean([abs(v["xo"] - v["xk"]) for v in S]):6.0f} ({np.median([abs(v["xo"] - v["xk"]) for v in S]):3.0f}) {f(1)} {f(2)} {f(3)} | {np.mean([abs(v["xo"] - v["xk"]) - abs(v["xo"] - v["xe"]) for v in S]):+4.0f} px | {100 * np.mean([v["kind"] not in ("ground",) for v in S]):3.0f} % | speed {np.percentile(sum((v["speed"] for v in S), []), [25, 50, 75]).round()} | after>4 s: n {sum(lng > 4)}, {lng[lng > 4].sum() / sum(v['nk'] for v in V):.3f} s a kill")
print("\nkills a visit and the visits:")
for w, V in G.items():
    nk = np.array([v["nk"] for v in V])
    dur = np.array([v["dur"] for v in V])
    print(f"{w:10s} n {len(V)} kills a visit {nk.mean():.2f}; share 0 / 1 / 2 / 3 / 4+ kills " + " ".join(f"{100 * (nk == k).mean():.0f}" for k in range(4)) + f" {100 * (nk >= 4).mean():.0f} %; no shot {100 * np.mean([not v['c'] for v in V]):.0f} %; "
          f"after, mean by kills 0..4+: " + " ".join(f"{np.mean([v['after'] for v in V if v['c'] and (v['nk'] == k if k < 4 else v['nk'] >= 4)] or [np.nan]):.2f}" for k in range(5)) + f"; left by: " + " ".join(f"{h} {100 * np.mean([v['how'] == h for v in V]):.0f}" for h in L.WAYS))

print("\nmobs on the ground: found on coming, killed, left alive at leaving (seen; the sim: true), a visit")
for w, V in G.items():
    c, k, l, m = (np.array([v.get(q, 0) for v in V], float) for q in ("came", "nk", "left", "left_mem"))
    r = np.random.default_rng(1)
    ci = lambda q: "[{:.2f}, {:.2f}]".format(*np.percentile([q[r.integers(0, len(q), len(q))].mean() for _ in range(600)], [2.5, 97.5]))  # noqa: E731
    print(f"{w:10s} n {len(V):4d} found {c.mean():.2f} {ci(c)}; killed {k.mean():.2f} {ci(k)}; left {l.mean():.2f} {ci(l)} (+{m.mean():.2f} remembered); came during the stay (killed + left - found) {(k + l - c).mean():.2f} {ci(k + l - c)}; "
          f"left one or more {100 * (l > 0).mean():.0f} % of visits; those: thrown off {100 * np.mean([v['how'] == 'thrown off' for v in V if v['left'] > 0]):.0f} %; seconds {np.mean([v['dur'] for v in V]):.1f}")
