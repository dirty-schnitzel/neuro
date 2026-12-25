"""Measurement P: is the "Mini" damage number the client's normal digit picture made smaller? Fits every digit picture of BasicEff.img (all sets) at scales 0.40-1.10
to a card frame where a number stands (131 on a mob, 59 on us). Masked mean difference, best ones printed. Run: .venv python tools/sim/p_digits.py"""
import sys
sys.path[:0] = ["tools/perc", "tools/sim", "."]
import json
import cv2, numpy as np
import frames as fr
from p_look import ROOT
clip = fr.clip("20261222_163004_card#0", card=True); st = cv2.imread(str(ROOT.parent / "strip.png")); B = json.loads((ROOT / "Effect/BasicEff.json").read_text(encoding="utf-8"))
sets = [k for k in B if k[:4] in ("NoRe", "NoCr", "NoVi", "NoBl")]


def go(crop, digit, label):
    res = []
    for s in sets:
        a = cv2.imread(str(ROOT / B[s][digit]["$c"][2]), -1)
        for sc in np.arange(.4, 1.101, .02):
            w, h = max(1, round(a.shape[1] * sc)), max(1, round(a.shape[0] * sc))
            if h > crop.shape[0] or w > crop.shape[1]: continue
            for nm, it in (("nearest", 0), ("linear", 1), ("area", 3)):
                b = cv2.resize(a, (w, h), interpolation=it); m = (b[..., 3] > 200).astype(np.float32)
                r = cv2.matchTemplate(crop.astype(np.float32), b[..., :3].astype(np.float32), cv2.TM_SQDIFF, mask=cv2.merge([m] * 3)) / (3 * m.sum())
                y, x = np.unravel_index(r.argmin(), r.shape); res.append((round(float(r.min()) ** .5, 1), s, round(float(sc), 2), nm, (w, h), (int(x), int(y))))
    res.sort(key=lambda q: q[0]); print(label, *res[:6], sep="\n   ")


t = st[840 + 80:840 + 140, 285:350]                 # frame 3592
cv2.imwrite(str(ROOT.parent / "digits_crop.png"), cv2.resize(np.hstack([t, st[210 + 10:210 + 70, 290:355]]), None, fx=6, fy=6, interpolation=0))
go(t, "1", "131's 1"); go(t, "3", "131's 3")
u = st[210 + 10:210 + 60, 290:350]; go(u, "5", "59's 5"); go(u, "9", "59's 9")
