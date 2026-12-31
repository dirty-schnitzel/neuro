"""Lucky Seven's depth below our feet - step 3: the picture sheet of depth_measure.py's cases.

    python tools/perc/track/depth_sheet.py CAP
    -> CORPUS/work/track-plan/step5b-depth/<cap>_sheet.png

Three scatters, dx in front (x) against dy = the mob's feet - ours (y, down = deeper), at the key-down, at the release
(key-down + the run's cast lag) and at key-down + 0.5 s. Circle = ground shot, triangle = jump-shot; filled green =
reacted, red cross inside = no reaction; outline blue = from level ground, orange = from a slope. Lines: dy 110 (the
fact's box bottom), dy 62 (the deepest ground shot of the capture), dx 330 (R with Keen Eyes 9). Below: whole frames
(1/3 size) of a few cases, if depth_sheet finds them in OUT/frames (tools/data/unpack.py ... --out OUT/frames).
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "track-plan" / "step5b-depth"
W, H, M = 520, 420, 50
X0, X1, Y0, Y1 = 0, 460, -40, 140
CROPS = [(3833, "#24 ground, level, dy 59, dx 218: hit"), (501, "#0 ground, slope, dy 62, dx 273: hit"),
         (7786, "#52 jump kd: dy 68, dx 343"), (7794, "#52 +0.13 s (release): dy 120 - hit"),
         (6625, "#50 jump, dy 64 / 76 rel, dx 114: NO reaction"), (6438, "#47 jump, dx 382: NO reaction")]


def panel(rows, key, title):
    img = np.full((H + 2 * M, W + 2 * M, 3), 255, np.uint8)

    def P(dx, dy):
        return int(M + (dx - X0) / (X1 - X0) * W), int(M + (dy - Y0) / (Y1 - Y0) * H)

    cv2.rectangle(img, P(X0, Y0), P(X1, Y1), (0, 0, 0), 1)
    for dy in range(-40, 141, 20):
        cv2.line(img, P(X0, dy), P(X0 - 3, dy), (0, 0, 0), 1)
        cv2.putText(img, str(dy), (5, P(X0, dy)[1] + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 1)
    for dx in range(0, 461, 100):
        cv2.putText(img, str(dx), (P(dx, Y1)[0] - 8, P(dx, Y1)[1] + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 1)
    for dy, col, lab in ((110, (0, 0, 200), "fact 110"), (62, (120, 120, 120), "62"), (0, (200, 200, 200), "0")):
        cv2.line(img, P(X0, dy), P(X1, dy), col, 1)
        cv2.putText(img, lab, (P(X1, dy)[0] - 55, P(X1, dy)[1] - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.35, col, 1)
    cv2.line(img, P(330, Y0), P(330, Y1), (0, 140, 0), 1)
    cv2.putText(img, "R 330", (P(330, Y0)[0] + 3, P(330, Y0)[1] + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 140, 0), 1)
    cv2.putText(img, title, (M, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.putText(img, "dx in front ->", (M + W // 2 - 40, H + 2 * M - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    for r in rows:
        dx, dy = r.get(f"dx_{key}"), r.get(f"dy_{key}")
        if dx is None or dy is None:
            continue
        c = P(dx, min(max(dy, Y0), Y1))
        edge = (200, 80, 0) if r.get("terrain") == "level" else (0, 140, 255)
        fill = (60, 190, 60) if r["reacted"] else (255, 255, 255)
        if r["shot"] == "ground":
            cv2.circle(img, c, 7, fill, -1)
            cv2.circle(img, c, 7, edge, 2)
        else:
            pts = np.array([(c[0], c[1] - 9), (c[0] - 8, c[1] + 6), (c[0] + 8, c[1] + 6)], np.int32)
            cv2.fillPoly(img, [pts], fill)
            cv2.polylines(img, [pts], True, edge, 2)
        if not r["reacted"]:
            cv2.line(img, (c[0] - 5, c[1] - 5), (c[0] + 5, c[1] + 5), (0, 0, 220), 2)
            cv2.line(img, (c[0] - 5, c[1] + 5), (c[0] + 5, c[1] - 5), (0, 0, 220), 2)
            cv2.putText(img, f"#{r['i']}", (c[0] + 9, c[1] + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 220), 1)
        if r["i"] == 52:
            cv2.putText(img, "#52", (c[0] + 9, c[1] + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 1)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    a = ap.parse_args()
    tag = a.cap.replace("#", "_")
    s = json.loads((OUT / f"{tag}_depth.json").read_text(encoding="utf-8"))
    rows = [r for r in s["rows"] if "skip" not in r]
    top = np.hstack([panel(rows, "kd", "dy at the KEY-DOWN"), panel(rows, "rel", f"dy at the RELEASE (+{s['cast_lag']} s)"),
                     panel(rows, "p50", "dy at key-down + 0.5 s")])
    leg = np.full((40, top.shape[1], 3), 255, np.uint8)
    cv2.putText(leg, f"{a.cap} Lucky Seven casts n {len(rows)}: circle = ground shot, triangle = jump-shot; green fill = a mob "
                     "reacted, red X = none; blue edge = from level ground, orange edge = from a slope", (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    parts = [leg, top]
    tiles = []
    for n, lab in CROPS:
        f = OUT / "frames" / f"{n:06d}.png"
        im = cv2.imread(str(f))
        if im is None:
            continue
        im = cv2.resize(im, (im.shape[1] // 3 + 50, im.shape[0] // 3 + 28))
        cv2.rectangle(im, (0, 0), (im.shape[1], 18), (255, 255, 255), -1)
        cv2.putText(im, f"frame {n}: {lab}", (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 0), 1)
        tiles.append(im)
    if tiles:
        per = max(1, top.shape[1] // tiles[0].shape[1])
        for k in range(0, len(tiles), per):
            row = tiles[k:k + per]
            strip = np.full((tiles[0].shape[0], top.shape[1], 3), 255, np.uint8)
            x = 0
            for t in row:
                strip[:, x:x + t.shape[1]] = t
                x += t.shape[1] + 4
            parts.append(strip)
    out = OUT / f"{tag}_sheet.png"
    cv2.imwrite(str(out), np.vstack(parts))
    print(out)


if __name__ == "__main__":
    main()
