"""Movement plan, measurement A2: are the "home floors empty" stretches really empty? 16 frames from the middle of the stretches of
1 s or more, evenly over the capture; the tracker's mobs circled. -> A2/empty_<cap>_frames.png (local only: names in the picture)
    python tools/brain/mv_a2_emptylook.py K4
"""
import sys

import cv2
import numpy as np

from mv_a2_empty import E, OUT
from mv_a2_lib import I
from mv_a_lib import LIVE

s = sys.argv[1]
I.allow_card_clips()
e = E(s)
import frames as F  # noqa: E402
from keys_anatomy import stay_dir  # noqa: E402

a = e.a
run, _ = stay_dir(I.CARD[s])
H = [z for z in e.stretches(e.hm == 0) if a.T[z[1] - 1] - a.T[z[0]] >= 1 and not e.off[(z[0] + z[1]) // 2]]
P = []
for k in np.linspace(0, len(H) - 1, 16).astype(int):
    i = (H[k][0] + H[k][1]) // 2
    p = F.picture(run, f"{i:06d}.png")
    for m in a.cp.mobs[i]:
        c = (int(m[2] - a.cp.cam[i][0]), int(m[3] - a.cp.cam[i][1]) - 20) if np.isfinite(a.cp.cam[i][0]) else (0, 0)
        cv2.circle(p, c, 26, (0, 0, 255) if m[5] in LIVE else (0, 200, 255), 3)
    cv2.putText(p, f"{a.T[i]:.1f} s", (560, 60), 0, 1.3, (0, 255, 255), 3)
    P.append(cv2.resize(p[:700], (683, 350)))
cv2.imwrite(str(OUT / f"empty_{s}_frames.png"), np.vstack([np.hstack(P[k:k + 4]) for k in range(0, 16, 4)]))
