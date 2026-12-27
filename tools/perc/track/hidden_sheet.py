"""By-eye sheets of the hidden tag's candidates (hidden_try.py's results): a tile a look, the picture as the card gave it.

    from hidden_sheet import sheet;  sheet("K3", [(row, {"both": (x, y), ...}, "text"), ...], "out.png")
Boxes = where the candidate puts our tag: both red, tag / nccm blue, body yellow, truth green. x, y = map px of the tag's middle top.
"""
import cv2
import numpy as np

import hidden_cache as H
import hidden_crops as X

COL = {"both": (0, 0, 255), "nccm": (255, 160, 0), "tag": (255, 0, 160), "body": (0, 230, 255), "truth": (0, 255, 0), "ours": (0, 0, 255)}


def sheet(s, items, out, cols=9, w=150, h=170):
    from neuro.card.space import Card
    R = H.load(s)["rows"]
    pics = {}
    for kind in (0, 1):
        idx, p, par, _ = X.load(s, kind)
        pics |= {k: (ox, oy, a) for (k, ox, oy), a in zip(idx, p)}
    card, tw, tiles = Card(par, dev="cpu"), next(r["tag"][2] for r in R if r["tag"]), []
    for k, places, text in items:
        ox, oy, a = pics[k]
        C = R[k]["C"]
        im = cv2.copyMakeBorder(card.to_bgr(np.asarray(a)[..., :3]), h, h, w, w, cv2.BORDER_CONSTANT)
        q = next(iter(places.values()))
        cx, cy = int(q[0] - C[0] - ox) + w, int(q[1] - C[1] - oy) + h
        x0, y0 = int(np.clip(cx - w // 2, 0, im.shape[1] - w)), int(np.clip(cy - h * 2 // 3, 0, im.shape[0] - h))
        im = im[y0:y0 + h, x0:x0 + w].copy()
        for n, p in places.items():
            x, y = int(p[0] - C[0] - ox) + w - x0, int(p[1] - C[1] - oy) + h - y0
            cv2.rectangle(im, (x - tw // 2 - 1, y - 1), (x + (tw + 1) // 2, y + 17), COL[n], 1)
        for th, col in ((3, (0, 0, 0)), (1, (255, 255, 255))):
            cv2.putText(im, text, (2, 10), 0, .34, col, th, cv2.LINE_AA)
        tiles.append(cv2.copyMakeBorder(im, 0, 2, 0, 2, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(str(out), np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]))
