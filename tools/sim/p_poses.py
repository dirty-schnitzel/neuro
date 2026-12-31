"""Measurement P: read our pose on every frame of a stretch of the card capture: the composed frame (action, n, facing) with the smallest mean difference at the
tracker's feet less (1, 1). Writes <out>/poses.jsonl (i, t, pose, its difference, the runner-up's) as it goes; `--sum` prints how long each pose was shown, the
throws' actions, and each pose's delay on the screen beside the client's. One process, idle priority. Run: .venv python tools/sim/p_poses.py 0 9000 | --sum"""
import collections
import ctypes
import json
import sys
from pathlib import Path
sys.path[:0] = ["tools/sim", "tools/brain", "tools/perc", "."]
import cv2
import numpy as np
from p_look import Look

OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\p")
SEEN = "00002000,00012000,00020000,00030000,01057037,01007102,01072038,01082037,01472001".split(",")
CAP = "20261222_163004_card#0"
ACT = ("stand1", "alert", "walk1", "jump", "swingO1", "swingO2", "swingO3", "swingOF", "stabO1", "stabO2", "stabOF", "rope", "ladder", "prone", "proneStab")


def run(a, b):
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40); cv2.setNumThreads(1)
    import frames as fr
    from capload import Cap
    c = Cap(CAP); clip = fr.clip(CAP, card=True); v = fr.video(clip.run); names = [n if isinstance(n, str) else n for n in getattr(v, "names", [])]
    lk = Look(SEEN); tab = []
    for act in ACT:
        for n in lk.frames(act):
            p = lk.frame(act, n)
            for s, q in (("L", p), ("R", p.flip())):
                ys, xs = np.nonzero(q.px[..., 3] > 200); tab.append((f"{act}:{n}", s, ys - q.feet[1], xs - q.feet[0], q.px[ys, xs, :3].astype(np.int16)))
    with open(OUT / "poses.jsonl", "w", encoding="utf-8") as fh:
        for i in range(a, b):
            if not np.isfinite(c.me[i][0]) or not np.isfinite(c.cam[i][0]): continue
            pic = fr.picture(clip.run, names[i] if names else f"{i:06d}.png")
            x, y = int(round(c.me[i][0] - c.cam[i][0])) - 1, int(round(c.me[i][1] - c.cam[i][1])) - 1
            if not (90 < x < 1276 and 100 < y < 690): continue
            crop = pic[y - 90:y + 40, x - 80:x + 80].astype(np.int16)
            r = sorted((float(np.abs(crop[ys + 90, xs + 80] - px).mean()), n, s) for n, s, ys, xs, px in tab)
            fh.write(json.dumps([i, round(float(c.T[i]), 4), r[0][1], r[0][2], round(r[0][0], 1), round(r[1][0], 1), int(c.place[i])]) + "\n")


def summary():
    lk = Look(SEEN); rows = [json.loads(s) for s in open(OUT / "poses.jsonl", encoding="utf-8")]; print(len(rows), "frames")
    d = np.array([r[4] for r in rows]); print("difference p5 / p50 / p95 / max", np.percentile(d, [5, 50, 95, 100]), " margin to the second p5 / p50", np.percentile([r[5] - r[4] for r in rows], [5, 50]))
    runs = []
    for r in rows:
        if runs and runs[-1][0] == r[2] and r[0] - runs[-1][2] <= 1: runs[-1][2] = r[0]; runs[-1][4] = r[1]
        else: runs.append([r[2], r[0], r[0], r[1], r[1]])
    by = collections.defaultdict(list)
    for q in runs[1:-1]: by[q[0]].append(q[2] - q[1] + 1)
    for k in sorted(by):
        a, n = k.split(":"); v = np.array(by[k]); p = lk.frame(a, n)
        print(f"{k:12s} client {p.delay:4d} ms | runs {len(v):4d}, frames {v.sum():5d}, ms p10 / p50 / p90 / max", *(int(q / 60 * 1000) for q in np.percentile(v, [10, 50, 90, 100])))


summary() if sys.argv[1] == "--sum" else run(int(sys.argv[1]), int(sys.argv[2]))
