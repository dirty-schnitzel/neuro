"""WHY THE BRAIN LEAVES THE GROUND EARLY: of cf_swamp_early's cases on the ground (1.5 s or more to his next cast there), where was that cast's target at the cast end - the first look the
tracker had at it: inside the picture then (it was there, hidden by the grass or missed, or born later) or outside.   -> swamp/sheet_unseen.png: the picture at the cast end round that place, 3 x"""
import json

import cf_swamp_plan as PL
import cv2
import numpy as np

W, L = PL.W, PL.r2()
pics = []
for s in ("CFt", "K3t"):
    b, d = L.bundle(s), W.load(s)
    a, cp = d.a, d.a.cp
    fs = {}
    for i in range(0, cp.n, 2):
        for m in cp.mobs[i]:
            if m[5] in L.LIVE:
                r = d.root.get(m[0], m[0])
                fs.setdefault(r, (float(cp.T[i]), m[2], m[3], m[5], i))
    ct = np.array([min(c["end"], e["start"]) for c, e in zip(b.casts, b.casts[1:])])
    n = dict(known=0, outside=0, inside=0, notarget=0)
    for r in json.loads((PL.SW / "open" / f"{s}_today.json").read_text(encoding="utf-8"))["rows"]:
        if r["what"] != "cast ends" or not r["stays"] or r["from"] != 17 or r["order"][:1] == [r["is"]]:
            continue
        k = int(np.argmin(abs(ct - r["t"])))
        e = b.casts[k + 1]
        if e["start"] - r["t"] <= 1.5:
            continue
        z = min(d.casts, key=lambda q: abs(q["t"] - e["t"]))
        tg = z.get("tg")
        if tg is None or tg not in fs:
            n["notarget"] += 1
            print(s, round(r["t"], 1), "no target known")
            continue
        t0, x, y, st, i0 = fs[tg]
        i = a.ix(r["t"])
        cam = cp.cam[i]
        ins = cam[0] <= x <= cam[0] + 1366 and cam[1] <= y <= cam[1] + 700
        key = "known" if t0 <= r["t"] else "inside" if ins else "outside"
        n[key] += 1
        cam0 = cp.cam[i0]
        edge = min(x - cam0[0], cam0[0] + 1366 - x)
        print(s, round(r["t"], 1), key, f"first tracked {t0 - r['t']:+.1f} s, then {edge:.0f} px inside the picture's side edge; at the cast end {x - cam[0]:.0f}, {y - cam[1]:.0f} on the screen; he cast {e['start'] - r['t']:.1f} s later")
        if key == "inside" and len(pics) < 12:
            im = W.frame(s, r["t"])
            u, v = int(x - cam[0]), int(y - cam[1])
            x0, y0 = max(0, min(im.shape[1] - 240, u - 120)), max(0, min(im.shape[0] - 150, v - 100))
            c = cv2.resize(im[y0:y0 + 150, x0:x0 + 240], None, fx=2, fy=2)
            cv2.putText(c, f"{s} {r['t']:.1f}", (6, 20), 0, .6, (0, 255, 255), 2)
            pics.append(c)
    print(s, n)
while len(pics) % 4:
    pics.append(np.zeros_like(pics[0]))
if pics:
    cv2.imwrite(str(PL.SW / "sheet_unseen.png"), np.vstack([np.hstack(pics[k:k + 4]) for k in range(0, len(pics), 4)]))
