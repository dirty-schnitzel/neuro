"""PLAN-simulator STEP 5: IS A MOB THAT A CAST OF OURS HAS KILLED ALREADY GIVEN THE NEXT ONE? On the recordings: the killing cast's stars are still in the air (or its first has landed), the mob
still stands there alive, and the next cast is taken with that mob the nearest in its band. Kept replays only: no game, no GPU; idle priority.

    python tools/sim/s5_doomed.py [CAPTURE ...]     -> how the next cast ended, by how long after the killing one it was taken; simulator-plan/s5/doomed.json

ended: `dry` nobody was hit (the doomed mob took it), `other` another mob in the band was hit (the doomed one was passed over). Counted apart: whether there was another in the band at all.
The place, the band and the moment: the engine's own (rules.in_band at the key + the recording's lag); the killing cast is the recording's (its EXP step, S2/casts_*.pkl), the mob still seen
alive by the tracker at the moment."""
import bisect
import collections
import functools
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import c_windows as W  # noqa: E402
from neuro.sim import rules as R  # noqa: E402
from neuro.sim import world as SW  # noqa: E402
from neuro.sim.settings import Factors  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s5")
REACH = {"N5": 250.0, "H1": 250.0, "H2": 250.0, "JJ2": 300.0}


@functools.lru_cache(None)
def kind(k: int) -> SW.Kind:
    return SW.Kind(k, json.loads((SW.ASSETS / "mobs" / str(k) / "mob.json").read_text(encoding="utf-8")), Factors(), False)


def cases(cap: str) -> list:
    """[(s from the killing cast's key to this one's, s left to its fall, others in the band, ended, t)]"""
    tape = W.Tape(cap)
    r, T, out = tape.r, tape.T, []
    band = (65.0, REACH.get(cap, 400.0), 28.0, 12.25, 0.25)
    killer = {k["mob"]: tape.casts[k["cast"]] for k in tape.kills if k["mob"] is not None and k["cast"] is not None}
    by_cast = {id(c): m for m, c in killer.items()}
    for n, c in enumerate(tape.casts):
        t = c["t"] + r.lag
        i = min(int(np.searchsorted(T, t, "right")) - 1, len(T) - 1)
        if r.place[i] < 0 or not np.isfinite(r.x[i]):
            continue
        ux, uy, inside = float(r.x[i]), float(r.y[i] - r.off), []
        for m in tape.cp.mobs[i]:
            k = tape.rid(m[0])
            if k in tape.tr and m[5] in ("live", "hit"):
                d = (m[2] - ux) * c["f"]
                if R.in_band(d, kind(tape.tr[k].kind).box, m[3] - uy, c["f"], band):
                    inside.append((abs(d), k))
        if not inside:
            continue
        near = min(inside)[1]
        for q in reversed(tape.casts[max(0, n - 4):n]):
            if by_cast.get(id(q)) == near:
                died = tape.tr[near].died
                others = [k for _, k in inside if k != near and not any(by_cast.get(id(z)) == k for z in tape.casts[max(0, n - 4):n])]
                hit = c["tg"] if c["how"] in ("kill", "react") else None
                out.append((round(c["t"] - q["t"], 3), None if died is None else round(died - t, 3), len(others), "other" if hit is not None and hit != near else "the same" if hit == near else "dry", round(c["t"], 2)))
                break
    return out


def main():
    W.k_.SetPriorityClass(W.ctypes.c_void_p(W.k_.GetCurrentProcess()), 0x40)
    all_, J = [], {}
    for cap in sys.argv[1:] or ("REF", "K1", "K4", "M1", "M2", "N5", "JJ2", "H1", "H2"):
        J[cap] = cases(cap)
        all_ += [(cap, *x) for x in J[cap]]
        c = collections.Counter((x[3], "others" if x[2] else "alone") for x in J[cap])
        print(cap, len(J[cap]), dict(c), flush=True)
    print("with another mob in the band, by s from the killing cast's key to this one's: dry / another hit / the same")
    for lo, hi in ((0, .3), (.3, .5), (.5, .6), (.6, .7), (.7, .8), (.8, 2)):
        q = [x for x in all_ if x[3] and lo <= x[1] < hi]
        print(f"  {lo}-{hi}: {sum(x[4] == 'dry' for x in q)} / {sum(x[4] == 'other' for x in q)} / {sum(x[4] == 'the same' for x in q)}")
    print("... and by s from its take to the doomed mob's fall")
    for lo, hi in ((-.1, .03), (.03, .06), (.06, .1), (.1, .15), (.15, .25), (.25, .8)):
        q = [x for x in all_ if x[3] and x[2] is not None and lo <= x[2] < hi]
        print(f"  {lo}-{hi}: {sum(x[4] == 'dry' for x in q)} / {sum(x[4] == 'other' for x in q)} / {sum(x[4] == 'the same' for x in q)}")
    (OUT / "doomed.json").write_text(json.dumps(J), encoding="utf-8")


if __name__ == "__main__":
    main()
