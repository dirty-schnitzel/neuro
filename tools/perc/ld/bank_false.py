"""The Lie Detector templates' false scores on the recording bank: every n-th frame of every stay that is not on a
hold-out map, on the GPU look the hunt uses (liedetector.GpuLieLook). Prints per template the best score and where,
and writes the best few frames' crops around the match (2x) to CORPUS\\work\\ld-false\\ to look at by eye: a score
over the bar is a real Lie Detector or a false one only by eye. The candidates CANDS (cut_native.py's windows and
crops) are scored beside the shipped templates.

    python tools/perc/ld/bank_false.py [--every 30] [--only SESSION#K ...]

2026-12-08, every 30th frame (14,556 frames of 71 stays), the best score per template:
  black title (game2 m1) 0.563, m2 0.578, bar 0.641 - the ITEM INVENTORY window's title (same style), always at
  (290, 9) or near; gold title 0.496; sound 0.446; quiz 0.531; blue title 0.848 on 3 frames = the REAL blue Lie
  Detector (the mouse game) of stays 20261118_232410_1#9 and 20261127_235920_1#2, then 0.570.
"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(ROOT / "tools" / "data"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus  # noqa: E402
import cut_native  # noqa: E402
import frames as fr  # noqa: E402

CANDS = [("game2", "m1", 96), ("game2", "m2", 96), ("game2", "bar", 96)]
TOP = 6                                             # crops written per template


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--every", type=int, default=30, help="every n-th frame of a stay (60 a second)")
    ap.add_argument("--only", nargs="*", default=None, help="these stays only")
    a = ap.parse_args()
    import torch
    from neuro.perception.liedetector import NAMES, GpuLieLook
    dev = torch.device("cuda")
    keys = [str(k) for k in CANDS] + list(NAMES)
    tpls = [cut_native.cut(*k)[0] for k in CANDS] + [np.load(ROOT / "assets" / n) for n in NAMES]
    look = GpuLieLook(tpls, dev)
    out = corpus.root() / "work" / "ld-false"
    out.mkdir(parents=True, exist_ok=True)
    best = {k: [] for k in keys}                    # [(score, stay, frame, loc)], the TOP best
    per_stay = []
    stays = [s for s in corpus.load() if corpus.group_of(s["map"]) != "holdout"]
    if a.only:
        stays = [s for s in stays if s["seg"] in a.only]
    total = 0
    for i, s in enumerate(stays):
        c = fr.clip(s["seg"], tool="bank_false.py")
        rows = c.frames(every=a.every)
        top = {k: 0.0 for k in keys}
        for n, name, _ in rows:
            img = c.read(name)
            if img is None:
                continue
            total += 1
            for sc, loc, j in look.looks(torch.from_numpy(np.ascontiguousarray(img)).to(dev)):
                k = keys[j]
                top[k] = max(top[k], sc)
                b = best[k]
                if len(b) < TOP or sc > b[-1][0]:
                    same = [e for e in b if e[1] == s["seg"] and abs(fr.number(e[2]) - n) < 600]
                    if same and same[0][0] >= sc:
                        continue                    # the same moment, already kept with a higher score
                    for e in same:
                        b.remove(e)
                    h, w = tpls[j].shape
                    x0, y0 = max(0, loc[0] - 60), max(0, loc[1] - 30)
                    crop = img[y0:loc[1] + h + 30, x0:loc[0] + w + 60]
                    b.append((sc, s["seg"], name, loc, crop))
                    b.sort(key=lambda e: -e[0])
                    del b[TOP:]
        per_stay.append((s["seg"], corpus.map_name(s["map"]), len(rows), top))
        print(f"{i + 1}/{len(stays)} {s['seg']:24s} {len(rows):6d} frames  "
              + "  ".join(f"{top[k]:.3f}" for k in keys), flush=True)
    print(f"\n{total} frames of {len(stays)} stays (every {a.every}th); templates: " + ", ".join(keys))
    print("\ntemplate                     best    the best frames (score, stay, frame, top-left)")
    for k in keys:
        b = best[k]
        print(f"{k:28s} {b[0][0]:.3f}   " + "; ".join(f"{sc:.3f} {seg} {name} {loc}" for sc, seg, name, loc, _ in b))
        for r, (sc, seg, name, loc, crop) in enumerate(b):
            safe = k.translate(str.maketrans("(),' ", "_____")).strip("_")
            cv2.imwrite(str(out / f"{safe}_{r}_{sc:.3f}_{seg.replace('#', '-')}_{name}"),
                        cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))
    print(f"\ncrops: {out}")


if __name__ == "__main__":
    main()
