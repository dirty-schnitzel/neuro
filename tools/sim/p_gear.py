"""Measurement P: which overall / shoes / glove / skin a character on the screen wears, found by comparing the item's own pictures with crops of the game whose pose
and place are known (alert:0, both facings; p_match.py). Visible pixels only (what a part above covers is left out); mean absolute difference 0-255 over B, G, R.
Needs `p_export.ps1 -What slot -Ids Longcoat|Shoes|Glove|Skin -Top alert`. Run: .venv python tools/sim/p_gear.py Longcoat BASE_IDS [alert|ladder]"""
import glob
import json
import sys
import xml.etree.ElementTree as E
from pathlib import Path
sys.path.insert(0, "tools/sim")
import cv2
import numpy as np
from p_look import ROOT, Img, Look, codes

OUT = ROOT.parent
CROPS = {"alert": [("throw1_060811.png", False), ("throw2_095797.png", True)], "ladder": [("rope_001356.png", False), ("rope_001882.png", False)]}
ACT = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] == "ladder" else "alert"


def names():
    r = E.parse(r"C:\Users\Yoav\dev\cw-data\export\String\Eqp.img.xml").getroot()
    return {int(i.get("name")): n.get("value") for t in r for s in t for i in s for n in i if n.get("name") == "name"}


def score(lk, item, crops):
    """MAD over the visible pixels of `item` in alert:0."""
    p = lk.frame(ACT, 0); h, w = p.px.shape[:2]; own = np.zeros((h, w), bool)
    x0, y0 = min(q[1] for q in p.parts), min(q[2] for q in p.parts)
    for _, x, y, pw, ph, f, i, name in p.parts:
        m = lk.picture(f)[..., 3] > 200; s = own[y - y0:y - y0 + ph, x - x0:x - x0 + pw]; s[m] = i == item
    if own.sum() < 8: return 999, 0
    d = []
    for c, right in crops:
        q, o = (p.flip(), own[:, ::-1]) if right else (p, own)
        t = c[129 - q.feet[1]:129 - q.feet[1] + h, 99 - q.feet[0]:99 - q.feet[0] + w].astype(float)
        d.append(np.abs(t[o] - q.px[..., :3][o]).mean())
    return float(np.mean(d)), int(own.sum())


if __name__ == "__main__":
    slot, base = sys.argv[1], sys.argv[2].split(","); nm = names(); crops = [(cv2.imread(str(OUT / "crops" / f)), r) for f, r in CROPS[ACT]]
    base = [i for i in base if f"/{slot}/" not in f"/{__import__('p_look').where(i)}/"]; rows = []; lk0 = Look(base)
    for f in sorted(glob.glob(str(ROOT / f"Slot/{slot}/{ACT}/*.json"))):
        iid = Path(f).stem; lk = Look(base); lk.png = lk0.png; im = Img(f"Slot/{slot}/{ACT}/{iid}"); im.t = {ACT: im.t, "info": {}}
        lk.img[iid] = im; lk.ids.append(iid)
        try: s, n = score(lk, iid, crops)
        except Exception: continue
        rows.append((round(s, 1), n, iid, nm.get(int(iid))))
    rows.sort(key=lambda r: r[0]); print(len(rows)); print(*rows[:8], sep="\n")
    lk = Look(base); print("the parts whose pictures are known:", {i: (round(s, 1), n) for i in base for s, n in [score(lk, i, crops)] if n})
    (OUT / f"gear_{slot}.json").write_text(json.dumps(rows), encoding="utf-8")
