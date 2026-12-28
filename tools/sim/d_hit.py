"""Letter d: which star flies, at what opacity, and how the hit's picture runs: K1 cast 177 (a flat throw, 278 px). The star: each candidate picture fitted as background + a x (picture - background) at
every place of a strip whose background is the strip's median. The hit: the same on the pictures after the first number.   python tools/sim/d_hit.py -> d/hit.json"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_lib import Cap, cv2, np
import p_look
R = Path(r"F:\dev\maple-corpus\work\simulator-plan\p\client"); OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\d")
c = Cap("K1"); q = c.casts[177]; me = c.me[c.at(q["t"])]
T = []
for i in range(c.at(q["t"] + .30), c.at(q["t"] + 1.45)):
    cx, cy = c.cam[i]; u, v = int(me[0] - 80 - cx), int(me[1] - 110 - cy); T.append((c.T[i] - q["t"], c.pic(i)[v:v + 112, u:u + 420].astype(np.float32)))
bg = np.median([p for _, p in T], 0)
def fit(im, box, where):
    al = im[..., 3:] / 255.; e = None; best = (0, 0, 0, 0, 0)
    x0, y0, x1, y1 = box; h, w = im.shape[:2]
    for y in range(y0, y1 - h):
        for x in range(x0, x1 - w):
            b = bg[y:y + h, x:x + w]; g = (al * (im[..., :3] - b)).ravel(); d = (where[y:y + h, x:x + w] - b).ravel()
            k = float(g @ d) / max(1., float(g @ g)); r = 1 - float(((d - k * g) ** 2).sum()) / max(1., float(d @ d))
            if k > 0 and r > best[0]: best = (r, k, x, y, 0)
    return best
rep = {"star": {}, "hit": []}
sel = [(t, p) for t, p in T if .64 < t < .70][::2]
for s in range(11):
    j = json.loads((R / f"Item/stars/{2070000 + s:08d}.json").read_text(encoding="utf-8")); v = []
    for n in [k for k in j if k.isdigit()]:
        im = cv2.imread(str(R / j[n]["$c"][2]), -1).astype(np.float32)
        for t, p in sel:
            r = fit(im, (118, 58, 250, 112), p); v.append((round(r[0], 2), round(r[1], 2), n, round(t, 3), r[2] - 80 + j[n]["origin"][0], r[3] - 110 + j[n]["origin"][1]))
    v.sort(reverse=True); rep["star"][s] = v[:3]; print(s, v[:3])
H = json.loads((R / "Skill/4001003.json").read_text(encoding="utf-8"))["hit"]["0"]
for t, p in T:
    if .76 < t < 1.42:
        m = c.mob(c.at(q["t"] + t), q["tg"]); v = []
        for n in "0123":
            im = cv2.imread(str(R / H[n]["$c"][2]), -1).astype(np.float32); r = fit(im, (170, 0, 300, 100), p); v.append((round(r[0], 2), round(r[1], 2), n, r[2] - 80 + H[n]["origin"][0], r[3] - 110 + H[n]["origin"][1]))
        v.sort(reverse=True); rep["hit"].append((round(float(t), 3), v[0], [round(float(m[1] - me[0])), round(float(m[2] - me[1])), m[3]] if m else None)); print(rep["hit"][-1])
(OUT / "hit.json").write_text(json.dumps(rep, default=float))
