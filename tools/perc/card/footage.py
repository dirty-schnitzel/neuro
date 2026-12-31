"""Frames of the card recordings (PLAN-card-perception): the game window of walk3.mkv / farm2.mkv as the card's own
planes.

    python tools/perc/card/footage.py FILE SECOND OUT.png        one frame as a BGR picture (to look at)

`frames(name, t0, n, step)` yields (frame number, K): K = uint8 (768, 1366, 3), THE CARD PICTURE: channel 0 = Y, 1 = U,
2 = V, the two colour planes repeated over their pixel pair. The window's left edge is at desktop column 263 (odd): its
column 0 shares the colour sample of desktop column 262, outside the window. Read through an ffmpeg pipe (exact planes,
no conversion); farm2 / walk3 are 60 a second with no gap, so frame n is at n / 60 s.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

DIR = Path(r"F:\dev\maple-corpus\work\second-pc\20261215_card_walk")
X0, Y0, W, H = 263, 142, 1366, 768
FPS = 60.0


def planes_to_k(y, u, v, x0=X0):
    """Y (H, W'), U / V (H, W' / 2) of a crop that starts at the even desktop column x0 & ~1 -> K of the window."""
    o = x0 & 1
    k = np.stack([y, np.repeat(u, 2, 1), np.repeat(v, 2, 1)], 2)
    return np.ascontiguousarray(k[:, o:o + W])


def frames(name: str, first: int, n: int, step: int = 1):
    cw = W + 2                                             # an even width that holds the window at either parity
    vf = f"crop={cw}:{H}:{X0 & ~1}:{Y0}:exact=1"
    if step > 1:
        vf = f"select='not(mod(n\\,{step}))'," + vf
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0, (first - 0.5) / FPS):.5f}", "-i", str(DIR / f"{name}.mkv"), "-vf", vf,
           "-fps_mode", "passthrough", "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "yuv422p", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=cw * H * 2 * 4)
    try:
        for i in range(n):
            b = p.stdout.read(cw * H * 2)
            if len(b) < cw * H * 2:
                return
            a = np.frombuffer(b, np.uint8)
            y = a[:cw * H].reshape(H, cw)
            u = a[cw * H:cw * H * 3 // 2].reshape(H, cw // 2)
            v = a[cw * H * 3 // 2:].reshape(H, cw // 2)
            yield first + i * step, planes_to_k(y, u, v)
    finally:
        p.kill()


if __name__ == "__main__":
    import cv2
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from neuro.card.space import Card
    _, k = next(frames(sys.argv[1], round(float(sys.argv[2]) * FPS), 1))
    cv2.imwrite(sys.argv[3], Card(X0, "cpu").to_bgr(k))
