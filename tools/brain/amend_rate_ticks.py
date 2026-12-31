"""amend_rate helper: the share of key events that share one report with another event (a neighbour within `tol`),
for the user's captures as recorded and re-timed (amend_rate.retime), at tolerances 1 / 2 / 3.5 ms.

    python tools/brain/amend_rate_ticks.py   -> rate\\same_tick.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_rate import CAPS, OUT, keys_of, retime, same_tick  # noqa: E402


def main():
    rng = np.random.default_rng(5)
    res = {}
    for name in CAPS:
        keys, _ = keys_of(name)
        t = np.array([e["t"] for e in keys])
        row = {}
        for mode in ("orig", "poll8", "grid75", "jitter"):
            vals = {tol: [] for tol in (0.001, 0.002, 0.0035)}
            for _ in range(1 if mode == "orig" else 5):
                tt = retime(t, mode, rng)
                for tol in vals:
                    vals[tol].append(same_tick(tt, tol))
            row[mode] = {f"{1000 * tol:g}ms": round(float(np.mean(v)), 4) for tol, v in vals.items()}
        d = np.diff(np.sort(t)) * 1000
        row["gaps_ms_under_8"] = np.histogram(d[d < 8], bins=np.arange(0, 8.5, 0.5))[0].tolist()
        res[name] = row
        print(name, row)
    (OUT / "same_tick.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
