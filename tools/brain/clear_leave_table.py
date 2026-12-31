"""Tables of the pieces of leaving (clear_leave_lib.py): seconds a kill and a visit, by piece and by way of leaving, bot against user."""
import sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_leave_lib as L  # noqa: E402

D = L.cache("fresh" in sys.argv)
A = {"bot": [v for s in L.BOT for v in D[s]], "user": [v for s in L.USER for v in D[s]]}
if "h3" in sys.argv:
    A["bot"] = D["H3"]
if "new" in sys.argv:
    A["bot"] = [v for s in L.NEW for v in D[s]]
if "sim" in sys.argv:
    M = L.sim_cache("fresh" in sys.argv)
    A = {"bot": [v for s, V in M.items() if s != "user" for v in V], "user": M["user"]}
if "simlive" in sys.argv:
    A["user"] = [v for s in L.USER for v in D[s]]
for w, V in A.items():
    S = [v for v in V if v["c"]]
    a = np.array([v["after"] for v in S])
    print(f"{w}: visits {len(V)}, with a shot {len(S)}, without a kill {sum(v['nk'] == 0 for v in V)} ({sum(v['nk'] == 0 for v in S)} of them with a shot), kills {sum(v['nk'] for v in V)}; "
          f"after: sum {a.sum():.0f} s, mean {a.mean():.2f}, p10/25/50/75/90 {np.percentile(a, [10, 25, 50, 75, 90]).round(2)}, max {np.sort(a)[-5:].round(1)}")
rows = lambda V: np.array([[v["P"][p] if v["c"] else 0 for p in L.PIECES] + [v.get("after", 0), v["nk"]] for v in V], float)  # noqa: E731
B, U = rows(A["bot"]), rows(A["user"])
print(f"\n{'piece':16s}| s a kill: bot  user  diff [95 %]          | s a visit: bot  user  diff [95 %]          | share of visits with it, bot user | median when there | p90 when there")
for i, p in enumerate(L.PIECES + ["ALL"]):
    k = L.boot(B, U, lambda q: q[:, i].sum() / q[:, -1].sum())
    m = L.boot(B, U, lambda q: q[:, i].mean())
    f = lambda q: q[q[:, i] > 0.02, i] if (q[:, i] > 0.02).any() else np.zeros(1)  # noqa: E731
    print(f"{p:16s}| {B[:, i].sum() / B[:, -1].sum():8.3f} {U[:, i].sum() / U[:, -1].sum():6.3f} {k[0]:+.3f} [{k[1]:+.3f}, {k[2]:+.3f}] | {B[:, i].mean():8.3f} {U[:, i].mean():6.3f} {m[0]:+.3f} [{m[1]:+.3f}, {m[2]:+.3f}] | "
          f"{100 * len(f(B)) / len(B):3.0f} {100 * len(f(U)) / len(U):3.0f} | {np.median(f(B)):.2f} {np.median(f(U)):.2f} | {np.percentile(f(B), 90):.2f} {np.percentile(f(U), 90):.2f}")
print("\nby way of leaving (visits with a shot)")
for h in L.WAYS:
    o = []
    for w in ("bot", "user"):
        S = [v for v in A[w] if v["c"] and v["how"] == h]
        a, d = np.array([v["after"] for v in S]), np.array([abs(v["xo"] - v["xe"]) for v in S])
        kl = sum(v["nk"] for v in A[w])
        o.append(f"{w:4s} n {len(S):3d} ({100 * len(S) / sum(bool(v['c']) for v in A[w]):3.0f} %) after mean {a.mean() if len(a) else 0:.2f} med {np.median(a) if len(a) else 0:.2f} p90 {np.percentile(a, 90) if len(a) else 0:.2f} s a kill {a.sum() / kl:.3f} "
                 f"|xo-xe| med {np.median(d) if len(d) else 0:4.0f} mean {d.mean() if len(d) else 0:4.0f}  " + " ".join(f"{p[:9]}:{sum(v['P'][p] for v in S) / max(1, len(S)):.2f}" for p in L.PIECES))
    print(f"{h:11s} " + ("\n" + " " * 12).join(o))
