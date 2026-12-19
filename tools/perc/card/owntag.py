"""Our own tag's picture cut from a card recording (as assets/self_tag_gray.npy was: the per-pixel median of aligned tags).

    python tools/perc/card/owntag.py FILE FIRST X Y W H OUT.npy [N] [STEP]

X Y W H: the tag's box on frame FIRST (by eye). N frames, every STEP-th, the box looked for by find_self's own match."""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import torch  # noqa: E402
from neuro.card.space import Card  # noqa: E402
from footage import frames  # noqa: E402
from neuro.perception.selfpos import find_self  # noqa: E402

name, first = sys.argv[1], int(sys.argv[2])
x, y, w, h = map(int, sys.argv[3:7])
out, n, step = sys.argv[7], int(sys.argv[8]) if len(sys.argv) > 8 else 300, int(sys.argv[9]) if len(sys.argv) > 9 else 10
card = Card()
greys = [cv2.cvtColor(card.to_bgr_gpu(torch.from_numpy(K).cuda()).cpu().numpy(), cv2.COLOR_BGR2GRAY)
         for _, K in frames(name, first, n, step)]
tpl = greys[0][y:y + h, x:x + w]
for it in range(3):
    cut, sc = [], []
    for g in greys:
        r = find_self(np.zeros((768, 1366, 3), np.uint8), tpl, min_score=0.7 if it else 0.6, edges=False, gray=g)
        if r is not None:
            cut.append(g[r[1]:r[1] + h, r[0]:r[0] + w])
            sc.append(r[4])
    cut = [c for c in cut if c.shape == (h, w)]
    tpl = np.median(np.stack(cut), 0).astype(np.uint8)
    print(it, len(cut), "of", len(greys), "score p5 / p50", np.percentile(sc, [5, 50]).round(3))
np.save(out, tpl)
cv2.imwrite(out.replace(".npy", ".png"), cv2.resize(tpl, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST))
