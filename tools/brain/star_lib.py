"""PLAN-utility 2b-0 (the star's shape, measured): shared pieces of the star_*.py measurements. Reads only; writes
nothing itself. No GPU, no game.

THE TWO SHAPES (the mob's place against ours in the facing's frame: d = forward px from OUR FEET's x, + in front;
v = the mob's FEET y - the reference y, y down: + = the mob lower; the body = the kind's stand box `lt / rb` around
the feet, as the registry's `mob.<kind>.body_box` - not mirrored, as close_casts.py and situation.py take it):

  shape_a   THE FACTS' RECTANGLE AS BUILT (neuro/brain/utility/situation.py, the `box` loop): the mob's CENTRE x not
            behind ours (d_c >= 0: 2b-1's near end), d_c <= R + half (half = max(-lt, rb): the body's wider half) and
            its feet -75 <= v <= +110 (the registry's `us.throw_box` = [0, R, -75, 110]).
  shape_b   MEOWDB'S BAND (docs/meowdb.md 5b) and its free variants, `params` (dict):
              x0  where the band begins in front (meowdb 65)       c   its centre line above the reference (28)
              h0  its half height at x0 (12.25 continuous, 16 stepped: both give 96 at the 400 px step)
              k   the widening, px of half height per px forward (0.25)
              s   the step length (20; 0 = continuous): a step's half height is the one at its START x
              end where it ends: "R" = at the reach, or a number added to R (+5: meowdb's last step 385-405)
              xref  "body" (the body box's x span) or "centre" (the mob's centre x only)
              yref  "body" (the body's height span) / "feet" / "mid" (half way up the body)
              near  True = also 2b-1's near end (the centre not behind us)
            A mob QUALIFIES when its x span [a, b] meets [x0, E] and at the farthest x it reaches (the band is widest
            there), b' = min(b, E), the band [-c - h, -c + h] (h at b', or at its step's start) meets the body's height
            span. That is exactly "overlaps a shaded step" for a band that never narrows.

`Rec`  one (cast, mob) geometry, arrays: d_lo, d_hi, d_c (forward), v (feet - reference y), top (lt[1] < 0), half.
"""
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "step2b0"
STEP2B1 = corpus_root() / "work" / "utility-plan" / "step2b1"
M1B = corpus_root() / "work" / "motor" / "m1b"
DEPTH = corpus_root() / "work" / "track-plan" / "step5b-depth"
RUNS = Path(r"C:\Users\Yoav\dev\neuro\runs\v2")
CACHE = corpus_root() / "work" / "utility-plan" / "amend" / "cache"
LIVE = ("live", "hit", "tentative")
A_DY = (-75.0, 110.0)
MEOW = {"x0": 65.0, "c": 28.0, "h0": 12.25, "k": 0.25, "s": 0.0, "end": 0.0, "xref": "body", "yref": "body",
        "near": False}
MEOW_STEP = dict(MEOW, h0=16.0, s=20.0, end=5.0)
_BODY = {}


def body(kind):
    """(lt_x, top, rb_x) of the kind's first stand frame (assets/mcw/mobs/<kind>/mob.json), as events._body and the
    registry's body_box; unknown: (-20, -40, 20)."""
    kind = int(kind)
    if kind not in _BODY:
        p = ROOT / "assets" / "mcw" / "mobs" / str(kind) / "mob.json"
        b = (-20.0, -40.0, 20.0)
        if p.exists():
            m = json.loads(p.read_text(encoding="utf-8"))
            fr = m.get("frames") or {}
            f0 = (fr.get("stand") or fr.get("move") or fr.get("fly") or [{}])[0]
            lt, rb = f0.get("lt") or (-30, -50), f0.get("rb") or (30, 0)
            b = (float(lt[0]), float(lt[1]), float(rb[0]))
        _BODY[kind] = b
    return _BODY[kind]


def name(kind):
    p = ROOT / "assets" / "mcw" / "mobs" / str(int(kind)) / "mob.json"
    return json.loads(p.read_text(encoding="utf-8")).get("name", str(kind)) if p.exists() else str(kind)


def rel(mx, my, kind, x, y, f):
    """One mob against us: dict(d_lo, d_hi, d_c, v, top, half)."""
    b = body(kind)
    lo, hi = sorted(((mx + b[0] - x) * f, (mx + b[2] - x) * f))
    return {"d_lo": lo, "d_hi": hi, "d_c": (mx - x) * f, "v": my - y, "top": b[1], "half": max(-b[0], b[2], 0.0)}


def arrays(recs):
    keys = ("d_lo", "d_hi", "d_c", "v", "top", "half", "R")
    return {k: np.array([r[k] for r in recs], float) for k in keys}


def shape_a(a):
    """The facts' rectangle as situation.py builds it (the module's text) -> bool array."""
    d, v = a["d_c"], a["v"]
    return (d >= 0) & (d <= a["R"] + a["half"]) & (v >= A_DY[0]) & (v <= A_DY[1])


def shape_b(a, p):
    """The band (the module's text) -> bool array."""
    E = a["R"] + float(p["end"])
    if p["xref"] == "centre":
        lo, hi = a["d_c"], a["d_c"]
    else:
        lo, hi = a["d_lo"], a["d_hi"]
    ok = (hi >= p["x0"]) & (lo <= E)
    xb = np.minimum(hi, E)
    xb = np.maximum(xb, p["x0"])
    if p["s"] and p["s"] > 0:
        last = p["x0"] + np.floor(max(0.0, (E.max() if np.ndim(E) else E) - p["x0"] - 1e-6) / p["s"]) * p["s"]
        xs = p["x0"] + np.floor((xb - p["x0"]) / p["s"]) * p["s"]
        xs = np.minimum(xs, p["x0"] + np.floor(np.maximum(0.0, E - p["x0"] - 1e-6) / p["s"]) * p["s"])
        del last
    else:
        xs = xb
    h = p["h0"] + p["k"] * (xs - p["x0"])
    btop, bbot = -p["c"] - h, -p["c"] + h
    v, top = a["v"], a["top"]
    if p["yref"] == "feet":
        mtop, mbot = v, v
    elif p["yref"] == "mid":
        mtop = mbot = v + top / 2
    else:
        mtop, mbot = v + top, v
    ok &= (mbot >= btop) & (mtop <= bbot)
    if p.get("near"):
        ok &= a["d_c"] >= 0
    return ok


# ----------------------------------------------------------------------------------------------- captures
def cap_cached(cap):
    """capload.Cap from amend/cache's compact arrays READ ONLY (never written: if the cache is missing or older than
    the kept replay this raises rather than let capload write one under amend/)."""
    os.environ["BRAIN_NOCACHE"] = "1"
    from capload import Cap, CACHED
    cp = Cap(cap, need_state=False)
    base = corpus_root() / "work" / cap
    tdir = base / cp.kept
    files = sorted(tdir.glob("rows_*.pkl"))
    cf = CACHE / f"{cap.replace('#', '_')}__{tdir.name}.pkl"
    if not cf.exists() or (files and cf.stat().st_mtime <= max(f.stat().st_mtime for f in files)):
        raise FileNotFoundError(f"no fresh cache for {cap}: {cf}")
    with open(cf, "rb") as fh:
        cp.__dict__.update(pickle.load(fh))
    cp.has_state = True
    cp._graph()
    return cp


def floor_y(cp, i):
    """close_casts.py's floor: our feet at the last STAND frame within 1.0 s before frame i (else our feet now)."""
    T, me, place = cp.T, cp.me, cp.place
    k = i
    while k > 0 and T[i] - T[k] < 1.0 and place[k] != cp.STAND:
        k -= 1
    return me[k, 1] if place[k] == cp.STAND and not np.isnan(me[k, 1]) else me[i, 1]


def us_at(cp, t, win=0.12):
    """close_casts.us_at: the nearest frame to t with us seen -> (i, x, y) or (i, None, None)."""
    i = cp.at(t)
    for d in range(0, 12):
        for k in (i - d, i + d):
            if 0 <= k < cp.n and abs(cp.T[k] - t) <= win and not np.isnan(cp.me[k, 0]):
                return k, float(cp.me[k, 0]), float(cp.me[k, 1])
    return i, None, None
