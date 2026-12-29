"""PACING: stretches of a simulated hunt without a kill in which the bot turns round again and again. Reads the stored runs of clear_runs.py (batches\\*\\runs\\*.pkl); nothing is played here.

    python tools/brain/clear_pace.py find [BATCH ...]       -> OUT\\found.json: every stretch, and each run's EXP and hours
    python tools/brain/clear_pace.py table [--turns 6] [--secs 20]
    python tools/brain/clear_pace.py kinds                  -> OUT\\kinds.json: what each stretch of 20 s and 6 turns is, by the stored run alone, the first that fits:
        wrong key   the path turns more than 0.7 times a second and there are 2 casts or fewer (clear_pace_why.py: in all of these that were played again the model held a climb key we had let go)
        a loop      the same rope taken 3 times running or more with no cast between (clear_pace_loops.py)
        rope wait / stand      still for 5 s or more in one piece, no cast in it: on a rope / on a floor
        else        shots, hits and ways between

A STRETCH = from one kill to the next (or the run's start / end), SECS or more. A TURN = a walk key goes down for the other side than the last one that did (`keys`), and our body really went: `swing` counts
the turns of the path itself, zigzags of 20 px and more. `seen` = the share of looks with a living mob in the picture (the brain also remembers mobs it no longer sees, so no stretch is left out for it)."""
import argparse
import ctypes
import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

CLEAR = Path(r"F:\dev\maple-corpus\work\movement-plan\clear")
OUT = CLEAR / "pace"
LEAST_S = 12.0


def zigzag(x, px: float = 20.0) -> int:
    """How often a path turns round, moves under `px` left out."""
    n, side, far = 0, 0, x[0]
    lo = hi = x[0]
    for v in x:
        if side == 0:
            lo, hi = min(lo, v), max(hi, v)
            if v - lo >= px:
                side, far = 1, v
            elif hi - v >= px:
                side, far = -1, v
        elif (v - far) * side > 0:
            far = v
        elif (far - v) * side >= px:
            n, side, far = n + 1, -side, v
    return n


def stretches(d: dict, least: float = LEAST_S) -> list:
    looks, end = d["looks"], d["looks"][-1][0]
    T = np.array([q[0] for q in looks])
    X = np.array([q[1] for q in looks])
    pl = np.array([q[3] for q in looks])
    kills = [e[1] for e in d["events"] if e[0] == "kill"]
    casts = np.array([e[1] for e in d["events"] if e[0] == "cast"])
    touch = np.array([e[1] for e in d["events"] if e[0] == "touch"])
    walk = [(t, k) for t, k, dn in d["keys"] if dn and k in ("left", "right")]
    turn = np.array([t for (t, k), (_, was) in zip(walk[1:], walk) if k != was])
    out = []
    for a, b in zip([0.0] + kills, kills + [end]):
        if b - a < least:
            continue
        i, j = np.searchsorted(T, (a, b))
        q = looks[i:j]
        if len(q) < 10:
            continue
        on = defaultdict(int)
        for r in q:
            if r[3] == "s":
                on[int(r[4])] += 1
        x, n = X[i:j], lambda v: int(((v > a) & (v < b)).sum())
        out.append({"a": round(a, 2), "b": round(b, 2), "turns": n(turn), "swing": zigzag(x), "casts": n(casts), "touches": n(touch), "x": [round(float(x.min())), round(float(x.max()))],
                    "rope": round(float((pl[i:j] == "r").mean()), 2), "seen": round(sum(r[6] > 0 for r in q) / len(q), 2), "reach": round(sum(bool(r[7]) for r in q) / len(q), 2),
                    "on": dict(sorted(((k, round(v / len(q), 2)) for k, v in on.items()), key=lambda z: -z[1])[:4]), "lines": sum(a <= t <= b for t, _ in d["lines"]), "end": b == end})
    return out


def find(names) -> None:
    f = OUT / "found.json"
    got = json.loads(f.read_text()) if f.exists() else {}
    for b in names or sorted(p.name for p in (CLEAR / "batches").iterdir() if p.name.startswith("1000")):
        d = CLEAR / "batches" / b
        rows = {}
        for ln in (d / "rows.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(ln)
            rows[f"{r['arm']}_{r['seed']}"] = r
        for p in sorted((d / "runs").glob("*.pkl")):
            k = f"{b}/{p.stem}"
            if k in got or p.stem not in rows:
                continue
            with open(p, "rb") as h:
                q = pickle.load(h)
            r = rows[p.stem]
            got[k] = {"batch": b, "arm": r["arm"], "seed": r["seed"], "seconds": r["seconds"], "exp": r["figures"]["EXP an hour"], "stretches": stretches(q)}
        f.write_text(json.dumps(got))
        print(b, len(got), flush=True)


def still(looks, casts) -> tuple:
    """The longest time in one place (12 px) with no cast in it: (seconds, "r" / "s", x, the floor)"""
    best, i = (0.0, "", 0, 0), 0
    for j, q in enumerate(looks):
        while abs(looks[i][1] - q[1]) > 12 or abs(looks[i][2] - q[2]) > 12 or looks[i][3] != q[3] or any(looks[i][0] < c < q[0] for c in casts):
            i += 1
        if q[0] - looks[i][0] > best[0]:
            best = round(q[0] - looks[i][0], 1), q[3], round(q[1]), int(q[4])
    return best


def kinds(turns: int = 6, secs: float = 20.0) -> None:
    from clear_pace_loops import loops
    got, out = json.loads((OUT / "found.json").read_text()), []
    for k, r in sorted(got.items()):
        S = [s for s in r["stretches"] if s["b"] - s["a"] >= secs and s["turns"] >= turns]
        if not S:
            continue
        b, n = k.split("/")
        with open(CLEAR / "batches" / b / "runs" / f"{n}.pkl", "rb") as h:
            d = pickle.load(h)
        L = loops(d)
        for s in S:
            q = [x for x in d["looks"] if s["a"] <= x[0] <= s["b"]]
            w = still(q, [e[1] for e in d["events"] if e[0] == "cast" and s["a"] < e[1] < s["b"]])
            lo = [z for z in L if z["a"] < s["b"] and z["b"] > s["a"]]
            kind = "wrong key" if s["swing"] / (s["b"] - s["a"]) > 0.7 and s["casts"] <= 2 else "a loop" if lo else ("rope wait" if w[1] == "r" else "stand") if w[0] >= 5 else "else"
            out.append({"run": k, "batch": b, "arm": r["arm"], "seed": r["seed"], "kind": kind, "still": w, "loops": lo, **s})
    (OUT / "kinds.json").write_text(json.dumps(out))
    T = defaultdict(list)
    for c in out:
        T[c["batch"], c["arm"], c["kind"]].append(c["b"] - c["a"])
    for (b, a, kind), v in sorted(T.items()):
        print(f"{b[:42]:42s} {a:10s} {kind:10s} {len(v):3d}  {sum(v):6.0f} s, the longest {max(v):.0f}")
    print({k: (len(v), round(sum(v))) for k in ("wrong key", "a loop", "rope wait", "stand", "else") for v in [[c["b"] - c["a"] for c in out if c["kind"] == k]]})


def table(turns: int, secs: float) -> None:
    got = json.loads((OUT / "found.json").read_text())
    by = defaultdict(list)
    for k, r in got.items():
        by[r["batch"], r["arm"]].append((k, r))
    print(f"stretches of {secs:g} s and more with no kill and {turns}+ turns: runs, hours, how many, an hour, seconds in them, share of the time %, the longest | all stretches of {secs:g} s an hour")
    for (b, arm), R in sorted(by.items()):
        h = sum(r["seconds"] for _, r in R) / 3600
        S = [(k, s) for k, r in R for s in r["stretches"] if s["b"] - s["a"] >= secs]
        P = [(k, s) for k, s in S if s["turns"] >= turns]
        L = [s["b"] - s["a"] for _, s in P]
        w = max(P, key=lambda z: z[1]["b"] - z[1]["a"], default=None)
        print(f"{b[:42]:42s} {arm:10s} {len(R):4d} {h:6.1f} {len(P):4d} {len(P) / h:6.2f} {sum(L):7.0f} {sum(L) / h / 36:5.2f}  {max(L, default=0):6.1f} {(w[0].split('/')[1] + ' ' + str(w[1]['a'])) if w else '':20s} | {len(S) / h:5.2f}")


if __name__ == "__main__":
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("find", "table", "kinds"))
    ap.add_argument("names", nargs="*")
    ap.add_argument("--turns", type=int, default=6)
    ap.add_argument("--secs", type=float, default=20.0)
    a = ap.parse_args()
    {"find": lambda: find(a.names), "kinds": lambda: kinds(a.turns, a.secs), "table": lambda: table(a.turns, a.secs)}[a.what]()
