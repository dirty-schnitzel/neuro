"""PLAN-utility 2b-2 offline, item 10 (`punch`): WHAT THE FRAMES SHOW after a few casts of JenkinsJob2's farming
capture (20261210_001917_1#0), whose outcome b2_punch_user.py could read only from the MP step. Decodes the video in a
window around each cast (close_look.py's line finder, no GPU) and prints every red number line born 0.25-1.1 s after the
key-down: its time after the key, its screen x relative to OUR screen x (signed by our believed facing: + in front),
and each mob's centre the same way. A punch: no MP step and one number 0.34-0.38 s after the key over the mob in
front; a throw: an MP step and numbers on the flight line (0.455 s + 1.36 ms a px).

    python tools/brain/b2_punch_look.py T [T ...]        (seconds of the capture)
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_lib as L  # noqa: E402
import close_look as LK  # noqa: E402

JJ2 = "20261210_001917_1#0"


def main(ts):
    import os
    L.patch()
    os.environ.pop("BRAIN_NOCACHE", None)
    from capload import Cap
    cp = Cap(JJ2)
    W = sorted((e["t"], e["key"]) for e in cp.keys if e["key"] in ("left", "right") and e["down"])
    for t in ts:
        f = next((1 if k == "right" else -1 for tt, k in reversed(W) if tt <= t), 1)
        res = LK.run_cap(JJ2, t - 0.05, t + 1.1, 1)
        i = cp.at(t)
        ux = cp.me[i, 0] - cp.cam[i, 0]
        mobs = [(int(m[0]), int(m[1]), round(float((m[2] - cp.cam[i, 0] - ux) * f)), round(float(m[3] - cp.me[i, 1])))
                for m in cp.mobs[i] if m[5] in ("live", "hit", "tentative") and abs(m[2] - cp.me[i, 0]) < 300]
        print(f"\n{t}: facing {f:+d}, mobs (id, kind, centre in front, dy) {mobs}")
        seen = []
        for n, tt, ls in res:
            for l in ls or []:
                if l[0] != "red" or tt - t < 0.25:
                    continue
                cx = (l[1] + l[3]) / 2
                if any(abs(cx - a) < 14 and 0 < tt - b < 0.8 for a, b in seen):
                    continue
                seen.append((cx, tt))
                print(f"   +{tt - t:.3f} s  x {round((cx - ux) * f):+d} px  width {l[3] - l[1]}  y {l[2]}")


if __name__ == "__main__":
    main([float(a) for a in sys.argv[1:]])
