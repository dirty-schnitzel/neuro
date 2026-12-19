"""PLAN-damage's measurement: BY-EYE SHEETS for damage_spacing*.py's classes. Reads the recordings' frames (the bank's
lossless video, the bot runs' own video) and the rows; writes PNG files under OUT/<tag>/sheets/ (never over one).

    python tools/brain/damage_spacing_sheet.py CASES.json NAME [--tag v1] [--frames 5]

CASES.json: [{"spec": "REF:6", "t0": 3227.5, "t1": 3229.6, "mob": 2254, "label": "...", "times": [t, ...]}]. Each
case is one row: `--frames` crops (360 x 240 px around our feet) at `times` (else evenly over t0..t1), and beside
them a STRIP of x against time over t0..t1 (left -> right = time; up = map x, +-200 px around us): our x white
(grey in the air), the case's mob's centre red with its body box as a dark red band, other near mobs dim, the casts
yellow ticks (letter: m moving jump, p in place, g ground, h held, b back, c turn in chord, s start), the jump
key-downs cyan, the walk presses as bars at the bottom (green left, blue right), hits on us magenta.
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "tools" / "perc"))
import frames as fr  # noqa: E402
import damage_spacing_lib as L  # noqa: E402

CW, CH = 360, 240
SW = 520
LET = {"moving jump": "m", "jump in place": "p", "ground": "g", "held": "h", "back": "b", "turn in chord": "c",
       "start": "s", "in a flight": "f", "rope": "r"}
_clips, _cams = {}, {}


def clip_of(s):
    key = s.spec.partition(":")[0]
    if key not in _clips:
        _clips[key] = fr.clip(str(s.dir) if s.bot else s.cp.cap)
    return _clips[key]


def cam_of(s):
    """Per frame index: (cam x, cam y) so that screen = map - cam."""
    if s.spec in _cams:
        return _cams[s.spec]
    if s.bot:
        cams = []
        with open(s.dir / "ticks.jsonl", encoding="utf-8") as f:
            for line in f:
                o = json.loads(line)["obs"]
                mm, me = o.get("me_map"), o.get("me")
                cams.append((mm[0] - me[0], mm[1] - me[1]) if mm and me else (np.nan, np.nan))
        cam = np.array(cams, float)
        ok = ~np.isnan(cam[:, 0])
        idx = np.arange(len(cam))
        for k in (0, 1):
            cam[:, k] = np.interp(idx, idx[ok], cam[ok, k])
    else:
        cam = s.cp.cam
    _cams[s.spec] = cam
    return cam


def crop(s, t, mob):
    c = clip_of(s)
    fl = c.frames(t - 0.04, t + 0.04)
    if not fl:
        return np.zeros((CH, CW, 3), np.uint8)
    n, name, tt = min(fl, key=lambda r: abs(r[2] - t))
    im = c.read(name)
    i = s.at(tt)
    cam = cam_of(s)[i]
    x = L.seen_x(s, i)
    y = s.me[i, 1] if not np.isnan(s.me[i, 1]) else np.nanmedian(s.me[max(0, i - 30):i + 30, 1])
    if im is None or x is None or np.isnan(cam[0]):
        return np.zeros((CH, CW, 3), np.uint8)
    sx, sy = int(x - cam[0]), int(y - cam[1])
    pad = cv2.copyMakeBorder(im, CH, CH, CW, CW, cv2.BORDER_CONSTANT)
    x0, y0 = sx + CW - CW // 2, sy + CH - int(CH * 0.7)
    out = pad[y0:y0 + CH, x0:x0 + CW].copy()
    cv2.drawMarker(out, (CW // 2, int(CH * 0.7)), (255, 255, 255), cv2.MARKER_TRIANGLE_UP, 8, 1)
    p = s.mob_at(mob, tt, 0.3) if mob is not None else None
    if p is not None:
        mx = int(p[0] - cam[0]) - sx + CW // 2
        my = int(p[1] - cam[1]) - sy + int(CH * 0.7)
        cv2.drawMarker(out, (mx, my + 6), (0, 0, 255), cv2.MARKER_TRIANGLE_UP, 8, 1)
    cv2.putText(out, f"{tt:.2f}", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 0), 1)
    return out


def strip(s, t0, t1, mob):
    im = np.zeros((CH, SW, 3), np.uint8)
    i0, i1 = s.at(t0), s.at(t1)
    xs = [L.seen_x(s, i) for i in range(i0, i1 + 1)]
    xs_ok = [x for x in xs if x is not None]
    if not xs_ok:
        return im
    xc = float(np.median(xs_ok))
    H = CH - 30

    def px(t, x):
        return int((t - t0) / (t1 - t0) * (SW - 1)), int(H / 2 - (x - xc) * H / 400.0)
    for i in range(i0, i1 + 1, 2):
        t = float(s.T[i])
        for m in s.mobs[i]:
            if m[5] not in L.LIVE:
                continue
            if m[0] == mob:
                lt, _, rb = s.box_of(m[1])
                a, b = px(t, m[2] + lt), px(t, m[2] + rb)
                cv2.line(im, a, b, (0, 0, 110), 2)
                cv2.circle(im, px(t, m[2]), 1, (0, 0, 255), -1)
            else:
                cv2.circle(im, px(t, m[2]), 1, (90, 90, 90), -1)
        x = xs[i - i0]
        if x is not None:
            cv2.circle(im, px(t, x), 1, (255, 255, 255) if s.place[i] == "stand" else (130, 130, 130), -1)
    for c in s.casts:
        if t0 <= c["t"] <= t1:
            a = px(c["t"], xc)[0]
            cv2.line(im, (a, 0), (a, 12), (0, 255, 255), 1)
            cv2.putText(im, LET.get(c["kind"], "?") + ("<" if c["f"] < 0 else ">"), (a + 1, 11),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
    for j in s.jumps:
        if t0 <= j <= t1:
            a = px(j, xc)[0]
            cv2.line(im, (a, 14), (a, 22), (255, 255, 0), 1)
    for d, u, k in L.walk_presses_in(s, t0 - 5, t1):
        u = u if u is not None else t1
        if u < t0:
            continue
        a, b = px(max(d, t0), xc)[0], px(min(u, t1), xc)[0]
        yy = CH - 20 if k < 0 else CH - 10
        cv2.line(im, (a, yy), (b, yy), (0, 200, 0) if k < 0 else (255, 120, 0), 4)
    for h in s.hits():
        if t0 <= h <= t1:
            a = px(h, xc)[0]
            cv2.line(im, (a, 0), (a, H), (255, 0, 255), 1)
    cv2.putText(im, f"{t0:.2f}-{t1:.2f}  x {xc:.0f}+-200", (4, CH - 24), cv2.FONT_HERSHEY_SIMPLEX, 0.35,
                (200, 200, 200), 1)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases")
    ap.add_argument("name")
    ap.add_argument("--tag", default="v1")
    ap.add_argument("--frames", type=int, default=5)
    ap.add_argument("--per", type=int, default=10, help="cases a PNG")
    a = ap.parse_args()
    cases = json.loads(Path(a.cases).read_text(encoding="utf-8"))
    od = L.OUT / a.tag / "sheets"
    od.mkdir(parents=True, exist_ok=True)
    for p0 in range(0, len(cases), a.per):
        out = od / f"{a.name}_{p0 // a.per + 1}.png"
        if out.exists():
            raise SystemExit(f"{out} exists")
        rows = []
        for k, cs in enumerate(cases[p0:p0 + a.per]):
            s = L.src(cs["spec"])
            ts = cs.get("times") or list(np.linspace(cs["t0"], cs["t1"], a.frames))
            row = [crop(s, t, cs.get("mob")) for t in ts[:a.frames]]
            row += [np.zeros((CH, CW, 3), np.uint8)] * (a.frames - len(row))
            row.append(strip(s, cs["t0"], cs["t1"], cs.get("mob")))
            r = np.hstack(row)
            cv2.putText(r, f"#{p0 + k + 1} {cs['spec']} {cs.get('label', '')}", (4, CH - 6),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            rows.append(r)
        cv2.imwrite(str(out), np.vstack(rows))
        print("->", out)


if __name__ == "__main__":
    main()
