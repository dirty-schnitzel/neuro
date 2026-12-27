"""PLAN-movement MV-4b part 4: THE WAITS UNDER A ROPE'S TOP in simulated hunts (tests/arena_floors.py), look by look: how many, how long, how they ended, and any movement or attack key
that is down while we hang.

    python tools/brain/mv4b_hang.py [--seconds 300] [--seeds 4]      Beeperz roaming The Murky Swamp II and Ant Tunnel IV, the wait on and off; prints
"""
import argparse
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MAPS = {"The Murky Swamp II": 10003111, "Ant Tunnel IV": 10005063}


def one(job):
    at, seed, on, seconds = job
    sys.path[:0] = [str(HERE.parents[1] / "tests"), str(HERE.parents[1])]
    from arena_floors import Floors
    from neuro.nav.body import ROPE
    f = Floors("recorded/Beeperz-2026-12-22", map_id=MAPS[at], seed=seed, active=("Haste", "Claw Booster"), tune={} if on else {"utility.rope_wait_px": 0.0})
    c, move = f.brain.combat, {f.motor.roles[r] for r in ("up", "down", "left", "right", "jump", "attack") if r in f.motor.roles} | {"up", "down", "left", "right"}
    looks, bad, onto, was, exits = 0, [], 0, None, 0
    while f.ticks / f.fps < seconds and f.tick():
        h = c.where.ways.hang
        if c.way is not None and c.way.waiting and f.body.mode == ROPE and h is not None and c.way.now > h["since"] + 0.1:
            looks += 1
            down = set(f.motor.held()) & move
            if down and not c.way._off:
                bad.append((round(f.wt, 2), sorted(down)))
        if was == ROPE and f.body.mode != ROPE and f.body.why not in ("jump",):
            exits += 1
        was = f.body.mode
    ev = [m for _, x in f.events_log if (m := re.search(r"waited ([\d.]+) s under the top of rope -?\d+: (.*)", str(x)))]
    return at, on, {"waits": [(float(m[1]), m[2]) for m in ev], "looks": looks, "bad": bad, "stuck": c.stats["stuck"], "kills": f.kills, "touches": len(f.touches), "exits": exits}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seconds", type=float, default=300.0)
    ap.add_argument("--seeds", type=int, default=4)
    a = ap.parse_args()
    with ProcessPoolExecutor(2) as ex:
        got = list(ex.map(one, [(m, s, on, a.seconds) for m in MAPS for on in (True, False) for s in range(1, a.seeds + 1)]))
    for m in MAPS:
        for on in (True, False):
            v = [r for at, o, r in got if at == m and o == on]
            w = [x for r in v for x in r["waits"]]
            print(f"{m}, the wait {'on ' if on else 'off'}: {len(v)} hunts of {a.seconds:.0f} s, exits {sum(r['exits'] for r in v)}, waits {len(w)}"
                  + (f" (s p50 / max {np.median([x[0] for x in w]):.1f} / {max(x[0] for x in w):.1f}; leaped off {sum('leap' in x[1] for x in w)})" if w else "")
                  + f"; looks hanging {sum(r['looks'] for r in v)}, with a key down {sum(len(r['bad']) for r in v)} {[b for r in v for b in r['bad']][:4]}; stuck {sum(r['stuck'] for r in v)}; kills "
                  f"{sum(r['kills'] for r in v)}, touches {sum(r['touches'] for r in v)}")


if __name__ == "__main__":
    main()
