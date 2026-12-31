"""Which pixels of the status bar + quickslot area are opaque UI: for each pixel of the region, over every frame in
F:\\dev\\maple-corpus\\work\\dashboard-plan\\look\\frames\\ (4 captures, 4 maps), the share of frames equal to the
pixel's most common BGR value. Writes look\\constancy.npz (mode, share) and look\\constancy_x3.png (the mode where
share == 1, magenta where it varies; x3 nearest, a ruler every 10 px).

    .venv\\Scripts\\python tools\\dash\\look\\constancy.py
"""
from pathlib import Path

import cv2
import numpy as np

LOOK = Path(r"F:\dev\maple-corpus\work\dashboard-plan\look")
X0, Y0, X1, Y1 = 280, 580, 1090, 768


def main():
    fs = sorted((LOOK / "frames").glob("*.png"))
    st = np.stack([cv2.imread(str(f))[Y0:Y1, X0:X1] for f in fs])          # N,H,W,3
    packed = (st[..., 0].astype(np.int32) << 16) | (st[..., 1].astype(np.int32) << 8) | st[..., 2]
    srt = np.sort(packed, axis=0)
    n = len(fs)
    # mode per pixel by runs along axis 0
    best = np.zeros(packed.shape[1:], np.int32)
    bestc = np.zeros(packed.shape[1:], np.int32)
    run = np.ones(packed.shape[1:], np.int32)
    for i in range(1, n):
        same = srt[i] == srt[i - 1]
        run = np.where(same, run + 1, 1)
        upd = run > bestc
        bestc = np.where(upd, run, bestc)
        best = np.where(upd, srt[i], best)
    upd = bestc == 0
    best = np.where(upd, srt[0], best)
    bestc = np.maximum(bestc, 1)
    mode = np.dstack([(best >> 16) & 255, (best >> 8) & 255, best & 255]).astype(np.uint8)
    share = bestc / n
    np.savez(LOOK / "constancy.npz", mode=mode, share=share, origin=np.array([X0, Y0]), n=n)
    vis = mode.copy()
    vis[share < 1] = (255, 0, 255)
    big = cv2.resize(vis, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
    pad = np.full((big.shape[0] + 30, big.shape[1] + 40, 3), 255, np.uint8)
    pad[30:, 40:] = big
    for x in range(X0 - X0 % 10, X1, 10):
        px = 40 + (x - X0) * 3
        if px >= 40:
            cv2.line(pad, (px, 20 if x % 50 else 10), (px, 29), (0, 0, 0), 1)
            if x % 50 == 0:
                cv2.putText(pad, str(x), (px - 10, 9), cv2.FONT_HERSHEY_PLAIN, 0.7, (0, 0, 0), 1)
    for y in range(Y0 - Y0 % 10, Y1, 10):
        py = 30 + (y - Y0) * 3
        if py >= 30:
            cv2.line(pad, (30 if y % 50 else 20, py), (39, py), (0, 0, 0), 1)
            cv2.putText(pad, str(y), (0, py + 4), cv2.FONT_HERSHEY_PLAIN, 0.6, (0, 0, 0), 1)
    cv2.imwrite(str(LOOK / "constancy_x3.png"), pad)
    print(n, "frames; constant px", int((share == 1).sum()), "of", share.size)


if __name__ == "__main__":
    main()
