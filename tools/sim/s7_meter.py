"""WHEN A MOB'S HP METER TELLS A CAST: the first fault step 7's exam found in the engine; mended in the repair 7b, whose measurement is s7b_meter.py. No game, no GPU.

    python tools/sim/s7_meter.py read [CAPTURE ...]         on the kept replays: the steps of the meter of the mob a cast hit, up to 1.15 s after its key; casts with another at the same mob within 0.9 s
                                                            are left out

WHAT THE RECORDINGS SAY (2026-12-27; nine of them): the meter falls in ONE step a cast, 0.05-0.2 s BEFORE the mob's hit pose, and a mob that a cast kills shows no step at all before it falls. The game
settles both stars at once. WHAT THE ENGINE TOLD THEN (look.py): what each star leaves, when it lands: between the two stars of a killing cast, 0.12 s, the bot reads that the mob lives with less, takes
its star for landed and throws once more at a mob that is about to fall."""
import argparse
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ALONE_S, WINDOW_S = 0.9, 1.15


def read(caps) -> None:
    sys.path[:0] = [str(HERE), str(ROOT)]
    import c_windows as W
    for cap in caps or ("H2", "N5", "JJ2", "K1", "K4", "M1", "M2"):
        q, told = W.Tape(cap), {}
        for t, ms in zip(q.T, q.cp.mobs):
            for m in ms:
                told.setdefault(q.rid(m[0]), []).append((float(t), m[6] if len(m) > 6 else None, m[5]))
        n, first = Counter(), []
        for c in q.casts:
            if c["dry"] or c["how"] not in ("kill", "react") or c["tg"] not in told or c.get("held") or any(o is not c and o["tg"] == c["tg"] and abs(o["t"] - c["t"]) < ALONE_S for o in q.casts):
                continue
            v = [x for x in told[c["tg"]] if c["t"] - 0.05 <= x[0] <= c["t"] + WINDOW_S]
            pose, fell = next((t for t, _, s in v if s in ("hit", "dying")), None), next((t for t, _, s in v if s == "dying"), None)
            steps = [t for (_, a, _), (t, b, _) in zip(v, v[1:]) if b is not None and b != a and (fell is None or t < fell)]
            n["it falls" if fell else "it lives", len(steps)] += 1
            if steps and pose and not fell:
                first.append(steps[0] - pose)
        say = {w: {k: n[w, k] for (x, k) in sorted(n) if x == w} for w in ("it falls", "it lives")}
        print(f"{cap}: the meter's steps before a mob falls {say['it falls']}, of one that lives {say['it lives']}" + (
            f"; the step less the hit pose, s: p10 / 50 / 90 {np.percentile(first, (10, 50, 90)).round(3).tolist()}" if len(first) > 9 else ""), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["read"])
    ap.add_argument("args", nargs="*")
    read(ap.parse_args().args)


if __name__ == "__main__":
    main()
