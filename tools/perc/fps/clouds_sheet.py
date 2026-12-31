"""bot-fps step 2's picture sheet: the frames where the fit's sightings differ at 60 and at 30 on the clouds capture,
each twice - with the clouds the 60 run followed and with the 30 run's (outlines of the cloud pictures at alpha 0.2,
coloured by picture, the opacity written at the top-left) - and the sighting only one run holds (a cross at its feet,
its numbers). Reads clouds_diff.py's JSON and the PNGs unpack.py wrote; draws, nothing else.

    python tools/perc/fps/clouds_sheet.py [--json F:/.../fps30/step2/clouds_diff.json] [--frames DIR] [--out PNG]
"""
import argparse
import json
import pickle
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
STEP2 = Path(r"F:\dev\maple-corpus\work\fps30\step2")
FPS = Path(r"F:\dev\maple-corpus\work\fps30")
CW, CH = 520, 330                                   # a panel's crop
COL = [(255, 128, 0), (0, 200, 255), (255, 0, 255), (0, 255, 0), (0, 128, 255), (255, 255, 0), (128, 0, 255)]


def cams(cap, name, want):
    d = FPS / cap / name
    m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    out = {}
    for k in range(m["chunks"]):
        for r in pickle.loads((d / f"rows_{k:03d}.pkl").read_bytes()):
            if r["n"] in want:
                out[r["n"]] = r["facts"]["scene_cam"]
    return out


def outline(k, cache={}):
    if k not in cache:
        im = cv2.imread(str(ROOT / "assets" / "scene" / "clouds" / f"{k}.png"), cv2.IMREAD_UNCHANGED)
        m = (im[..., 3] >= 51).astype(np.uint8)
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cache[k] = cs
    return cache[k]


def panel(img, C, clouds, sight, other, title, x0, y0):
    p = img.copy()
    for c in clouds:                                # (id, k, mx, my, vx, vy, o, seen, share, n)
        k, sx, sy = c[1], c[2] - C[0], c[3] - C[1]
        cv2.drawContours(p, [cc + np.array([sx, sy]) for cc in outline(k)], -1, COL[k % len(COL)], 2)
        cv2.putText(p, f"k{k} o{c[6]:.4f}{'' if c[7] else ' coast'}", (sx + 4, sy + 16), cv2.FONT_HERSHEY_SIMPLEX,
                    0.45, COL[k % len(COL)], 1, cv2.LINE_AA)
    for m, col in ((sight, (0, 0, 255)), (other, (0, 0, 255))):
        if m is None:
            continue
        fx, fy = m["feet"]
        cv2.drawMarker(p, (fx, fy), col, cv2.MARKER_CROSS, 24, 2)
        cv2.rectangle(p, (fx - 40, fy - 80), (fx + 40, fy), col, 1)
    crop = p[y0:y0 + CH, x0:x0 + CW]
    crop = cv2.copyMakeBorder(crop, 40, 0, 0, 0, cv2.BORDER_CONSTANT, value=(30, 30, 30))
    for i, s in enumerate(title.split("  | ")):
        cv2.putText(crop, s, (4, 15 + 18 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
    return crop


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=str(STEP2 / "clouds_diff.json"))
    ap.add_argument("--frames", default=str(STEP2 / "frames"))
    ap.add_argument("--out", default=str(STEP2 / "sheet.png"))
    ap.add_argument("--cap", default="20261123_163821_2#0")
    ap.add_argument("--only", default="5684,5690,7622,9302,9304,9306,10488,16102,16394")
    a = ap.parse_args()
    d = json.loads(Path(a.json).read_text(encoding="utf-8"))
    want = {int(v) for v in a.only.split(",")}
    rows = [r for r in d["fit_diff"] if r["n"] in want]
    C60, C30 = cams(a.cap, "r60", want), cams(a.cap, "r30", want)
    lines = []
    for r in rows:
        n = r["n"]
        img = cv2.imread(str(Path(a.frames) / f"{n:06d}.png"))
        img = cv2.copyMakeBorder(img, CH, CH, CW, CW, cv2.BORDER_CONSTANT)    # crops near the edge stay whole
        sa = (r["only_r60"] or [None])[0]
        sb = (r["only_r30"] or [None])[0]
        m = sa or sb
        fx, fy = m["feet"]
        x0, y0 = fx + CW - CW // 2, fy + CH - CH // 2 - 40
        C = tuple(v - o for v, o in zip(C60[n], (CW, CH)))
        C3 = tuple(v - o for v, o in zip(C30[n], (CW, CH)))
        who = "60" if sa else "30"
        txt = (f"{m['type']} {m['pose']} seen {m['seen']} covered {m['covered']} cloud {m['cloud']} votes {m['votes']}"
               f" op {m['opacity']}")
        sh = lambda s: dict(s, feet=[s["feet"][0] + CW, s["feet"][1] + CH]) if s else None
        p60 = panel(img, C, r["clouds_r60"], sh(sa), None,
                    f"frame {n} t {r['t']:.2f}  AT 60: {len(r['clouds_r60'])} clouds" +
                    (f"  | sighting ONLY here: {txt}" if sa else ""), x0, y0)
        p30 = panel(img, C3, r["clouds_r30"], sh(sb), None,
                    f"AT 30: {len(r['clouds_r30'])} clouds" + (f"  | sighting ONLY here: {txt}" if sb else ""), x0, y0)
        lines.append(np.hstack([p60, np.full((p60.shape[0], 6, 3), 255, np.uint8), p30]))
        print(f"{n}: only at {who}: {txt}")
    sheet = np.vstack([np.vstack([ln, np.full((6, ln.shape[1], 3), 255, np.uint8)]) for ln in lines])
    cv2.imwrite(a.out, sheet)
    print(a.out, sheet.shape)


if __name__ == "__main__":
    main()
