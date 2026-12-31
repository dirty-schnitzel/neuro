"""PLAN-utility 2b-0 (7): PICTURE SHEETS of the casts the two shapes judge DIFFERENTLY (star_cases.py's
disagree_<O>.json) and the named cases, grouped by the kind of disagreement. No GPU (video / JPEG decode only).

    python tools/brain/star_sheet.py [O]     -> OUT/sheet_<group>.png, one sheet a group

Each panel: the game frame nearest the star's release (the key-down + 0.125 s), cropped around us and the mob;
  ORANGE = shape A (situation.py's box: the region where the mob's CENTRE x and FEET y must be - 0..R+half in front,
           75 px above to 110 px below OUR FEET AT THE RELEASE; the near end at our x), our feet then (orange dot);
  GREEN  = meowdb's band (65 px ahead, centre line 28 px up, half height 12.25 + x / 4, to R) from OUR FEET AT THE
           KEY-DOWN + O (green dot) - the mob's BODY must overlap it;
  RED    = the mob's body box (registry stand box) at the release (the hit mob, or an over's target);
  YELLOW = the other seen live mobs' body boxes. Text: source, time, kind, outcome, each shape's verdict.
Frames: the recording = the bank's lossless video; utility_step2b1 = its lossless video; utility_step2 / 2b / 2a =
  the kept JPEG every third tick (the nearest kept frame: its time offset is printed); 20261213_013450_1 has none.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "perc"))
import star_eval as E  # noqa: E402
import star_lib as S  # noqa: E402

CW, CH = 560, 330
FONT = cv2.FONT_HERSHEY_SIMPLEX
PER = 8
NAMED = [("utility_step2b", 191.089, "lip 1"), ("utility_step2b", 191.902, "lip 2"), ("utility_step2b", 192.923, "lip 3"),
         ("utility_step2b", 193.673, "lip 4"), ("utility_step2b", 52.17, "2b 52.17 held")]


class RecSrc:
    def __init__(self):
        import close_sheet as CS
        self.cp, self.clip, self.fr, _ = CS.ctx()
        self.ts = [f[2] for f in self.fr]

    def at(self, t):
        i = int(np.clip(np.searchsorted(self.ts, t), 0, len(self.fr) - 1))
        img = self.clip.read(self.fr[i][1])
        k = self.cp.at(self.fr[i][2])
        return img, self.cp.cam[k], self.fr[i][2], [m for m in self.cp.mobs[k] if m[5] in S.LIVE]


class BotSrc:
    def __init__(self, name):
        import close_bot as CB
        import frames as FR
        self.FR = FR
        self.run = S.RUNS / name
        self.tk = CB.Ticks(self.run)

    def at(self, t):
        tk = self.tk
        i = tk.at(t)
        ks = [j for j in range(max(0, i - 4), min(tk.n, i + 5)) if tk.frame[j]]
        if not ks:
            return None, None, None, None
        k = min(ks, key=lambda j: abs(tk.T[j] - t))
        img = self.FR.read(self.run, tk.frame[k])
        return img, tk.cam[k], tk.T[k], [(m[0], m[1], m[2], m[3], None, m[4]) for m in tk.mobs[k] if m[4] in S.LIVE]


def band_poly(x, y, f, R, p):
    pts_top, pts_bot = [], []
    E_ = R + p["end"]
    for xx in np.linspace(p["x0"], E_, 30):
        h = p["h0"] + p["k"] * (xx - p["x0"])
        pts_top.append((x + f * xx, y - p["c"] - h))
        pts_bot.append((x + f * xx, y - p["c"] + h))
    return np.array(pts_top + pts_bot[::-1], np.int32)


def panel(src, c, row, o, title):
    tr = c["t"] + 0.125
    img, cam, tf, mobs = src.at(tr)
    if img is None:
        return None
    cx, cy = cam
    sA, sB = c["snap"].get(0.125), c["snap"].get(o)
    if sA is None or sB is None:
        return None
    im = img.copy()
    ov = im.copy()
    f, R = c["f"], c["R"]
    # band (green), from our feet at the key-down + o
    bx, by = sB[0] - cx, sB[1] - cy
    poly = band_poly(bx, by, f, R, S.MEOW)
    cv2.fillPoly(ov, [poly], (0, 200, 0))
    im = cv2.addWeighted(ov, 0.25, im, 0.75, 0)
    cv2.polylines(im, [poly], True, (0, 230, 0), 1)
    cv2.circle(im, (int(bx), int(by)), 4, (0, 230, 0), -1)
    # shape A (orange): centre 0..R+half (the mob's half drawn at the hit mob's), feet -75..+110 from our feet at release
    ax, ay = sA[0] - cx, sA[1] - cy
    hm = row["mob"]
    half = 31.0
    tgt = next((m for m in mobs if m[0] == hm), None)
    if tgt is not None:
        b = S.body(tgt[1])
        half = max(-b[0], b[2])
    x1 = ax + f * (R + half)
    cv2.rectangle(im, (int(min(ax, x1)), int(ay - 75)), (int(max(ax, x1)), int(ay + 110)), (0, 140, 255), 1)
    # bodies
    for m in mobs:
        b = S.body(m[1])
        col = (0, 0, 255) if m[0] == hm else (0, 220, 255)
        cv2.rectangle(im, (int(m[2] + b[0] - cx), int(m[3] + b[1] - cy)), (int(m[2] + b[2] - cx), int(m[3] - cy)),
                      col, 2 if m[0] == hm else 1)
        if m[0] == hm:
            cv2.drawMarker(im, (int(m[2] - cx), int(m[3] - cy)), (0, 0, 255), cv2.MARKER_CROSS, 8, 1)
    for (px, py), col in (((bx, by), (0, 230, 0)), ((ax, ay), (0, 140, 255))):
        cv2.circle(im, (int(px), int(py)), 6, (0, 0, 0), -1)
        cv2.circle(im, (int(px), int(py)), 4, col, -1)
    mx = tgt[2] - cx if tgt is not None else ax + f * 150
    mid = (ax + mx) / 2
    x0 = int(np.clip(mid - CW / 2, 0, 1366 - CW))
    y0 = int(np.clip(ay - CH * 0.55, 0, 768 - CH))
    crop = im[y0:y0 + CH, x0:x0 + CW].copy()
    cv2.rectangle(crop, (0, 0), (CW, 48), (0, 0, 0), -1)
    vA = ("A: hit" if row["inA"] else "A: none")
    vB = ("band: hit" if row["inB"] else "band: none")
    cv2.putText(crop, f"{title}  {c['cap'][-17:]} {c['t']:.2f}s {c.get('kind')} f{f:+d}", (4, 14), FONT, 0.42,
                (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(crop, f"OUTCOME {row['outcome'].upper()}  | {vA} {row['inA']} | {vB} {row['inB']}", (4, 29), FONT,
                0.38, (0, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(crop, f"band@kd+{o}: {row['geoB'][:44]}  frame +{tf - c['t']:.3f}s", (4, 43), FONT, 0.36,
                (180, 255, 180), 1, cv2.LINE_AA)
    return crop


def legend():
    lg = np.zeros((70, CW * 2, 3), np.uint8)
    cv2.putText(lg, "ORANGE box + dot = shape A (mob centre x / feet y must be inside; from our feet at key-down+0.125)",
                (6, 18), FONT, 0.45, (0, 140, 255), 1, cv2.LINE_AA)
    cv2.putText(lg, "GREEN band + dot = meowdb's band (mob body must overlap; from our feet at key-down+O)", (6, 38),
                FONT, 0.45, (0, 230, 0), 1, cv2.LINE_AA)
    cv2.putText(lg, "RED = the hit mob / an over's target (body box, feet cross); YELLOW = other live mobs", (6, 58),
                FONT, 0.45, (0, 220, 255), 1, cv2.LINE_AA)
    return lg


def main():
    o = float(sys.argv[1]) if len(sys.argv) > 1 else 0.017
    dis = json.loads((S.OUT / f"disagree_{o}.json").read_text(encoding="utf-8"))
    cases = E.load()
    idx = {(c["cap"], round(c["t"], 3)): c for grp in ("rec", "bot") for c in cases[grp]}
    groups = defaultdict(list)
    for r in dis:
        if r["src"] == "pairs":
            continue
        if r["outcome"] == "over":
            g = "over_A_hit_band_none" if r["inA"] and not r["inB"] else "over_band_hit_A_none" if r["inB"] and not \
                r["inA"] else None
        else:
            g = "hit_A_yes_band_no" if r["okA"] and not r["okB"] else "hit_band_yes_A_no" if r["okB"] and not \
                r["okA"] else None
        if g:
            groups[g].append(r)
    srcs = {}

    def src(cap):
        if cap not in srcs:
            srcs[cap] = RecSrc() if cap == "20261213_101643_2#0" else BotSrc(cap)
        return srcs[cap]
    import star_cases as SC
    named = []
    for cap, t, lab in NAMED:
        c = min((c for c in cases["bot"] if c["cap"] == cap), key=lambda c: abs(c["t"] - t))
        r = SC.one(c, E.outcome(c) or "over", E.hit_mob(c), o)
        named.append((lab, c, r))
    summary = {}
    for g, rows in list(groups.items()) + [("named", None)]:
        panels = []
        if g == "named":
            for lab, c, r in named:
                p = panel(src(c["cap"]), c, r, o, lab)
                if p is not None:
                    panels.append(p)
        else:
            rows = sorted(rows, key=lambda r: (r["src"] != "rec", r["cap"], r["t"]))
            pick = [r for r in rows if r["src"] == "rec"][:PER] + [r for r in rows if r["src"] == "bot"
                                                                 and r["cap"] == "utility_step2b1"][:max(2, PER - 4)]
            pick += [r for r in rows if r["src"] == "bot" and r["cap"] != "utility_step2b1"][:max(0, PER + 4 - len(pick))]
            for r in pick:
                c = idx.get((r["cap"], round(r["t"], 3)))
                if c is None:
                    continue
                p = panel(src(c["cap"]), c, r, o, g)
                if p is not None:
                    panels.append(p)
        summary[g] = {"n": len(rows) if rows else len(named), "drawn": len(panels)}
        if not panels:
            continue
        if len(panels) % 2:
            panels.append(np.zeros_like(panels[0]))
        sheet = np.vstack([legend()] + [np.hstack(panels[i:i + 2]) for i in range(0, len(panels), 2)])
        p = S.OUT / f"sheet_{g}.png"
        cv2.imwrite(str(p), sheet)
        print(f"{g}: {summary[g]} -> {p}")
    (S.OUT / "sheets.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
