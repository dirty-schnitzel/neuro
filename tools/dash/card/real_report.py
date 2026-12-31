"""PLAN-dashboard card-first, the REAL card: the arms' numbers side by side (reads OUT/<arm>/arm.json, owner.json,
dash.json; nothing is run). Adds the CPU's spread: % of one core per 10 s piece of the arm's window (min / p50 / max),
by cycles and by process_time, and serve's Pacer line (rate reached, late ticks).

    python tools/dash/card/real_report.py        -> OUT/report.json (+ printed)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\card-first\real")


def pieces(rows, lo, hi, hz, step=10.0):
    r = np.array([x for x in rows if lo <= x[0] <= hi], float)
    if len(r) < 3:
        return None
    cyc, pt = [], []
    t = r[0, 0]
    while t + step <= r[-1, 0]:
        i, j = np.searchsorted(r[:, 0], t), np.searchsorted(r[:, 0], t + step)
        j = min(j, len(r) - 1)
        if j > i:
            wall = r[j, 0] - r[i, 0]
            cyc.append(100 * (r[j, 1] - r[i, 1]) / hz / wall)
            pt.append(100 * (r[j, 2] - r[i, 2]) / wall)
        t += step
    q = lambda a: [round(float(x), 1) for x in np.percentile(a, (0, 50, 100))]      # noqa: E731
    return {"n_pieces": len(cyc), "cycles_min_p50_max": q(cyc), "process_time_min_p50_max": q(pt)}


def main():
    rep = {}
    for arm in "ABCD":
        d = OUT / arm
        if not (d / "arm.json").exists():
            continue
        a = json.loads((d / "arm.json").read_text(encoding="utf-8"))
        o = json.loads((d / "owner.json").read_text(encoding="utf-8"))
        lo, hi = a["window_s"][0], a["window_s"][1]
        r = {"owner_cpu": a["owner_cpu"], "owner_cpu_10s": pieces(o["samples"], lo, hi, a["cycle_hz"])}
        if (d / "dash.json").exists():
            dl = json.loads((d / "dash.json").read_text(encoding="utf-8"))
            r["dash_cpu"] = a.get("dash_cpu")
            r["dash_cpu_10s"] = pieces(dl["samples"], lo, hi, a["cycle_hz"])
        for k in ("picture_own_window", "picture_dashboard", "tap_ms", "numbers", "window_changes", "own_window_show_call_ms"):
            if k in a:
                r[k] = a[k]
        if a["prog"] == "serve":
            r["runs"] = [x["numbers"] for x in a["runs"]]
            text = (d / "stdout.txt").read_text(encoding="utf-8", errors="replace")
            r["pacer"] = re.findall(r"rate: asked.*", text)
            r["lie_detector"] = re.findall(r".*LIE DETECTOR.*", text)
            r["minimap_misses"] = len(re.findall(r"no minimap window", text))
            r["no_scene_camera_lines"] = len(re.findall(r"no scene camera for", text))
            r["serve_end_lines"] = [x for x in text.splitlines() if re.search(r"the window:|the card: \d", x)]
        rep[arm] = r
    (OUT / "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
