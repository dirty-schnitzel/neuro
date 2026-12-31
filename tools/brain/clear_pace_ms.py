"""THE BRAIN'S TIME, SETTINGS OFF AGAINST ON: the same simulated hunt twice in one process, a look of the one and a look of the other in turn, the order changed every look, so that what else the PC does falls on both.

    python tools/brain/clear_pace_ms.py --side SIDE --tune body.climb_told=true ... [--seconds 300] BATCH:ARM:SEED ...

Timed: the Situation and both tiers (`Utility.step`), and with it the Door's part (`Door.do`: the mover's look). While the two hunts are the same (`same`: up to where), look n of the one is look n of the other."""
import argparse
import ctypes
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_pace as C  # noqa: E402
import clear_pace_play as P  # noqa: E402
import clear_runs as R  # noqa: E402


def timed(o, name: str, into: list) -> None:
    was = getattr(o, name)

    def f(*a, **k):
        t = time.perf_counter()
        try:
            return was(*a, **k)
        finally:
            into.append((time.perf_counter() - t) * 1000)
    setattr(o, name, f)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+"), ap.add_argument("--side", required=True), ap.add_argument("--seconds", type=float, default=300.0)
    ap.add_argument("--tune", action="append", default=[])
    a = ap.parse_args()
    P.load(C.CLEAR / "sides" / a.side)
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    for z in a.runs:
        batch, arm, seed = z.split(":")
        two, T = [], []
        for tune in ({}, R.tuned(a.tune)):
            _, s, _ = P.arm_of(batch, arm, None)
            o = s["player"]["options"]
            o["tune"] = {**o.get("tune", {}), **tune}
            r = Run(Settings.from_dict({**s, "seed": int(seed)}))
            brain, door = [], []
            timed(r.player.brain, "step", brain)
            timed(r.player.door, "do", door)
            two.append(r)
            T.append((brain, door))
        n = 0
        while two[0].goes_on(a.seconds) and two[1].goes_on(a.seconds):
            for r in two if n % 2 else two[::-1]:
                r.step()
            n += 1
        same = [repr(x) for x in two[0].world.events] == [repr(x) for x in two[1].world.events]
        print(f"{z}: {n} looks, the same hunt: {same}")
        k = min(len(v) for q in T for v in q)
        B = [np.array(b[:k]) for b, _ in T]
        D = [np.array(b[:k]) + np.array(d[:k]) for b, d in T]
        for name, (x, y) in (("the Situation and both tiers", B), ("... and the mover", D)):
            p, d = lambda v: " / ".join(f"{q:.3f}" for q in np.percentile(v, (50, 90, 99))), y - x                 # noqa: E731
            m = [float(np.median(v)) for v in np.array_split(d, 20)]
            print(f"  {name:30s} p50 / p90 / p99 ms: off {p(x)}, on {p(y)}; on less off, the median look {np.median(d):+.4f} (of 20 parts {min(m):+.4f} .. {max(m):+.4f})", flush=True)


if __name__ == "__main__":
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    main()
