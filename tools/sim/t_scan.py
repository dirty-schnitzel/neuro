"""T: THE DAMAGE NUMBERS AND MISSES THE GAME DREW OVER US, read off the recorded pictures wherever a tracked mob's body is on us (processor only, ONE thread, idle priority).

    python tools/sim/t_scan.py NAME [NAME ...]    -> t/text_<NAME>.jsonl: a line an event {t, size, violet, x, y (our feet, map px)} and a line a window done {done: t};
                                                     at the end t/text_<NAME>.json (events, seconds read), t/crops/<NAME>_<t>.jpg the picture round each event 0.15 s after its start
IT WAITS while a process with "-m neuro play" or "-m neuro serve" runs (looked at every 180 s while waiting, every 45 s while reading), and goes on after the last window done when started again.
Read: every 3rd frame (0.05 s) of the windows = the frames where a seen mob's standing box is on our feet's x and height (t_hits.py's rule, 12 px to spare), 0.25 s before to 0.45 s after, joined
under 1 s. A mob is on us with its feet up to 50 px over ours (docs/game_rules.md B1); until PLAN-simulator step 5b only 20 were looked at, and t/text_*.json were read so: the 40 MISSes
that left out on eight captures are in s5/contacts/more_all.json. The counts are damage_hits_purple.py's / rest_s_purple.py's (purple R > 150, B > 130, G < 90; violet B > R + 30, B - G > 100, B > 150; x +- 90, 40-260 px above our feet).
An event: the purple count goes to 60 or more after under 40 at most 0.1 s before, its size = the largest count of the next 0.3 s in the crop held where our feet were at its start."""
import os
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_k] = "1"
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "threads;1"
import ctypes  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import cv2  # noqa: E402
import numpy as np  # noqa: E402

cv2.setNumThreads(1)
BELOW_PX = 50 + 12              # a mob's feet are at most this far over ours: our body's height and 12 px to spare
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tools" / "brain"), str(ROOT / "tools" / "perc"), str(ROOT)]
import frames as F  # noqa: E402
from capload import Cap  # noqa: E402
from t_lib import OUT  # noqa: E402

IDS = {"M1": "20261126_200826_2#0", "M2": "20261126_202434_4#0", "REF": "20261210_103325_2#0", "K1": "20261222_163004_card#0", "K2": "20261222_173034_card#0",
       "K3": "20261222_205124_card#0", "K4": "20261222_230306_card#0", "A1": "20261225_092856_card#0", "A2": "20261225_094537_card#0", "M3": "20261127_235920_1#2",
       "JJ2": "20261210_001917_1#0", "SLOPE": "20261211_224146_1#0", "BK": "20261211_231719_1#0", "12a": "20261212_094755_1#0", "12b": "20261212_094818_2#0",
       "12c": "20261212_094825_3#0", "12d": "20261212_095133_4#0", "12e": "20261212_102900_1#0", "CLOSE": "20261213_101643_2#0", "STAR": "20261218_001422_1#0",
       "N5": "20261222_235309_card#0", "H2": "20261224_094232_card#0"}


def bgr(k, card, y0, y1, x0, x1):
    c = k[max(0, y0):max(0, y1), max(0, x0):max(0, x1)].astype(np.float32)
    if card:
        y, u, v = 1.164 * (c[..., 0] - 16), c[..., 1] - 128, c[..., 2] - 128
        c = np.stack([np.clip(q, 0, 255) for q in (y + 2.112 * u, y - 0.213 * u - 0.533 * v, y + 1.793 * v)], -1)
    return c


def counts(c):
    b, g, r = c[..., 0], c[..., 1], c[..., 2]
    return int(((r > 150) & (b > 130) & (g < 90)).sum()), int(((b > r + 30) & (b - g > 100) & (b > 150)).sum())


def filled(T, a, most=0.5):
    a, last = a.copy(), -1
    for i in range(len(a)):
        if np.isfinite(a[i, 0]):
            last = i
        elif last >= 0 and T[i] - T[last] <= most:
            a[i] = a[last]
    return a


def hunting():
    q = "@(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -match '-m neuro (play|serve)' }).Count"
    r = subprocess.run(["powershell", "-NoProfile", "-Command", q], capture_output=True, text=True, creationflags=0x08000040)
    return r.stdout.strip() != "0"                              # no answer = a hunt


_LOOKED = [0.0]


def give_way():
    if time.time() - _LOOKED[0] < 45:
        return
    while hunting():
        print(time.strftime("%H:%M:%S"), "a hunt is on: waiting", flush=True)
        time.sleep(180)
    _LOOKED[0] = time.time()


def windows(T, me, mobs):
    from t_hits import LIVE, box
    w = []
    for i in range(0, len(T), 2):
        x, y = me[i]
        if not np.isfinite(x):
            continue
        for m in mobs[i]:
            if m[5] in LIVE:
                l, t, r, _ = box(int(m[1]))
                if m[2] + l - 12 <= x <= m[2] + r + 12 and m[3] + t - 12 <= y <= m[3] + BELOW_PX:
                    a, b = float(T[i]) - 0.25, float(T[i]) + 0.45
                    if w and a - w[-1][1] < 1.0:
                        w[-1][1] = b
                    else:
                        w.append([a, b])
                    break
    return w


def scan(s):
    c = Cap(IDS[s])
    T, me, cam, run = c.T, filled(c.T, c.me), filled(c.T, c.cam), c.dir
    card = F.is_card(run)
    W = windows(T, me, c.mobs)
    f, done, ev = OUT / f"text_{s}.jsonl", -1.0, []
    if f.exists():
        for q in map(json.loads, f.read_text(encoding="utf-8").splitlines()):
            if "done" in q:
                done = q["done"]
            else:
                ev.append(q)
        ev = [e for e in ev if e["t"] <= done]
    (OUT / "crops").mkdir(exist_ok=True)
    print(s, "windows", len(W), "seconds", round(sum(b - a for a, b in W)), "of", round(float(T[-1])), flush=True)
    t0 = time.time()
    with open(f, "a", encoding="utf-8") as fh:
        for a, b in W:
            if b <= done:
                continue
            prev, open_ = [(-9, 0), (-9, 0)], []
            i0 = int(np.searchsorted(T, a))
            for i in range(i0, int(np.searchsorted(T, b)), 3):
                give_way()
                t = float(T[i])
                if not np.isfinite(me[i, 0]) or not np.isfinite(cam[i, 0]):
                    continue
                k = F.read(run, f"{i:06d}.png")
                if k is None:
                    continue
                x, y = int(me[i, 0] - cam[i, 0]), int(me[i, 1] - cam[i, 1])
                v, w = counts(bgr(k, card, y - 260, y - 40, x - 90, x + 90))
                for e in list(open_):
                    if t - e["t"] > 0.3:
                        open_.remove(e)
                        continue
                    ex, ey = int(e["x"] - cam[i, 0]), int(e["y"] - cam[i, 1])
                    p, q = counts(bgr(k, card, ey - 260, ey - 40, ex - 90, ex + 90))
                    e["size"], e["violet"] = max(e["size"], p), max(e["violet"], q)
                    if not e.pop("shot", True) and t - e["t"] >= 0.14:
                        cv2.imwrite(str(OUT / "crops" / f"{s}_{e['t']:.2f}.jpg"), bgr(k, card, ey - 240, ey + 10, ex - 110, ex + 110).astype(np.uint8))
                    elif t - e["t"] < 0.14:
                        e["shot"] = False
                if i > i0 and v >= 60 and prev[-1][1] < 60 and min(prev[-1][1], prev[-2][1]) < 40 and t - prev[-1][0] < 0.2 and not (ev and 0 <= t - ev[-1]["t"] < 0.3):
                    e = dict(t=round(t, 3), size=v, violet=w, x=float(me[i, 0]), y=float(me[i, 1]), shot=False)
                    ev.append(e)
                    open_.append(e)
                prev = [prev[-1], (t, v)]
            for e in ev:
                if e["t"] >= a:
                    e.pop("shot", None)
                    fh.write(json.dumps(e) + "\n")
            fh.write(json.dumps(dict(done=b)) + "\n")
            fh.flush()
    (OUT / f"text_{s}.json").write_text(json.dumps(dict(name=s, capture=IDS[s], windows=W, of_s=float(T[-1]), events=ev)), encoding="utf-8")
    print(s, "events", len(ev), "in", round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    for s in sys.argv[1:] or IDS:
        if (OUT / f"text_{s}.json").exists():
            continue
        give_way()
        try:
            scan(s)
        except Exception as e:  # noqa: BLE001
            print(s, "FAILED", repr(e), flush=True)
