"""How much of the native picture survives the client's stretch to 1920x1080 and our resize back to 1366x768?

    .venv\\Scripts\\python tools\\wide\\stretch_loss.py

Reads the user's lossless grabs of 2026-12-14 (tools/wide/shot.py; the same spot, the same window resized):
shots\\psc_1366\\00N_dxcam.png (native) and shots\\psc_1920\\00N_dxcam.png (the client's own stretch, x 1.406).
The stretched grab is resized to 1366x768 three ways and compared with the native grab on rectangles that hold
only static HUD art (the control: two native grabs against each other on the same rectangles). Per rectangle: the
share of pixels whose largest channel difference is 0, <= 4 (the scene model's tolerance) and <= 30; the best of
the shifts -1..1 px is taken, so a whole-pixel offset is not counted as loss.
"""
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(r"F:\dev\maple-corpus\work\wide-view-plan\shots")
RECTS = {  # x0, y0, x1, y1 in the native frame: static art only
    "status buttons (cash shop, menu, short cut)": (858, 734, 1080, 766),
    "status bar, level + name": (288, 734, 490, 766),
    "minimap title + map name": (2, 2, 250, 62),
    "quick slots' key caps": (940, 628, 1078, 648),
}
WAYS = {"area": cv2.INTER_AREA, "linear": cv2.INTER_LINEAR, "cubic": cv2.INTER_CUBIC, "lanczos": cv2.INTER_LANCZOS4}


def load(label, i):
    im = cv2.imread(str(ROOT / label / f"{i:03d}_dxcam.png"), cv2.IMREAD_COLOR)
    assert im is not None, (label, i)
    return im.astype(np.int16)


def shares(a, b):
    d = np.abs(a - b).max(axis=2)
    return float((d == 0).mean()), float((d <= 4).mean()), float((d <= 30).mean())


def best(native, other, rect):
    x0, y0, x1, y1 = rect
    a = native[y0:y1, x0:x1]
    out = None
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            b = other[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
            s = shares(a, b)
            if out is None or s[1] > out[0][1]:
                out = (s, (dx, dy))
    return out


def main():
    n0, n1 = load("psc_1366", 0), load("psc_1366", 1)
    print(f"native {n0.shape[1]}x{n0.shape[0]}; stretched {load('psc_1920', 0).shape[1]}x{load('psc_1920', 0).shape[0]}")
    print(f"{'rectangle':46s} {'pair':22s}  =0     <=4    <=30   shift")
    for name, rect in RECTS.items():
        (s, sh) = best(n0, n1, rect)
        print(f"{name:46s} {'native vs native':22s} {s[0]:6.1%} {s[1]:6.1%} {s[2]:6.1%}  {sh}")
        for way, flag in WAYS.items():
            rows = []
            for i in range(3):
                big = load("psc_1920", i).astype(np.uint8)
                back = cv2.resize(big, (1366, 768), interpolation=flag).astype(np.int16)
                rows.append(best(n0, back, rect))
            s = np.mean([r[0] for r in rows], axis=0)
            lo = min(r[0][1] for r in rows)
            hi = max(r[0][1] for r in rows)
            print(f"{'':46s} {'stretched, ' + way:22s} {s[0]:6.1%} {s[1]:6.1%} {s[2]:6.1%}  "
                  f"<=4 over 3 grabs {lo:.1%}-{hi:.1%}; shifts {[r[1] for r in rows]}")


if __name__ == "__main__":
    main()
