"""By-eye sheets for damage_incidents.py: for each hit on us (and a chosen set of close episodes) one row of crops of
the run's video around us at fixed offsets from the contact (or the episode's start), each with OUR X (green line:
the brain's track x; our feet = a green dot) and THE MOB'S BODY as the track has it (red box: x +- half width, feet
y up by the kind's body height; magenta when the track holds it unseen), labelled with the tick time, our place and
the gap. Reads the run's video in place (tools/perc/frames.py, nothing written into the run folder).

    python tools/brain/damage_incidents_sheet.py RUN hits|close [--ids T0,T1,...] [--offsets -1.2,-0.6,-0.3,0,0.3]

-> F:\\dev\\maple-corpus\\work\\utility-plan\\damage\\incidents\\<run>\\sheet_<what>.png. Close episodes: by default
the ones that last >= 0.2 s, every k-th so that about 12 are shown (--ids picks their start times).
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools" / "perc"))
import frames as fr  # noqa: E402

RUNS = Path(r"C:\Users\Yoav\dev\neuro\runs\v2")
OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\damage\incidents")
HEIGHT = {2: 26, 3: 34, 5: 34, 6: 51, 11: 51}
W, H = 300, 200


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("what", choices=("hits", "close"))
    ap.add_argument("--ids", default="")
    ap.add_argument("--offsets", default="-1.2,-0.6,-0.3,0,0.3")
    ap.add_argument("--n", type=int, default=12)
    a = ap.parse_args()
    offs = [float(x) for x in a.offsets.split(",")]
    inc = json.loads((OUT / a.run / "incidents.json").read_text(encoding="utf-8"))
    if a.what == "hits":
        cases = [(h["contact_t"], h["toucher"], f"HIT {h['t']} {h['kind']} closed {h['closing'].get('who')}")
                 for h in inc["hits"] if h.get("toucher") is not None]
    else:
        cl = [c for c in inc["close"] if c["dur"] >= 0.2]
        if a.ids:
            want = [float(x) for x in a.ids.split(",")]
            cl = [c for c in cl if any(abs(c["t0"] - w) < 0.02 for w in want)]
        else:
            k = max(1, len(cl) // a.n)
            cl = cl[::k][:a.n]
        cases = [(c["t0"], c["mid"], f"CLOSE {c['t0']} {c['kind']} who {c['who']} min gap {c['min_gap']}") for c in cl]
    T, rec = [], []
    with open(RUNS / a.run / "ticks.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            o, tr = r["obs"], (r["timings"].get("track") or {})
            T.append(o["t"])
            rec.append((r["n"], o.get("cam") or o.get("scene_cam"), tr.get("us"), tr.get("mobs") or []))
    T = np.array(T)
    v = fr.video(RUNS / a.run)
    rows = []
    for tc, mid, label in cases:
        cells = []
        for off in offs:
            i = int(np.clip(np.searchsorted(T, tc + off), 0, len(T) - 1))
            n, cam, us, mobs = rec[i]
            img = v.frame(v.at[n]) if n in v.at else None
            cell = np.zeros((H + 34, W, 3), np.uint8)
            if img is not None and cam and us and us[0] is not None:
                sx, sy = int(us[0] - cam[0]), int(us[1] - cam[1])
                x0 = int(min(max(sx - W // 2, 0), 1366 - W))
                y0 = int(min(max(sy - H + 50, 0), 768 - H))
                c = img[y0:y0 + H, x0:x0 + W].copy()
                cv2.line(c, (sx - x0, 0), (sx - x0, H - 1), (0, 255, 0), 1)
                cv2.circle(c, (sx - x0, sy - y0), 3, (0, 255, 0), -1)
                gap = None
                for m in mobs:
                    if m[0] != mid:
                        continue
                    mx, my, half = m[2] - cam[0] - x0, m[3] - cam[1] - y0, m[4]
                    col = (0, 0, 255) if m[6] else (255, 0, 255)
                    cv2.rectangle(c, (int(mx - half), int(my - HEIGHT.get(m[1], 40))), (int(mx + half), int(my)), col, 1)
                    lo, hi = m[2] - half, m[2] + half
                    gap = 0 if lo <= us[0] <= hi else (lo - us[0] if us[0] < lo else us[0] - hi)
                cell[:H] = c
                cv2.putText(cell, f"{T[i]:.2f} ({off:+.1f}) {us[2]} gap {gap}", (3, H + 13), cv2.FONT_HERSHEY_SIMPLEX,
                            0.4, (255, 255, 255), 1, cv2.LINE_AA)
            cv2.putText(cell, label[:46], (3, H + 28), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 255, 255), 1, cv2.LINE_AA)
            cv2.rectangle(cell, (0, 0), (W - 1, H + 33), (80, 80, 80), 1)
            cells.append(cell)
        rows.append(np.hstack(cells))
    out = OUT / a.run / f"sheet_{a.what}.png"
    cv2.imwrite(str(out), np.vstack(rows))
    print(out, len(rows), "rows")


if __name__ == "__main__":
    main()
