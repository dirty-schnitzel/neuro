"""B: WHAT A SIMULATED SECOND COSTS in today's simulator (and, `plain --engine new`, in neuro/sim), and where it goes (the simulator's plan, requirement 11's baseline). No game, no GPU.

    python tools/sim/b_speed.py split CELL [--seconds 300] [--seed 1] [--pin]           one run, its time split by part (exclusive: a part less the parts in it)
    python tools/sim/b_speed.py plain CELL [--seconds 900] [--procs 1] [--pin] [--engine today|new]    N runs at once, nothing measured inside them: seconds of a core a run, the
                                                                                        simulated seconds a second of the clock
CELL: HHG2 (Neuralz, 13 mobs), L1, AT4 (Beeperz with Haste and Claw Booster, the capacity's formula). --pin: the performance cores only (logical 0-15 of the
i7-12700K). THE BASELINE of requirement 11 = `plain CELL --seconds 900 --procs 1 --pin`, three times each, on a quiet PC. The CPU load at the start is printed: a
run beside other work is not a baseline. Rows go to F:/dev/maple-corpus/work/simulator-plan/b/speed.jsonl."""
import argparse
import ctypes
import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tools" / "brain"), str(ROOT)]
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


def make(cell: str, seed: int, engine: str = "today", **more):
    """A run of a cell, not begun. `more`: `cap` or `tune` of its own."""
    who, kw = CELLS[cell]
    kw = {**kw, **more}
    if engine == "today":
        from arena_floors import Floors
        return Floors(who, seed=seed, **kw)
    from neuro.sim.run import Run
    from neuro.sim.settings import Character, Player, Settings
    options, buffs, world = {"tune": kw["tune"]} if kw.get("tune") else {}, list(kw.get("active", ())), None
    s = Settings(kw["map_id"], Character(who, buffs=buffs), fill=kw.get("cap"), seed=seed, player=Player("brain", options))
    if engine != "new":                 # "old": the engine with today's rules (old_rules.py); "damage", "touches": that half of step 4's calculated
        from old_rules import Old, OldWorld
        s.mobs.hop = False
        world = OldWorld(s, sheet=Old(who, buffs, damage=engine != "damage", touches=engine != "touches"))
    return Run(s, world)


class Split:
    """Exclusive time by part."""

    def __init__(self):
        self.t, self.n, self.stack, self.last = defaultdict(float), defaultdict(int), ["(record)"], time.perf_counter()

    def wrap(self, obj, name: str, part: str) -> None:
        fn, clock = getattr(obj, name), time.perf_counter

        def timed(*a, **k):
            now = clock()
            self.t[self.stack[-1]] += now - self.last
            self.last = now
            self.stack.append(part)
            self.n[part] += 1
            try:
                return fn(*a, **k)
            finally:
                now = clock()
                self.t[part] += now - self.last
                self.last = now
                self.stack.pop()
        setattr(obj, name, timed)


def split(a) -> dict:
    f = make(a.cell, a.seed)
    s = Split()
    for obj, name, part in ((f.brain, "step", "brain"), (f.motor, "tick", "motor"), (f.motor.keys, "pump", "motor"), (f.door, "see", "door"), (f.door, "do", "door"),
                            (f, "_world", "world: the loop, casts, rounds"), (f, "_move", "world: our body"), (f, "_mobs_step", "world: the mobs"),
                            (f.camera, "run", "world: the camera"), (f, "_view", "the picture (state for the brain)"), (f, "_told", "the tracker's place"),
                            (f.late, "look", "the lateness"), (f.late, "step", "the lateness")):
        s.wrap(obj, name, part)
    t0, c0 = time.perf_counter(), time.process_time()
    s.last = t0
    f.run(a.seconds)
    wall, cpu = time.perf_counter() - t0, time.process_time() - c0
    s.t[s.stack[-1]] += time.perf_counter() - s.last
    ms = {k: round(1000 * v / f.seconds, 3) for k, v in sorted(s.t.items(), key=lambda q: -q[1])}
    world = sum(v for k, v in ms.items() if k.startswith("world"))
    return {"mode": "split", "cell": a.cell, "seed": a.seed, "seconds": f.seconds, "wall": round(wall, 2), "cpu": round(cpu, 2), "ms a simulated second": ms,
            "world": round(world, 3), "brain": ms.get("brain"), "all": round(1000 * wall / f.seconds, 3), "mobs": f.cap, "kills": f.kills}


def plain(a) -> dict:
    if a.worker is not None:
        t0 = time.perf_counter()
        f = make(a.cell, a.worker, a.engine)
        t1, c1 = time.perf_counter(), time.process_time()
        f.run(a.seconds)
        print(json.dumps({"seed": a.worker, "made": round(t1 - t0, 3), "wall": round(time.perf_counter() - t1, 3), "cpu": round(time.process_time() - c1, 3), "kills": f.kills}))
        return {}
    t0 = time.perf_counter()
    P = [subprocess.Popen([sys.executable, __file__, "plain", a.cell, "--seconds", str(a.seconds), "--worker", str(a.seed + i), "--engine", a.engine] + (["--pin"] if a.pin else []),
                          stdout=subprocess.PIPE, text=True) for i in range(a.procs)]
    rows = [json.loads(p.communicate()[0].strip().splitlines()[-1]) for p in P]
    wall = time.perf_counter() - t0
    cpu = [r["cpu"] for r in rows]
    return {"mode": "plain", "engine": a.engine, "cell": a.cell, "procs": a.procs, "seconds": a.seconds, "pinned": a.pin, "runs": rows, "cpu a run": round(sum(cpu) / len(cpu), 2),
            "ms a simulated second": round(1000 * sum(cpu) / len(cpu) / a.seconds, 2), "times real time, one run": round(a.seconds / (sum(r["wall"] for r in rows) / len(rows)), 1),
            "simulated s a second, all": round(a.procs * a.seconds / max(r["wall"] for r in rows), 1), "wall with the start": round(wall, 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("mode", choices=["split", "plain"])
    ap.add_argument("cell", choices=CELLS)
    ap.add_argument("--seconds", type=float, default=None)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--procs", type=int, default=1)
    ap.add_argument("--pin", action="store_true")
    ap.add_argument("--engine", choices=["today", "new", "old", "damage", "touches"], default="today")
    ap.add_argument("--worker", type=int, default=None, help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.mode == "split" and a.engine != "today":
        ap.error("split: today's only")
    a.seconds = a.seconds or (300.0 if a.mode == "split" else 900.0)
    if a.pin:
        pin()
    if a.worker is not None:
        plain(a)
        return
    load = busy()
    r = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "load before": load, "pid": os.getpid(), **(split(a) if a.mode == "split" else plain(a))}
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "speed.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(r) + "\n")
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
