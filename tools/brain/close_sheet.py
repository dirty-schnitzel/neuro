"""PLAN-utility 2b-1: PICTURE SHEETS of casts on the real frames - each panel: the frame at the star's release and the
frame(s) where the outcome shows, cropped around us and the target, with the bodies' boxes (the kind's body_box at the
tracker's place; ours = x +- 15 px, 60 px tall), our feet's x (a white line), the star's line (a cyan tick, feet - 30),
the edge gap, the kind and the outcome class. No GPU (video decode only).

    python tools/brain/close_sheet.py check   [--per 8]   a sample of each outcome class (the by-eye check)
                                                          -> OUT/check_<class>.png
    python tools/brain/close_sheet.py cases T [T ...] --name NAME [--title TEXT]   the casts at these key-down times
                                                          -> OUT/NAME.png
Panels read OUT/casts.json (close_casts.py).
"""
import argparse
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_lib as L  # noqa: E402

CW, CH = 420, 300            # a crop
FONT = cv2.FONT_HERSHEY_SIMPLEX


def ctx():
    L.patch()
    import frames as rec
    from capload import Cap
    cp = Cap(L.CAP)
    clip = rec.clip(L.CAP, False, "brain/close_sheet.py")
    fr = clip.frames()
    return cp, clip, fr, L.registry()


def frame_at(clip, fr, t):
    ts = [f[2] for f in fr]
    i = int(np.clip(np.searchsorted(ts, t), 0, len(fr) - 1))
    return clip.read(fr[i][1]), fr[i][2]


def panel(cp, clip, fr, reg, r, t, label):
    img, tf = frame_at(clip, fr, t)
    i = cp.at(tf)
    cx, cy = cp.cam[i]
    us = r.get("us")
    tg = r.get("target")
    if us is not None:
        ax = us[0] - cx
        ay = us[1] - cy
    else:
        ax, ay = 683, 450
    if tg is not None:
        ax = (ax + (tg["x"] - cx)) / 2
    x0 = int(np.clip(ax - CW / 2, 0, 1366 - CW))
    y0 = int(np.clip(ay - CH * 0.62, 0, 700 - CH))
    im = img.copy()
    for m in cp.mobs[i]:
        if m[5] not in ("live", "hit", "tentative", "dying"):
            continue
        b = L.body(reg, m[1])
        p0 = (int(m[2] + b[0] - cx), int(m[3] + b[1] - cy))
        p1 = (int(m[2] + b[2] - cx), int(m[3] + b[3] - cy))
        col = (0, 0, 255) if tg is not None and m[0] == tg["id"] else (0, 200, 255)
        cv2.rectangle(im, p0, p1, col, 1)
    k = cp.at(tf)
    if not np.isnan(cp.me[k, 0]):
        ux, uy = int(cp.me[k, 0] - cx), int(cp.me[k, 1] - cy)
        cv2.rectangle(im, (ux - 15, uy - 60), (ux + 15, uy), (255, 255, 0), 1)
        cv2.line(im, (ux, uy - 75), (ux, uy + 5), (255, 255, 255), 1)
        f = r["f"]
        cv2.line(im, (ux, uy - 30), (ux + 22 * f, uy - 30), (255, 255, 0), 2)
    crop = im[y0:y0 + CH, x0:x0 + CW].copy()
    cv2.rectangle(crop, (0, 0), (CW, 34), (0, 0, 0), -1)
    cv2.putText(crop, label[0], (4, 14), FONT, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(crop, label[1] + f"  +{tf - r['t']:.2f}s", (4, 29), FONT, 0.42, (0, 255, 255), 1, cv2.LINE_AA)
    return crop


def labels(r):
    tg = r.get("target") or {}
    a = (f"{r['t']:.2f}s {r['kind']} f{'+' if r['f'] > 0 else '-'} h{r.get('height')} "
         f"mp{'Y' if r['mp_cast'] else 'n'} -> {r['outcome'].upper()}")
    b = (f"{tg.get('kind', '-')} gap {tg.get('gap')} cx {tg.get('cx')} ov {tg.get('overlap')} "
         f"top_up {tg.get('top_up')}")
    return a, b


def rows_panels(cp, clip, fr, reg, rows):
    out = []
    for r in rows:
        lab = labels(r)
        t1 = r["t"] + (r["lines"][0][1] + 0.08 if r.get("lines") else 0.55)
        tmid = r["t"] + 0.30
        out.append(np.hstack([panel(cp, clip, fr, reg, r, r["t"] + 0.125, lab),
                              panel(cp, clip, fr, reg, r, tmid, lab),
                              panel(cp, clip, fr, reg, r, t1, lab)]))
    return out


def strip(cp, clip, fr, reg, r, offs=(0.0, 0.125, 0.25, 0.35, 0.45, 0.55, 0.65, 0.8)):
    """One cast as a row of small crops (260 x 190 around us) at these offsets after the key-down."""
    global CW, CH
    keep = CW, CH
    CW, CH = 260, 190
    lab = labels(r)
    ps = []
    for o in offs:
        p = panel(cp, clip, fr, reg, r, r["t"] + o, (f"{r['t']:.2f} {r['kind']} {r['outcome']}", lab[1][:34]))
        ps.append(p)
    CW, CH = keep
    return np.hstack(ps)


def save(panels, path, title, cols=1):
    if not panels:
        return
    h = 30
    rows_ = [np.hstack(panels[i:i + cols] + [np.zeros_like(panels[0])] * (cols - len(panels[i:i + cols])))
             for i in range(0, len(panels), cols)]
    sheet = np.vstack(rows_)
    top = np.zeros((h, sheet.shape[1], 3), np.uint8)
    cv2.putText(top, title, (6, 21), FONT, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    sep = np.vstack([top, sheet])
    cv2.imwrite(str(path), sep)
    print(f"-> {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("check", "cases", "strips"))
    ap.add_argument("times", nargs="*", type=float)
    ap.add_argument("--per", type=int, default=8)
    ap.add_argument("--name", default="cases")
    ap.add_argument("--title", default="")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--cols", type=int, default=1)
    a = ap.parse_args()
    d = json.loads((L.OUT / "casts.json").read_text(encoding="utf-8"))["casts"]
    cp, clip, fr, reg = ctx()
    if a.what == "check":
        rnd = random.Random(a.seed)
        for cls in sorted({r["outcome"] for r in d}):
            rs = [r for r in d if r["outcome"] == cls]
            pick = sorted(rnd.sample(rs, min(a.per, len(rs))), key=lambda r: r["t"])
            save(rows_panels(cp, clip, fr, reg, pick), L.OUT / f"check_{cls}.png",
                 f"check: {cls} ({len(pick)} of {len(rs)}): release / +0.30 s / outcome frame", a.cols)
    elif a.what == "strips":
        rs = [min(d, key=lambda r: abs(r["t"] - t)) for t in a.times]
        save([strip(cp, clip, fr, reg, r) for r in rs], L.OUT / f"{a.name}.png",
             (a.title or a.name) + "  (key-down +0 / .125 / .25 / .35 / .45 / .55 / .65 / .8 s)")
    else:
        rs = [min(d, key=lambda r: abs(r["t"] - t)) for t in a.times]
        save(rows_panels(cp, clip, fr, reg, rs), L.OUT / f"{a.name}.png", a.title or a.name, a.cols)


if __name__ == "__main__":
    main()
