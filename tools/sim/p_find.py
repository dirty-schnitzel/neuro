"""Measurement P: cut our character out of a card capture where he stands, runs, hangs in the air, climbs and throws (the kept replay names the frame
and our feet; no GPU). Writes <out>/crops/<tag>_<n>.png (200 x 180 px, our feet at 100, 130 - the picture as the card program makes it) and crops.json
(index, seconds after the key-down, feet, place). Run: .venv python tools/sim/p_find.py"""
import json
import sys
from pathlib import Path

sys.path[:0] = ["tools/brain", "tools/perc", "."]
import cv2
import numpy as np
import frames as fr
from capload import Cap

CAP = "20261222_163004_card#0"
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\p\crops")
L, T, W, H = 100, 130, 200, 180


def feet(c, i):
    return np.array(c.me[i], float) - np.array(c.cam[i], float)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    c = Cap(CAP)
    print(c.PLACES)
    t = np.array(c.T, float)
    me = np.array(c.me, float)
    place = np.array([int(p) for p in c.place])
    clip = fr.clip(CAP, card=True)
    print(clip)
    ok = np.isfinite(me[:, 0])
    pick = []
    downs = sorted(p[0] for k in c.pr for p in c.pr[k])
    for a, b in zip(downs, downs[1:]):          # nothing pressed for 2 s: he stands
        if b - a > 6 and len(pick) < 6:
            i = int(np.searchsorted(t, a + 5))
            if i < len(t) and ok[i]: pick.append(("still", i, 5.0))
    n = 0
    for p in c.pr["space"]:                     # a throw on the ground: the whole of it, by 0.05 s
        i0 = int(np.searchsorted(t, p[0]))
        j = slice(i0 - 10, i0 + 60)
        if n < 3 and ok[j].all() and (place[j] == 0).all() and np.ptp(me[j, 0]) < 3:
            n += 1
            for d in np.arange(0, 0.8, 0.05): pick.append((f"throw{n}", int(np.searchsorted(t, p[0] + d)), round(float(d), 2)))
    n = 0
    for p in c.pr["shift"]:
        i0 = int(np.searchsorted(t, p[0]))
        near = [q for q in c.pr["space"] if -0.9 < q[0] - p[0] < 0.7]
        if n < 4 and not near and ok[i0:i0 + 40].all():
            n += 1; pick.append((f"air{n}", int(np.searchsorted(t, p[0] + 0.33)), 0.33))
    for k in ("left", "right"):
        n = 0
        for p in c.pr[k]:
            if p[1] and p[1] - p[0] > 1.0 and n < 1:
                i = int(np.searchsorted(t, p[0] + 0.7))
                if (place[i - 20:i + 20] == 0).all() and ok[i]:
                    n += 1
                    for d in range(0, 48, 8): pick.append((f"walk_{k}", i + d, round(.7 + d / 60, 2)))
    n = 0
    for i in np.flatnonzero(np.array([str(c.PLACES[p]) in ("rope", "ladder", "climb") if p >= 0 else False for p in place])):
        if n < 4 and (not pick or i - pick[-1][1] > 400): n += 1; pick.append(("rope", int(i), 0))
    rows = []
    names = clip.names if hasattr(clip, "names") else None
    for tag, i, d in pick:
        nm = names[i] if names else f"{i:06d}.png"
        pic = fr.picture(clip.run if hasattr(clip, "run") else clip, nm)
        x, y = (int(round(v)) for v in feet(c, i))
        big = cv2.copyMakeBorder(pic, 200, 200, 200, 200, cv2.BORDER_CONSTANT)
        crop = big[y + 200 - T:y + 200 - T + H, x + 200 - L:x + 200 - L + W]
        f = f"{tag}_{i:06d}.png"
        cv2.imwrite(str(OUT / f), crop)
        rows.append(dict(tag=tag, i=i, dt=d, feet=[x, y], place=str(c.PLACES[place[i]]) if place[i] >= 0 else "?", file=f))
    (OUT / "crops.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    tiles = []
    for r in rows:
        im = cv2.imread(str(OUT / r["file"])); cv2.line(im, (90, 130), (110, 130), (0, 0, 255), 1)
        cv2.putText(im, f"{r['tag']} {r['dt']} {r['place']}", (2, 12), 0, .4, (0, 255, 255), 1); tiles.append(im)
    while len(tiles) % 8: tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(str(OUT.parent / "crops_sheet.png"), np.vstack([np.hstack(tiles[k:k + 8]) for k in range(0, len(tiles), 8)]))


main()
