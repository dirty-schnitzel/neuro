"""The capture card's picture in a window with as little delay as this PC allows (PLAN-second-pc P4, a prototype).

    python tools/hw/card_view.py                         watch the card (close the window to quit)
    python tools/hw/card_view.py --record FILE.mkv       the same, and every frame into a lossless file

How it works, and why each piece (the reader and the window are neuro/card/source.py and view.py, which `record --card`
plays by; this tool keeps the fake source, its recorder and the measurement log):
  - a reader thread takes the card's raw YUY2 bytes through PyAV (ffmpeg's library, its DirectShow input) inside this
    process: no pipe, no decoder, no clock. Only the NEWEST frame is kept: a frame the window could not show in time
    is dropped, so no queue can build up (ffplay shows every frame on the stream's own clock);
  - the window is a Direct3D 11 flip-model swap chain: the raw bytes go to the GPU as they are, a small shader makes
    RGB of them (BT.709 limited range: what the card really sends, card_exact.py), Present with no wait for the
    screen's refresh and DXGI's tearing flag. The flag is what makes it fast: without it Windows queued our 60 frames a
    second in front of the 60 Hz screen's own 60, 35-59 ms from a drawn picture to the desktop against 9-12 with it
    (2026-12-15, p50s of 40 presses; `--no-tear`, `--vsync` to compare). Its price: a line across the picture may show;
  - `--record`: the reader also hands each frame to a writer thread, which pipes it into an ffmpeg process of its own
    (H.264 lossless, yuv422p = the card's planes), at a lower priority. The window never waits for it. Beside the file:
    FILE.times.npy, the arrival of each frame (perf_counter seconds = the PC-wide clock). Frames wait in memory when
    the encoder is slow; past `--queue` of them one is dropped and counted.

For the measurements (delay.py): `--log FILE.npz` writes each frame's arrival and present times, with `--crop X,Y,W,H`
also that part of its brightness; `--source fake:NAME` draws its own picture (a square that follows the byte of the shared
memory NAME) instead of the card's, to test the tools without a card; `--out null` opens no window.
"""
from __future__ import annotations

import argparse
import queue
import subprocess
import sys
import threading
import time
from ctypes import wintypes as w
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from neuro.card.source import CARD, H, W, Reader, card_frames  # noqa: E402,F401  (the reader and the window live in
from neuro.card.view import P, Flip, Window, k32, u32  # noqa: E402,F401          neuro/card/; delay.py takes them here)

BELOW_NORMAL, HIGH = 0x4000, 0x80
k32.GetCurrentProcess.restype = w.HANDLE
k32.SetPriorityClass.argtypes = [w.HANDLE, w.DWORD]


# ------------------------------------------------------------------------------------------------------ sources
def fake_frames(shm_name: str, fps: float = 60.0):
    """A grey picture with a dark square while the shared byte is 1; a thin line blinks beside it, like a caret."""
    from multiprocessing import shared_memory
    m = shared_memory.SharedMemory(name=shm_name)
    pics = {}
    for on in (0, 1):
        for caret in (0, 1):
            a = np.empty((H, W, 2), np.uint8)
            a[..., 0], a[..., 1] = 235, 128
            if on:
                a[300:307, 400:409, 0] = 16
            if caret:
                a[296:310, 411 if on else 399, 0] = 16
            pics[on, caret] = a.reshape(-1)
    t0, i = time.perf_counter(), 0
    try:
        while m.buf[1] == 0:                          # byte 1 = quit
            i += 1
            left = t0 + i / fps - time.perf_counter()
            if left > 0:
                time.sleep(left)
            yield time.perf_counter(), pics[m.buf[0], int(time.perf_counter() / 0.53) % 2]
    finally:
        m.close()


class Recorder:
    """A tap: every frame -> a lossless file, by an ffmpeg process fed from a thread of its own."""

    def __init__(self, path: Path, most: int = 300):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path, self.most = path, most
        self.q: queue.SimpleQueue = queue.SimpleQueue()
        self.times, self.dropped, self.deepest = [], 0, 0
        self.err = open(path.with_suffix(".ffmpeg.txt"), "w", encoding="utf-8")
        self.p = subprocess.Popen(
            ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-y", "-f", "rawvideo", "-pixel_format", "yuyv422",
             "-video_size", f"{W}x{H}", "-framerate", "60", "-i", "-", "-c:v", "libx264", "-preset", "ultrafast",
             "-qp", "0", "-pix_fmt", "yuv422p", str(path)],
            stdin=subprocess.PIPE, stderr=self.err, bufsize=0, creationflags=BELOW_NORMAL)
        self.thread = threading.Thread(target=self._run, name="record", daemon=True)
        self.thread.start()

    def __call__(self, n, t, f):
        depth = self.q.qsize()
        self.deepest = max(self.deepest, depth)
        if depth >= self.most:
            self.dropped += 1
            return
        self.times.append(t)
        self.q.put(f)

    def _run(self):
        while (f := self.q.get()) is not None:
            mv = memoryview(f).cast("B") if not isinstance(f, np.ndarray) else memoryview(f)
            try:
                while len(mv):
                    mv = mv[self.p.stdin.write(mv):]
            except OSError:
                return

    def close(self):
        self.q.put(None)
        self.thread.join(60)
        self.p.stdin.close()
        rc = self.p.wait(60)
        self.err.close()
        np.save(self.path.with_suffix(".times.npy"), np.array(self.times))
        print(f"recorded {len(self.times)} frames -> {self.path} (ffmpeg {rc}); {self.dropped} dropped, at most "
              f"{self.deepest} waiting")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--name", default=CARD)
    ap.add_argument("--source", default="card")
    ap.add_argument("--out", choices=("flip", "null"), default="flip")
    ap.add_argument("--vsync", action="store_true", help="wait for the screen's refresh at each frame")
    ap.add_argument("--no-tear", action="store_true", help="never a torn picture: 25-50 ms slower on a 60 Hz screen")
    ap.add_argument("--borderless", action="store_true", help="no title bar: fills a 1920x1080 screen")
    ap.add_argument("--x", type=int, default=None)
    ap.add_argument("--y", type=int, default=None)
    ap.add_argument("--record", type=Path, default=None, metavar="FILE.mkv")
    ap.add_argument("--queue", type=int, default=300, help="frames the recorder may keep waiting (4 MB each)")
    ap.add_argument("--log", type=Path, default=None, metavar="FILE.npz")
    ap.add_argument("--crop", default=None, metavar="X,Y,W,H")
    ap.add_argument("--seconds", type=float, default=0.0, help="quit by itself after this long")
    a = ap.parse_args()
    u32.SetProcessDpiAwarenessContext(P(-4))
    k32.SetPriorityClass(k32.GetCurrentProcess(), HIGH)
    sys.setswitchinterval(0.0005)
    taps, arrivals, crops, shown = [], [], [], []
    rec = Recorder(a.record, a.queue) if a.record else None
    if rec:
        taps.append(rec)
    if a.log:
        x, y, cw, ch = map(int, a.crop.split(",")) if a.crop else (0, 0, 0, 0)

        def log(n, t, f):
            arrivals.append(t)
            if cw:
                crops.append(np.frombuffer(f, np.uint8).reshape(H, W, 2)[y:y + ch, x:x + cw, 0].copy())
        taps.append(log)
    src = card_frames(a.name) if a.source == "card" else fake_frames(a.source.split(":", 1)[1])
    win = Window("card_view", a.x, a.y, a.borderless) if a.out == "flip" else None
    out = Flip(win.hwnd, a.vsync, not (a.no_tear or a.vsync)) if win else None
    reader = Reader(src, taps).start()
    t0, missed, last = time.perf_counter(), 0, 0
    rc = 0
    try:
        while not (win and win.closed):
            if win:
                win.wait(reader.event)
            else:
                k32.WaitForSingleObject(w.HANDLE(reader.event), 100)
            f = reader.take()
            if f is not None and out:
                t1 = time.perf_counter()
                out.show(f[2])
                missed += f[0] - last - 1
                last = f[0]
                if a.log:
                    shown.append((f[0], t1, time.perf_counter()))
            if reader.ended:
                if reader.error:
                    print(f"the card: {reader.error}")
                    rc = 1
                break
            if a.seconds and time.perf_counter() - t0 > a.seconds:
                break
    except KeyboardInterrupt:
        pass
    reader.close()
    print(f"{reader.n} frames in {time.perf_counter() - t0:.1f} s, {missed} not shown")
    if rec:
        rec.close()
    if a.log:
        a.log.parent.mkdir(parents=True, exist_ok=True)
        np.savez(a.log, arrival=np.array(arrivals), shown=np.array(shown), crops=np.array(crops), crop=a.crop or "")
    return rc


if __name__ == "__main__":
    sys.exit(main())
