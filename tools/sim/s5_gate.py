"""PLAN-simulator STEP 5'S GATE. No game, no GPU; idle priority but for the speed. Outputs: simulator-plan/s5/.

    (a) the throw rule on the nine tapes          python tools/sim/s5_throw.py run; ... table; ... causes
    (b) following                                 python tools/sim/s5_follow.py grade; ... fresh
    (c) flinch and death                          python tools/sim/s5_gate.py stars
    (d) the world's cost                          python tools/sim/s5_gate.py world [--reps 7]     ms of a core a simulated second, the keys of a run of the bot in this engine fed to the
                                                  world alone, on the performance cores -> s5/world.jsonl; at most 1.3 times step 1's
    the speed gate                                python tools/sim/s5_gate.py speed                b_speed.py plain, both engines turn about, three times a cell -> s5/speed.jsonl
    the rows of kills and EXP an hour             python tools/sim/s5_rows.py
    today's rules still playable                  python tools/sim/s5_old.py"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s5")
STEP_1 = {"HHG2": 0.625, "L1": 0.625, "AT4": 0.729}


# ---- (d) --------------------------------------------------------------------------------------------------------------------
def world(a) -> None:
    import b_speed as SP
    from neuro.sim.events import row
    from neuro.sim.world import World
    SP.pin()
    for cell in a.cells or SP.CELLS:
        r = SP.make(cell, 2001, "new")
        r.run(300.0)
        keys, told, s = [(e["t"], e["role"], e["down"]) for e in r.sent], [row(e) for e in r.world.events if e.t <= 299.0], r.settings
        r.close()
        w, v = World(s), []
        load = SP.busy()
        for _ in range(a.reps):
            w.reset(2001)
            c = time.process_time()
            for k in keys:
                w.key(*k)
            w.run(300.0)
            v.append((time.process_time() - c) * 1000 / 300)
        assert [row(e) for e in w.events if e.t <= 299.0] == told, "the keys fed again gave another run"
        v.sort()
        x = {"at": time.strftime("%Y-%m-%d %H:%M"), "cell": cell, "note": a.note, "load before": load, "load after": SP.busy(), "min": round(v[0], 3), "median": round(v[len(v) // 2], 3),
             "max": round(v[-1], 3), "n": len(v), "limit": round(1.3 * STEP_1[cell], 3), "kills": sum(e[0] == "kill" for e in told)}
        print(json.dumps(x), flush=True)
        OUT.mkdir(parents=True, exist_ok=True)
        with open(OUT / "world.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(x) + "\n")


def speed(a) -> None:
    import s3_gate
    s3_gate.OUT = OUT
    s3_gate.speed(a)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["world", "speed"])
    ap.add_argument("cells", nargs="*")
    ap.add_argument("--reps", type=int, default=7)
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    {"world": world, "speed": speed}[a.what](a)


if __name__ == "__main__":
    main()
