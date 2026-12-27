"""Picture sheets: the stands of CF at the moment the place was taken; the travelling jump-shots the 30 px rule stops, at the take-off and the landing.

    python tools/brain/cf_spot_sheet.py stands [CF|K3]     -> careful/cf_spot_stands_<s>.png   16 stands spread over the capture and the floors
    python tools/brain/cf_spot_sheet.py shots CF|K3        -> careful/cf_spot_shots_<s>.png    12 shots, two pictures each

green = our feet and the stand's place (50 px wide), yellow = where he came from (the arrival or the stand before), magenta = surviving mobs of the floor (body width, an arrow
the way they walk), grey = other mobs, white bars = the floor's ends (an arrow at the picture's edge when outside), cyan = the ropes' tops.
"""
import sys

import cv2
import numpy as np

import cf_spot_lib as Z
import cf_spot_shot as SH
from cf_spot_lib import HALF


def draw(z, i, f, x=None, x0=None, extra=()):
    img, cam = Z.L.frame(z.s, float(z.T[i])).copy(), z.cp.cam[i]
    p = lambda u, w: (int(u - cam[0]), int(w - cam[1]))  # noqa: E731
    for m in z.mobs(i):
        c = (255, 0, 255) if m[3] == f else (150, 150, 150)
        a, b = p(m[1] - HALF[m[4]], m[2] + 6), p(m[1] + HALF[m[4]], m[2] + 6)
        cv2.line(img, a, b, c, 5)
        if abs(m[5]) > 15:
            q = p(m[1], m[2] + 16)
            cv2.arrowedLine(img, q, (q[0] + int(np.sign(m[5]) * 40), q[1]), c, 3, tipLength=0.4)
    if f in z.ends:
        for e in z.ends[f]:
            u, w = p(e, z.floor_y(f, e))
            if 0 <= u < img.shape[1]:
                cv2.rectangle(img, (u - 3, w - 60), (u + 3, w + 10), (255, 255, 255), -1)
            else:
                k = 20 if u < 0 else img.shape[1] - 20
                cv2.arrowedLine(img, (k + (30 if u < 0 else -30), w - 30), (k - (15 if u < 0 else -15), w - 30), (255, 255, 255), 4, tipLength=0.5)
        for rx, nd in zip(z.a.g.rope_x, z.a.g.rope_top_node):
            if z.a.rep.get(int(nd), int(nd)) == f:
                cv2.circle(img, p(float(rx), z.floor_y(f, float(rx))), 9, (255, 255, 0), 3)
        if x0 is not None:
            u = p(x0, z.floor_y(f, x0))
            cv2.line(img, (u[0], u[1] - 12), (u[0], u[1] + 24), (0, 255, 255), 5)
        if x is not None:
            u = p(x, z.floor_y(f, x))
            cv2.rectangle(img, (u[0] - 25, u[1] + 12), (u[0] + 25, u[1] + 20), (0, 255, 0), -1)
    cv2.circle(img, p(z.x[i], z.y[i]), 6, (0, 255, 0), -1)
    for e in extra:
        cv2.line(img, p(e, z.y[i] - 40), p(e, z.y[i] + 25), (0, 165, 255), 3)
    return img


def cap(img, txt, W=660):
    H = int(img.shape[0] * W / img.shape[1])
    r = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
    bar = np.zeros((20, W, 3), np.uint8)
    cv2.putText(bar, txt, (4, 14), 0, 0.42, (0, 255, 255), 1, cv2.LINE_AA)
    return np.vstack([bar, r])


def grid(L_, n):
    while len(L_) % n:
        L_.append(np.zeros_like(L_[0]))
    return np.vstack([np.hstack(L_[k:k + n]) for k in range(0, len(L_), n)])


def stands(s):
    z = Z.load(s)
    P = []
    for f in Z.RAISED:
        G = [g for g in z.G if g["f"] == f and g["t1"] - g["t0"] >= 1.5]
        G = [G[k] for k in np.linspace(0, len(G) - 1, 4 if f == 47 else 3).astype(int)]
        P += G
    P.sort(key=lambda g: g["t0"])
    out = []
    for g in P[:16]:
        v = z.V[g["v"]]
        pr = next((h for h in z.G if h["v"] == g["v"] and h["n"] == g["n"] - 1), None)
        x0 = pr["x"] if pr else v["x"]
        own = [abs(m[1] - g["x"]) - HALF[m[4]] for m in z.mobs(g["i"], own=g["f"])]
        out.append(cap(draw(z, g["i"], g["f"], g["x"], x0), f"{s} t {g['t0']:.1f}  floor {g['f']}  came {abs(g['x'] - x0):.0f} px from {'the arrival (' + str(v['by']) + ')' if not pr else 'the stand before'}  held {g['t1'] - g['t0']:.1f} s, "
                       f"{len(g['casts'])} casts  nearest gap {max(0, min(own)) if own else -1:.0f}"))
    cv2.imwrite(str(Z.L.CAREFUL / f"cf_spot_stands_{s}.png"), grid(out, 4))


def shots(s):
    z = Z.load(s)
    Q = [r for r in SH.table(z) if r["by"] == "place" and r["go"] and r["d"] < 30]
    Q = [Q[k] for k in np.linspace(0, len(Q) - 1, 12).astype(int)]
    out = []
    for r in Q:
        c = min(z.d.casts, key=lambda c: abs(c["t"] - r["t"]))
        i, j = z.ix(c["flight"][0]), z.ix(min(c["flight"][1], c["flight"][0] + 0.56))
        xl = float(z.x[i]) + np.sign(c["dx_j"]) * SH.HOP
        out.append(cap(draw(z, i, r["floor"], extra=(xl,)), f"{s} t {r['t']:.2f} TAKE-OFF  forecast gap {r['d']:.0f}  target {Z.NAME.get(r['tk'])} blows left {r['need']}"))
        out.append(cap(draw(z, j, r["floor"], extra=(xl,)), f"LANDING  {'HIT' if r['hit'] else 'MISS drawn' if r['touched'] else 'clean'}"))
    cv2.imwrite(str(Z.L.CAREFUL / f"cf_spot_shots_{s}.png"), grid(out, 4))


if __name__ == "__main__":
    dict(stands=stands, shots=shots)[sys.argv[1]](sys.argv[2] if len(sys.argv) > 2 else "CF")
