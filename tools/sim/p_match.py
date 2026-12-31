"""Measurement P: which composed frame (action, frame, facing) a crop of the game shows and where its feet are: the mean absolute difference (0-255, grey) over
the composed frame's opaque pixels, its feet tried within +-4 px of the tracker's. The crops' feet are at (100, 130) (p_find.py).
`best(look, crop, actions)` -> [(mad, action, n, side, dx, dy)]. Run alone: the best three of every crop -> <out>/match.json."""
import json
import sys
from pathlib import Path
sys.path.insert(0, "tools/sim")
import cv2
import numpy as np
from p_look import Look

OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\p")
BEEPERZ = "00002000,00012000,00020000,00030000,01057040,01007102,01072001,01082002,01472001"
ACTIONS = ("stand1", "alert", "walk1", "jump", "swingO1", "swingO2", "swingO3", "swingOF", "stabO1", "stabO2", "stabOF", "rope", "ladder", "prone")


def fit(px, feet, crop, r=4, at=(100, 130)):
    """(mad, dx, dy) of the best place."""
    h, w = px.shape[:2]; m = px[..., 3] > 200; g = px[..., :3].astype(np.float32)[m]; ys, xs = np.nonzero(m)
    if len(ys) < 20: return (999, 0, 0)
    res = []
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            y = ys + at[1] - feet[1] + dy; x = xs + at[0] - feet[0] + dx
            if y.min() < 0 or x.min() < 0 or y.max() >= crop.shape[0] or x.max() >= crop.shape[1]: continue
            res.append((float(np.abs(crop[y, x] - g).mean()), dx, dy))
    return min(res) if res else (999, 0, 0)


def table(look, actions=ACTIONS):
    t = []
    for a in actions:
        for n in look.frames(a):
            p = look.frame(a, n); t += [(a, n, "left", p), (a, n, "right", p.flip())]
    return t


def best(tab, crop, r=4):
    crop = crop.astype(np.float32)
    return sorted(((*fit(p.px, p.feet, crop, r), a, n, s) for a, n, s, p in tab), key=lambda q: q[0])


if __name__ == "__main__":
    tab = table(Look((sys.argv[1] if len(sys.argv) > 1 else BEEPERZ).split(","))); rows = json.loads((OUT / "crops/crops.json").read_text()); out = []
    for r in rows:
        b = best(tab, cv2.imread(str(OUT / "crops" / r["file"])))
        out.append({**r, "best": b[:3]}); print(r["tag"], r["dt"], r["place"], [(round(q[0], 1), *q[1:]) for q in b[:3]])
    (OUT / "match.json").write_text(json.dumps(out, indent=1))
