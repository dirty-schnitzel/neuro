"""Measurement P: crops of a character standing still, for reading his look (p_wear.py): frames where nothing was pressed for 1 s and he is on the ground.
Run: .venv python tools/sim/p_who.py CAPTURE TAG"""
import json, sys
sys.path[:0] = ["tools/sim", "tools/brain", "tools/perc", "."]
import cv2, numpy as np
import frames as fr
from p_look import ROOT
from capload import Cap
cap, tag = sys.argv[1:3]; c = Cap(cap); clip = fr.clip(cap, card="card" in cap); O = ROOT.parent / "who"; O.mkdir(exist_ok=True)
downs = sorted(q for k in c.pr for p in c.pr[k] for q in p if q); T = []; last = -1e9; n = 0
for i in range(0, c.n, 7):
    t = c.T[i]; k = np.searchsorted(downs, t)
    if c.place[i] != 0 or not np.isfinite(c.me[i][0]) or t - last < 8 or (k and t - downs[k - 1] < 0.25) or np.ptp(c.me[max(0, i - 8):i + 1, 0]) > 0: continue
    x, y = (int(round(v)) for v in np.array(c.me[i]) - np.array(c.cam[i]))
    if not (120 < x < 1240 and 150 < y < 640): continue
    pic = fr.picture(clip.run, f"{i:06d}.png"); cr = pic[y - 130:y + 50, x - 100:x + 100]; f = f"{tag}_{i:06d}.png"; cv2.imwrite(str(O / f), cr); T.append(cr); last = t; n += 1
    if n == 24: break
while len(T) % 8: T.append(np.zeros_like(T[0]))
cv2.imwrite(str(O / f"_{tag}.png"), np.vstack([np.hstack(T[k:k + 8]) for k in range(0, len(T), 8)])); print(n)
