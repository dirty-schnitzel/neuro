"""amend_rate helper: repeated key-downs (a down for a key already down = the keyboard repeat seen by the hook) in each
capture, their gaps, and the period scan of the event times with and without them; the scan of M2 / M3 too.

    python tools/brain/amend_rate_repeat.py   -> rate\\repeat.json
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_rate import CAPS, OUT, keys_of, q, scan  # noqa: E402


def main():
    Ps = np.round(np.arange(10.0, 50.0001, 0.01), 3)
    res = {}
    for name in CAPS:
        keys, _ = keys_of(name)
        down, rep, gaps, first_gap = {}, [], [], []
        last = {}
        for i, e in enumerate(keys):
            k = e["key"]
            if e["down"]:
                if k in down:
                    rep.append(i)
                    (first_gap if last[k] == down[k] else gaps).append(1000 * (e["t"] - last[k]))
                    last[k] = e["t"]
                else:
                    down[k] = last[k] = e["t"]
            else:
                down.pop(k, None)
        t = np.array([e["t"] for e in keys]) * 1000
        keep = np.ones(len(keys), bool)
        keep[rep] = False
        row = {"events": len(keys), "repeat_downs": len(rep),
               "repeat_keys": collections.Counter(keys[i]["key"] for i in rep).most_common(6),
               "first_repeat_after_down_ms": q(first_gap, (10, 50, 90)), "repeat_gap_ms": q(gaps, (10, 50, 90))}
        for lab, tt in (("all", t), ("no_repeats", t[keep])):
            sc = scan(tt, Ps)
            row[f"scan_top_{lab}"] = [(float(Ps[i]), round(float(sc[i]), 4)) for i in np.argsort(-sc)[:6]]
            row[f"scan_median_{lab}"] = round(float(np.median(sc)), 4)
        res[name] = row
        print(name, row)
    (OUT / "repeat.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
