"""P7 side question (2026-12-20): the user's own cases of "both walk keys down" in the bank, beside the scripted
pattern `left` down, `right` down +0.2 s, `left` up +1.0 s, `right` up +0.5 s (or mirrored).

    python p7_bank_both.py [CAP ...] [--out DIR] [--n 5]

An OVERLAP: a walk key (left / right) pressed at a0, released at b0; the other walk key pressed at a1 with
a0 < a1 < b0 (pressed while the first is still down), released at b1. "crossed" = b1 > b0 (the first released first:
the scripted pattern), "nested" = b1 <= b0. Intervals: d1 = a1 - a0, d2 = b0 - a1, d3 = b1 - b0.
For comparison also amend_hands.py's "turn.overlap" (consecutive walk presses of different keys whose second down
is within 0.5 s of the first's up: overlap = the second down before the first up).

Context, from keys.jsonl (JenkinsJob2's keys: attack space, jump shift) and the kept replay (work/CAP/track, rows'
me_map = our feet on the map, me = our tag on screen): `attack` = a space press overlapping [a0, end], `jump` = a
shift press overlapping it, `floor` = our map y moves at most 4 px over [a0, end + 0.4] with no missing frame;
end = max(b0, b1). Our x is read at the phase boundaries.

Ranking against the script: distance sqrt((d1-0.2)^2 + (d2-1.0)^2 + (d3-0.5)^2) in s, crossed cases only, clean
ones (floor, no attack, no jump) first. Writes DIR/overlaps.json, DIR/best.json, DIR/both_bank_sheet.png
(a row per chosen case: crops 300 x 220 around our tag at a0+.05, a1+.05, (a1+b0)/2, b0+.05, b0+.3, b1+.05, b1+.4).
Reads only: keys, the kept replay, the video frames (no GPU).
"""
import argparse
import bisect
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\utility-build")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "brain"))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(ROOT / "tools" / "perc" / "track"))
from keys_anatomy import load_keys, presses, stay_dir  # noqa: E402
import dump  # noqa: E402
import frames as fr  # noqa: E402

CAPS = ["20261210_001917_1#0", "20261211_224146_1#0", "20261211_231719_1#0", "20261212_094825_3#0",
        "20261212_095133_4#0", "20261212_102900_1#0", "20261213_101643_2#0", "20261218_001422_1#0"]
OUT = Path(r"F:\dev\maple-corpus\work\second-pc\p7\bank")
SCRIPT = (0.2, 1.0, 0.5)
CW, CH = 300, 220


def q(v):
    if not v:
        return None
    a = np.asarray(v, float)
    return {"n": len(v), "min": round(float(a.min()), 3), "p10": round(float(np.percentile(a, 10)), 3),
            "p50": round(float(np.percentile(a, 50)), 3), "p90": round(float(np.percentile(a, 90)), 3),
            "max": round(float(a.max()), 3)}


class Track:
    def __init__(self, cap):
        rows = dump.rows(cap)
        self.t = [r["t"] for r in rows]
        self.rows = rows

    def at(self, t):
        i = min(max(bisect.bisect_left(self.t, t), 0), len(self.t) - 1)
        if i > 0 and abs(self.t[i - 1] - t) < abs(self.t[i] - t):
            i -= 1
        return self.rows[i]

    def span(self, t0, t1):
        i, j = bisect.bisect_left(self.t, t0), bisect.bisect_right(self.t, t1)
        return self.rows[i:j]


def overlaps(cap):
    d, _ = stay_dir(cap)
    keys = load_keys(d)
    pr = presses(keys)
    W = sorted((a, b, k) for k in ("left", "right") for a, b in pr.get(k, []) if b is not None)
    other = lambda k: "right" if k == "left" else "left"  # noqa: E731
    tr = Track(cap)
    out, turns = [], []
    for (a0, b0, k0), (a1, b1, k1) in zip(W, W[1:]):          # amend_hands' turn definition
        if k0 != k1 and abs(a1 - b0) < 0.5:
            turns.append(a1 - b0)
    for a0, b0, k0 in W:
        for a1, b1, k1 in W:
            if k1 != other(k0) or not (a0 < a1 < b0):
                continue
            end = max(b0, b1)
            hit = lambda k: any(a < end and b > a0 for a, b in pr.get(k, []) if b is not None)  # noqa: E731
            sp = tr.span(a0, end + 0.4)
            ys = [r["me_map"][1] for r in sp if r.get("me_map")]
            floor = len(ys) == len(sp) and len(ys) > 0 and max(ys) - min(ys) <= 4
            xs = {}
            for nm, tt in (("a0", a0), ("a1", a1), ("b0", b0), ("b1", b1), ("b1+.4", b1 + 0.4)):
                r = tr.at(tt)
                xs[nm] = r["me_map"][0] if r.get("me_map") else None
            c = dict(cap=cap, first=k0, a0=round(a0, 3), a1=round(a1, 3), b0=round(b0, 3), b1=round(b1, 3),
                     d1=round(a1 - a0, 3), d2=round(b0 - a1, 3), d3=round(b1 - b0, 3),
                     kind="crossed" if b1 > b0 else "nested", attack=hit("space"), jump=hit("shift"),
                     loot=hit("z"), updown=hit("up") or hit("down"), floor=floor,
                     y_range=(max(ys) - min(ys)) if ys else None, x=xs)
            c["dist"] = round(math.dist((c["d1"], c["d2"], c["d3"]), SCRIPT), 3)
            out.append(c)
    return out, turns, tr


def crop(img, cx, cy):
    x0 = int(min(max(cx - CW // 2, 0), img.shape[1] - CW))
    y0 = int(min(max(cy - 160, 0), img.shape[0] - CH))
    return img[y0:y0 + CH, x0:x0 + CW].copy()


def sheet(best, tracks, path):
    rows_img = []
    for i, c in enumerate(best):
        clip = fr.clip(c["cap"], False, "p7_bank_both")
        tr = tracks[c["cap"]]
        moments = [("1st dn+.05", c["a0"] + .05), ("2nd dn+.05", c["a1"] + .05), ("mid both", (c["a1"] + c["b0"]) / 2),
                   ("1st up+.05", c["b0"] + .05), ("1st up+.3", c["b0"] + .3), ("2nd up+.05", c["b1"] + .05),
                   ("2nd up+.4", c["b1"] + .4)]
        cells = []
        for lab, tt in moments:
            r = tr.at(tt)
            img = clip.read(r["frame"])
            me = r.get("me") or (683, 450)
            cell = crop(img, me[0], me[1])
            x = r["me_map"][0] if r.get("me_map") else None
            cv2.rectangle(cell, (0, 0), (CW, 34), (0, 0, 0), -1)
            cv2.putText(cell, f"{lab} t={r['t']:.2f}", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1)
            cv2.putText(cell, f"x={x:.0f}" if x is not None else "x=?", (4, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.42,
                        (0, 255, 255), 1)
            cells.append(cell)
        head = np.zeros((26, CW * len(cells) + 6 * (len(cells) - 1), 3), np.uint8)
        txt = (f"{i + 1}. {c['cap']}  {c['first']} dn {c['a0']:.2f}, other dn +{c['d1']:.2f}, {c['first']} up "
               f"+{c['d2']:.2f}, other up +{c['d3']:.2f}  (script .20/1.00/.50)  floor={c['floor']} atk={c['attack']} "
               f"jump={c['jump']}  x: {c['x']}")
        cv2.putText(head, txt, (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        sep = np.full((CH, 6, 3), 80, np.uint8)
        row = cells[0]
        for cl in cells[1:]:
            row = np.hstack([row, sep, cl])
        rows_img += [head, row, np.full((8, row.shape[1], 3), 40, np.uint8)]
    cv2.imwrite(str(path), np.vstack(rows_img))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("caps", nargs="*", default=CAPS)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--n", type=int, default=5)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    allc, summ, tracks = [], {}, {}
    for cap in a.caps:
        cs, turns, tr = overlaps(cap)
        tracks[cap] = tr
        allc += cs
        cr = [c for c in cs if c["kind"] == "crossed"]
        summ[cap] = dict(overlaps=len(cs), crossed=len(cr), nested=len(cs) - len(cr),
                         turns_amend=len(turns), turns_amend_overlap=sum(x < 0 for x in turns),
                         crossed_d1=q([c["d1"] for c in cr]), crossed_d2=q([c["d2"] for c in cr]),
                         crossed_d3=q([c["d3"] for c in cr]),
                         clean_crossed=sum(c["floor"] and not c["attack"] and not c["jump"] for c in cr))
        print(cap, json.dumps(summ[cap]))
    cr = [c for c in allc if c["kind"] == "crossed"]
    clean = sorted((c for c in cr if c["floor"] and not c["attack"] and not c["jump"]), key=lambda c: c["dist"])
    rest = sorted((c for c in cr if c not in clean), key=lambda c: c["dist"])
    best = (clean + rest)[:a.n]
    (out / "overlaps.json").write_text(json.dumps(dict(summary=summ, cases=allc), indent=1), encoding="utf-8")
    (out / "best.json").write_text(json.dumps(dict(best=best, clean_top10=clean[:10], any_top10=sorted(
        cr, key=lambda c: c["dist"])[:10]), indent=1), encoding="utf-8")
    for c in best:
        print("BEST", json.dumps(c))
    sheet(best, tracks, out / "both_bank_sheet.png")


if __name__ == "__main__":
    main()
