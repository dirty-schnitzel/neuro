"""Letter n: numbers to read by eye, the reader's own reading NOT on the sheet (it is in the .json beside it).

    python tools/sim/n_sheet.py NAME n_each SEED REF JJ2 ...      -> n/sheet_NAME.png (x3, numbered), n/sheet_NAME.json
A NAME that begins with "crit" takes criticals only, "veil" the ones n_veil.py read. Drawn at random from the stars given to a cast; the picture is the 3rd look at the number (0.07 s after its first).
"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_lib import *
import random
name, n, seed, S = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
random.seed(seed); cells, key = [], []
for s in S:
    c = Cap(s); R = [r for r in json.loads((OUT / f"stars_{s}.json").read_text(encoding="utf-8"))["rows"] if r["cast"] is not None and (r["crit"] or not name.startswith("crit")) and (r["e"] > 9 or not name.startswith("veil"))]
    for r in sorted(random.sample(R, min(n, len(R))), key=lambda r: r["i0"]):
        i = r["i0"] + (4 if r["looks"] >= 3 else 0); f = c.pic(i); X, Y = r["X"] - 12 + int(c.cam[r["i0"]][0] - c.cam[i][0]), r["Y"] - 12
        p = np.pad(f, ((80, 80), (130, 130), (0, 0)))[Y + 80:Y + 80 + 60, X + 130:X + 130 + 105]
        p = cv2.resize(p, None, fx=2.4, fy=2.4, interpolation=cv2.INTER_NEAREST); cv2.rectangle(p, (0, 0), (p.shape[1] - 1, p.shape[0] - 1), (0, 255, 0), 1)
        cv2.putText(p, str(len(cells) + 1), (3, p.shape[0] - 4), 0, .5, (0, 255, 0), 1); cells.append(p); key.append(dict(no=len(cells), cap=s, v=r["v"], c=r["crit"], t=r["t0"]))
while len(cells) % 7: cells.append(np.zeros_like(cells[0]))
cv2.imwrite(str(OUT / f"sheet_{name}.png"), np.vstack([np.hstack(cells[i:i + 7]) for i in range(0, len(cells), 7)]))
(OUT / f"sheet_{name}.json").write_text(json.dumps(key), encoding="utf-8")
