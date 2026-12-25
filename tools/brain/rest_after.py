"""Why the simulated bot kills a little more a minute of play with short rests (PLAN-utility step 5, the row "kills a minute of play"): its kills by the time
since the last rest ended, and how many live mobs the map holds then, beside the same seeds with no rests. Nothing here is a gate.

    python tools/brain/rest_after.py [--seeds 1-12] [--procs 3]     Neuralz on Henesys Hunting Ground II, `--rest-test`, 10 minutes a run
"""
import argparse
import ctypes
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BINS = ((0, 15), (15, 30), (30, 1e9))
OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\step5")


def one(job):
    seed, rest = job
    sys.path[:0] = [str(ROOT / "tests"), str(ROOT)]
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    from arena_floors import Floors
    f = Floors("Neuralz", map_id=10001011, seed=seed, tune={"utility.rest": rest, "utility.rest_test": rest})
    secs, kills, mobs, end, was = [0.0] * 4, [0] * 4, [0.0] * 4, None, 0
    while f.ticks / f.fps < 600.0 and f.tick():
        r = f.brain.rest
        if r.active:
            end = f.wt
            was = f.kills
            continue
        k = 3 if end is None else next(i for i, (a, b) in enumerate(BINS) if a <= f.wt - end < b)       # (3: before the first rest)
        secs[k] += 1 / f.fps
        kills[k] += f.kills - was
        mobs[k] += sum(m["state"] != "dying" for m in f.mobs) / f.fps
        was = f.kills
    return rest, secs, kills, mobs


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--seeds", default="1-12")
    a.add_argument("--procs", type=int, default=3)
    a = a.parse_args()
    lo, hi = (int(x) for x in a.seeds.split("-"))
    with ProcessPoolExecutor(min(a.procs, 4)) as pool:
        got = list(pool.map(one, [(s, r) for s in range(lo, hi + 1) for r in (True, False)]))
    res = {}
    for rest, names in ((True, ("0-15 s after a rest", "15-30 s", "30 s and later", "before the first rest")), (False, (None, None, None, "no rests"))):
        for i, n in enumerate(names):
            s, k, m = (sum(g[j][i] for g in got if g[0] == rest) for j in (1, 2, 3))
            if n and s:
                res[n] = [round(s), k, round(60 * k / s, 2), round(m / s, 1)]
                print(f"{n:24} {s:6.0f} s  {k:4} kills  {60 * k / s:5.2f} a minute  {m / s:5.1f} live mobs on the map")
    (OUT / "after.json").write_text(json.dumps(res), encoding="utf-8")
