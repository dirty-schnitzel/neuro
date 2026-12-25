"""`--no-rest` IS THE OLD BRAIN TO THE LAST KEY (PLAN-utility step 5's gate): the same simulated hunts by two checkouts, every key event compared.

    python tools/brain/rest_same.py run TREE NAME [--procs 4] [--part 1/2]     TREE's brain -> step5/same/NAME.json: a hash of the keys of each run
    python tools/brain/rest_same.py table OLD NEW                              the runs that differ

The runs: Combat's one-floor references (tests/arena.py by arena_gate.py: three characters, seeds 1-20, 300 s each) and 12 on several floors
(tests/arena_floors.py: Neuralz on Henesys Hunting Ground II and Beeperz on Line 1, buffs live, seeds 1-6, 300 s each). An arena that knows no rests (a tree
of before) runs as it is; one that does has them off."""
import argparse
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\step5\same")
JOBS = [("floor", who, s) for s in range(1, 21) for who in ("JenkinsJob2", "the reference", "the final state")] + \
       [("map", w, s) for s in range(1, 7) for w in ("N", "L")]


def one(job):
    tree, (kind, who, seed) = job
    sys.path[:0] = [f"{tree}/tools/brain", f"{tree}/tests", tree]
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    if kind == "floor":
        import arena_gate
        f = arena_gate.WHO[who](seed=seed)
    else:
        from arena_floors import Floors
        f = Floors("Neuralz", map_id=10001011, seed=seed) if who == "N" else Floors("recorded/Beeperz-2026-12-22", map_id=10003061, seed=seed, live_buffs=True)
    f.run(300.0)
    import neuro
    assert Path(neuro.__file__).resolve().is_relative_to(Path(tree).resolve()), neuro.__file__
    keys = [(round(e["t"], 6), e["role"], e["down"]) for e in f.sent]
    row = {"keys": len(keys), "sha": hashlib.sha256(repr(keys).encode()).hexdigest()[:16], "kills": f.kills, "touches": len(f.touches)}
    return f"{kind} {who} {seed}", row


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("what", choices=("run", "table"))
    a.add_argument("a")
    a.add_argument("b")
    a.add_argument("--procs", type=int, default=4)
    a = a.parse_args()
    if a.what == "run":
        with ProcessPoolExecutor(min(a.procs, 4)) as pool:
            got = dict(pool.map(one, [(a.a, j) for j in JOBS]))
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{a.b}.json").write_text(json.dumps(got, indent=1), encoding="utf-8")
        print(a.b, len(got), "runs")
    else:
        x, y = (json.loads((OUT / f"{n}.json").read_text(encoding="utf-8")) for n in (a.a, a.b))
        bad = [k for k in x if x[k]["sha"] != y.get(k, {}).get("sha")]
        print(f"{len(x)} runs, {sum(v['keys'] for v in x.values())} key events; differ: {len(bad)} {bad[:8]}")
        for who in ("JenkinsJob2", "the reference", "the final state"):
            t = [y[k] for k in y if k.startswith(f"floor {who} ")]
            print(f"  {who}: touches a kill {sum(v['touches'] for v in t) / max(sum(v['kills'] for v in t), 1):.3f} (300 s a run)")
