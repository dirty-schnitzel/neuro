"""THE PICTURE EACH MOB WAS DRAWN WITH WHEN A CAST WAS TAKEN (PLAN-simulator, the repair 7b, B): out of the kept replays, for s7b_band.py. No game, no GPU; idle priority.

    python tools/sim/s7b_poses.py CAPTURE ...       -> simulator-plan/s7b/poses_<capture>.pkl: {frame: {mob: (pose, facing)}} for the six frames round every cast's take"""
import pickle
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7b")


def main():
    import c_windows as W
    W.k_.SetPriorityClass(W.ctypes.c_void_p(W.k_.GetCurrentProcess()), 0x40)
    for cap in sys.argv[1:]:
        tape = W.Tape(cap)
        want, out, n = set(), {}, 0
        for c in tape.casts:
            i = int(np.searchsorted(tape.T, c["t"] + tape.r.lag, "right")) - 1
            want |= set(range(i - 4, i + 3))
        d = Path(tape.cp.dir)
        base = Path(r"F:\dev\maple-corpus\work") / tape.cp.cap / tape.cp.kept
        for f in sorted(base.glob("rows_*.pkl")):
            with open(f, "rb") as fh:
                rows = pickle.load(fh)
            for r in rows:
                if n in want:
                    fit = [] if r.get("cam") is None else [(g["type"], g["pose"], g["facing"], g["feet"][0] + r["cam"][0], g["feet"][1] + r["cam"][1]) for g in r["facts"].get("fit") or ()]
                    out[n] = {}
                    for m in r.get("shadow") or ():
                        near = [g for g in fit if g[0] == m["mob"] and abs(g[3] - m["x"]) < 8 and abs(g[4] - m["y"]) < 14]
                        if near:
                            out[n][m["id"]] = min(near, key=lambda g: abs(g[3] - m["x"]) + abs(g[4] - m["y"]))[1:3]
                n += 1
            del rows
        assert n == tape.cp.n, (n, tape.cp.n)
        (OUT / f"poses_{cap}.pkl").write_bytes(pickle.dumps(out, protocol=4))
        print(cap, len(out), "of", n, d.name, flush=True)


if __name__ == "__main__":
    main()
