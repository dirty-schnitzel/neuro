"""THE GAME'S CAMERA, measured (docs/game_rules.md J; the rule: neuro/nav/camera.py; PLAN-movement MV-2). No game, no GPU: the scene camera of every frame
of a recording with its kept replay (exact to the pixel) and our feet.

    python tools/nav/camera_rule.py [REF K1 K2 K3 K4 N5 H2] [--fit]

  rest    our feet in the picture (x, y) after 1.5 s in which neither moved, the camera not at a bound: how often at which px (the three commonest)
  model   the rule run along the recording's own feet from its first frame against the real camera: |x|, |y| p50 / p90, px - and beside it the arena's
          camera until 2026-12-24 (our feet at 0.55 of a 700 px picture, no lag)
  --fit   the rule's PART and TICK_S tried over a grid on REF's first half, which is the only part they were read off"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "brain"), str(HERE.parents[1])]
from neuro.nav import camera as CAM  # noqa: E402


def along(x, y, t, bounds, start) -> np.ndarray:
    """The rule's camera at times t along feet x, y (nan: unknown, the last kept), from `start`."""
    c, out, p = CAM.Camera(bounds), [], None
    if np.isfinite(start).all():
        c.x, c.y, c.t = float(start[0]), float(start[1]), float(t[0])
    for i in range(len(t)):
        if np.isfinite(x[i]) and np.isfinite(y[i]):
            p = float(x[i]), float(y[i])
        out.append((np.nan, np.nan) if p is None else c.run(float(t[i]), *p))
    return np.array(out, float)


def main():
    fit = "--fit" in sys.argv
    names = [a for a in sys.argv[1:] if a != "--fit"] or ["REF", "N5", "H2"]
    sys.argv = [sys.argv[0]]
    import mv_g2_lib as L
    q = lambda v: np.nanpercentile(v, (50, 90)).round(1).tolist()           # noqa: E731
    for n in names:
        if n in L.I.CARD:
            L.I.register(n)
        tr, _ = L.track(n)
        B, cam = tr.g.bounds, np.asarray(tr.cap.cam, float)
        for name, a, b in ((n + " 1st half", 0.0, 0.5), (n + " 2nd half", 0.5, 1.0)) if n == "REF" else ((n, 0.0, 1.0),):
            i, j = int(a * tr.n), int(b * tr.n)
            T, x, y, c = tr.T[i:j], tr.me[i:j, 0], tr.me[i:j, 1], cam[i:j]
            if fit:
                k = slice(0, min(len(T), 60 * 600))
                for CAM.PART in (26.0, 27.0, 28.0, 29.0, 30.0):
                    print(CAM.PART, {tick: q(np.abs(along(x[k], y[k], T[k], B, c[0]) - c[k]).max(1)) for tick in (1 / 60, 0.025, 0.030, 1 / 30, 0.040)
                                     if not setattr(CAM, "TICK_S", tick)}, flush=True)
                return
            rest = []
            for ax, f, lo, hi in ((0, x, B["left"], B["right"] - 1366), (1, y, B["top"], B["bottom"] - 768)):
                s = [round(float(f[k] - c[k, ax])) for k in range(90, len(T), 15) if np.ptp(f[k - 90:k + 1]) <= 1 and np.ptp(c[k - 12:k + 1, ax]) == 0
                     and lo + 30 < c[k, ax] < hi - 30]
                rest.append(Counter(s).most_common(3))
            e = np.abs(along(x, y, T, B, c[0]) - c)
            old = np.stack([np.clip(x - 683, B["left"], max(B["right"] - 1366, B["left"])), np.clip(y - 385, B["top"] - 200, max(B["bottom"] - 550, B["top"] - 200))], 1)
            o = np.abs(old - c)
            print(json.dumps({"on": name, "rest x": rest[0], "rest y": rest[1], "the rule |x|": q(e[:, 0]), "|y|": q(e[:, 1]),
                              "the arena's |x|": q(o[:, 0]), "|y| ": q(o[:, 1])}), flush=True)


if __name__ == "__main__":
    main()
