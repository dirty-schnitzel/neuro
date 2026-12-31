"""PLAN-second-pc P1 -> PLAN-card-perception step 1: what the MS2130 does to a native frame, fitted on P1's grabs.

    python tools/hw/p1_model.py P1_DIR          fits on pictures 1-2, then grades 1-4 (3 and 4: game frames, not fitted)

card(rgb) -> (Y, U, V) as the card's YUY2 carries them (U, V at half width):
  1. RGB -> BT.709 limited range (the chroma a little weaker than the standard's: fitted)
  2. the chroma taken at the even pixel, 1/4 1/2 1/4 over its two neighbours in the row
  3. the luma sharpened along the row: Y + g (2 Y - left - right), clipped to 0..255 (the neighbour outside the
     picture counts as 0: only the desktop's first and last column)
The numbers are fitted, not assumed: fit() returns them.
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

NAMES = {1: "1_colours", 2: "2_edges", 3: "3_game_even", 4: "4_game_odd"}
WINDOW = {3: (276, 148), 4: (263, 142)}   # where the 1366x768 game frame sits in pictures 3 and 4


def load(p1: Path, n: int) -> tuple:
    z = np.load(p1 / "grab" / f"{n}_yuy2.npz")
    ref = cv2.imread(str(p1 / "charts" / f"{NAMES[n]}.png"))[:, :, ::-1].astype(np.float64)
    return ref, z["Y"].astype(np.float64), z["U"].astype(np.float64), z["V"].astype(np.float64)


def _pad(a, **kw):
    return np.pad(a, ((0, 0), (1, 1)), **(kw or {"mode": "edge"}))


def fit(p1: Path) -> dict:
    """Colour weights on picture 1's patch centres (flat, so no filter acts); the gain on picture 2's grey noise."""
    ref, Y, U, V = load(p1, 1)
    rows = (1080 - 48) // 16
    ys = np.arange(rows) * 16 + 24
    xs = np.arange(120) * 16 + 8
    c = ref[np.ix_(ys, xs)].reshape(-1, 3)
    A = np.c_[c, np.ones(len(c))]
    m = {k: np.linalg.lstsq(A, p[np.ix_(ys, x)].ravel(), rcond=None)[0].tolist()
         for k, p, x in (("Y", Y, xs), ("U", U, xs // 2), ("V", V, xs // 2))}
    ref, Y, _, _ = load(p1, 2)
    t = (ref[640:840] @ np.array(m["Y"][:3])) + m["Y"][3]
    lap = 2 * t[:, 1:-1] - t[:, :-2] - t[:, 2:]
    got = Y[640:840, 1:-1]
    ok = (got > 0) & (got < 255)
    m["gain"] = float(np.sum(lap[ok] * (got - t[:, 1:-1])[ok]) / np.sum(lap[ok] ** 2))
    return m


def card(rgb: np.ndarray, m: dict) -> tuple:
    f = rgb.astype(np.float64)
    y, u, v = (f @ np.array(m[k][:3]) + m[k][3] for k in "YUV")
    y = np.rint(y)
    p = _pad(y, constant_values=0)
    y = np.clip(np.floor(y + m["gain"] * (2 * y - p[:, :-2] - p[:, 2:])), 0, 255)
    out = [y]
    for c in (u, v):
        p = _pad(np.floor(c))
        out.append(np.clip(np.floor(0.25 * p[:, :-2] + 0.5 * p[:, 1:-1] + 0.25 * p[:, 2:] + 0.75)[:, 0::2], 0, 255))
    return tuple(out)


def line(e: np.ndarray) -> str:
    e = np.abs(e)
    return (f"mean {e.mean():.2f} p99 {np.percentile(e, 99):.0f} max {e.max():.0f} "
            f"over 2: {100 * (e > 2).mean():.3f} %")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("p1", type=Path)
    a = ap.parse_args()
    m = fit(a.p1)
    (a.p1 / "model.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    print(json.dumps({k: np.round(v, 5).tolist() for k, v in m.items()}))
    for n in NAMES:
        if not (a.p1 / "grab" / f"{n}_yuy2.npz").exists():
            continue
        keep = np.zeros((1080, 1920), bool)
        if n in WINDOW:                                  # the game's own pixels
            x, y = WINDOW[n]
            keep[y:y + 768, x:x + 1366] = True
        else:
            keep[:1000, 1:-1] = True                     # the mouse pointer stood below row 1000
        ref, *got = load(a.p1, n)
        want = card(ref, m)
        raw = [ref @ np.array(m[k][:3]) + m[k][3] for k in "YUV"]
        for i, k in enumerate("YUV"):
            kp = keep if i == 0 else keep[:, 0::2]
            simple = raw[i] if i == 0 else raw[i][:, 0::2]
            e = want[i] - got[i]
            print(f"picture {n} {k}: model {line(e[kp])}   | without filters {line((simple - got[i])[kp])}")
            if n > 2 and np.abs(e[kp]).max() > 2:
                yy, xx = np.nonzero((np.abs(e) > 2) & kp)
                print(f"    over 2 in rows {yy.min()}-{yy.max()}, columns {xx.min()}-{xx.max()}, {len(yy)} places")
    return 0


if __name__ == "__main__":
    sys.exit(main())
