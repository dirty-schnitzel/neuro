"""The simulator's stored hunts read as clear_floor_model.py reads its own, to hold the model against them: python clear_floor_real.py -> floor/real_<map>_<profile>.jsonl and the tables.
"touches", "casts", "visits" (a stand of 0.15 s or more on a ground), "mobs at landing" (true ones), the shares of the time from the stored figures."""
import json
import pickle
from pathlib import Path

import clear_floor_model as M
import numpy as np
from neuro.sim import measures as MS

CLEAR, LIKE = M.OUT.parent, Path(r"F:\dev\maple-corpus\work\sim\likeness_swamp")
B = {(m, p): CLEAR / "batches" / f"{m}_{p.replace('/', '-')}_996" for m in (10003111, 10003061) for p in ("recorded/Beeperz-2026-12-27", "Beeperz")}


def read(f, G, seconds=996.0):
    d = pickle.load(open(f, "rb"))
    ev, V, on = d["events"], [], None
    for q in d["looks"]:
        g = G.get(q[4]) if q[3] == "s" else None
        if g is None:
            continue
        if on is None or on[0] != g:
            on = [g, q[0], q[0]]
            V.append(on)
        on[2] = q[0]
    W = []
    for v in V:
        if v[2] - v[1] >= 0.149:
            if W and W[-1][0] == v[0]:
                W[-1][2] = v[2]
            else:
                W.append(v)
    V = W
    kills = [e for e in ev if e[0] == "kill"]
    dead = {e[3]: e[1] for e in kills}
    born = [(e[1], G.get(e[6]), dead.get(e[2], 1e9)) for e in ev if e[0] == "birth"]
    at = np.array([sum(1 for t0, g, t1 in born if g == v[0] and t0 <= v[1] < t1) for v in V])[1:-1]
    back = [V[i + 1][0] == V[i - 1][0] for i in range(1, len(V) - 1)]
    h = seconds / 3600
    return {"EXP an hour": sum(e[5] for e in kills) / h, "kills an hour": len(kills) / h, "casts a kill": sum(e[0] == "cast" for e in ev) / len(kills), "touches a kill": sum(e[0] == "touch" for e in ev) / len(kills),
            "visits a minute": len(at) / (seconds / 60), "straight back %": 100 * float(np.mean(back)), "mobs at landing": float(at.mean()), "landings on 0-1 %": 100 * float(np.mean(at <= 1)),
            "secs by ground": {str(g): round(sum(v[2] - v[1] for v in V if v[0] == g), 1) for g in {v[0] for v in V}}}, V


if __name__ == "__main__":
    import re
    for (m, p), d in B.items():
        G = {n: g.id for n, g in MS.grounds(m).items()}
        T = {}
        out = M.OUT / f"real_{m}_{p.replace('/', '-')}.jsonl"
        have = {(r["rule"], r["seed"]): r for r in map(json.loads, out.read_text().splitlines())} if out.exists() else {}
        L = [(q.stem.rsplit("_", 1), q) for q in sorted((d / "runs").glob("*.pkl"))]
        if m == 10003111 and "recorded" not in p:
            pass
        if m == 10003111 and "recorded" in p:
            L += [((a, s), LIKE / "runs" / f"{a}_{s}.pkl") for a in ("as_is", "loop", "finish", "path0") for s in range(1, 41)]
        if m == 10003111 and "recorded" not in p:
            L += [((a, s), LIKE / "runs" / f"{a}_{s}.pkl") for a in ("haste1",) for s in range(1, 21)]
        for (a, s), q in L:
            if (a, int(s)) not in have and q.exists():
                r = {"rule": a, "seed": int(s), **read(q, G)[0]}
                have[a, int(s)] = r
                with open(out, "a") as o:
                    o.write(json.dumps(r) + "\n")
        for r in have.values():
            T.setdefault(r["rule"], []).append(r)
        print(m, p)
        for a, v in T.items():
            print(f"  {a:10s}{len(v):4d} " + " ".join(f"{k} {np.mean([r[k] for r in v]):.2f}" for k in list(v[0])[2:-1]))
            c = {}
            for r in v:
                for g, x in r["secs by ground"].items():
                    c[g] = c.get(g, 0) + x / len(v) / 9.96
            print("             share of the time stood by ground, %:", {g: round(x, 1) for g, x in sorted(c.items(), key=lambda q: -q[1]) if x > 0.5})
