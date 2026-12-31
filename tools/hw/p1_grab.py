"""PLAN-second-pc P1: waits for each test picture of p1_charts.py on the capture card and measures the raw stream.

    python tools/hw/p1_grab.py OUT [--name "USB3 Video"] [--minutes 15]

For each picture not yet done: waits until it has been on the card for SETTLE seconds (the browser's own full-screen
message must be gone), then takes 600 raw YUY2 frames (the motion picture: 1800), and beeps: one
beep = show the next picture, three = all done. Nothing is converted to RGB: the planes are kept as delivered.
Writes OUT/<n>_<mode>.npz (Y, U, V of the first and last frame, per pixel min and max of the luma over the stream,
the arrival times, which frames equal the one before, the motion picture's counters) and OUT/log.txt.
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p1_charts import read_counter, read_mark  # noqa: E402

W, H = 1920, 1080
SETTLE = 7.0
FRAMES = {"yuy2": {5: 1800}}
DEFAULT = {"yuy2": 600}         # add "mjpeg" here to measure that stream too: the MS2130 does not need it


class Card:
    """The card's frames through ffmpeg, as raw YUYV (yuy2) or planar 4:2:2 as the JPEG holds it (mjpeg)."""

    def __init__(self, name: str, mode: str, log):
        self.mode = mode
        src = ["-pixel_format", "yuyv422"] if mode == "yuy2" else ["-vcodec", "mjpeg"]
        out = ["-c", "copy"] if mode == "yuy2" else ["-pix_fmt", "yuvj422p", "-fps_mode", "passthrough"]
        self.p = subprocess.Popen(
            ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "warning", "-f", "dshow", "-rtbufsize", "1500M", *src,
             "-video_size", f"{W}x{H}", "-framerate", "60", "-i", f"video={name}", "-map", "0:v", *out,
             "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=log, bufsize=0)
        self.n = W * H * 2

    def read(self) -> np.ndarray | None:
        buf = np.empty(self.n, np.uint8)
        mv, got = memoryview(buf), 0
        while got < self.n:
            k = self.p.stdout.readinto(mv[got:])
            if not k:
                return None
            got += k
        return buf

    def luma(self, b: np.ndarray) -> np.ndarray:
        return b.reshape(H, W, 2)[:, :, 0] if self.mode == "yuy2" else b[:W * H].reshape(H, W)

    def planes(self, b: np.ndarray) -> tuple:
        if self.mode == "yuy2":
            a = b.reshape(H, W, 2)
            return a[:, :, 0].copy(), a[:, 0::2, 1].copy(), a[:, 1::2, 1].copy()
        k = W * H
        return (b[:k].reshape(H, W).copy(), b[k:k + k // 2].reshape(H, W // 2).copy(),
                b[k + k // 2:].reshape(H, W // 2).copy())

    def close(self) -> None:
        self.p.kill()
        self.p.wait()


def beep(n: int) -> None:
    try:
        import winsound
        for _ in range(n):
            winsound.Beep(1200, 250)
            time.sleep(0.12)
    except RuntimeError:
        pass


def take(card: Card, n: int, count: int, out: Path, say) -> bool:
    """Reads `count` frames while picture n is up; False when it went away before the end."""
    first = last = prev = lo = hi = None
    t, same, cnt = [], [], []
    for i in range(count):
        b = card.read()
        if b is None:
            say(f"  picture {n}: the stream ended")
            return False
        t.append(time.perf_counter())
        Y = card.luma(b)
        if i % 30 == 0 and read_mark(Y) != n:
            say(f"  picture {n}: gone after {i} frames, taken again when it is back")
            return False
        same.append(prev is not None and np.array_equal(b, prev))
        if n == 5:
            cnt.append(read_counter(Y))
        elif not same[-1]:
            lo = Y.copy() if lo is None else np.minimum(lo, Y)
            hi = Y.copy() if hi is None else np.maximum(hi, Y)
        first = b if first is None else first
        prev = last = b
    f, g = card.planes(first), card.planes(last)
    np.savez_compressed(out / f"{n}_{card.mode}.npz", Y=f[0], U=f[1], V=f[2], Y2=g[0], U2=g[1], V2=g[2],
                        lo=lo if lo is not None else 0, hi=hi if hi is not None else 0, t=np.array(t),
                        same=np.array(same), counter=np.array(cnt, int))
    dt = np.diff(t) * 1000
    say(f"  picture {n} {card.mode}: {count} frames, {(count - 1) / (t[-1] - t[0]):.2f} a second, gaps p50 "
        f"{np.median(dt):.1f} p99 {np.percentile(dt, 99):.1f} max {dt.max():.1f} ms, {int(np.sum(same))} equal to the "
        f"one before")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--name", default="USB3 Video")
    ap.add_argument("--minutes", type=float, default=15)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    logf = open(a.out / "log.txt", "a", encoding="utf-8")
    err = open(a.out / "ffmpeg.txt", "a", encoding="utf-8")

    def say(s: str) -> None:
        print(s, flush=True)
        logf.write(time.strftime("%H:%M:%S ") + s + "\n")
        logf.flush()

    todo = [n for n in (1, 2, 3, 4, 5) if not all((a.out / f"{n}_{m}.npz").exists() for m in DEFAULT)]
    end = time.time() + 60 * a.minutes
    card = Card(a.name, "yuy2", err)
    seen, since, frames = None, 0.0, 0
    say(f"waiting for pictures {todo}")
    try:
        while todo and time.time() < end:
            b = card.read()
            if b is None:
                say("the stream ended (the card in use, or unplugged)")
                return 1
            frames += 1
            if frames % 10:
                continue
            n = read_mark(card.luma(b))
            if n != seen:
                seen, since = n, time.time()
                if n:
                    say(f"picture {n} on the card" + ("" if n in todo else " (done already)"))
            if n not in todo or time.time() - since < SETTLE:
                continue
            ok = True
            for mode in DEFAULT:
                if mode != card.mode:
                    card.close()
                    card = Card(a.name, mode, err)
                    for _ in range(30):
                        card.read()
                ok = ok and take(card, n, FRAMES[mode].get(n, DEFAULT[mode]), a.out, say)
            card.close()
            card = Card(a.name, "yuy2", err)
            seen = None if not ok else seen
            if ok:
                todo.remove(n)
                beep(1 if todo else 3)
                say(f"picture {n} done; left: {todo}")
    finally:
        card.close()
    say("all done" if not todo else f"time is up; left: {todo}")
    return 0 if not todo else 2


if __name__ == "__main__":
    sys.exit(main())
