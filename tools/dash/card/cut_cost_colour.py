"""Where cv2's YUY2 -> BGR differs from the card's model (cut_cost.py's colour row): signed bias per channel, and the same
against the CPU model without the sharpening undone. CPU only, 10 frames of the recording cut_cost.py used.

    .venv\\Scripts\\python.exe tools\\dash\\card\\cut_cost_colour.py
Output: F:\\dev\\maple-corpus\\work\\dashboard-plan\\card-first\\cut_cost\\cut_cost_colour.json
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from neuro.card import space                                  # noqa: E402
from neuro.card.record import Tape                            # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\card-first\cut_cost")
tape = Tape(Path(r"F:\dev\maple-corpus\card\20261219_002407_card"))
x0, y0 = tape.window(6000)
card = space.Card(x0, dev="cpu")
res = {}
acc = {k: [] for k in ("undo", "no_undo")}
for i in range(6000, 6600, 60):
    f = tape.raw(0, i)
    c = cv2.cvtColor(f[y0:y0 + space.H, x0:x0 + space.W], cv2.COLOR_YUV2BGR_YUY2).astype(np.int16)
    for k, undo in (("undo", True), ("no_undo", False)):
        m = card.to_bgr(space.k_of(f, x0, y0), undo=undo).astype(np.int16)
        d = c - m
        acc[k].append((d.reshape(-1, 3).mean(0), np.abs(d).reshape(-1, 3).mean(0), (np.abs(d).max(2) > 8).mean()))
for k, v in acc.items():
    res[k] = {"n_frames": len(v), "signed_mean_cv2_minus_model_BGR": [round(float(x), 2) for x in np.mean([r[0] for r in v], 0)],
              "mean_abs_BGR": [round(float(x), 2) for x in np.mean([r[1] for r in v], 0)],
              "share_px_over_8": round(float(np.mean([r[2] for r in v])), 4)}
print(json.dumps(res, indent=1))
(OUT / "cut_cost_colour.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
