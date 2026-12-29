"""Movement plan, B2: by eye on the card captures: 10 random spawns traced to a point per capture (the fade: 0.05 s before
and 0.75 s after the birth's time, the point crossed yellow, the tracked mob red), and after a wait of the respawn clock
(mv_b2_clock) the frame of the first kill and of the first birth.

    python tools/brain/mv_b2_look.py K1 K2       -> B2/look_births_<cap>.png
"""
import random

import cv2
import numpy as np

import mv_b2_lib as L

NAMES = L.args()
I = L.I
I.allow_card_clips()
import frames as F  # noqa: E402
import mv_b_data as B  # noqa: E402
from keys_anatomy import stay_dir  # noqa: E402

for n in NAMES:
    d = B.load(n)
    run, _ = stay_dir(d["cap"])
    P = {p["i"]: p for p in d["pts"]}
    H = [b for b in d["births"].values() if b["point"] is not None]
    random.Random(4).shuffle(H)
    tiles = []
    for b in sorted(H[:10], key=lambda b: b["t"]):
        f, x, y, s, st = d["tr"][b["id"]]
        q = []
        for dt in (-.1, .75):
            i = int(np.searchsorted(d["T"], b["t"] + dt))
            im = cv2.copyMakeBorder(F.picture(run, f"{i:06d}.png"), 200, 200, 200, 200, cv2.BORDER_CONSTANT)
            C = d["cam"][i]
            k = min(int(np.searchsorted(f, i)), len(f) - 1)
            sx, sy = int(b["x"] - C[0]) + 200, int(b["y"] - C[1]) + 200
            p = P[b["point"]]
            cv2.drawMarker(im, (int(p["x"] - C[0]) + 200, int(p["y"] - C[1]) + 200), (0, 255, 255), cv2.MARKER_CROSS, 14, 2)
            if dt > 0:
                cv2.circle(im, (int(x[k] - C[0]) + 200, int(y[k] - C[1]) + 200), 5, (0, 0, 255), 2)
            c = im[max(0, sy - 130):max(0, sy - 130) + 200, max(0, sx - 150):max(0, sx - 150) + 300]
            c = cv2.copyMakeBorder(c, 0, 200 - c.shape[0], 0, 300 - c.shape[1], cv2.BORDER_CONSTANT)
            cv2.putText(c, f"{n} {b['t'] + dt:.1f} pt {b['point']}", (4, 14), 0, .45, (0, 255, 0), 1)
            q.append(c)
        tiles.append(np.hstack(q))
    cv2.imwrite(str(L.OUT2 / f"look_births_{n}.png"), np.vstack([np.hstack(tiles[a:a + 2]) for a in range(0, 10, 2)]))
