"""PLAN-movement, measurement H: ONE PICTURE of the features that say who plays: per stream (the user's captures blue,
the old brain's hunts red, the utility brain's orange) the 10th-90th percentile bar and the median of its 60 s windows;
and, printed, the spread of the place a rope is jumped for (|x - rope| at the take-off, per rope and side).

    python tools/brain/mv_h_draw.py      -> <H>/features.png, rope_spread.json
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_features as F  # noqa: E402
import mv_h_lib as H  # noqa: E402

A = json.loads((H.OUT / "auc.json").read_text(encoding="utf-8"))
SHOW = ("walk_share", "nowalk_p90", "pauses", "go", "kill_leave", "lrl_k", "turns_k", "jumps", "hop_travel", "atk_moving")


def picture():
    names = [n for n in list(H.USER) + list(H.PLAY) + list(H.BOT) if A["jumps"]["dist"][n].get("n", 0) >= 3
             and n != "v2CLd"]                              # stuck on one spot (mv_h_test.LEFT_OUT)
    pw, rh, top, left = 230, 20, 60, 90
    im = np.full((top + rh * len(names) + 20, left + pw * len(SHOW), 3), 255, np.uint8)
    put = lambda s, x, y, c=(40, 40, 40), z=0.42: cv2.putText(im, s, (x, y), 0, z, c, 1, cv2.LINE_AA)  # noqa: E731
    for r, n in enumerate(names):
        c = (180, 90, 20) if n not in H.BOT else ((0, 130, 240) if H.BOT[n][1] == "utility" else (40, 40, 210))
        put(n, 8, top + r * rh + 14, c)
    for k, f in enumerate(SHOW):
        d = [A[f]["dist"][n] for n in names]
        hi = max([v["p90"] for v in d if v.get("n")] + [1e-6])
        x0, w = left + k * pw + 8, pw - 24
        put(f, x0, 20, (0, 0, 0), 0.5)
        put(f"0 .. {hi:.3g}", x0, 42)
        for r, (n, v) in enumerate(zip(names, d)):
            y = top + r * rh + 10
            cv2.line(im, (x0, y), (x0 + w, y), (235, 235, 235), 1)
            if not v.get("n"):
                continue
            c = (180, 90, 20) if n not in H.BOT else ((0, 130, 240) if H.BOT[n][1] == "utility" else (40, 40, 210))
            p = [x0 + int(w * min(1, max(0, v[q] / hi))) for q in ("p10", "p50", "p90")]
            cv2.line(im, (p[0], y), (p[2], y), c, 3)
            cv2.circle(im, (p[1], y), 5, c, -1)
    cv2.imwrite(str(H.OUT / "features.png"), im)


def rope_spread():
    out = {}
    for n in ("REF", "SP", "PL1", "v2L1a", "v2L1b", "v2L1c", "v2L1d", "v2L1e", "PA1", "v2ATb"):
        by = defaultdict(list)
        for c in F.rope_tries(H.load(n)):
            if c["ok"] and abs(c["dx"]) > 15:
                by[(c["r"], int(np.sign(c["dx"])))].append(abs(c["dx"]))
        v = {k: a for k, a in by.items() if len(a) >= 4}
        g = [float(np.abs(np.subtract.outer(a, a)).sum() / (len(a) * (len(a) - 1))) for a in v.values()]
        al = [x for a in by.values() for x in a]
        out[n] = dict(ropes_and_sides=len(v), mean_difference_px=H.q(g, 1), distance=H.q(al, 1))
        print(n, out[n])
    (H.OUT / "rope_spread.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    picture()
    rope_spread()
