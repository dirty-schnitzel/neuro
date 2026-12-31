"""Our place in a live run (its ticks.jsonl): how long our name tag was not read, and whether our place was known all the same.

    python tools/perc/track/hidden_live.py [RUN]      RUN: a run folder; none: the newest under runs/ that holds a ticks.jsonl
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]


def main():
    if len(sys.argv) > 1:
        run = Path(sys.argv[1])
    else:
        run = max((ROOT / "runs").glob("**/ticks.jsonl"), key=lambda p: p.stat().st_mtime).parent
    rows = []
    for line in open(run / "ticks.jsonl", encoding="utf-8"):
        r = json.loads(line)
        f, tm = r.get("facts") or {}, r.get("timings") or {}
        if f.get("scene_cam") is None:
            continue
        p = tm.get("parts") or {}
        rows.append((f["t"], "read" if f.get("tag") else (f.get("tag_part") or [None] * 6)[5] or "none",
                     p.get("self_part", 0) + p.get("self_wide", 0), tm.get("tick_ms") or tm.get("perceive_ms") or 0.0, r["obs"].get("me_map")))
    if not rows:
        raise SystemExit(f"{run}: no look with a camera")
    how, lost = Counter(q[1] for q in rows), [q for q in rows if q[1] != "read"]
    print(f"{run}\n{len(rows)} looks, {rows[-1][0] - rows[0][0]:.0f} s. The name tag read whole on {how['read'] / len(rows):.1%}.")
    if lost:
        ok = [q for q in lost if q[1] != "none"]
        print(f"Not read on {len(lost)} looks: our place known on {len(ok) / len(lost):.1%} of them "
              f"(by its visible part {how['tag']}, with the body {how['both']}, by the body {how['body']}; not known {how['none']}).")
    for name, bad in (("the name tag not read", lambda q: q[1] != "read"), ("our place not known", lambda q: q[1] == "none")):
        holes, i = [], 0
        while i < len(rows):
            j = i
            while j < len(rows) and bad(rows[j]):
                j += 1
            if j > i:
                holes.append((rows[j - 1][0] - rows[i][0] + 0.03, rows[i][0], rows[max(0, i - 1)][4]))
            i = j + 1
        holes.sort(reverse=True)
        print(f"Longest times with {name}: " + (", ".join(f"{d:.1f} s at {t:.1f} s (last place {p})" for d, t, p in holes[:5] if d >= 0.1) or "none"))
    for name, z in (("the tag read", [q for q in rows if q[1] == "read"]), ("not read", lost)):
        if z:
            print(f"ms a look with {name}: p50 {np.median([q[3] for q in z]):.1f}, p99 {np.percentile([q[3] for q in z], 99):.1f}, "
                  f"of it for our place p50 {np.median([q[2] for q in z]):.1f}, max {max(q[2] for q in z):.1f}")


if __name__ == "__main__":
    main()
