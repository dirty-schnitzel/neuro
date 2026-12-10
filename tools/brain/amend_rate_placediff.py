"""amend_rate helper: WHERE the tracker's place rule run at 30 a second differs from the 60 result subsampled - each
run of differing frames against the nearest change of place in the 60 version (a landing = air -> stand, a take-off ...)
and its length.

    python tools/brain/amend_rate_placediff.py [M1 JJ2]   -> rate\\placediff.json
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_rate import CAPS, OUT, place_on, q  # noqa: E402
from capload import Cap  # noqa: E402


def main():
    res = {}
    for name in (sys.argv[1:] or ["M1", "JJ2"]):
        c = Cap(CAPS[name])
        P60 = c.place
        ch = np.nonzero(np.diff(P60) != 0)[0] + 1            # frames where the 60 place changes
        row = {}
        for par in (0, 1):
            idx = np.arange(par, c.n, 2)
            p30, _ = place_on(c, idx)
            dif = p30 != P60[idx]
            runs, i = [], 0
            while i < len(idx):
                if dif[i]:
                    j = i
                    while j + 1 < len(idx) and dif[j + 1]:
                        j += 1
                    f0 = idx[i]
                    k = ch[np.argmin(np.abs(ch - f0))] if len(ch) else f0
                    trans = (c.PLACES[P60[k - 1]] if P60[k - 1] >= 0 else "?", c.PLACES[P60[k]] if P60[k] >= 0 else "?")
                    runs.append({"t": float(c.T[f0]), "frames30": j - i + 1, "dt_to_60_change_s": float(c.T[k] - c.T[f0]),
                                 "60_change": f"{trans[0]}->{trans[1]}",
                                 "kind": f"{c.PLACES[P60[f0]] if P60[f0] >= 0 else '?'}(60)->"
                                         f"{c.PLACES[p30[i]] if p30[i] >= 0 else '?'}(30)"})
                    i = j + 1
                else:
                    i += 1
            near = [r for r in runs if abs(r["dt_to_60_change_s"]) <= 0.05]
            row["even" if par == 0 else "odd"] = {
                "runs": len(runs), "run_len_frames30": collections.Counter(r["frames30"] for r in runs).most_common(6),
                "within_50ms_of_a_60_change": len(near),
                "by_60_change_and_kind": collections.Counter(f"{r['60_change']} | {r['kind']}" for r in near).most_common(8),
                "dt_to_60_change_s": q([r["dt_to_60_change_s"] for r in runs], (10, 50, 90)),
                "far_runs": [r for r in runs if abs(r["dt_to_60_change_s"]) > 0.05][:15]}
        res[name] = row
        print(name, json.dumps(row, indent=1)[:3000])
        del c
    (OUT / "placediff.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
