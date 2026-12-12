"""The picture sheet of offer_refusals.py's not-offered backward casts: one panel a case, the REAL frame at the cast
(offer_frames.py) with the replay's numbers drawn on it in map px -> screen px by the camera at the cast:
    blue line      x_cast at the decision (where the brain expected the cast to find us)
    grey arrow     the backward hop: x_cast -> x_back (where the hop puts us by the cast)
    black line     the floor's end behind us (the end `_room` measures; none on a rope)
    orange ring    the user's target at the decision;  red ring: at the cast
    green line     the box's far end on the side shot (x_back + side x (R + the target's half))
    yellow arrow   the side shot

    python tools/brain/offer_sheet.py   -> F:/dev/maple-corpus/work/utility-plan/step2a/offer/offer_sheet.png
"""
import json
from pathlib import Path

import cv2
import numpy as np

W = Path("F:/dev/maple-corpus/work/utility-plan/step2a/offer")
rows = [r for r in json.loads((W / "offer_cases.json").read_text(encoding="utf-8")) if not r["offered"]]
frames = json.loads((W / "frames.json").read_text(encoding="utf-8"))
SKIP = {("JJ2:3", 775.775), ("JJ2:3", 777.808)}        # 12 panels: two of the eight alike JJ2:3 casts left out
rows = [r for r in rows if (r["spec"], r["t"]) not in SKIP]
FIRST = {"M3": "(a) floor behind: room {room} < {need} px",
         "rope": "(d) on a rope at the decision (no options)",
         "nobox": "(b) box empty: no tracked mob in reach"}
CW, CH, SC = 760, 380, 0.62                     # the crop around us, and its scale on the sheet
PW, PH = int(CW * SC), int(CH * SC) + 58
cols = 3
sheet = np.full((PH * ((len(rows) + cols - 1) // cols) + 74, PW * cols, 3), 255, np.uint8)
legend = ["Backward jump-shots the brain did not offer (fitted stretches). The real frame at the user's cast; lines in map px "
          "from the replay at the DECISION (0.3 s before the jump key):",
          "blue = x_cast, grey arrow = the hop to x_back, black = floor end behind, orange ring = target at decision, "
          "red ring = target at cast, green = box far end, yellow = side shot"]
for k, s in enumerate(legend):
    cv2.putText(sheet, s, (8, 22 + 22 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.47, (0, 0, 0), 1, cv2.LINE_AA)


def first_of(r):
    d = r["dec"]
    f = d["fails"]
    if f and f[0].startswith("(d) no options"):
        return "(d) on a rope at the decision"
    if any(x.startswith("(a)") for x in f) and not any(x.startswith("(b") for x in f):
        return f"(a) floor behind: room {d['room_behind']:.0f} < {d['room_need']:.0f} px"
    tf = d.get("target_fails") or []
    if any(x.startswith("(b) height") for x in tf):
        return "(b) height: " + next(x for x in tf if x.startswith("(b) height"))[12:]
    if not d["target"]["present"]:
        return "(b) box empty: the user's mob is not in the state"
    return "; ".join(f)


for n, r in enumerate(rows):
    fr = frames[f"{r['spec']}@{r['t']}"]
    img = cv2.imread(str(W / "frames" / fr["cap"].replace("#", "_") / f"{fr['cast']:06d}.png"))
    cx, cy = fr["cam_cast"]
    d, c = r["dec"], r["cast"]
    side = r["f"]
    sx = lambda x: int(round(x - cx))           # noqa: E731
    sy = lambda y: int(round(y - cy))           # noqa: E731
    fy = sy(d["floor_y"])
    ov = img.copy()
    xc, xb = sx(d["x_cast"]), sx(d["x_back"])
    cv2.line(ov, (xc, fy - 120), (xc, fy + 10), (255, 90, 0), 3)
    cv2.arrowedLine(ov, (xc, fy - 100), (xb, fy - 100), (140, 140, 140), 3, tipLength=0.3)
    end = d["floor_hi"] if -side > 0 else d["floor_lo"]
    if end is not None:
        cv2.line(ov, (sx(end), fy - 60), (sx(end), fy + 30), (0, 0, 0), 4)
    tg = d.get("target") or {}
    half = tg.get("half") or 27.0
    far = d["box"][1] + half
    cv2.line(ov, (sx(d["x_back"] + side * far), fy - 140), (sx(d["x_back"] + side * far), fy + 20), (0, 170, 0), 3)
    cv2.arrowedLine(ov, (xb, fy - 130), (xb + side * 70, fy - 130), (0, 220, 255), 3, tipLength=0.3)
    if tg.get("present"):
        cv2.circle(ov, (sx(tg["x"]), sy(tg["y"]) - 25), 30, (0, 140, 255), 3)
    tc = (c or {}).get("target") or {}
    if tc.get("present"):
        cv2.circle(ov, (sx(tc["x"]), sy(tc["y"]) - 25), 22, (0, 0, 230), 3)
    img = cv2.addWeighted(ov, 0.85, img, 0.15, 0)
    x0 = min(max(0, (xc + xb) // 2 - CW // 2 + side * 120), img.shape[1] - CW)
    top = min([fy - 150] + [sy(z["y"]) - 70 for z in (tg, tc) if z.get("present")])
    y0 = min(max(0, min(fy - CH + 120, top)), img.shape[0] - CH)
    crop = cv2.resize(img[y0:y0 + CH, x0:x0 + CW], (PW, int(CH * SC)), interpolation=cv2.INTER_AREA)
    ox, oy = (n % cols) * PW, 74 + (n // cols) * PH
    sheet[oy:oy + crop.shape[0], ox:ox + PW] = crop
    t1 = f"{r['spec']} t {r['t']:.2f}  shot {'right' if side > 0 else 'left'}  {first_of(r)}"
    if tg.get("present"):
        t2 = (f"target dec: dx_cast {tg['dx_cast']:+.0f} dx_back {tg['dx_back']:+.0f} dy {tg['dy']:+.0f} half {half:.0f}"
              + (f" | cast: dx {tc['dx_x']:+.0f} dy {tc['dy']:+.0f}" if tc.get("present") else ""))
    else:
        t2 = "the tracker holds no mob the user shot at (frame: an untracked mob?)" if r["spec"].startswith("JJ2") \
            else "no mob on that side, in the state or the frame"
    cv2.putText(sheet, t1, (ox + 6, oy + crop.shape[0] + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.43, (0, 0, 160), 1, cv2.LINE_AA)
    cv2.putText(sheet, t2, (ox + 6, oy + crop.shape[0] + 42), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (40, 40, 40), 1, cv2.LINE_AA)
    cv2.rectangle(sheet, (ox, oy), (ox + PW - 1, oy + PH - 1), (180, 180, 180), 1)
cv2.imwrite(str(W / "offer_sheet.png"), sheet)
print(W / "offer_sheet.png", len(rows), sheet.shape)
