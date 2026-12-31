"""Real card frames with what the prototype found drawn on them, to look at: OUT = work/card-perception/sheet_real.png.

    python tools/perc/card/sheet_real.py"""
import json
import pickle
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(r"F:\dev\maple-corpus\work\card-perception")
MCW = Path(__file__).resolve().parents[3] / "assets" / "mcw" / "mobs"
PICK = [("card_farm2_a_v2", "farm2", 8394), ("card_farm2_b_v2", "farm2", 17834), ("card_walk3_1070_v2", "walk3", 6886),
        ("card_walk3_2010_v2", "walk3", 27812), ("card_walk3_4090_v2", "walk3", 38540), ("card_walk3_1080_v2", "walk3", 14104)]
fr = [(x["kept"] + "_v2", x["file"], x["n"]) for x in json.loads((ROOT / "labels" / "frames.json").read_text(encoding="utf-8"))]
out = []
for kept, f, n in PICK:
    n = min((m for k, g, m in fr if k == kept), key=lambda m: abs(m - n))
    im = cv2.imread(str(ROOT / "labels" / f"{f}_{n}.png"))
    r = next(r for p in (ROOT / "replay" / kept / f).glob("rows_*.pkl") for r in pickle.loads(p.read_bytes()) if r["n"] == n)
    for m in r["facts"]["fit"]:
        d = json.loads((MCW / str(m["type"]) / "mob.json").read_text(encoding="utf-8"))
        a, i = m["pose"].rsplit("_", 1)
        pic = cv2.imread(str(MCW / str(m["type"]) / d["frames"][a][int(i)]["file"]), -1)
        h, w = pic.shape[:2] if pic is not None and pic.shape[0] > 1 else (40, 50)
        ox, oy = d["frames"][a][int(i)].get("origin") or (w // 2, h)
        x, y = m["feet"][0] - (ox if m["facing"] == "left" else w - ox), m["feet"][1] - oy
        cv2.rectangle(im, (x, y), (x + w, y + h), (0, 255, 255), 2)
        cv2.putText(im, f"{d.get('name')} {100 * m['seen']:.0f}%", (x - 6, y - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3)
        cv2.putText(im, f"{d.get('name')} {100 * m['seen']:.0f}%", (x - 6, y - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    if r["facts"]["tag"]:
        x, y, w, h = map(int, r["facts"]["tag"][:4])
        cv2.rectangle(im, (x, y), (x + w, y + h), (0, 255, 0), 2)
    for d in r["facts"]["drops"] or []:
        x, y, w, h = map(int, d["box"])
        cv2.rectangle(im, (x, y), (x + w, y + h), (255, 120, 0), 2)
    out.append(im)
cv2.imwrite(str(ROOT / "sheet_real.png"), np.vstack([np.hstack(out[i:i + 2]) for i in (0, 2, 4)]))
