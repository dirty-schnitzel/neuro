"""Rest plan, part c: 6 rests' edges as pictures, to judge the last cast, the stop's start, its end and the first cast by eye.
    python tools/brain/rest_c_sheet.py        -> edges_1.png, edges_2.png (three rests each; two rows a rest)
Upper row: -0.3, +0.15, +0.45 s from the last cast's key, half way to the stop, 0.2 s after the stop's start. Lower row: 0.2 s before the stop's end,
half way to the first cast, -0.2, +0.15, +0.45 s from the first cast. Local only: other players' names can be in the pictures."""
import sys

import cv2
import numpy as np

from rest_c_cache import MV, OUT, get, idle
from rest_c_lib import Cp

idle()
sys.path.insert(0, str(MV / "tools" / "brain"))
import mv_i0_card as I  # noqa: E402

I.allow_card_clips()
import frames as F  # noqa: E402
from capload import Cap  # noqa: E402
from keys_anatomy import stay_dir  # noqa: E402

IDS = dict(I.CARD, REF="20261210_103325_2#0")
PICK = [("REF", 1628.6), ("REF", 3567.0), ("K1", 1396.3), ("K2", 1403.4), ("K3", 943.8), ("K4", 1595.1)]


def pic(run, cp, c, t):
    i = min(c.ix(t), len(c.T) - 1)
    p = F.picture(run, f"{i:06d}.png")
    if p is None:
        return np.zeros((330, 440, 3), np.uint8)
    j = i
    while j > 0 and np.isnan(cp.me[j, 0] + cp.cam[j, 0]):
        j -= 1
    x, y = cp.me[j] - cp.cam[j]
    x0, y0 = int(np.clip(x - 330, 0, 1366 - 660)), int(np.clip(y - 300, 0, 768 - 495))
    q = cv2.resize(p[y0:y0 + 495, x0:x0 + 660], (440, 330), interpolation=cv2.INTER_AREA)
    cv2.circle(q, (int((x - x0) / 1.5), int((y - y0) / 1.5)), 5, (0, 255, 255), 1)
    return q


if __name__ == "__main__":
    rows = []
    for s, a in PICK:
        c, run = Cp(s), stay_dir(IDS[s])[0]
        cp = Cap(IDS[s])
        e = min(c.rests, key=lambda r: abs(r["a"] - a))
        for ts, nm in (([e["lc"] - .3, e["lc"] + .15, e["lc"] + .45, (e["lc"] + e["a"]) / 2 + .3, e["a"] + .2], ["last cast -0.3", "last cast +0.15", "last cast +0.45", "on the way", "stop +0.2"]),
                       ([e["b"] - .2, (e["b"] + e["fc"]) / 2, e["fc"] - .2, e["fc"] + .15, e["fc"] + .45], ["stop's end -0.2", "on the way", "first cast -0.2", "first cast +0.15", "first cast +0.45"])):
            P = []
            for t, n in zip(ts, nm):
                p = pic(run, cp, c, t)
                cv2.putText(p, f"{s} {t:.2f} {n}", (6, 20), 0, .55, (0, 0, 0), 4)
                cv2.putText(p, f"{s} {t:.2f} {n}", (6, 20), 0, .55, (0, 255, 255), 1)
                P.append(p)
            rows.append(np.hstack(P))
        print(s, e["lc"], e["a"], e["b"], e["fc"], flush=True)
    cv2.imwrite(str(OUT / "edges_1.png"), np.vstack(rows[:6]))
    cv2.imwrite(str(OUT / "edges_2.png"), np.vstack(rows[6:]))
