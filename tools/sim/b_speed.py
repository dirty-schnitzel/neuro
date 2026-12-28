"""B: WHAT A SIMULATED SECOND COSTS (the simulator's plan, requirement 11: never slower than the simulator of before, whose own times are in PLAN-simulator, B and step 11). No game, no GPU.

    python tools/sim/b_speed.py plain CELL [--seconds 900] [--procs 1] [--pin]          N runs at once, nothing measured inside them: seconds of a core a run, the simulated seconds a second of the clock
CELL: HHG2 (Neuralz, 13 mobs), L1, AT4 (Beeperz with Haste and Claw Booster, the capacity's formula). --pin: the performance cores only (logical 0-15 of the
i7-12700K). A measurement = `plain CELL --seconds 900 --procs 1 --pin`, three times each, on a quiet PC. The CPU load at the start is printed: a
run beside other work is not one. Rows go to F:/dev/maple-corpus/work/simulator-plan/b/speed.jsonl."""
import argparse
import ctypes
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "brain"), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\b")
BUFFS = ("Haste", "Claw Booster")
CELLS = {"HHG2": ("Neuralz", dict(map_id=10001011, cap=13)), "L1": ("recorded/Beeperz-2026-12-22", dict(map_id=10003061, active=BUFFS)),
         "AT4": ("recorded/Beeperz-2026-12-22", dict(map_id=10005063, active=BUFFS))}


def pin() -> None:
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetProcessAffinityMask(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.c_size_t(0xFFFF))


def busy(s: float = 1.0) -> float:
    """The share of all logical cores at work over `s` seconds."""
    def read():
        v = [ctypes.c_ulonglong() for _ in range(3)]
        ctypes.windll.kernel32.GetSystemTimes(*(ctypes.byref(x) for x in v))
        return [x.value for x in v]
    a = read()
    time.sleep(s)
    b = read()
    idle, total = b[0] - a[0], b[1] - a[1] + b[2] - a[2]
    return round(1 - idle / total, 3)


def make(cell: str, seed: int, **more):
    """A run of a cell, not begun. `more`: `cap` or `tune` of its own."""
    from neuro.sim.run import Run
    from neuro.sim.settings import Character, Player, Settings
    who, kw = CELLS[cell]
    kw = {**kw, **more}
    return Run(Settings(kw["map_id"], Character(who, buffs=list(kw.get("active", ()))), fill=kw.get("cap"), seed=seed, player=Player("brain", {"tune": kw["tune"]} if kw.get("tune") else {})))


def plain(a) -> dict:
    if a.worker is not None:
        t0 = time.perf_counter()
        f = make(a.cell, a.worker)
        t1, c1 = time.perf_counter(), time.process_time()
        f.run(a.seconds)
        print(json.dumps({"seed": a.worker, "made": round(t1 - t0, 3), "wall": round(time.perf_counter() - t1, 3), "cpu": round(time.process_time() - c1, 3), "kills": f.kills}))
        return {}
    t0 = time.perf_counter()
    P = [subprocess.Popen([sys.executable, __file__, "plain", a.cell, "--seconds", str(a.seconds), "--worker", str(a.seed + i)] + (["--pin"] if a.pin else []),
                          stdout=subprocess.PIPE, text=True) for i in range(a.procs)]
    rows = [json.loads(p.communicate()[0].strip().splitlines()[-1]) for p in P]
    wall = time.perf_counter() - t0
    cpu = [r["cpu"] for r in rows]
    return {"mode": "plain", "cell": a.cell, "procs": a.procs, "seconds": a.seconds, "pinned": a.pin, "runs": rows, "cpu a run": round(sum(cpu) / len(cpu), 2),
            "ms a simulated second": round(1000 * sum(cpu) / len(cpu) / a.seconds, 2), "times real time, one run": round(a.seconds / (sum(r["wall"] for r in rows) / len(rows)), 1),
            "simulated s a second, all": round(a.procs * a.seconds / max(r["wall"] for r in rows), 1), "wall with the start": round(wall, 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("mode", choices=["plain"])
    ap.add_argument("cell", choices=CELLS)
    ap.add_argument("--seconds", type=float, default=900.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--procs", type=int, default=1)
    ap.add_argument("--pin", action="store_true")
    ap.add_argument("--worker", type=int, default=None, help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.pin:
        pin()
    if a.worker is not None:
        plain(a)
        return
    load = busy()
    r = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "load before": load, "pid": os.getpid(), **plain(a)}
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "speed.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(r) + "\n")
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
