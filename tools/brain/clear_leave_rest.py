"""The rest of the leaving question: a visit's fixed seconds and what more kills a visit are worth; the steps away after the last shot; how even the bot's leaving is beside the user's; the one long simulated case."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_leave_lib as L  # noqa: E402

D, M = L.cache(), L.sim_cache()
G = {"H7+H4": D["H7"] + D["H4"], "H3+new": D["H3"] + [v for s in L.NEW for v in D[s]], "user": D["CF"] + D["K3"], "sim": [v for s, V in M.items() if s != "user" for v in V], "sim user": M["user"]}
rng = np.random.default_rng(1)
print("a visit's seconds that do not grow with its kills: the way there, to the first shot, after the last shot (every visit counted), and a kill")
for w, V in G.items():
    f = np.array([(min(v["ta"] - v["tp"], 30), max(0, v["c"][0][0] - v["ta"]) if v["c"] else v["dur"], v.get("after", 0), v["nk"]) for v in V], float)
    m = f.mean(0)
    ci = np.percentile([(q := f[rng.integers(0, len(f), len(f))])[:, :3].sum() / q[:, 3].sum() for _ in range(400)], [2.5, 97.5])
    print(f"  {w:9s} a visit {m[:3].round(2)} = {m[:3].sum():.2f} s; kills a visit {m[3]:.2f}; a kill {m[:3].sum() / m[3]:.3f} {ci.round(2)}; with the user's 2.91 kills a visit {m[:3].sum() / 2.906:.3f}; the leaving alone {m[2] / m[3]:.3f} -> {m[2] / 2.906:.3f}")

print("\nby the mobs found: seconds after the last shot, a kill")
for w, V in G.items():
    print(f"  {w:9s} " + "  ".join(f"{k if k < 4 else '4+'} found: n {len(q)} kills {np.mean([v['nk'] for v in q]):.2f} fixed {np.mean([min(v['ta'] - v['tp'], 30) + (max(0, v['c'][0][0] - v['ta']) if v['c'] else v['dur']) + v.get('after', 0) for v in q]) / max(.01, np.mean([v['nk'] for v in q])):.2f} s a kill"
                                 for k in range(5) if len(q := [v for v in V if min(4, v["came"]) == k])))

print("\nthe steps away begun or still walked after the last swing's end (live)")
for name, H in (("H7+H4", ("H7", "H4")), ("H3+new", ("H3",) + L.NEW)):
    a, b, st, lost = [], [], 0.0, []
    for s in H:
        z = L.load(s)
        for v in D[s]:
            if not v["c"]:
                continue
            k = [i for i in range(v["ie"], v["b"]) if z.R[i]["terms"].get("step") and z.R[i]["fg"] == "combat"]
            (a if k else b).append(v["after"])
            if k:
                st += sum(z.dt[i] for i in k)
                lost.append((round(v["after"] - abs(v["xo"] - v["xe"]) / 162, 2), s, round(v["e"], 1)))
    kl = sum(v["nk"] for s in H for v in D[s])
    print(f"  {name}: {len(a)} of {len(a) + len(b)} visits; after {np.mean(a):.2f} against {np.mean(b):.2f} s; in the step {st / kl:.3f} s a kill; over the straight walk {sum(x[0] for x in lost) / kl:.3f} s a kill; the longest {sorted(lost, reverse=True)[:6]}")

print("\nhow even it is: standing before the first move, s: share of visits with none (< 0.02 s), p50, p75, p90, max; pauses / hops / buffs on the way out, % of visits with a shot; over the straight walk at 162 px/s: p10 p50 p90")
for w, V in G.items():
    S = [v for v in V if v["c"] and v["how"] not in ("thrown off", "shot's jump")]
    a = np.array([v["P"]["first still"] for v in S])
    o = np.array([v["after"] - abs(v["xo"] - v["xe"]) / 162 for v in S])
    print(f"  {w:9s} none {100 * (a < 0.02).mean():.0f} %, {np.percentile(a, [50, 75, 90]).round(2)}, {a.max():.2f} | " + " ".join(f"{p} {100 * np.mean([v['P'][p] > 0.05 for v in S]):.0f}" for p in ("later still", "hop", "buff", "walk away")) + f" | {np.percentile(o, [10, 50, 90]).round(2)}")

q = L.Sim(L.SIM / "runs" / "as_is_3.pkl")
print("\nas_is_3, 828-907 s:")
last = None
for i in range(q.at(828), q.at(850)):
    if i % 15 == 0:
        print(f"{q.T[i]:.1f}{q.pl[i]}x{q.x[i]:.0f}y{q.y[i]:.0f}", end=" ")
print("\n", [k for k in q.K if 830 < k[0] < 838][:14], [e for e in q.lines if 800 < e[0] < 910][:12], [e[:4] for e in q.ev if 828 < e[1] < 908 and e[0] in ("touch", "cast", "kill", "drink", "buff")][:20])
for i in range(q.at(895), q.at(908)):
    if i % 15 == 0:
        print(f"{q.T[i]:.1f}{q.pl[i]}x{q.x[i]:.0f}y{q.y[i]:.0f}", end=" ")
