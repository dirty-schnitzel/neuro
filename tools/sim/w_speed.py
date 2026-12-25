"""W: WHAT A SIMULATED SECOND OF THE WORLD COSTS, in ms of one core. Idle priority; --pin: the performance cores only (logical 0-15). The core's own time
(process_time) is counted, so waiting behind other work does not count, a core shared with it (hyper-threading, its cache, its clock) still does: the load is printed.

    python tools/sim/w_speed.py tapes [CELL ...]            first: the real brain hunts 300 s on the new world at each step -> w/tapes/new_CELL_STEP.json (the keys)
    python tools/sim/w_speed.py all [--reps 7] [--pin] [--cells HHG2 L1 AT4]    today's world, the new one's rows, `reset`, by part, steps a second -> w/speed.json
    python tools/sim/w_speed.py procs [--n 4] [--pin]       steps a second of n processes at once, 12 s

A row plays 300 s of keys that were pressed AT THIS WORLD (its own seed), so the hunt in it is a whole one: kills, touches and all.
  today           `Floors._world` with its brain left out, fed tape CELL_1's keys and moments (its looks cut its steps, as in a real run)
  world           the new one: the keys, nothing read
  world, grid     ... with every grid step made (lazy=False)
  body 1/60       ... with config Body.step_s = 1/60 instead of 8.5 ms
  +obs            ... run to each 1/30 s and `obs()` taken
  parts           +obs with a clock round each part (the clocks cost something themselves: shares, not sums)"""
import argparse
import json
import subprocess
import sys
import time
from collections import defaultdict

import w_tapes as TP
from b_speed import CELLS, busy, pin
from w_tapes import OUT, idle
from w_world import Body, Setup, World

STEPS = {"w5": 0.005, "w8": 0.008, "w16": 1 / 60}


def setup(cell):
    who, kw = CELLS[cell]
    return Setup(who, kw["map_id"], kw.get("active", ()))


def tape(cell, step):
    return json.loads((OUT / "tapes" / f"new_{cell}_{step}.json").read_text(encoding="utf-8"))


def tapes(cells):
    import w_same as SM
    for cell in cells:
        for name, step in STEPS.items():
            f = SM.floors(cell, 2001, SM.OnNew)
            f.put(cell, step, 2001)
            f.run(300.0)
            n = f.new.numbers()
            (OUT / "tapes" / f"new_{cell}_{name}.json").write_text(json.dumps({"seed": 2001, "numbers": n, "keys": [(e["t"], e["role"], e["down"]) for e in f.sent]}), encoding="utf-8")
            print(cell, name, n, flush=True)


def play(w, K, seconds, obs):
    """-> steps made"""
    if not obs:
        for k in K:
            w.key(*k)
        w.run(seconds)
        return 0
    i, n, key, run, look = 0, int(seconds * 30), w.key, w.run, w.obs
    for s in range(1, n + 1):
        t = s / 30
        while i < len(K) and K[i][0] <= t:
            key(*K[i])
            i += 1
        run(t)
        look()
    return n


def timed(fn, reps):
    out = []
    for _ in range(reps):
        c = time.process_time()
        fn()
        out.append(time.process_time() - c)
    return out


def row(v, secs=300.0):
    v = sorted(1000 * x / secs for x in v)
    return {"min": round(v[0], 3), "median": round(v[len(v) // 2], 3), "max": round(v[-1], 3), "n": len(v)}


def today(cell, reps):
    from w_same import Old
    d = json.loads((OUT / "tapes" / f"{cell}_1.json").read_text(encoding="utf-8"))
    out = []
    for _ in range(reps):
        w, i, K = Old(cell, 1), 0, d["keys"]
        c0 = time.process_time()
        for c in d["cuts"]:
            w.run(c)
            if i < len(K) and K[i][0] == c:
                w.f.now[0] = c
                w.f._key(K[i][1], K[i][2])
                i += 1
        out.append(time.process_time() - c0)
    assert w.f.kills == d["kills"]
    return row(out)


def parts(w, K, seed):
    t, stack, last, clock = defaultdict(float), ["the loop"], [0.0], time.perf_counter

    def wrap(fn, part):
        def go(*a):
            now = clock()
            t[stack[-1]] += now - last[0]
            stack.append(part)
            last[0] = now
            r = fn(*a)
            now = clock()
            t[part] += now - last[0]
            last[0] = now
            stack.pop()
            return r
        return go
    names = {"_touches": "touches", "_come": "mobs that come", "_round": "rounds", "_cast": "casts, stars", "_take": "casts, stars", "_land": "casts, stars", "obs": "the observation", "key": "keys"}
    run = Body.run
    for n, p in names.items():
        setattr(w, n, wrap(getattr(w, n), p))
    Body.run = wrap(run, "our body")
    w.reset(seed)
    t.clear()
    try:
        last[0] = clock()
        play(w, K, 300.0, True)
        t[stack[-1]] += clock() - last[0]
    finally:
        Body.run = run
    return {k: round(1000 * v / 300, 3) for k, v in sorted(t.items(), key=lambda q: -q[1])}


def every(a):
    out = json.loads((OUT / "speed.json").read_text(encoding="utf-8")) if (OUT / "speed.json").exists() else []
    for cell in a.cells:
        s, r = setup(cell), {"at": time.strftime("%Y-%m-%d %H:%M"), "cell": cell, "pinned": a.pin, "load before": busy()}
        r["today"] = today(cell, a.reps)
        for name, step in STEPS.items():
            d = tape(cell, name)
            seed, K, cap = d["seed"], d["keys"], CELLS[cell][1].get("cap")
            for what, kw, obs in (("world", {}, False), ("world, grid", {"lazy": False}, False), ("body 1/60", {"body_step": 1 / 60}, False), ("+obs", {}, True), ("+obs, body 1/60", {"body_step": 1 / 60}, True)):
                w, v = World(s, cap=cap, step=step, **kw), []
                for _ in range(a.reps):
                    w.reset(seed)
                    v += timed(lambda: play(w, K, 300.0, obs), 1)
                r[f"{name} {what}"] = {**row(v), "kills": w.kills}
                if not kw:
                    assert w.kills == d["numbers"]["kills"], (w.kills, d["numbers"])
                if what == "+obs":
                    q = r[f"{name} {what}"]
                    q["steps a second"] = [round(1000 * 30 / q["max"]), round(1000 * 30 / q["median"]), round(1000 * 30 / q["min"])]
                    r[f"{name} parts"] = parts(World(s, cap=cap, step=step), K, seed)
        w = World(s, cap=cap)
        v = timed(lambda: [w.reset(i) for i in range(1000)], a.reps)
        r["reset ms"] = {k: x for k, x in row(v, 1000.0).items()}
        t = time.perf_counter()
        setup(cell)
        r["Setup s"] = round(time.perf_counter() - t, 2)
        r["load after"] = busy()
        out.append(r)
        print(json.dumps(r, indent=1), flush=True)
        (OUT / "speed.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def work(cell, secs):
    d, w = tape(cell, "w16"), World(setup(cell), cap=CELLS[cell][1].get("cap"))
    play(w.reset(d["seed"]), d["keys"], 30.0, True)
    print("ready", flush=True)
    sys.stdin.readline()
    n, t = 0, time.perf_counter()
    while time.perf_counter() - t < secs:
        n += play(w.reset(d["seed"]), d["keys"], 300.0, True)
    print(n / (time.perf_counter() - t), flush=True)


def procs(a):
    for cell in a.cells:
        P = [subprocess.Popen([sys.executable, __file__, "worker", "--cells", cell] + (["--pin"] if a.pin else []), stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) for _ in range(a.n)]
        load = busy()
        for p in P:
            p.stdout.readline()
        for p in P:
            p.stdin.write("go\n"), p.stdin.flush()
        time.sleep(2)
        during = busy(4)
        v = [float(p.stdout.readline()) for p in P]
        r = {"at": time.strftime("%Y-%m-%d %H:%M"), "cell": cell, "procs": a.n, "pinned": a.pin, "load before (they load)": load, "load during": during, "steps a second each": [round(x) for x in v],
             "together": round(sum(v))}
        print(json.dumps(r), flush=True)
        with open(OUT / "procs.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(r) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["tapes", "all", "procs", "worker"])
    ap.add_argument("--cells", nargs="*", default=list(CELLS))
    ap.add_argument("--reps", type=int, default=7)
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--pin", action="store_true")
    a = ap.parse_args()
    idle()
    if a.pin:
        pin()
    {"tapes": lambda: tapes(a.cells), "all": lambda: every(a), "procs": lambda: procs(a), "worker": lambda: work(a.cells[0], 12.0)}[a.what]()


if __name__ == "__main__":
    main()
