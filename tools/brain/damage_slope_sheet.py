"""PLAN-damage, the throw on slopes: THE BY-EYE SHEET of chosen casts (damage_slope.py's casts of a label). One row a
cast, three crops of the game window: at the key-down + 0.017 s (the band's moment) with the geometry drawn on it, at
+ 0.45 s (the star in flight), and when the target's number would be up (the flight line + 0.15 s).
Drawn on the first crop: the map's footholds (yellow), meowdb's band from our feet (green), the target's body box (red),
the other live mobs' boxes (orange), the line from our hand (feet - 28) to the target's body middle (cyan). The row's
caption: the source, t, the shot, our place, the outcome read by damage_slope.py, the target's d / v, the depth of
the hand line under our ground (pen_hm, + = under it) and the verdicts of the band and of the "lip" variant.

    python tools/brain/damage_slope_sheet.py --label NAME --name SHEET CAP@T [CAP@T ...]
        -> OUT/NAME/sheet_<SHEET>.png (refuses to overwrite)
"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "tools" / "perc"))
import damage_slope as D  # noqa: E402
import damage_slope_grade as G  # noqa: E402
import frames as FR  # noqa: E402
import star_lib as S  # noqa: E402

CW, CH = 560, 330


def frame_at(run, saved, t):
    ts = np.array([s[2] for s in saved])
    k = int(np.argmin(np.abs(ts - t)))
    return FR.read(run, saved[k][1]), saved[k][2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("cases", nargs="+")
    a = ap.parse_args()
    d = D.OUT / a.label
    out = d / f"sheet_{a.name}.png"
    if out.exists():
        sys.exit(f"{out} exists: not overwritten")
    import pickle
    rows = pickle.load(open(d / "casts.pkl", "rb"))
    cs, _ = G.prep(rows)
    lip = G.v_pen("pen_hm", -5, True)
    srcs, runs = {}, {}
    strips = []
    for spec in a.cases:
        cap, t = spec.rsplit("@", 1)
        t = float(t)
        c = min((c for c in cs if c["cap"] == cap), key=lambda c: abs(c["t"] - t))
        if abs(c["t"] - t) > 0.3:
            print("no judged cast near", spec)
            continue
        if cap not in srcs:
            srcs[cap] = D.CapSrc(cap) if "#" in cap else D.RunSrc(cap)
            run = FR.clip(cap, tool="damage_slope_sheet.py").run if "#" in cap else D.RUNS / cap
            sv = FR.clip(cap, tool="damage_slope_sheet.py").frames() if "#" in cap else FR.saved(run)
            runs[cap] = (run, sv)
        src, (run, sv) = srcs[cap], runs[cap]
        T = D.terrain(c["map"])
        g = c["tg"]
        x, y = c["us"]
        f = c["f"]
        mx, my = x + g["d_c"] * f, y + g["v"]
        pred = 0.455 + 0.00136 * abs(g["d_c"])
        panels = []
        for k, dt in enumerate((D.O, 0.45, pred + 0.15)):
            img, tf = frame_at(run, sv, c["t"] + dt)
            i = src.at(tf)
            cam = src.cam[i]
            if img is None or np.isnan(cam[0]):
                panels.append(np.zeros((CH, CW, 3), np.uint8))
                continue
            img = img.copy()
            if k == 0:
                def P(px, py):
                    return int(round(px - cam[0])), int(round(py - cam[1]))
                for x1, y1, x2, y2 in T.S:
                    cv2.line(img, P(x1, y1), P(x2, y2), (0, 220, 255), 1)
                xs = np.arange(65, c["R"] + 1, 5)
                top = [P(x + q * f, y - 28 - 12.25 - 0.25 * (q - 65)) for q in xs]
                bot = [P(x + q * f, y - 28 + 12.25 + 0.25 * (q - 65)) for q in xs]
                cv2.polylines(img, [np.array(top + bot[::-1], np.int32)], True, (0, 255, 0), 1)
                for q in c["mobs"]:
                    b = S.body(q["kind"])
                    qx, qy = x + q["d_c"] * f, y + q["v"]
                    col = (0, 0, 255) if q["id"] == c["target"] else (0, 140, 255)
                    cv2.rectangle(img, P(qx + b[0], qy + b[1]), P(qx + b[2], qy), col, 1)
                cv2.line(img, P(x, y - 28), P(mx, my + g["top"] / 2), (255, 255, 0), 1)
                cv2.circle(img, P(x, y), 3, (255, 255, 255), -1)
            cx, cy = (x + mx) / 2 - cam[0], (y + my) / 2 - cam[1] - 30
            x0 = int(np.clip(cx - CW / 2, 0, 1366 - CW))
            y0 = int(np.clip(cy - CH / 2, 0, 768 - CH))
            crop = img[y0:y0 + CH, x0:x0 + CW]
            cv2.putText(crop, f"+{tf - c['t']:.3f} s", (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            panels.append(crop)
        cap_txt = (f"{cap} t {c['t']:.2f}  {c['kind']} {c['place']}  OUTCOME {c['outcome'].upper()}  {c['cls']}  "
                   f"target {S.name(g['kind'])} d {g['d_c']:.0f} v {g['v']:+.0f}  pen_hm {g['pen_hm']:+.0f}  "
                   f"band {'R' if G.verdict(c, G.v_band()) else 'W'} lip(-5) {'R' if G.verdict(c, lip) else 'W'}")
        bar = np.full((24, CW * 3, 3), 40, np.uint8)
        cv2.putText(bar, cap_txt, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        strips.append(np.vstack([bar, np.hstack(panels)]))
        print("drew", spec, c["outcome"], c["cls"])
    cv2.imwrite(str(out), np.vstack(strips))
    print("->", out)


if __name__ == "__main__":
    main()
