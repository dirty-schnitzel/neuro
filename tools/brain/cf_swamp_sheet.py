"""PICTURES for the check by eye.   python tools/brain/cf_swamp_sheet.py grass|early     -> careful/swamp/sheet_<what>_<s>.png
grass   12 frames of the ground floor a capture where the first replay had no place of ours: the new place = the red cross (our feet)
early   the ground's cast ends where the user stayed 1.5 s or more and the brain would have left (cf_swamp_early): the whole view at the cast end, ours a red cross, live mobs of the
        tracker green, the place of his next cast an arrow"""
import json
import sys

import cf_swamp_plan as PL
import cv2
import numpy as np

W = PL.W
what = sys.argv[1]
for s in ("CFt", "K3t"):
    d = W.load(s)
    a, cp = d.a, d.a.cp
    pics = []
    if what == "grass":
        om = np.load(rf"{W.L.PREP}\lib_aligned\move\{W.BASE[s]}.npz")["me"][:, 0]
        ix = np.flatnonzero((a.floor == 17) & np.isnan(om) & ~np.isnan(cp.me[:, 0]) & d.play)
        for i in np.random.default_rng(3).choice(ix, 12, replace=False):
            im = W.frame(s, float(a.T[i])).copy()
            x, y = int(cp.me[i, 0] - cp.cam[i, 0]), int(cp.me[i, 1] - cp.cam[i, 1])
            cv2.drawMarker(im, (x, y), (0, 0, 255), cv2.MARKER_CROSS, 24, 2)
            x0, y0 = max(0, min(im.shape[1] - 360, x - 180)), max(0, min(im.shape[0] - 240, y - 170))
            c = im[y0:y0 + 240, x0:x0 + 360].copy()
            cv2.putText(c, f"{a.T[i]:.2f} s", (6, 18), 0, .55, (0, 255, 255), 2)
            pics.append(c)
        n = 4
    else:
        L = PL.r2()
        b = L.bundle(s)
        R = [r for r in json.loads((PL.SW / "open" / f"{s}_today.json").read_text(encoding="utf-8"))["rows"] if r["what"] == "cast ends" and r["stays"] and r["from"] == 17 and r["order"][:1] != [r["is"]]]
        ct = np.array([min(c["end"], e["start"]) for c, e in zip(b.casts, b.casts[1:])])
        for r in R:
            k = int(np.argmin(abs(ct - r["t"])))
            e = b.casts[k + 1]
            if e["start"] - r["t"] < 1.5 or len(pics) == 8:
                continue
            i = a.ix(r["t"])
            im = W.frame(s, r["t"]).copy()
            f = lambda x, y: (int(x - cp.cam[i, 0]), int(y - cp.cam[i, 1]))  # noqa: E731
            cv2.drawMarker(im, f(a.x[i], a.y[i]), (0, 0, 255), cv2.MARKER_CROSS, 40, 4)
            for m in cp.mobs[i]:
                if m[5] in ("live", "hit"):
                    cv2.circle(im, f(m[2], m[3] - 20), 30, (0, 255, 0), 3)
            j = a.ix(e["t"])
            cv2.arrowedLine(im, f(a.x[i], a.y[i] - 90), f(a.x[j], a.y[i] - 90), (0, 200, 255), 5)
            cv2.putText(im, f"{s} {r['t']:.1f} s, next cast {e['start'] - r['t']:.1f} s later, the brain: ground {r['order'][0]}", (230, 40), 0, .9, (0, 255, 255), 2)
            pics.append(cv2.resize(im, None, fx=.5, fy=.5))
        n = 2
    h, w = pics[0].shape[:2]
    while len(pics) % n:
        pics.append(np.zeros((h, w, 3), np.uint8))
    cv2.imwrite(str(PL.SW / f"sheet_{what}_{s}.png"), np.vstack([np.hstack(pics[k:k + n]) for k in range(0, len(pics), n)]))
    print(s, what, len(pics))
