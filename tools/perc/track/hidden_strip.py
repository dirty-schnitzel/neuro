"""Strips of the holes of our own name tag, one hole a row: the last frame with the tag, frames inside, the first with it again.

    python tools/perc/track/hidden_strip.py K3 OUT.png --at 125.2 299.8 ... [--n 5] [--w 200 --h 190]
Each picture is cut around the place between the hole's two ends (the camera moved out); its text = the seconds into the capture.
"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hidden_cache as H

sys.path[:0] = [str(H.ROOT / "tools" / "perc"), str(H.ROOT)]


def holes(R):
    seen = np.array([r["tag"] is not None and r["C"] is not None for r in R])
    d = np.diff(np.r_[1, seen.astype(int), 1])
    return list(zip(np.where(d == -1)[0], np.where(d == 1)[0]))


def cut(im, cx, cy, w, h):
    x, y = int(cx - w / 2), int(cy - h * .62)
    pad = cv2.copyMakeBorder(im, h, h, w, w, cv2.BORDER_CONSTANT)
    return pad[y + h:y + 2 * h, x + w:x + 2 * w].copy()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cap")
    p.add_argument("out")
    p.add_argument("--at", type=float, nargs="+")
    p.add_argument("--n", type=int, default=5)
    p.add_argument("--w", type=int, default=200)
    p.add_argument("--h", type=int, default=190)
    a = p.parse_args()
    H.idle()
    import frames as rec
    R = H.load(a.cap)["rows"]
    run = rec.clip(H.CAPS[a.cap], False, "hidden_strip", card=True).run
    hs, out = holes(R), []
    for t in a.at:
        i, j = min(hs, key=lambda q: abs(R[q[0]]["t"] - t))
        me = lambda k: (R[k]["tag"][0] + R[k]["tag"][2] / 2 + R[k]["C"][0], R[k]["tag"][1] + R[k]["C"][1])  # noqa: E731
        p0, p1 = me(max(i - 1, 0)), me(min(j, len(R) - 1))
        row = []
        for k in [i - 1, *np.linspace(i, j - 1, a.n).astype(int), min(j, len(R) - 1)]:
            u = (k - i + 1) / max(1, j - i + 1)
            C = R[k]["C"] or R[i - 1]["C"]
            im = cut(rec.picture(run, R[k]["frame"]), p0[0] + (p1[0] - p0[0]) * u - C[0], p0[1] + (p1[1] - p0[1]) * u - C[1], a.w, a.h)
            for th, col in ((3, (0, 0, 0)), (1, (255, 255, 255))):
                cv2.putText(im, f"{a.cap} {R[k]['t']:.2f}", (3, 12), 0, .42, col, th, cv2.LINE_AA)
            row.append(cv2.copyMakeBorder(im, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=(0, 255, 0) if R[k]["tag"] else (0, 0, 255)))
        out.append(np.hstack(row))
    cv2.imwrite(a.out, np.vstack(out))


if __name__ == "__main__":
    main()
