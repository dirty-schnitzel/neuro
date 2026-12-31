"""What the card perception's fit misses / adds against the exact replay of the same frames, by opacity, size seen, pose.

    python tools/perc/card/misses.py CAP SIM_DIR EXACT_DIR        (folders of kept replays)"""
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np


def rows(d):
    m = json.loads((Path(d) / "meta.json").read_text(encoding="utf-8"))
    return {r["n"]: r for k in range(m["chunks"]) for r in pickle.loads((Path(d) / f"rows_{k:03d}.pkl").read_bytes())}


def main():
    S, R = rows(sys.argv[1]), rows(sys.argv[2])
    tot, miss = Counter(), Counter()
    seen_m, runs, last = [], [], {}
    extra = Counter()
    for n in sorted(set(S) & set(R)):
        a, b = R[n]["facts"]["fit"] or [], S[n]["facts"]["fit"] or []
        ub = set()
        for m in a:
            o = "o " + ("1" if m["opacity"] > 0.97 else ".6-.97" if m["opacity"] >= 0.6 else ".3-.6" if m["opacity"] >= 0.3 else "<.3")
            s = "px " + ("60-100" if m["n_seen"] < 100 else "100-200" if m["n_seen"] < 200 else "200-400" if m["n_seen"] < 400 else "400+")
            j = next((i for i, q in enumerate(b) if i not in ub and abs(q["feet"][0] - m["feet"][0]) <= 5 and abs(q["feet"][1] - m["feet"][1]) <= 5), None)
            keys = (o, s if o == "o 1" else "fading", "pose " + m["pose"].rsplit("_", 1)[0], "all")
            tot.update(keys)
            if j is None:
                miss.update(keys)
            else:
                ub.add(j)
        for i, q in enumerate(b):
            if i not in ub:
                extra[(q["type"], "o1" if q["opacity"] > .97 else "fade", q["n_seen"] // 100 * 100)] += 1
    for k in sorted(tot):
        print(f"{k:14s} {tot[k]:7d} missed {miss[k]:6d}  {100 * miss[k] / tot[k]:5.1f} %")
    print("extra", sum(extra.values()), extra.most_common(12))


if __name__ == "__main__":
    main()
