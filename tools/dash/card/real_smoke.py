"""PLAN-dashboard card-first, the REAL card's tools checked WITHOUT the card: real_dash.py fed one recorded card frame
(paths_common.REC, frame 30; its game window at an even x) through real_common.RealBlock as if the window were at x (even)
and at x + 1 (odd: the cut from the same even column, the shader shifted one column), the FHD monitor's hole grabbed by
desktop duplication, and the hole's brightness matched against the frame's Y at column shifts -3..3 (0 = aligned).

    python tools/dash/card/real_smoke.py      -> OUT/real/smoke.json, smoke_even.png, smoke_odd.png
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.coinit_flags = 0
import paths_common as C  # noqa: E402
import real_common as R  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\card-first\real")
HERE = Path(__file__).resolve().parent
HOLE = (-1366, 261)


def match(shot, frame, x, y):
    hole = shot[0:C.GH, 1920 - C.GW:1920].astype(float)
    g = 0.0722 * hole[..., 0] + 0.7152 * hole[..., 1] + 0.2126 * hole[..., 2]
    Y = (frame[..., 0].astype(float) - 16) * 255 / 219
    res = {}
    for s in range(-3, 4):
        lo, hi = max(0, x + s), min(1920, x + s + C.GW)
        ref = Y[y:y + C.GH, lo:hi]
        got = g[:, lo - (x + s):lo - (x + s) + ref.shape[1]]
        res[s] = round(float(np.abs(got[20:-20, 20:-20] - ref[20:-20, 20:-20]).mean()), 2)
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    from neuro.card.record import Tape
    tape = Tape(C.REC)
    frame = np.ascontiguousarray(tape.raw(0, 30))
    x, y = tape.window(30)
    blk = R.RealBlock(create=True)
    ready, stop = OUT / "smoke_ready.flag", OUT / "smoke_stop.flag"
    for f in (ready, stop):
        f.unlink(missing_ok=True)
    dash = subprocess.Popen([sys.executable, str(HERE / "real_dash.py"), "--screen", "1", "--seconds", "60",
                             "--measure", str(OUT / "smoke_measure.json"), "--log", str(OUT / "smoke_dash.json"),
                             "--ready", str(ready), "--stop", str(stop)], cwd=str(C.ROOT))
    res = {"window": [x, y]}
    try:
        end = time.perf_counter() + 30
        while not ready.exists() and time.perf_counter() < end:
            time.sleep(0.1)
        time.sleep(1.5)
        meter = C.Meter(*HOLE).start()
        for name, xx in (("even", x), ("odd", x + 1)):
            # the odd case: the frame shifted right by one column, so the game window really starts at x + 1
            fr = frame if xx == x else np.ascontiguousarray(np.concatenate([frame[:, :1], frame[:, :-1]], axis=1))
            x0 = xx & ~1
            import threading
            go = threading.Event()

            def feed():
                i = 0
                while not go.is_set():
                    blk.write(fr[y:y + C.GH, x0:x0 + C.GW + 2], i, time.perf_counter(), xx, y)
                    i += 1
                    time.sleep(1 / 60)
            th = threading.Thread(target=feed, daemon=True)
            th.start()
            time.sleep(0.5)
            ok = meter.screenshot(OUT / f"smoke_{name}.png")
            go.set()
            th.join()
            res[name] = {"x": xx, "shot": ok, "err_by_shift": match(meter.shot, fr, xx, y) if ok else None}
        meter.close()
    finally:
        stop.write_text("x", encoding="utf-8")
        dash.wait(30)
    dl = json.loads((OUT / "smoke_dash.json").read_text(encoding="utf-8"))
    res["dash_notes"], res["dash_errors"], res["shown"] = dl["notes"], dl["errors"], len(dl["shown"])
    (OUT / "smoke.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
