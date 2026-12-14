"""Reads snap_game.py's corner grabs (rows 756-767 of the client, 3 grabs each) and says, per corner, how many
pixels differ between rounding on (DEFAULT) and DONOTROUND, against the noise between grabs of one state.
Writes corners.json and corners.png (each state's two corner patches, x8)."""
import json
from pathlib import Path

import cv2
import numpy as np

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\snap-game")
tags = ["A_default_before", "B_square", "C_default_again", "D_square_again", "nontopmost_30s", "topmost_30s",
        "R_restored"]
S = 16
g = {t: np.load(OUT / f"corners_{t}.npy").astype(int) for t in tags}


def patch(a, side):
    return a[..., :, :S, :] if side == "L" else a[..., :, -S:, :]


def ndiff(a, b):
    return int(np.any(a != b, axis=-1).sum())


res = {}
for side in "LR":
    r = {}
    for t in tags:
        p = patch(g[t], side)
        r[f"noise_{t}"] = [ndiff(p[0], p[1]), ndiff(p[1], p[2])]
    for a, b in [("A_default_before", "B_square"), ("B_square", "C_default_again"), ("C_default_again", "D_square_again"),
                 ("A_default_before", "C_default_again"), ("B_square", "D_square_again"),
                 ("D_square_again", "nontopmost_30s"), ("D_square_again", "topmost_30s")]:
        r[f"{a}_vs_{b}"] = ndiff(patch(g[a], side)[0], patch(g[b], side)[0])
    # where they differ (rounding on vs off), as a mask of the 12x16 patch
    m = np.any(patch(g["A_default_before"], side)[0] != patch(g["B_square"], side)[0], axis=-1)
    r["mask_A_vs_B"] = ["".join("#" if v else "." for v in row) for row in m]
    r["A_pixels_bottom_row_outer4"] = (patch(g["A_default_before"], side)[0][-1, :4] if side == "L"
                                       else patch(g["A_default_before"], side)[0][-1, -4:]).tolist()
    r["B_pixels_bottom_row_outer4"] = (patch(g["B_square"], side)[0][-1, :4] if side == "L"
                                       else patch(g["B_square"], side)[0][-1, -4:]).tolist()
    res[side] = r
rows = []
for t in tags:
    a = g[t][0].astype(np.uint8)
    rows.append(np.hstack([a[:, :S], np.full((12, 4, 3), 255, np.uint8), a[:, -S:]]))
sheet = np.vstack([np.vstack([r, np.full((2, r.shape[1], 3), 128, np.uint8)]) for r in rows])
cv2.imwrite(str(OUT / "corners.png"), cv2.resize(sheet, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST))
res["sheet_rows"] = tags
(OUT / "corners.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print(json.dumps(res, indent=1))
