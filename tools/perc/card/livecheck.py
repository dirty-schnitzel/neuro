"""`serve --card --observe` (neuro/card/live.py) with a card recording in the card's place: the same process, window,
pacing, files and parts, at the card's 60 a second - so its speed is measured before the second PC is asked for. Nothing
else may use the GPU meanwhile.

    python tools/perc/card/livecheck.py walk3 T0 SECONDS --self-tag NPY [--no-view] [--loop N] [--keys] [--out DIR] [--x X --y Y]

The frames (whole 1920 x 1080 YUY2, SECONDS of them: 0.25 GB a second) are read into memory first, then given out on a steady
60-a-second clock; `--loop N`: N times over (a jump back in the picture each time: the camera searches, as after a
teleport). `--keys`: made-up key events beside it (forward's own writer: an attack key every 0.6 s, a walk key between), so
that the events' part runs; they belong to nothing on the picture. What it cannot show: the card's own read (PyAV's thread). Then: tools/perc/card/step3.py gate RUN."""
import argparse
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import footage  # noqa: E402

W, H = 1920, 1080


def whole(name: str, t0: float, n: int) -> list:
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0, t0 - 0.5 / 60):.5f}", "-i", str(footage.DIR / f"{name}.mkv"),
           "-fps_mode", "passthrough", "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "yuyv422", "-"]
    p, out = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 8), []
    for _ in range(n):
        b = np.empty(W * H * 2, np.uint8)
        if p.stdout.readinto(memoryview(b)) < b.size:
            break
        out.append(b)
    p.kill()
    return out


def paced(pics: list, loops: int):
    t0 = time.perf_counter()
    for i in range(len(pics) * loops):
        while (left := t0 + i / 60 - time.perf_counter()) > 0:
            time.sleep(left)
        yield time.perf_counter(), pics[i % len(pics)]


def typing(stop, tap):
    """What `neuro forward` does beside a run, with keys of nobody."""
    n = 0
    while not stop.wait(0.03):
        n += 1
        for at, key, up in ((1, (0x39, False), False), (4, (0x39, False), True), (8, (0x4D, True), False), (15, (0x4D, True), True)):
            if n % 20 == at:
                tap.note(key, up, time.perf_counter())
        tap.poll()
    tap.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("t0", type=float)
    ap.add_argument("seconds", type=float)
    ap.add_argument("--self-tag", required=True)
    ap.add_argument("--no-view", action="store_true")
    ap.add_argument("--loop", type=int, default=1)
    ap.add_argument("--keys", action="store_true")
    ap.add_argument("--out", default=r"F:\dev\maple-corpus\work\card-perception\step3\livecheck")
    ap.add_argument("--x", type=int, default=None)
    ap.add_argument("--y", type=int, default=None)
    a = ap.parse_args()
    from neuro.card import live
    from neuro.config import Config
    from neuro.procperf import prefer_performance
    print(prefer_performance())
    sys.setswitchinterval(0.0005)
    pics = whole(a.file, a.t0, round(a.seconds * 60))
    print(f"{len(pics)} frames of {a.file} in memory", flush=True)
    cfg = Config()
    t00 = time.perf_counter()
    maps = live.Maps(cfg, lambda m: print(f"{time.perf_counter() - t00:7.2f}s {m}", flush=True))
    maps.rig.self_tag = np.load(a.self_tag)
    # the map is made before the frames run: loading it takes longer than the footage lasts
    card = maps.card(footage.X0 & 1)
    del card
    m = maps.which([maps.picture(pics[i].reshape(H, W, 2), (footage.X0, footage.Y0)) for i in (0, 10, 20)])
    print("the map:", m.map_id, m.why)
    maps.perceiver(m.map_id, footage.X0 & 1)
    stop = threading.Event()
    if a.keys:
        from neuro.card.keys import KeyTap
        threading.Thread(target=typing, args=(stop, KeyTap()), daemon=True).start()
    live.serve_card(a.out, cfg, frames=paced(pics, a.loop), view=not a.no_view, x=a.x, y=a.y, maps=maps)
    stop.set()


if __name__ == "__main__":
    main()
