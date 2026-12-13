"""PLAN-utility 2b-1: THE DRAWN NUMBERS of a recording, frame by frame - every damage line the game draws (our damage on
a mob: the red-to-yellow digits of Effect/BasicEff NoRed*, and the red "MISS" of NoRed0/Miss.png; a mob's touch on us:
the violet NoViolet digits / "MISS"). Decodes the video (no GPU), writes one record a frame; close_casts.py tracks them.

    python tools/brain/close_look.py [CAP] [--t0 S --t1 S] [--every N]    -> OUT/<cap>_lines.pkl
    python tools/brain/close_look.py --run RUN_DIR                         a bot run's kept JPG frames -> OUT/<run>_lines.pkl

HOW A LINE IS FOUND (in the play area, y < 700, the minimap's corner and the quick slots left out):
  fill     a pixel of the digits' fill: hue <= 32 or >= 175 (OpenCV 0..180), saturation >= 150, value >= 200 ("red");
           hue 120..170, saturation >= 90, value >= 140 ("violet")
  glyph    a connected fill component 8-45 px high, at most 130 px wide, >= 25 px, whose 2-px ring around it is
           >= 30 % near-white (saturation <= 70, value >= 200): the digits' white outline. A Red Snail's shell, the
           mobs' HP meters, the Perion ground are as saturated but have no white outline (checked on frames by eye)
  line     glyphs of one colour whose vertical centres are within 9 px and whose boxes are within 14 px sideways, grouped;
           its box, its glyph count. The same line is seen on ~45 frames (0.75 s) as it rises: close_casts.py tracks it.
  A "MISS" line is told from a number by its width (the red MISS is ~ 90 px wide at this graphics setting, a two-digit
  number ~ 40 px: the numbers seen in the recording are under 3 digits) - close_casts.py decides it, after the
  widths are looked at.
"""
import argparse
import pickle
import sys
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_lib as L  # noqa: E402

K3 = np.ones((3, 3), np.uint8)
RED_S, WHITE_S = 55, 40          # a digit under the weather clouds: saturation 60-93 (285.8 s); clear: 150-255


def lines(img):
    """-> [(colour, x0, y0, x1, y1, n_glyphs, area)] of one frame (BGR, full window)."""
    im = img[:700]
    H = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    h, s, v = H[..., 0], H[..., 1], H[..., 2]
    white = (s <= WHITE_S) & (v >= 200)
    out = []
    for col, fill in (("red", ((h <= 32) | (h >= 170)) & (s >= RED_S) & (v >= 200)),
                      ("violet", (h >= 120) & (h <= 170) & (s >= 90) & (v >= 140))):
        fill = fill.copy()
        fill[:175, :260] = False                        # the minimap
        fill[620:, 930:1090] = False                    # the quick slots
        n, lab, st, _ = cv2.connectedComponentsWithStats(fill.astype(np.uint8), connectivity=8)
        gl = []
        for i in range(1, n):
            x, y, w, hh, a = (int(z) for z in st[i])
            if a < 25 or hh < 8 or hh > 45 or w > 130:
                continue
            x0, y0, x1, y1 = max(0, x - 3), max(0, y - 3), min(im.shape[1], x + w + 3), min(700, y + hh + 3)
            m = (lab[y0:y1, x0:x1] == i).astype(np.uint8)
            ring = cv2.dilate(m, K3, iterations=2).astype(bool) & ~m.astype(bool)
            if not ring.any():
                continue
            wr = float(white[y0:y1, x0:x1][ring].mean())
            if wr >= 0.30:
                gl.append([x, y, x + w, y + hh, a])
        gl.sort()
        used = [False] * len(gl)
        for i, g in enumerate(gl):                     # group glyphs into lines
            if used[i]:
                continue
            box, ng, area = list(g[:4]), 1, g[4]
            used[i] = True
            grew = True
            while grew:
                grew = False
                for j, q in enumerate(gl):
                    if used[j]:
                        continue
                    cy, qy = (box[1] + box[3]) / 2, (q[1] + q[3]) / 2
                    if abs(cy - qy) <= 9 and q[0] <= box[2] + 14 and q[2] >= box[0] - 14:
                        box = [min(box[0], q[0]), min(box[1], q[1]), max(box[2], q[2]), max(box[3], q[3])]
                        ng, area, used[j], grew = ng + 1, area + q[4], True, True
            out.append((col, *box, ng, area))
    return out


def run_cap(cap, t0, t1, every):
    import frames as rec
    c = rec.clip(cap, False, "brain/close_look.py")
    fr = c.frames(t0, t1, every)
    res, a = [], time.perf_counter()
    for k, (n, name, t) in enumerate(fr):
        img = c.read(name)
        res.append((n, t, lines(img) if img is not None else None))
        if k % 3000 == 0:
            print(f"  {k} / {len(fr)} frames, {time.perf_counter() - a:.0f} s", flush=True)
    return res


def run_dir(d):
    """A bot run: its kept frames (frames/NNNNNN.jpg, every 3rd tick) with the tick's time from ticks.jsonl."""
    import json
    T = {}
    with open(d / "ticks.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r.get("frame"):
                T[r["frame"]] = r["obs"]["t"]
    res = []
    for p in sorted((d / "frames").glob("*.jpg")):
        t = T.get(p.name)
        if t is None:
            continue
        res.append((int(p.stem), t, lines(cv2.imread(str(p)))))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap", nargs="?", default=L.CAP)
    ap.add_argument("--t0", type=float, default=0.0)
    ap.add_argument("--t1", type=float, default=1e9)
    ap.add_argument("--every", type=int, default=1)
    ap.add_argument("--run", default=None)
    a = ap.parse_args()
    L.patch()
    if a.run:
        d = Path(a.run)
        res = run_dir(d)
        p = L.OUT / f"{d.name}_lines.pkl"
    else:
        res = run_cap(a.cap, a.t0, a.t1, a.every)
        p = L.OUT / f"{a.cap.replace('#', '_')}_lines.pkl"
    p.write_bytes(pickle.dumps(res, protocol=pickle.HIGHEST_PROTOCOL))
    print(f"{len(res)} frames, {sum(len(x[2] or []) for x in res)} lines -> {p}")


if __name__ == "__main__":
    main()
