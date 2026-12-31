"""Plans' amendment, THE HANDS, the one-level-down looks on amend_hands.py's output (raw.json): per segment and per
REF part, the named statistics' quantiles, and fine histograms of the distributions that differ.

    python tools/brain/amend_hands_look.py STAT [STAT ...] [--hist BIN] [--segs JJ2,M1,...]
"""
import argparse
import json
from pathlib import Path

import numpy as np

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\amend\hands")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stats", nargs="+")
    ap.add_argument("--hist", type=float, default=0)
    ap.add_argument("--lo", type=float, default=0)
    ap.add_argument("--hi", type=float, default=1)
    ap.add_argument("--segs", default="JJ2,M1,M2,M3,REF,P1,P2,P3,P4,P5,P6,P7,P8,SP")
    a = ap.parse_args()
    raw = json.loads((OUT / "raw.json").read_text(encoding="utf-8"))
    for st in a.stats:
        print(f"== {st}")
        for s in a.segs.split(","):
            if st not in raw.get(s, {}):
                continue
            o = raw[s][st]
            if o[0] == "d":
                v = np.asarray(o[1])
                if not len(v):
                    continue
                p = np.percentile(v, [10, 25, 50, 75, 90])
                line = f"  {s:5s} n{len(v):5d} " + " ".join(f"{x:.3f}" for x in p)
                if a.hist:
                    h, _ = np.histogram(v, bins=np.arange(a.lo, a.hi + 1e-9, a.hist))
                    line += "  | " + " ".join(f"{100 * x / len(v):.0f}" for x in h)
                print(line)
            elif o[0] == "s":
                print(f"  {s:5s} {o[1]}/{o[2]} = {o[1] / max(1, o[2]):.3f}")
            elif o[0] == "m":
                print(f"  {s:5s} mean {np.mean(o[1]):.2f} over {len(o[1])} min")
            else:
                print(f"  {s:5s} {o[1] if o[0] == 'k' else len(o[1])}")
        if a.hist:
            print("  bins from", a.lo, "by", a.hist)


if __name__ == "__main__":
    main()
