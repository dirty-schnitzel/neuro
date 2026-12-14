"""PLAN-wide-view measurement 6: shared pieces (loading, the views, the node geometry). No GPU, nothing pressed.

The loader is utility-build's `tools/brain/capload.py` (the kept replay's compact cache + the user's keys + our place
by track/us.Place). It is not on this branch: it is imported from a detached copy of `origin/utility-build`
(env M6_UB, default the scratchpad copy named below). The casts and their targets are amend_shot.py's per-cast rows
(`F:/dev/maple-corpus/work/utility-plan/amend/shot/<NAME>.json`, `_casts`: a cast = an attack press or a held-key
recast with its MP fall; the target = the mob whose hit / die reaction was matched to the cast by the star's flight
line, PLAN-utility measurement 7).

Views (map px; cam = the scene camera = the map point at the screen's top-left, from the kept replay):
  1366       x cam .. cam+1366, y cam .. cam+700 (the play area above the HUD)
  1920_up    x cam-277 .. cam+1643, y cam-312 .. cam+700      (all 312 extra rows above)
  1920_down  x cam-277 .. cam+1643, y cam .. cam+1012          (all below)
  1920_split x cam-277 .. cam+1643, y cam-156 .. cam+856       (156 / 156)
  1920_clamped  the split view moved inside vrBounds (an assumption: the rule the 1366 camera follows here)
No clamping at the map's bounds is applied to the other 1920 views (the brief: geometry only).
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

UB = Path(os.environ.get("M6_UB", r"C:\Users\Yoav\AppData\Local\Temp\claude\s\227885335117\scratchpad\ub-m6"))
sys.path.insert(0, str(UB / "tools" / "brain"))
from capload import Cap  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\wide-view-plan\m6")
SHOT = Path(r"F:\dev\maple-corpus\work\utility-plan\amend\shot")
CAPS = {"JJ2": "20261210_001917_1#0", "REF": "20261210_103325_2#0", "M1": "20261126_200826_2#0",
        "M2": "20261126_202434_4#0", "M3": "20261127_235920_1#2"}
VIEWS = {"1366": (0, 1366, 0, 700), "1920_up": (-277, 1643, -312, 700),
         "1920_down": (-277, 1643, 0, 1012), "1920_split": (-277, 1643, -156, 856),
         "1920_clamped": None}
BOUNDS = {}     # the map's vrBounds, set by the caller per capture (for 1920_clamped)
SEEN = ("live", "hit", "tentative", "dying")          # on screen this frame
HELD = SEEN + ("hidden", "offscreen")                  # held by the tracker (also remembered)


def pct(v, nd=1):
    a = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if len(a) == 0:
        return {"n": 0}
    p = np.percentile(a, [0, 10, 50, 90, 100])
    return {"n": int(len(a)), "min": round(float(p[0]), nd), "p10": round(float(p[1]), nd),
            "p50": round(float(p[2]), nd), "p90": round(float(p[3]), nd), "max": round(float(p[4]), nd)}


def inside(x, y, cam, view):
    if view == "1920_clamped":
        # an EXTRA variant, an assumption: the 1920 split view moved inside vrBounds by the rule the 1366 camera
        # follows in these captures (cam x >= left, cam x + width <= right, cam y >= top, cam y + window <= bottom)
        b = BOUNDS
        cx = min(max(cam[0] - 277, b["left"]), b["right"] - 1920)
        cy = min(max(cam[1] - 156, b["top"]), b["bottom"] - 1080)
        return (cx <= x) & (x < cx + 1920) & (cy <= y) & (y < cy + 1012)
    x0, x1, y0, y1 = VIEWS[view]
    return (cam[0] + x0 <= x) & (x < cam[0] + x1) & (cam[1] + y0 <= y) & (y < cam[1] + y1)


def edge_dist(x, y, cam):
    """distance to the nearest edge of the 1366 x 700 play area (negative: outside)"""
    sx, sy = x - cam[0], y - cam[1]
    return float(min(sx, 1366 - sx, sy, 700 - sy))


def node_points(g, step=4.0):
    """per floor node id: an array of (x, surface y) every `step` px along its footholds, and its length in px"""
    pts = {}
    for ci, ch in enumerate(g.chains):
        lo, hi = g.seg_lo[ci], g.seg_hi[ci]
        xs, ys = [], []
        for s in range(lo, hi):
            x1, y1, x2, y2 = g.seg_x1[s], g.seg_y1[s], g.seg_x2[s], g.seg_y2[s]
            k = max(2, int(np.ceil((x2 - x1) / step)) + 1)
            t = np.linspace(0, 1, k)
            xs.append(x1 + t * (x2 - x1))
            ys.append(y1 + t * (y2 - y1))
        a = np.stack([np.concatenate(xs), np.concatenate(ys)], 1)
        pts[int(ch[0])] = a
    return pts


def load(name):
    cp = Cap(CAPS[name])
    d = json.loads((SHOT / f"{name}.json").read_text(encoding="utf-8"))
    casts = sorted(d["_casts"], key=lambda c: c["t"])
    return cp, casts, d
