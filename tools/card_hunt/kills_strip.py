"""Frames of 20261219_002407_card at given arrival times, cropped around a screen point -> one PNG (CPU).
    python tools/card_hunt/kills_strip.py OUT.png CX CY T1 T2 ...
"""
import json, sys
from pathlib import Path
import cv2, numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "perc")); sys.path.insert(0, str(ROOT))
import frames as rec
from neuro.card.space import Card
RUN = Path(r"F:\dev\maple-corpus\card\20261219_002407_card")
out, cx, cy, ts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), [float(x) for x in sys.argv[4:]]
v = rec.video(RUN)
card = Card(json.loads((RUN / "window.jsonl").read_text(encoding="utf-8").splitlines()[0])["x"], "cpu")
T = np.array(v.t)
tiles = []
for t in ts:
    i = int(np.argmin(abs(T - t)))
    img = card.to_bgr(v.frame(i))
    H, W = img.shape[:2]
    x0, y0 = max(0, min(W - 420, cx - 210)), max(0, min(H - 260, cy - 160))
    tl = img[y0:y0 + 260, x0:x0 + 420].copy()
    cv2.putText(tl, f"arrival {v.t[i]:.2f} n {v.n[i]}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    tiles.append(tl)
rows = [np.hstack(tiles[k:k + 4] + [np.zeros_like(tiles[0])] * (4 - len(tiles[k:k + 4]))) for k in range(0, len(tiles), 4)]
cv2.imwrite(out, np.vstack(rows)); print(out)
