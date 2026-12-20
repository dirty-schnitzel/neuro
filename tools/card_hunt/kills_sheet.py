"""A picture sheet of chosen not-ours blows on 20261219_002407_card (PLAN-card-hunt's measurement, 2026-12-20). CPU only.

    python tools/card_hunt/kills_sheet.py [--tag L0633]

For each case (OUT/<tag>/cases.json, picked below by time): the card's frame at the witness (the recording's video, the
card's colours undone on the CPU) cropped 480 x 300 around the mob's track (red circle; map place - the camera of the kept
replay), our place (green cross), and a caption: time, witness, judge, group. -> OUT/<tag>/sheet.png
"""
import argparse
import json
import pickle
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(ROOT / "tools" / "perc" / "track"))
sys.path.insert(0, str(ROOT))
import frames as rec  # noqa: E402
import oldpickle  # noqa: E402
from neuro.card.space import Card  # noqa: E402

RUN = Path(r"F:\dev\maple-corpus\card\20261219_002407_card")
KD = Path(r"F:\dev\maple-corpus\work\card-perception\replay\step4\20261219_002407_card")
OUT = Path(r"F:\dev\maple-corpus\work\card-hunt-plan\kills")
CAP = RUN.name
PICK = [(313.662, 89), (432.8248, 147), (464.8921, 180), (89.4386, 28), (162.2796, 33), (373.262, 123),
        (184.7784, 47), (411.3581, 140), (585.8908, 177), (77.3367, 2), (194.4132, 62), (560.6232, 198)]


def main(tag):
    d = json.loads((OUT / tag / "cases.json").read_text(encoding="utf-8"))
    fr = oldpickle.loads((OUT / tag / f"{CAP}_frames.pkl").read_bytes())
    F = {f[0]: f for f in fr["frames"]}
    rows = {}
    for p in sorted(KD.glob("rows_*.pkl")):
        for r in pickle.loads(p.read_bytes()):
            rows[r["n"]] = r["C"]
    v = rec.video(RUN)
    idx = {n: i for i, n in enumerate(v.n)}
    wx = json.loads((RUN / "window.jsonl").read_text(encoding="utf-8").splitlines()[0])["x"]
    card = Card(wx, "cpu")
    tiles = []
    for t, mid in PICK:
        c = next(c for c in d["cases"] if abs(c["t"] - t) < 1e-3 and c["id"] == mid)
        n = c["n"]
        f = F[n]
        m = next((m for m in f[7] if m[0] == mid), None)
        C = rows.get(n)
        img = card.to_bgr(v.frame(idx[n]))
        H, W = img.shape[:2]
        cx, cy = W // 2, H // 2
        if m is not None and C is not None:
            cx, cy = int(m[4] - C[0]), int(m[5] - C[1])
            cv2.circle(img, (cx, cy - 20), 34, (0, 0, 255), 2)
        if f[5] is not None and C is not None:
            ux, uy = int(f[5][0] - C[0]), int(f[5][1] - C[1])
            cv2.drawMarker(img, (ux, uy), (0, 255, 0), cv2.MARKER_CROSS, 20, 2)
        x0 = max(0, min(W - 480, cx - 240))
        y0 = max(0, min(H - 300, cy - 180))
        tile = img[y0:y0 + 300, x0:x0 + 480].copy()
        cap = np.zeros((40, 480, 3), np.uint8)
        cv2.putText(cap, f"t {t:.2f} n {n} id {mid} kind {c['kind']} {'+'.join(c['how'])} -> {c['by']}"
                         f"{' KILL' if c['kill'] else ''}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        cv2.putText(cap, c["group"][:62], (4, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1)
        tiles.append(np.vstack([cap, tile]))
    rows_img = [np.hstack(tiles[i:i + 3]) for i in range(0, len(tiles), 3)]
    out = OUT / tag / "sheet.png"
    cv2.imwrite(str(out), np.vstack(rows_img))
    print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="L0633")
    main(ap.parse_args().tag)
