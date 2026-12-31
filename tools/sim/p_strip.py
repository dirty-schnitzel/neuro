"""Measurement P: a strip of a few seconds of the card capture around a cast, wide enough for the star, the hit and the damage numbers.
Run: .venv python tools/sim/p_strip.py OUT.png CAST_INDEX STEP COUNT"""
import sys
sys.path[:0] = ["tools/brain", "tools/perc", "."]
import cv2, numpy as np
import frames as fr
from capload import Cap
CAP = "20261222_163004_card#0"; c = Cap(CAP); clip = fr.clip(CAP, card=True)
p = c.pr["space"][int(sys.argv[2])]; i0 = c.at(p[0]); print(i0, p, c.place[i0]); T = []
x, y = (int(v) for v in np.array(c.me[i0]) - np.array(c.cam[i0]))
for k in range(int(sys.argv[4])):
    i = i0 + 12 + k * int(sys.argv[3]); pic = fr.picture(clip.run, f"{i:06d}.png"); x0 = max(0, min(1366 - 660, x - 330)); t = pic[max(0, y - 170):max(0, y - 170) + 210, x0:x0 + 660].copy()
    cv2.putText(t, f"{i} +{c.T[i] - p[0]:.2f}", (4, 14), 0, .5, (0, 255, 255), 1); T.append(t)
cv2.imwrite(sys.argv[1], np.vstack([np.hstack(T[k:k + 2]) for k in range(0, len(T) - 1, 2)]))
