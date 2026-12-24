"""Movement plan, measurement E (user): case sheets - each case = our path over the map's floors and ropes, and the keys
under it, so a kind can be checked by eye.

    python tools/nav/mv_e_cases.py [KIND-substring ...] [--n 15]     # -> E/cases_<kind>.png

A tile: grey floors, brown ropes; the path from 0.7 s before the move's first air frame to 0.4 s after the landing:
blue = standing, yellow = air, orange = rope, red = our place not read (interpolated); green ring = the last frame on
A, red ring = the first on B. Below: the keys (L R U D, J the jump key, S the throw), green line = the commitment,
white = the first air frame and the landing. The heading: capture, seconds into it, A > B, kind, seconds.
"""
import argparse
import collections
import random
import re

import cv2
import numpy as np

from mv_e_lib import CAPS, OUT, load

TW, TH, KH = 430, 250, 84
KEYS = (("left", "L"), ("right", "R"), ("up", "U"), ("down", "D"), ("shift", "J"), ("space", "S"))
FONT = cv2.FONT_HERSHEY_SIMPLEX


def tile(u, a, b, title, tc=None, pre=0.7, post=0.4, marks=()):
    """frames a (last on A) .. b (first on B)"""
    img = np.full((TH + KH, TW, 3), 28, np.uint8)
    ta, tb = u.T[a] - pre, u.T[b] + post
    i0, i1 = u.at(ta), u.at(tb)
    xs, ys = u.x[i0:i1 + 1], u.y[i0:i1 + 1]
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    s = min(1.6, (TW - 40) / max(60, np.ptp(xs) + 40), (TH - 60) / max(60, np.ptp(ys) + 50))

    def P(x, y):
        return int(TW / 2 + (x - cx) * s), int(18 + (TH - 18) / 2 + (y - cy) * s)
    g = u.g
    for k in range(len(g.seg_x1)):
        cv2.line(img, P(g.seg_x1[k], g.seg_y1[k]), P(g.seg_x2[k], g.seg_y2[k]), (120, 120, 120), 1)
    for r in g.ropes:
        cv2.line(img, P(r.x, r.top), P(r.x, r.bottom), (60, 90, 140), 3)
    for i in range(i0, i1):
        c = (60, 60, 255) if not u.ok[i] else (255, 160, 60) if u.lab[i] > 0 else (0, 140, 255) if u.lab[i] < 0 \
            else (0, 230, 230)
        cv2.line(img, P(u.x[i], u.y[i]), P(u.x[i + 1], u.y[i + 1]), c, 1, cv2.LINE_AA)
        if i % 6 == 0:
            cv2.circle(img, P(u.x[i], u.y[i]), 2, c, -1)
    cv2.circle(img, P(u.x[a], u.y[a]), 6, (80, 255, 80), 1)
    cv2.circle(img, P(u.x[b], u.y[b]), 6, (80, 80, 255), 1)
    img[:18] = 45
    cv2.putText(img, title, (4, 13), FONT, 0.38, (240, 240, 240), 1, cv2.LINE_AA)

    def X(t):
        return int(20 + (TW - 30) * (t - ta) / (tb - ta))
    img[TH:] = 40
    for j, (k, n) in enumerate(KEYS):
        yy = TH + 8 + j * 12
        cv2.putText(img, n, (5, yy + 4), FONT, 0.35, (200, 200, 200), 1)
        for d, up in u.pr.get(k, []):
            if up >= ta and d <= tb:
                cv2.rectangle(img, (X(max(d, ta)), yy - 4), (max(X(max(d, ta)) + 1, X(min(up, tb))), yy + 4),
                              (200, 170, 90) if k != "shift" else (90, 220, 220), -1)
    for t, c in [(u.T[a], (255, 255, 255)), (u.T[b], (255, 255, 255))] + ([(tc, (80, 255, 80))] if tc else []) + \
            [(m, (255, 80, 255)) for m in marks]:
        cv2.line(img, (X(t), TH), (X(t), TH + KH - 8), c, 1)
    cv2.putText(img, f"{tb - ta:.2f} s", (TW - 60, TH + KH - 1), FONT, 0.33, (170, 170, 170), 1)
    return img


def sheet(tiles, path, cols=4):
    while len(tiles) % cols:
        tiles.append(np.full_like(tiles[0], 15))
    rows = [np.hstack([np.pad(t, ((2, 2), (2, 2), (0, 0))) for t in tiles[i:i + cols]])
            for i in range(0, len(tiles), cols)]
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), np.vstack(rows))
    print(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kinds", nargs="*")
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--back", action="store_true", help="the moves that came back on A")
    a = ap.parse_args()
    by = collections.defaultdict(list)
    for s in CAPS:
        u = load(s)
        for m in u.moves:
            if (m["src"] == m["dst"]) == a.back:
                by[m["kind"]].append((u, m))
    rnd = random.Random(a.seed)
    for k, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
        if a.kinds and not any(x in k for x in a.kinds):
            continue
        pick = v if len(v) <= a.n else rnd.sample(v, a.n)
        ts = [tile(u, m["a"], m["b"], f"{u.s} {m['t0'] - u.T[0]:.1f}s {m['src']}>{m['dst']} {k} {m['secs']:.2f}s",
                   m["tc"]) for u, m in pick]
        sheet(ts, OUT / "E" / "cases" / (("back_" if a.back else "") + re.sub(r"[^a-z_]+", "_", k) + ".png"))


if __name__ == "__main__":
    main()
