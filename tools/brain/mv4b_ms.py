"""PLAN-movement MV-4b: THE BRAIN'S MS ON THE VERY SAME LOOKS, two checkouts: the inputs of a simulated hunt (what Utility.step was handed, look by look) kept once, then given to the
brain of each checkout in open loop, in turns. No game, no GPU; a quiet PC.

    python tools/brain/mv4b_ms.py keep [--map "Ant Tunnel IV"] [--marks] [--seconds 60] [--seed 1]      -> mv4b/looks_<map><_marks>.pkl
    python tools/brain/mv4b_ms.py run ROOT_A ROOT_B [--map ...] [--marks] [--turns 5]                    p50 / p90 a turn and their medians; --profile: the functions of ROOT_B
"""
import argparse
import pickle
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv4b")
MAPS = {"Henesys Hunting Ground II": 10001011, "Line 1": 10003061, "Ant Tunnel IV": 10005063}
MARKS = {"Ant Tunnel IV": frozenset({194, 231})}


def world(root, a, seed):
    sys.path[:0] = [str(Path(root) / "tests"), str(root)]
    from arena_floors import Floors, two_marks
    who = "Neuralz" if a.map.startswith("Henesys") else "recorded/Beeperz-2026-12-22"
    kw = {} if who == "Neuralz" else {"active": ("Haste", "Claw Booster")}
    if a.marks:
        kw["marks"] = MARKS.get(a.map) or two_marks(MAPS[a.map])
    return Floors(who, map_id=MAPS[a.map], seed=seed, **kw)


class Seen:
    """The Motor's expectations as they stood at that look."""

    def __init__(self, e):
        self.swing_until, self.air_until, self.facing, self.walking = e.swing_until, e.air_until, e.facing, e.walking
        self.pending = [dict(k) for k in e.pending]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["keep", "run", "one"])
    ap.add_argument("roots", nargs="*")
    ap.add_argument("--map", default="Ant Tunnel IV")
    ap.add_argument("--marks", action="store_true")
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--turns", type=int, default=5)
    ap.add_argument("--profile", action="store_true")
    a = ap.parse_args()
    f = OUT / f"looks_{a.map.replace(' ', '')}{'_marks' if a.marks else ''}.pkl"
    if a.what == "keep":
        w = world(HERE.parents[1], a, a.seed)
        kept, real = [], w.brain.step

        def step(t, us, mobs, keys, events, buffs=None, expect=None, view=None):
            kept.append((t, dict(us), [vars(m).copy() for m in mobs], [dict(k) for k in keys], list(events), None if buffs is None else dict(buffs), None if expect is None else Seen(expect), view))
            return real(t, us, mobs, keys, events, buffs, expect, view)
        w.brain.step = step
        w.run(a.seconds)
        with open(f, "wb") as h:
            pickle.dump(kept, h)
        print(len(kept), "looks ->", f)
    elif a.what == "one":
        from types import SimpleNamespace
        sys.modules["__main__"].Seen = Seen
        w = world(a.roots[0], a, a.seed)
        b = w.brain
        b.combat.live = False
        looks = pickle.loads(f.read_bytes())
        rows = [(t, us, [SimpleNamespace(**m) for m in ms], ks, ev, bu, ex, vi) for t, us, ms, ks, ev, bu, ex, vi in looks]
        if a.profile:
            import cProfile
            import pstats
            p = cProfile.Profile()
            p.enable()
        for r in rows:
            b.step(*r)
        if a.profile:
            p.disable()
            pstats.Stats(p).sort_stats("tottime").print_stats(45)
        v = sorted(b.ms[60:])
        print(f"{v[len(v) // 2]:.4f} {v[int(0.9 * len(v))]:.4f}")
    else:
        got = {r: [] for r in a.roots}
        base = [sys.executable, __file__, "one"]
        rest = ["--map", a.map, *(["--marks"] if a.marks else [])]
        if a.profile:
            print(subprocess.run([*base, a.roots[-1], *rest, "--profile"], capture_output=True, text=True, cwd=a.roots[-1]).stdout)
            return
        for k in range(a.turns):
            for r in (a.roots if k % 2 == 0 else a.roots[::-1]):
                o = subprocess.run([*base, r, *rest], capture_output=True, text=True, cwd=r)
                if o.returncode:
                    print(o.stderr[-1500:])
                    return
                got[r].append(tuple(map(float, o.stdout.split()[-2:])))
        for r, v in got.items():
            p = sorted(x[0] for x in v)
            print(f"{Path(r).name:6} {a.map}{' marks' if a.marks else ''}: p50 {p[len(p) // 2]:.3f} ({' '.join(f'{x[0]:.3f}' for x in v)}), p90 {sorted(x[1] for x in v)[len(v) // 2]:.3f}")


if __name__ == "__main__":
    main()
