"""Movement plan, measurement B: pictures of cases, to check by eye what the tables count.

    python tools/brain/mv_b_look.py another REF 12     random deaths credited to "another": the frame 0.25 s before the
                                                       death, 900 x 420 around the mob, the mob crossed, us ringed
    python tools/brain/mv_b_look.py own                births at a point whose own earlier mob still lives > 100 px away
                                                       (never within 60 px of another mob: no identity mix): the birth
                                                       of the first mob, half way, the second birth + 0.5 s
    -> OUT/look_*.png
"""
import random
import sys

import cv2
import numpy as np

from mv_b_data import CAPS, OUT, load

sys.path.insert(0, str(OUT.parents[0]))


def img(d, i):
    import dump
    import frames as rec
    c = dump.clip_of(d["cap"])
    return rec.read(c.run, f"{i:06d}.png")


def crop(d, i, x, y, w, h, marks, text):
    im = img(d, i)
    C = d["cam"][i]
    im = cv2.copyMakeBorder(im, h, h, w, w, cv2.BORDER_CONSTANT, value=(60, 0, 60))
    for mx, my, col in marks:
        if not np.isnan(mx):
            cv2.drawMarker(im, (int(mx - C[0]) + w, int(my - C[1]) + h), col, cv2.MARKER_CROSS, 26, 2)
    sx, sy = int(x - C[0]) + w, int(y - C[1]) + h
    sx, sy = min(max(sx, w // 2), im.shape[1] - w // 2), min(max(sy, h // 2), im.shape[0] - h // 2)
    cr = im[sy - h // 2:sy + h // 2, sx - w // 2:sx + w // 2].copy()
    cv2.putText(cr, text, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
    return cr


def another(name, n):
    d = load(name)
    L = [x for x in d["deaths"] if x["by"] == "another" and x["how"] == "seen"]
    random.Random(3).shuffle(L)
    T, out = d["T"], []
    for x in L[:n]:
        i = int(np.searchsorted(T, x["t"] - .25))
        out.append(crop(d, i, x["x"], x["y"], 900, 420, [(x["x"], x["y"], (0, 0, 255)), (*d["me"][i], (0, 255, 0))],
                        f"{name} t {x['t']:.2f} mob {x['id']}"))
    out += [np.zeros_like(out[0])] * (-len(out) % 2)
    cv2.imwrite(str(OUT / f"look_another_{name}.png"),
                cv2.resize(np.vstack([np.hstack(out[k:k + 2]) for k in range(0, len(out), 2)]), None, fx=.75, fy=.75, interpolation=cv2.INTER_AREA))


def own():
    cases = [("REF", 1748.8, 38), ("REF", 748.43, 49), ("R2", 1196.39, 25), ("M1", 308.17, 20), ("M2", 262.06, 38),
             ("M2", 332.89, 34), ("M2", 91.77, 32)]
    rows = []
    for name, t, p in cases:
        d = load(name)
        B = sorted((b for b in d["births"].values() if b["point"] == p), key=lambda b: b["t"])
        k = min(range(len(B)), key=lambda q: abs(B[q]["t"] - t))
        a, b = B[k - 1], B[k]
        P = next(q for q in d["pts"] if q["i"] == p)
        f, x, y, s, st = d["tr"][a["id"]]
        fr = []
        for tt in (a["t"] + .5, (a["t"] + b["t"]) / 2, b["t"] + .6):
            i = int(np.searchsorted(d["T"], tt))
            q = min(int(np.searchsorted(f, i)), len(f) - 1)
            fr.append(crop(d, i, P["x"], P["y"] - 40, 960, 220, [(x[q], y[q], (0, 0, 255)), (P["x"], P["y"], (0, 255, 255))],
                           f"{name} point {p} t {tt:.2f}: red = first mob, yellow = the point"))
        rows.append(np.hstack(fr))
    cv2.imwrite(str(OUT / "look_own.png"), cv2.resize(np.vstack(rows), None, fx=.6, fy=.6, interpolation=cv2.INTER_AREA))


if __name__ == "__main__":
    sys.path.insert(0, str(OUT.parents[0]))
    if sys.argv[1] == "own":
        own()
    else:
        another(sys.argv[2], int(sys.argv[3]))
