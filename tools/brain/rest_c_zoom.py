"""Rest plan, part c: the casts at the edges of the four card rests of rest_c_sheet.py, close up: every 0.12 s from -0.12 to +0.84 s of the cast's key,
the character at 1:1 with the MP number of the same frame under it.   python tools/brain/rest_c_zoom.py -> edges_zoom.png"""
import cv2
import numpy as np

from rest_c_sheet import F, IDS, OUT, PICK, Cap, Cp, stay_dir

rows = []
for s, a in PICK[2:]:
    c, run, cp = Cp(s), stay_dir(IDS[s])[0], Cap(IDS[s])
    e = min(c.rests, key=lambda r: abs(r["a"] - a))
    for nm in ("lc", "fc"):
        P, mp = [], []
        for dt in np.arange(-.12, .85, .12):
            i = c.ix(e[nm] + dt)
            p = F.picture(run, f"{i:06d}.png")
            j = i
            while np.isnan(cp.me[j, 0] + cp.cam[j, 0]):
                j -= 1
            x, y = cp.me[j] - cp.cam[j]
            x0, y0 = int(np.clip(x - 120, 0, 1366 - 240)), int(np.clip(y - 130, 0, 768 - 190))
            q = np.vstack([p[y0:y0 + 190, x0:x0 + 240], p[738:768, 480:720]])
            cv2.putText(q, f"{s} {nm} {dt:+.2f} mp {cp.mp[i]}", (3, 14), 0, .42, (0, 0, 0), 3)
            cv2.putText(q, f"{s} {nm} {dt:+.2f} mp {cp.mp[i]}", (3, 14), 0, .42, (0, 255, 255), 1)
            P.append(q)
            mp.append(cp.mp[i])
        rows.append(np.hstack(P))
        print(s, nm, round(e[nm], 2), mp)
cv2.imwrite(str(OUT / "edges_zoom.png"), np.vstack(rows))
