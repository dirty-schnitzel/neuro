"""PLAN-utility step 5 (Rest), measurement H: the frames of the user's stops, to be judged by eye (CPU decoding).

    python tools/brain/rest_h_sheet.py cut K1       # one process a capture: its stops' pictures -> <rest\\h>\\cut\\K1_<n>_<k>.jpg
    python tools/brain/rest_h_sheet.py check K1     # the frame times against the kept replay's
    python tools/brain/rest_h_sheet.py sheets       # -> sheet_long_1..N.png (stops of 10 s or more, 8 a sheet), sheet_short.png
Per stop: 1 s before the last key, on arrival (+0.2 s), a third in, 0.3 s before its end, 2 s after. Green ring = our feet by
the tracker (none: not seen), red = a live mob, yellow = a mob it holds without seeing. Local only: other players' names.
"""
import ctypes
import json
import pickle
import sys
from pathlib import Path

import cv2
import numpy as np

sys.dont_write_bytecode = True
K32 = ctypes.windll.kernel32
K32.GetCurrentProcess.restype = ctypes.c_void_p
K32.SetPriorityClass(ctypes.c_void_p(K32.GetCurrentProcess()), 0x40)
cv2.setNumThreads(1)
MB = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build")
for p in (MB, MB / "tools" / "perc" / "track", MB / "tools" / "brain", MB / "tools" / "perc"):
    sys.path.insert(0, str(p))
OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\rest\h")
CUT = OUT / "cut"
W, H = 480, 246
LIVE = ("live", "hit", "tentative")


def times(r):
    a, b = r["t"], r["t"] + r["s"]
    return [("before", a - 1.0), ("arrival", a + 0.2), ("a third in", a + r["s"] / 3), ("near the end", b - 0.3), ("2 s after", b + 2.0)]


def cut(s, check=False):
    import frames as F
    with open(OUT / f"cap_{s}.pkl", "rb") as fh:
        c = pickle.load(fh)
    run, T = Path(c["dir"]), c["T"]
    v = F.Video(run)
    vt = np.array(v.t)
    o = vt[0] - T[0] if abs(len(vt) - len(T)) < 5 else 0
    j = np.searchsorted(vt, T + o).clip(0, len(vt) - 1)
    print(s, run.name, "video", len(vt), "replay", len(T), "first times", vt[:2], T[:2], "offset", round(float(o), 3), "max mismatch ms",
          round(1000 * float(np.abs(vt[j] - T - o).max()), 1))
    if check:
        return
    CUT.mkdir(exist_ok=True)
    R = [r for r in json.loads((OUT / "stops.json").read_text(encoding="utf-8")) if r["cap"] == s]
    for r in R:
        for k, (nm, t) in enumerate(times(r)):
            f = CUT / f"{s}_{r['n']}_{k}.jpg"
            if t < T[0] or t > T[-1]:
                f.unlink(missing_ok=True)
                continue
            i = int(np.clip(np.searchsorted(T, t), 0, len(T) - 1))
            p = F.picture(run, F.name_of(v.n[int(np.clip(np.searchsorted(vt, T[i] + o), 0, len(vt) - 1))]))
            if p is None:
                continue
            p = p.copy()
            cam = c["cam"][i]
            if np.isfinite(cam[0]):
                for m in c["mobs6"][min(i // 6, len(c["mobs6"]) - 1)]:
                    cv2.circle(p, (int(m[2] - cam[0]), int(m[3] - cam[1]) - 20), 24, (0, 0, 255) if m[5] in LIVE else (0, 200, 255), 2)
                if np.isfinite(c["x"][i]):
                    cv2.circle(p, (int(c["x"][i] - cam[0]), int(c["y"][i] - cam[1]) - 30), 44, (0, 255, 0), 3)
            cv2.imwrite(str(f), p, [cv2.IMWRITE_JPEG_QUALITY, 88])


def row(r, cls):
    P = []
    for k, (nm, t) in enumerate(times(r)):
        p = cv2.imread(str(CUT / f"{r['cap']}_{r['n']}_{k}.jpg"))
        p = np.full((H, W, 3), 40, np.uint8) if p is None else cv2.resize(p[:700], (W, H), interpolation=cv2.INTER_AREA)
        cv2.putText(p, f"{t:.1f} s {nm}", (120, 14), 0, 0.45, (0, 0, 0), 3)
        cv2.putText(p, f"{t:.1f} s {nm}", (120, 14), 0, 0.45, (0, 255, 255), 1)
        P.append(p)
    bar = np.full((24, 5 * W, 3), 20, np.uint8)
    w = f"rope, {r['below_top']} px under its top" if "below_top" in r else r["place"]
    cv2.putText(bar, f"{r['cap']} #{r['n']}  {r['map']}  {r['t']:.1f} s, {r['s']:.1f} s long  {w}  class: {cls}  keys in it: "
                     f"{' '.join(k for _, k in r['keys_in'][:10])}", (6, 17), 0, 0.5, (255, 255, 255), 1)
    return np.vstack([bar, np.hstack(P)])


def sheets():
    R = json.loads((OUT / "stops.json").read_text(encoding="utf-8"))
    f = OUT / "classes.json"
    C = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    L = [r for r in R if r["s"] >= 10]
    S = [r for r in R if r["s"] < 10 and not r["chat"]]
    S = [S[k] for k in np.linspace(0, len(S) - 1, 16).round().astype(int)]
    where = {}
    for name, v in [(f"sheet_long_{q // 8 + 1}", L[q:q + 8]) for q in range(0, len(L), 8)] + [("sheet_short", S)]:
        for z, r in enumerate(v):
            where[f"{r['cap']}#{r['n']}"] = [name + ".png", z + 1]
        cv2.imwrite(str(OUT / f"{name}.png"), np.vstack([row(r, C.get(f"{r['cap']}#{r['n']}", "?")) for r in v]))
        print(name, [f"{r['cap']}#{r['n']}" for r in v])
    (OUT / "sheet_rows.json").write_text(json.dumps(where, indent=0), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "sheets":
        sheets()
    else:
        cut(sys.argv[2], sys.argv[1] == "check")
