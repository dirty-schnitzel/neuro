"""Movement plan, G2: map-space picture sheets of a flight or a flag, to check cases by eye.

    python tools/nav/mv_g2_sheet.py missed K1        every missed rope of the events file -> G2/sheet_missed_K1.png
    python tools/nav/mv_g2_sheet.py ignored|knock K2  16 drawn of the ignored jump keys / the throws seen
    python tools/nav/mv_g2_sheet.py at K2 T [T ...]  a panel round each time (key clock moved, s) -> G2/sheet_at_K2.png

A panel, 2:1 px: floors black, ropes brown (with their number); our feet from t - 0.5 to t + 1.1 s, green = up held, red = down
held, blue = neither; a small ring = a swing running; a cross = the start (t); filled squares: the tracker's place is rope.
The bars below: the keys (as the picture shows them, moved by the lag), the swings the model believes (pin), the MP falls and
HP changes as ticks, on the panel's time.
"""
import sys

import cv2
import numpy as np

from mv_g2_lib import OUT, R, I, track

W, H, BAR = 520, 400, 100
KEYS = ("left", "right", "up", "down", "shift", "space")


def panel(tr, t, title, a=0.5, b=1.1, marks=()):
    im = np.full((H, W, 3), 255, np.uint8)
    i0, i1 = np.searchsorted(tr.T, (t - a, t + b))
    me = tr.me[i0:i1].copy()
    me[:, 1] -= tr.off
    ok = np.isfinite(me[:, 0])
    if not ok.any():
        return im
    x0, x1, y0, y1 = me[ok, 0].min() - 60, me[ok, 0].max() + 60, me[ok, 1].min() - 50, me[ok, 1].max() + 40
    ph = H - BAR - 20
    k = min(2.0, (W - 4) / (x1 - x0), ph / (y1 - y0))
    P = lambda x, y: (int((x - x0) * k + 2), int((y - y0) * k + 18))  # noqa: E731
    for nd in tr.nodes:
        pts = [P(x, y) for x, y in zip(nd[3], nd[4])]
        for p, q in zip(pts, pts[1:]):
            cv2.line(im, p, q, (0, 0, 0), 1)
    for n, (rx, top, bot) in enumerate(tr.ropes):
        cv2.line(im, P(rx, top), P(rx, bot), (40, 90, 150), 2)
        if x0 < rx < x1:
            cv2.putText(im, str(-1 - n), (P(rx, 0)[0] + 3, max(30, min(ph, P(rx, top)[1] + 12))), 0, 0.33, (40, 90, 150), 1)
    im[:18] = 255
    im[H - BAR:] = 255
    for i in range(i0, i1):
        if not np.isfinite(tr.me[i, 0]):
            continue
        p = P(tr.me[i, 0], tr.me[i, 1] - tr.off)
        kt = tr.T[i] - tr.lag
        col = (0, 160, 0) if tr.c.held(kt, "up") else (0, 0, 230) if tr.c.held(kt, "down") else (220, 90, 0)
        if tr.place[i] == R:
            cv2.rectangle(im, (p[0] - 3, p[1] - 3), (p[0] + 3, p[1] + 3), col, -1)
        else:
            cv2.circle(im, p, 2, col, -1)
        if tr.pinned(kt):
            cv2.circle(im, p, 5, (170, 170, 170), 1)
    i = int(np.searchsorted(tr.T, t))
    if np.isfinite(tr.me[i, 0]):
        cv2.drawMarker(im, P(tr.me[i, 0], tr.me[i, 1] - tr.off), (0, 0, 0), cv2.MARKER_TILTED_CROSS, 14, 1)
    X = lambda q: int(20 + (q - t + a) / (a + b) * (W - 24))  # noqa: E731
    for q, key in enumerate(KEYS + ("pin",)):
        y = H - BAR + 4 + q * 11
        cv2.putText(im, key[:2], (1, y + 8), 0, 0.3, (0, 0, 0), 1)
        for d, u in (tr.pins if key == "pin" else tr.c.pr.get(key, [])):
            d, u = d + tr.lag, u + tr.lag
            if u > t - a and d < t + b:
                cv2.rectangle(im, (max(20, X(d)), y), (min(W - 2, X(u)), y + 8), (160, 160, 160) if key != "pin" else (90, 200, 220), -1)
    y = H - 16
    for z, col, nm in ((tr.c.mpch, (200, 0, 0), "MP"), (tr.c.hpch, (0, 0, 220), "HP")):
        for _, w, d, _ in z:
            if t - a < w < t + b:
                cv2.line(im, (X(w), y - 6), (X(w), y + 2), col, 2)
                cv2.putText(im, f"{nm}{d:+.0f}", (X(w) + 2, y + (8 if nm == "HP" else 0)), 0, 0.3, col, 1)
    cv2.line(im, (X(t), H - BAR), (X(t), H - 1), (0, 0, 0), 1)
    for m in marks:
        cv2.line(im, (X(m), H - BAR), (X(m), H - 1), (0, 170, 0), 1)
    cv2.putText(im, title, (3, 13), 0, 0.4, (0, 0, 0), 1)
    cv2.rectangle(im, (0, 0), (W - 1, H - 1), (180, 180, 180), 1)
    return im


def sheet(ims, name, cols=4):
    while len(ims) % cols:
        ims.append(np.full((H, W, 3), 255, np.uint8))
    f = OUT / name
    cv2.imwrite(str(f), np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]))
    print(f)


if __name__ == "__main__":
    kind, s = sys.argv[1:3]
    if s in I.CARD:
        I.register(s)
    tr, e = track(s)
    if kind == "missed":
        sheet([panel(tr, k["t"], f"{s} {k['t']:.2f} dx {k['dx']:.0f} {k['why'][:30]}") for k in e["missed"]], f"sheet_missed_{s}.png")
    elif kind in ("ignored", "knock"):                    # 16 drawn at random of the events file (jump keys; throws seen)
        z = [k for k in e[kind] if (k["t"] if kind == "knock" else k["kind"] == "jump")]
        z = [z[i] for i in sorted(np.random.default_rng(5).permutation(len(z))[:16])]
        sheet([panel(tr, k["t"], f"{s} {k['t']:.2f} {k.get('how') or k['why']} {k.get('size', '')}") for k in z], f"sheet_{kind}_{s}.png")
    else:
        sheet([panel(tr, float(t), f"{s} {t}") for t in sys.argv[3:]], f"sheet_at_{s}.png")
