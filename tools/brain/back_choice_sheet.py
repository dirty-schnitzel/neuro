"""PLAN-utility step 2a f: a picture sheet of the open loop's backward choices on the graded stretches (the code of f,
before the user's word on the box): one panel a choice, drawn from what the brain had at the user's decision moment -
where the cast would find us standing (x_cast, 0), where the backward hop has carried us by the cast (x_back), the
target's body, the throw's direction. Numbers from `back_choices.json` (written by the run that found them).

    python tools/brain/back_choice_sheet.py   -> F:/dev/maple-corpus/work/utility-plan/step2a/back_choices_sheet.png
"""
import json
from pathlib import Path

import cv2
import numpy as np

W = Path("F:/dev/maple-corpus/work/utility-plan/step2a")
rows = json.loads((W / "back_choices.json").read_text(encoding="utf-8"))
PW, PH, S = 420, 200, 0.9                       # a panel; px of the map -> px of the sheet
cols = 4
sheet = np.full((PH * ((len(rows) + cols - 1) // cols) + 40, PW * cols, 3), 255, np.uint8)
cv2.putText(sheet, "the open loop's backward jump-shot choices (graded stretches): blue = us standing (x_cast), "
            "grey arrow = the hop by the cast, red = the target's body, green arrow = the throw", (8, 26),
            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
for n, r in enumerate(rows):
    ox, oy = (n % cols) * PW, 40 + (n // cols) * PH
    cx, gy = ox + PW // 2, oy + 160                 # x_cast and the floor's line
    cv2.rectangle(sheet, (ox + 2, oy + 2), (ox + PW - 2, oy + PH - 2), (200, 200, 200), 1)
    cv2.line(sheet, (ox + 10, gy), (ox + PW - 10, gy), (120, 120, 120), 1)
    side, dxc, dxb, half, dy = r["side"], r["dx_cast"], r["dx_back"], r["half"], r["dy"]
    xb = cx + int((dxc - dxb) * side * S)           # x_back - x_cast, in the sheet's x (+ = right)
    cv2.rectangle(sheet, (cx - 6, gy - 30), (cx + 6, gy), (200, 80, 0), -1)
    cv2.arrowedLine(sheet, (cx, gy - 36), (xb, gy - 36), (140, 140, 140), 2, tipLength=0.3)
    mx = cx + int(dxc * side * S)                    # the target's centre (dx_cast is along `side`)
    mx = min(max(mx, ox + 12 + int(half * S)), ox + PW - 12 - int(half * S))
    my = gy + int(dy * 0.6)        # (up: 0.6 of a px)
    cv2.rectangle(sheet, (mx - int(half * S), my - 22), (mx + int(half * S), my), (40, 40, 220), 2)
    cv2.arrowedLine(sheet, (xb, gy - 52), (xb + side * 60, gy - 52), (0, 160, 0), 2, tipLength=0.3)
    cv2.putText(sheet, f"{r['spec']} t {r['t']:.1f}  user: {r['user']}", (ox + 8, oy + 18), cv2.FONT_HERSHEY_SIMPLEX,
                0.42, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.putText(sheet, f"target {dxc:+.0f} px from us along the throw, {dy:+.0f} px from the floor", (ox + 8, oy + 36),
                cv2.FONT_HERSHEY_SIMPLEX, 0.38, (60, 60, 60), 1, cv2.LINE_AA)
    cv2.putText(sheet, r["why"], (ox + 8, oy + PH - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.4,
                (0, 0, 200) if r["why"].startswith("BEHIND") else (0, 100, 0), 1, cv2.LINE_AA)
cv2.imwrite(str(W / "back_choices_sheet.png"), sheet)
print(W / "back_choices_sheet.png", len(rows))
