"""PLAN-simulator step 1: what the world's grid does. The new world at 5 ms and at 1/60 s with the same seeds, keys and luck, run by run (the gate's tapes and made-up player).

    python tools/sim/s1_grid.py CELL [--seeds 40] [--per 6]      -> a line a mode: the mean at 5 ms, the difference at 1/60 s +- its standard error"""
import argparse
import json
import math

import numpy as np

import s1_gate as S
from neuro.sim.world import World


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cell", choices=list(S.MS))
    ap.add_argument("--seeds", type=int, default=40)
    ap.add_argument("--per", type=int, default=6)
    a = ap.parse_args()
    S.idle()
    s = S.settings(a.cell)
    s.step = 0.005
    S.New.worlds[a.cell, "fine"] = World(s)
    wait = S.Free()
    for mode in ("tape", "player"):
        D = {"fine": [], "sim": []}
        for seed in range(1, a.seeds + 1):
            for k in range(a.per):
                wait()
                for name, v in D.items():
                    v.append(S.one(mode, a.cell, name, seed, k, 300.0))
        out = {"mode": mode, "cell": a.cell, "runs": len(D["sim"])}
        for q in S.NAMES:
            x, y = (np.array([r[q] for r in D[n]], float) for n in ("fine", "sim"))
            out[q] = [round(float(x.mean()), 2), round(float((y - x).mean()), 2), round(float((y - x).std(ddof=1) / math.sqrt(len(x))), 2)]
        print(json.dumps(out), flush=True)


if __name__ == "__main__":
    main()
