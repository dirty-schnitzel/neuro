"""Measurement P: a quick picture of some composed frames (x4). Run: .venv python tools/sim/p_try.py OUT.png IDS action:n ..."""
import sys
sys.path.insert(0, "tools/sim")
import cv2, numpy as np
from p_look import Look
lk = Look(sys.argv[2].split(",")); tiles = []
for a in sys.argv[3:]:
    act, n = a.split(":"); p = lk.frame(act, n)
    t = np.full((120, 160, 3), 150, np.uint8); x, y = 80 - p.feet[0], 90 - p.feet[1]; h, w = p.px.shape[:2]
    al = p.px[..., 3:] / 255; t[y:y + h, x:x + w] = (p.px[..., :3] * al + t[y:y + h, x:x + w] * (1 - al)).astype(np.uint8)
    t[90, 70:90] = (0, 0, 255); t = cv2.resize(t, None, fx=3, fy=3, interpolation=0); cv2.putText(t, a, (4, 14), 0, .5, (0, 0, 0), 1); tiles.append(t)
    print(a, p.px.shape, p.feet, p.delay, [(q[6], q[7]) for q in p.parts])
while len(tiles) % 5: tiles.append(np.zeros_like(tiles[0]))
cv2.imwrite(sys.argv[1], np.vstack([np.hstack(tiles[k:k + 5]) for k in range(0, len(tiles), 5)])); print(set(lk.missing))
