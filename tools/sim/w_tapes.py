"""W: THE KEYS OF REAL BRAIN RUNS, kept to be fed to a world without the brain (w_same.py). Runs today's `Floors` (brain, Motor, card delay) and writes, a seed, the keys
its hand sent and the run's own numbers. One process, idle priority.

    python tools/sim/w_tapes.py CELL [--seeds 40] [--seconds 300]       -> F:/dev/maple-corpus/work/simulator-plan/w/tapes/CELL_SEED.json (a seed already there is skipped)
CELL: HHG2 (Neuralz, cap 13), L1, AT4 (Beeperz, Haste and Claw Booster on, the capacity's formula), as b_speed.py. `cuts`: seed 1 only, every moment the world was asked to run to."""
import argparse
import ctypes
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tools" / "brain"), str(ROOT / "tools" / "sim"), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\w")


def idle() -> None:
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)


def main():
    from b_speed import make
    ap = argparse.ArgumentParser()
    ap.add_argument("cell")
    ap.add_argument("--seeds", type=int, default=40)
    ap.add_argument("--seconds", type=float, default=300.0)
    a = ap.parse_args()
    idle()
    for seed in range(1, a.seeds + 1):
        p = OUT / "tapes" / f"{a.cell}_{seed}.json"
        if p.exists():
            continue
        t = time.process_time()
        f, cuts = make(a.cell, seed), []
        if seed == 1:
            world = f._world
            f._world = lambda until: (cuts.append(until), world(until))
        f.run(a.seconds)
        row = {"cell": a.cell, "seed": seed, "seconds": a.seconds, "stop": f.stop, "died": f.died, "fell": f.fell, "kills": f.kills, "casts": len(f.casts),
               "found": sum(c["target"] is not None for c in f.casts), "touches": len(f.touches), "hits": f.hits_taken, "end": [f.wt, f.sim.b.x, f.sim.b.y],
               "keys": [(e["t"], e["role"], e["down"]) for e in f.sent], "cuts": cuts}
        p.write_text(json.dumps(row), encoding="utf-8")
        print(a.cell, seed, {k: row[k] for k in ("kills", "casts", "found", "touches", "hits", "stop", "fell")}, len(f.sent), "keys", round(time.process_time() - t, 1), "s cpu", flush=True)


if __name__ == "__main__":
    main()
