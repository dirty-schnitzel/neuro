"""Letter n, first look: the client's digit sets side by side, and the frames after a few casts (crops round the target).
    python tools/sim/n_look.py sets | python tools/sim/n_look.py CAPTURE k [k ...]
"""
import sys, pickle, json
from pathlib import Path
import cv2, numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools/brain"), str(ROOT / "tools/perc"), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\n"); OUT.mkdir(exist_ok=True, parents=True)
EFF = Path(r"C:\Users\Yoav\dev\cw-data\export\Effect\png\BasicEff")
if sys.argv[1] == "sets":
    rows = []
    for d in sorted(EFF.glob("No*")):
        r = np.full((70, 900, 3), 90, np.uint8); x = 90
        cv2.putText(r, d.name, (2, 40), 0, .4, (255,) * 3, 1)
        for f in sorted(d.glob("*.png")):
            p = cv2.imread(str(f), -1)
            if x + p.shape[1] > 900: break
            h = min(p.shape[0], 70); a = p[:h, :, 3:] / 255.
            r[:h, x:x + p.shape[1]] = r[:h, x:x + p.shape[1]] * (1 - a) + p[:h, :, :3] * a
            x += p.shape[1] + 4
        print(d.name, [(f.stem, cv2.imread(str(f), -1).shape[1::-1]) for f in sorted(d.glob("*.png"))])
        rows.append(r)
    cv2.imwrite(str(OUT / "sets.png"), np.vstack(rows))
else:
    from n_lib import Cap
    c = Cap(sys.argv[1]); rows = []
    for k in map(int, sys.argv[2:]):
        cs = c.casts[k]; r = []
        for dt in (.3, .42, .54, .66, .78, .9, 1.02, 1.14):
            i = c.at(cs["t"] + dt); f = c.pic(i); m = c.mob(i, cs["tg"], 90)
            x, y = (int(m[1] - c.cam[i][0]), int(m[2] - c.cam[i][1])) if m else (683, 400)
            p = np.pad(f, ((250, 250), (250, 250), (0, 0)))[y + 250 - 190:y + 250 + 10, x + 250 - 100:x + 250 + 100].copy()
            cv2.putText(p, f"{k} {dt} {m and m[3]}", (2, 10), 0, .35, (0, 255, 0), 1); r.append(p)
        rows.append(np.hstack(r))
    cv2.imwrite(str(OUT / f"look_{sys.argv[1]}.png"), np.vstack(rows))
