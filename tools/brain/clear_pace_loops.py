"""THE SAME ROPE AGAIN AND AGAIN, in the stored runs: a rope left for a floor and taken again within BACK_S, no cast between, ROUNDS times running or more.

    python tools/brain/clear_pace_loops.py      -> OUT\\loops.json and a table: per batch and arm the loops, their seconds, the longest; and where they are

A loop: (the rope's x, the floors stood on between, how many rounds, its first and last moment). Only stands of 0.05 s and more on a rope count."""
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_pace as C  # noqa: E402

BACK_S, ROUNDS = 6.0, 3


def loops(d: dict) -> list:
    casts = [e[1] for e in d["events"] if e[0] in ("cast", "touch", "kill")]
    v = []                                      # [rope x, from, to, the floors since the one before]
    on = []
    for q in d["looks"]:
        if q[3] == "r":
            x = round(q[1])
            if v and not on and abs(v[-1][0] - x) <= 12:
                v[-1][2] = q[0]
            else:
                v.append([x, q[0], q[0], on])
                on = []
            v[-1][0] = x                        # (its last look: hung at the rope's own x)
        elif q[3] == "s" and (not on or on[-1] != q[4]):
            on.append(int(q[4]))
    out, k = [], 0
    while k < len(v):
        j = k
        while j + 1 < len(v) and abs(v[j + 1][0] - v[k][0]) <= 3 and v[j + 1][1] - v[j][2] <= BACK_S and v[j + 1][3] and not any(v[j][1] <= c <= v[j + 1][1] for c in casts):
            j += 1
        if j - k + 1 >= ROUNDS:
            out.append({"x": v[k][0], "a": round(v[k][1], 2), "b": round(v[j][2], 2), "rounds": j - k + 1, "on": Counter("-".join(map(str, z[3])) for z in v[k + 1:j + 1]).most_common(1)[0][0]})
        k = max(j, k + 1)
    return out


def main() -> None:
    rows = json.loads((C.OUT / "found.json").read_text())
    got, hours, runs = defaultdict(list), Counter(), Counter()
    for k, r in rows.items():
        b, n = k.split("/")
        with open(C.CLEAR / "batches" / b / "runs" / f"{n}.pkl", "rb") as h:
            L = loops(pickle.load(h))
        hours[b, r["arm"]] += r["seconds"] / 3600
        runs[b, r["arm"]] += 1
        got[b, r["arm"]] += [{**z, "seed": r["seed"]} for z in L]
    (C.OUT / "loops.json").write_text(json.dumps([{"batch": b, "arm": a, "hours": hours[b, a], "loops": v} for (b, a), v in got.items()]))
    where = Counter()
    for (b, a), v in sorted(got.items()):
        s = sum(z["b"] - z["a"] for z in v)
        w = max(v, key=lambda z: z["b"] - z["a"], default=None)
        print(f"{b[:42]:42s} {a:10s} {runs[b, a]:4d} runs: {len(v):3d} loops, {len(v) / hours[b, a]:5.2f} an hour, {s:5.0f} s = {s / hours[b, a] / 36:.2f} %; the longest {w and (w['seed'], w['a'], round(w['b'] - w['a']), w['rounds'], w['x'], w['on'])}")
        for z in v:
            where[b[:8], z["x"], z["on"]] += 1
    for k, n in where.most_common(25):
        print(n, k)


if __name__ == "__main__":
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    main()
