"""Where the 1366x768 game client sits in the card's 1920x1080 frame, and whether it is 1:1.

    python offset.py FRAMES_DIR [--ref PNG] [--out DIR]

For every frame (PNG / JPG) in FRAMES_DIR: the rectangle WxH (W 1360-1372, H 762-774) whose four sides carry the
most edge energy per pixel (|horizontal step| on the two columns, |vertical step| on the two rows), found exactly
with cumulative sums over every (x, y). A 1:1 client gives the best score at 1366x768; a scaled one elsewhere.
Second check with --ref (a native 1366x768 frame of this PC's bank, same HUD): the bottom HUD strip of the ref
matched (normalized correlation) into the card's crop at scales 0.97-1.03 - the best scale should be 1.000.
Writes offset.json, and for the first frame full.png + crop_1366x768.png.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np


def edges(g: np.ndarray):
    g = g.astype(np.float32)
    gx = np.zeros_like(g)
    gy = np.zeros_like(g)
    gx[:, 1:] = np.abs(g[:, 1:] - g[:, :-1])   # gx[y, x] = step between x-1 and x
    gy[1:, :] = np.abs(g[1:, :] - g[:-1, :])
    return gx, gy


def best_rect(g: np.ndarray, Wc: int, Hc: int):
    gx, gy = edges(g)
    H, W = g.shape
    cx = np.vstack([np.zeros((1, W), np.float64), np.cumsum(gx, 0)])  # column sums down rows
    cy = np.hstack([np.zeros((H, 1), np.float64), np.cumsum(gy, 1)])  # row sums along columns
    ny, nx = H - Hc, W - Wc            # y0 in [1, ny), x0 in [1, nx): the bottom/right side at y0+Hc, x0+Wc
    ys = np.arange(1, ny)
    xs = np.arange(1, nx)
    Y, X = np.meshgrid(ys, xs, indexing="ij")
    left = cx[Y + Hc, X] - cx[Y, X]
    right = cx[Y + Hc, X + Wc] - cx[Y, X + Wc]
    top = cy[Y, X + Wc] - cy[Y, X]
    bot = cy[Y + Hc, X + Wc] - cy[Y + Hc, X]
    s = (left + right) / (2 * Hc) + (top + bot) / (2 * Wc)
    i = np.unravel_index(np.argmax(s), s.shape)
    return float(s[i]), int(X[i]), int(Y[i])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("frames")
    ap.add_argument("--ref", default=r"F:\dev\maple-corpus\work\fps30\step2\frames\005684.png")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    files = sorted([p for p in Path(a.frames).iterdir() if p.suffix.lower() in (".png", ".jpg")])
    out = Path(a.out) if a.out else Path(a.frames).parent
    res = []
    ref = cv2.imread(a.ref) if a.ref and Path(a.ref).exists() else None
    for k, f in enumerate(files):
        img = cv2.imread(str(f))
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        sizes = {}
        for Wc in range(1360, 1373, 2 if k else 1):
            for Hc in range(762, 775, 2 if k else 1):
                sizes[f"{Wc}x{Hc}"] = best_rect(g, Wc, Hc)
        top = sorted(sizes.items(), key=lambda kv: -kv[1][0])[:5]
        s0, ex, ey = sizes["1366x768"]
        row = {"file": f.name, "edge_x0": ex, "edge_y0": ey, "edge_score_1366x768": round(s0, 2),
               "edge_top5": [(n, round(v[0], 2), v[1], v[2]) for n, v in top]}
        x0, y0 = ex, ey
        if ref is not None:
            # the HUD's bottom strip of a native frame, found in the whole card frame: offset = its place - (0, 700)
            strip = ref[700:768, 0:1366]
            scales = {}
            for sc in (np.round(np.arange(0.97, 1.0301, 0.005), 3) if k == 0 else [1.0]):
                t = cv2.resize(strip, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_LINEAR)
                m = cv2.matchTemplate(img, t, cv2.TM_CCOEFF_NORMED)
                _, mx, _, loc = cv2.minMaxLoc(m)
                scales[str(sc)] = (round(float(mx), 4), loc)
            row["hud_strip_ncc_by_scale"] = scales
            mx, loc = scales["1.0"]
            x0, y0 = int(loc[0]), int(loc[1]) - 700
            row["hud_ncc_1.0"] = mx
        row["x0"], row["y0"] = x0, y0
        if k == 0:
            crop = img[y0:y0 + 768, x0:x0 + 1366]
            cv2.imwrite(str(out / "full.png"), img)
            cv2.imwrite(str(out / "crop_1366x768.png"), crop)
            if ref is not None:
                cv2.imwrite(str(out / "ref_vs_crop.png"), np.vstack([crop, ref]))
        res.append(row)
        print(f.name, "hud", x0, y0, row.get("hud_ncc_1.0"), "edges", ex, ey, round(s0, 2), top[:2])
    xy = {(r["x0"], r["y0"]) for r in res}
    summary = {"n_frames": len(res), "distinct_offsets": sorted(xy), "rows": res}
    with open(out / "offset.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)
    print("distinct offsets:", sorted(xy))
    if res and "hud_strip_ncc_by_scale" in res[0]:
        print("hud strip ncc by scale:", {k: v[0] for k, v in res[0]["hud_strip_ncc_by_scale"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
