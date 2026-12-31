"""PLAN-motor M4 amendment: picture sheets of recording 1 (20261219_002407_card) around chosen moments, to look at.

    python tools/brain/m4_lag_sheet.py NAME T0 [T1 ...] [--offs -0.1,0,0.1,...] [--crop W]

Each moment T (the keys' clock, s) -> one row of tiles: the recording's video frame nearest T + each offset, the card's
picture turned back to BGR on the CPU (neuro/card/space.Card(x0, "cpu").to_bgr), cropped W x W*0.56 around our tag (the
kept look nearest T) or the whole window halved when no tag. Every tile is labelled with its frame number and its time
from T in ms. -> OUT/sheet_NAME.png. Reads only; no GPU.
"""
import argparse
import json
import pickle
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
import frames as rec  # noqa: E402
from neuro.card.space import Card  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\m4-amend\lag")
RUN = Path(r"F:\dev\maple-corpus\card\20261219_002407_card")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("t", type=float, nargs="+")
    ap.add_argument("--offs", default="-0.1,0,0.05,0.1,0.15,0.2,0.3,0.5")
    ap.add_argument("--crop", type=int, default=420)
    a = ap.parse_args()
    offs = [float(x) for x in a.offs.split(",")]
    v = rec.video(RUN)
    T = np.array(v.t)
    x0 = json.loads((RUN / "window.jsonl").read_text(encoding="utf-8").splitlines()[0])["x"]
    card = Card(x0, "cpu")
    L = pickle.loads((OUT / "looks_rec1.pkl").read_bytes())["looks"]
    LT = np.array([r["t"] for r in L])
    W = a.crop
    H = int(W * 0.56)
    rows = []
    for t in a.t:
        k = int(np.abs(LT - t).argmin())
        tag = next((L[q]["tag"] for q in range(k, max(0, k - 60), -1) if L[q]["tag"] is not None), None)
        tiles = []
        for o in offs:
            i = int(np.abs(T - (t + o)).argmin())
            K = v.frame(i)
            img = np.zeros((H, W, 3), np.uint8) if K is None else card.to_bgr(K)
            if K is not None:
                if tag is not None:
                    cx, cy = int(tag[0] + tag[2] / 2), int(tag[1])
                    xa, ya = max(0, min(img.shape[1] - W, cx - W // 2)), max(0, min(img.shape[0] - H, cy - int(H * 0.7)))
                    img = img[ya:ya + H, xa:xa + W].copy()
                else:
                    img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
            cv2.putText(img, f"n{v.n[i]} {1000 * (v.t[i] - t):+.0f}ms", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                        (0, 255, 255), 1)
            tiles.append(img)
        row = np.hstack(tiles)
        cv2.putText(row, f"T={t}", (4, H - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        rows.append(row)
    p = OUT / f"sheet_{a.name}.png"
    cv2.imwrite(str(p), np.vstack(rows))
    print(p)


if __name__ == "__main__":
    main()
