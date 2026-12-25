"""Letter n: casts of which only ONE number was read: was the other star a miss? Sheet of the box over the target 0.06 s before the
number, at it, and 0.07 / 0.17 / 0.3 s after.   python tools/sim/n_single.py K4 n seed"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_lib import *
import random
s, n, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); random.seed(seed); c = Cap(s)
R = [r for r in json.loads((OUT / f"stars_{s}.json").read_text(encoding="utf-8"))["rows"] if r["cast"] is not None and not r["both"] and r["how"] in ("kill", "react")]
print("casts with one number and a sure target:", len(R)); rows = []
for r in sorted(random.sample(R, min(n, len(R))), key=lambda r: r["i0"]):
    row = []
    for k in (-9, -4, 1, 5, 11, 18):
        i = r["i0"] + k; f = c.pic(i); X, Y = (int(v) for v in np.array([r["cx"], r["y0"]]) - c.cam[i])
        p = np.pad(f, ((150, 150), (150, 150), (0, 0)))[Y + 150 - 65:Y + 150 + 65, X + 150 - 65:X + 150 + 65].copy()
        cv2.putText(p, f"{r['cast']} {r['v']} s{r['star']}" if k == -9 else f"{k / 60:.2f}", (2, 11), 0, .38, (0, 255, 0), 1); row.append(p)
    rows.append(np.hstack(row))
if len(rows) % 2: rows.append(np.zeros_like(rows[0]))
h = len(rows) // 2; cv2.imwrite(str(OUT / f"single_{s}.png"), np.hstack([np.vstack(rows[:h]), np.vstack(rows[h:])]))
