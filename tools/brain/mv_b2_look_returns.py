"""Movement plan, B2: by eye - 12 random returns of mv_b2_belief.py on a card capture: the frame at which the mobs were counted
(0.5 s after the piece was wholly on screen), the piece boxed yellow, the tracked mobs circled red, held / found / believed.

    python tools/brain/mv_b2_look_returns.py K3 K1      -> B2/look_returns_<cap>.png
"""
import json
import random

import cv2
import numpy as np

import mv_b2_lib as L

NAMES = L.args(("K3",))
L.I.allow_card_clips()
import frames as F  # noqa: E402
import mv_b_data as B  # noqa: E402
from keys_anatomy import stay_dir  # noqa: E402

for n in NAMES:
    d = B.load(n)
    J = json.loads((L.OUT2 / f"returns_{n}.json").read_text(encoding="utf-8"))
    run, _ = stay_dir(d["cap"])
    Q = [q for q in J["returns"] if q["away"] and q["away"] > 15 and not q["dead"]]
    random.Random(7).shuffle(Q)
    out = []
    for q in sorted(Q[:12], key=lambda q: q["t0"]):
        p = J["pieces"][q["p"]]
        i = int(np.searchsorted(d["T"], q["t1"] + .5))
        im, C = F.picture(run, f"{i:06d}.png").copy(), d["cam"][i]
        g = lambda x, y: (int(x - C[0]), int(y - C[1]))  # noqa: E731
        cv2.rectangle(im, g(p["x0"], p["y0"]), g(p["x1"], p["y1"]), (0, 255, 255), 2)
        for m, (f, x, y, s, st) in d["tr"].items():
            if m in d["births"] and f[0] <= i <= f[-1]:
                k = min(int(np.searchsorted(f, i)), len(f) - 1)
                cv2.circle(im, g(x[k], y[k]), 9, (0, 0, 255), 3)
        im = cv2.resize(im[:700], None, fx=.45, fy=.45, interpolation=cv2.INTER_AREA)
        cv2.putText(im, f"{n} {q['t1'] + .5:.1f} away {q['away']:.0f} held {q['held']} found {q['found']} belief {q['cap']:.1f}", (5, 16), 0, .5, (0, 255, 0), 2)
        out.append(im)
    cv2.imwrite(str(L.OUT2 / f"look_returns_{n}.png"), np.vstack([np.hstack(out[a:a + 3]) for a in range(0, 12, 3)]))
