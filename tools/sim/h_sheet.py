"""Letter h: x over time after a hit, ours and the mob's, a sheet. python tools/sim/h_sheet.py [first] [count] -> h/sheet_<first>.png
The longest segments first (h_segs.py). Blue = us (thick: on the mob's floor; thin: on another), red = the mob, grey = its floor's two ends.
The bar on top: green = our floor differs and we are over 40 px ABOVE it, orange = over 40 px BELOW. A grid line every 100 px and every second.
"""
import sys
import cv2
import numpy as np
from h_lib import OUT, idle
from h_segs import MAIN, NAMES, allsegs

BLUE, RED, GREY, GREEN, ORANGE = (200, 90, 20), (30, 30, 220), (120, 120, 120), (60, 160, 40), (20, 140, 255)


def panel(s, w=470, h=290, extra=None):
    im = np.full((h, w, 3), 255, np.uint8)
    lo, hi = min(s.x.min(), s.mx.min()) - 20, max(s.x.max(), s.mx.max()) + 20
    X = lambda t: (t / max(s.dur, 1) * (w - 12) + 6)  # noqa: E731
    Y = lambda x: h - 6 - (x - lo) / (hi - lo) * (h - 40)  # noqa: E731
    for g in np.arange(np.ceil(lo / 100) * 100, hi, 100):
        cv2.line(im, (0, int(Y(g))), (w, int(Y(g))), (232, 232, 232), 1)
    for g in range(int(s.dur) + 1):
        cv2.line(im, (int(X(g)), 24), (int(X(g)), h), (205, 205, 205) if g % 5 == 0 else (236, 236, 236), 1)
    for e in s.ends:
        if lo < e < hi:
            cv2.line(im, (0, int(Y(e))), (w, int(Y(e))), GREY, 1)
    P = lambda x: np.stack([X(s.tau), Y(x)], 1)  # noqa: E731
    cv2.polylines(im, [np.int32(P(s.mx) * 8)], False, BLUE, 1, cv2.LINE_AA, 3)
    p = np.int32(P(s.mx))
    for a, b, q in zip(p[:-1:2], p[2::2], s.same[::2]):
        if q:
            cv2.line(im, a.tolist(), b.tolist(), BLUE, 3)
    cv2.polylines(im, [np.int32(P(s.x) * 8)], False, RED, 2, cv2.LINE_AA, 3)
    dy = s.gy - s.y
    for m, c in (((dy < -40) & ~s.same, GREEN), ((dy > 40) & ~s.same, ORANGE)):
        for t in s.tau[m][::3]:
            cv2.line(im, (int(X(t)), 26), (int(X(t)) + 1, 26), c, 4)
    if extra:
        extra(im, s, X, Y)
    cv2.putText(im, f"{s.cap} {NAMES[s.kind][0]} #{s.id} t{s.t0:.1f} hit{s.nth} {s.dur:.1f}s->{s.why}", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.rectangle(im, (0, 0), (w - 1, h - 1), (0, 0, 0), 1)
    return im


def draw(S, f, cols=4, extra=None):
    P = [panel(s, extra=extra) for s in S]
    while len(P) % cols:
        P.append(np.full_like(P[0], 255))
    cv2.imwrite(str(f), np.vstack([np.hstack(P[i:i + cols]) for i in range(0, len(P), cols)]))


if __name__ == "__main__":
    idle()
    a, n = (int(v) for v in (sys.argv[1:] + ["0", "20"])[:2])
    S = sorted(allsegs(MAIN), key=lambda s: -s.dur)
    draw(S[a:a + n], OUT / f"sheet_{a}.png")
