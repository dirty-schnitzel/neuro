"""PLAN-movement MV-4c: HOW THE WAITS UNDER A ROPE'S TOP END in simulated hunts (tests/arena_floors.py; structure, no result of the game's: M1), and in a live hunt's log.

    python tools/brain/mv4c_ends.py [--seconds 600] [--seeds 4] [--map swamp|line1|ant4]     Beeperz roaming, config `rope_through` on and off, the same seeds; prints
    python tools/brain/mv4c_ends.py log RUNS/.../log.txt                                     the same counts of a hunt (its casts = the log's `cast at` lines)

A LEAP LED TO A CAST = a cast within CAST_S after its line (the user's own leaps: 11 of 11 in 3 s; here from the hand-over, the flight in it). A REPEAT = a leap off the rope left
by the last leap, no cast between (the gate: 0). `back` = the leaps for EXP after which that rope was waited on again with no cast between: they led to nothing.
"""
import argparse
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAPS = {"swamp": 10003111, "line1": 10003061, "ant4": 10005063}
WAIT = re.compile(r"waited ([\d.]+) s under the top of rope (-\d+): (.*)")
CAST_S = 3.5
HP = 1254                                       # Beeperz's on the hunts of 2026-12-27


def count(waits, casts) -> Counter:
    """waits [(t, s, rope, how)], casts [t]"""
    n, last = Counter(), {}
    for t, secs, rope, how in waits:
        dry = rope in last and not any(last[rope] < c < t for c in casts)
        n["waits"] += 1
        n["s waited"] += secs
        n["back"] += dry
        if "leaped" in how:
            n["leaps"] += 1
            n["repeats"] += dry
            n["leaps with a cast"] += any(t < c <= t + CAST_S for c in casts)
            last[rope] = t
        else:
            n["through" if "through" in how else "free"] += 1
    return n


def one(job):
    at, seed, on, seconds = job
    sys.path[:0] = [str(HERE.parents[1] / "tests"), str(HERE.parents[1])]
    from arena_floors import Floors
    f = Floors("recorded/Beeperz-2026-12-22", map_id=MAPS[at], seed=seed, active=("Haste", "Claw Booster"), tune={"utility.rope_through": on})
    f.hp = f.hp_max = HP                        # (the arena's 532 for everyone would make the bound of the critical line fire far too often)
    c, rope, longest, run = f.brain.combat, 0, 0.0, 0.0
    while f.ticks / f.fps < seconds and f.tick():
        rope += f.body.mode == "rope" or c.way is not None and c.way.hangs
        run = run + 1 / f.fps if c.way is not None and c.way.waiting else 0.0
        longest = max(longest, run)
    waits = [(t, float(m[1]), m[2], m[3]) for t, x in f.events_log if (m := WAIT.search(str(x)))]
    n = count(waits, [k["t"] for k in f.casts])
    n.update({"kills": f.kills, "touches": len(f.touches), "hits": f.hits_taken, "stuck": c.stats["stuck"], "rope s": rope / f.fps, "exp": sum(e for _, e in f.exp_steps), "longest": longest})
    return on, n, [w for w in waits if "leaped" in w[3]], f.stop


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "log":
        t, waits, casts = 0.0, [], []
        for x in open(sys.argv[2], encoding="utf-8"):
            if m := re.match(r"\s*([\d.]+)s ", x):
                t = float(m[1])
            if m := WAIT.search(x):
                waits.append((t, float(m[1]), m[2], m[3]))
            casts += [float(m[1]) for m in re.finditer(r"cast at ([\d.]+) s", x)]
        return print(dict(count(waits, sorted(casts))))
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("--map", default="swamp", choices=MAPS)
    a = ap.parse_args()
    with ProcessPoolExecutor(4) as ex:
        got = list(ex.map(one, [(a.map, s, on, a.seconds) for s in range(1, a.seeds + 1) for on in (True, False)]))
    for on in (True, False):
        v = [n for o, n, _, _ in got if o == on]
        t = sum(v, Counter())
        print(f"{a.map}, rope_through {'on ' if on else 'off'}, {len(v)} hunts of {a.seconds:.0f} s: " + ", ".join(f"{k} {t[k]:.0f}" for k in (
            "waits", "free", "through", "leaps", "leaps with a cast", "back", "repeats", "s waited", "rope s", "kills", "exp", "touches", "hits", "stuck"))
            + f"; the longest hang {max(n['longest'] for n in v):.1f} s; stops {[s for o, _, _, s in got if o == on and s]}")
    print("the leaps with it on:", [w for o, _, ls, _ in got if o for w in ls][:12])


if __name__ == "__main__":
    main()
