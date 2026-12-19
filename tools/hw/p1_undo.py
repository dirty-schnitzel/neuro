"""PLAN-second-pc P1: can the card's sharpening be undone on the incoming frame? (pictures 3 and 4, the game window)

    python tools/hw/p1_undo.py P1_DIR

Each row solves Y' = (1 + 2g) Y - g (left + right) for Y (a tridiagonal system), then compares with the brightness the
native frame has before the filter. Clipped pixels (Y' = 0 or 255) lost information: they are counted apart.
"""
import json
import sys
from pathlib import Path

import numpy as np
import torch

from p1_model import WINDOW, load

p1 = Path(sys.argv[1])
m = json.loads((p1 / "model.json").read_text(encoding="utf-8"))
g, W = m["gain"], 1920
A = np.diag(np.full(W, 1 + 2 * g)) - g * (np.eye(W, k=1) + np.eye(W, k=-1))
inv = np.linalg.inv(A)
print("largest row sum of |inverse|:", round(float(np.abs(inv).sum(1).max()), 3))
for n, (x, y) in WINDOW.items():
    ref, Y, _, _ = load(p1, n)
    true = ref @ np.array(m["Y"][:3]) + m["Y"][3]
    back = (Y + 0.5) @ inv.T
    s = np.s_[y:y + 768, x:x + 1366]
    clip = (Y == 0) | (Y == 255)
    near = clip.copy()
    for k in (1, 2, 3):
        near[:, k:] |= clip[:, :-k]
        near[:, :-k] |= clip[:, k:]
    e, c, q = np.abs(back - true)[s], clip[s], near[s]
    print(f"picture {n}: clipped {100 * c.mean():.2f} % of the window, within 3 px of one {100 * q.mean():.2f} %")
    for name, k in (("all", np.ones_like(c)), ("away from clipped", ~q), ("near clipped", q)):
        if k.any():
            v = e[k]
            print(f"  {name}: mean {v.mean():.2f} p99 {np.percentile(v, 99):.1f} max {v.max():.1f} over 4: {100 * (v > 4).mean():.2f} %")
if torch.cuda.is_available():
    import time
    M, F = torch.tensor(inv.T, dtype=torch.float32).cuda(), torch.rand(768, W).cuda()
    for _ in range(20):
        F @ M
    torch.cuda.synchronize(); t = time.perf_counter()
    for _ in range(100):
        F @ M
    torch.cuda.synchronize(); print(f"GPU: {(time.perf_counter() - t) * 10:.2f} ms a frame (a dense matrix, untuned)")
