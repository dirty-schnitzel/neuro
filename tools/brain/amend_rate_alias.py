"""amend_rate helper: is the ~29 ms peak of the period scan on M1-M3 the keyboard's 7.5 ms grid (aliasing) or the hand?
The scan (10-50 ms) of the event times as recorded, jittered by +-3.75 ms (the grid removed), re-timed onto an 8 ms
poll, and with the times shuffled within each key (the gaps' structure kept, the grid kept).

    python tools/brain/amend_rate_alias.py   -> rate\\alias.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_rate import OUT, keys_of, retime, scan  # noqa: E402


def top(sc, Ps, k=4):
    return [(float(Ps[i]), round(float(sc[i]), 4)) for i in np.argsort(-sc)[:k]]


def main():
    Ps = np.round(np.arange(10.0, 50.0001, 0.01), 3)
    rng = np.random.default_rng(7)
    res = {}
    for name in ("M1", "M2", "M3", "JJ2", "REF"):
        keys, _ = keys_of(name)
        t = np.array([e["t"] for e in keys])
        row = {"orig": top(scan(t * 1000, Ps), Ps)}
        for mode in ("jitter", "poll8"):
            row[mode] = [top(scan(retime(t, mode, rng) * 1000, Ps), Ps, 2) for _ in range(3)]
        # within a window around 29 ms: the peak height as recorded vs jittered
        w = (Ps >= 27.5) & (Ps <= 30.5)
        row["peak_27.5-30.5"] = {"orig": round(float(scan(t * 1000, Ps[w]).max()), 4),
                                  "jitter": [round(float(scan(retime(t, "jitter", rng) * 1000, Ps[w]).max()), 4)
                                             for _ in range(3)],
                                  "random_times_same_n": [round(float(scan(rng.uniform(t.min(), t.max(), len(t)) * 1000,
                                                                           Ps[w]).max()), 4) for _ in range(3)]}
        # the downs only and the ups only
        for lab, sel in (("downs", [e["down"] for e in keys]), ("ups", [not e["down"] for e in keys])):
            tt = t[np.array(sel)] * 1000
            row[lab] = top(scan(tt, Ps), Ps, 3)
        res[name] = row
        print(name, row)
    (OUT / "alias.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
