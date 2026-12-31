"""PLAN-dashboard card-first, the picture's paths: the card's OWNER process on the synthetic 60-a-second source (the card is
never opened), as record --card / serve --card --observe would run it (high priority, switchinterval 0.0005).

    python tools/dash/card/paths_owner.py PATH --seconds S --out FILE.json [--every 2] [--topmost] [--x X --y Y]

PATH:
  base  the source and source.Reader only, each frame taken and dropped (the owner's CPU without a picture path)
  p0    today's window: view.Window borderless 1920x1080 at (--x, --y) + view.Flip(hwnd, False, True), as record.py
  p1    the dashboard as built: cut -> BGR (cv2 YUYV, into a scratch) -> Publisher.frame under PREFIX, the block's time
        word = the frame's ARRIVAL; poll() at every frame; --every 2 = every 2nd frame published
  p2    the raw cut (768x1368x2) into RawBlock + SetEvent on a named event (the owner never waits on the dashboard)
  p3    the owner's own borderless 1366x768 window at the hole (--x, --y) + CutFlip (tearing); --topmost: HWND_TOPMOST
Output FILE.json: the source's arrivals, per handled frame (n, arrival, start, end = Present returned / in the block),
the process' CPU (% of one core over the run), notes.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import threading
import time
from ctypes import wintypes as w

import numpy as np

import paths_common as C  # noqa: E402  (tools/dash/card on the path: run as a script)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", choices=("base", "p0", "p1", "p2", "p3"))
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--out", required=True)
    ap.add_argument("--every", type=int, default=1)
    ap.add_argument("--topmost", action="store_true")
    ap.add_argument("--notear", action="store_true")
    ap.add_argument("--cv-threads", type=int, default=None, help="p1: cv2.setNumThreads (default: cv2's own)")
    ap.add_argument("--x", type=int, default=-1920)
    ap.add_argument("--y", type=int, default=261)
    a = ap.parse_args()
    C.high_priority()
    from neuro.card import source
    bufs = C.synth_buffers()
    arrivals, stop = [], threading.Event()
    reader = source.Reader(C.synth_frames(bufs, log=arrivals, stop=stop))
    notes, handled = [], []
    win = flip = pub = raw = None
    if a.path == "p0":
        from neuro.card import view as v
        win = v.Window("paths p0", a.x, a.y, True)
        flip = v.Flip(win.hwnd, False, not a.notear)
    elif a.path == "p3":
        from neuro.card import view as v
        v.W, v.H = C.GW, C.GH                         # (the module's size is the window's: never 1920 wide here)
        try:
            win = v.Window("paths p3", a.x, a.y, True)
        finally:
            v.W, v.H = C.FW, C.FH
        u = ctypes.WinDLL("user32")
        u.SetWindowPos.argtypes = [w.HWND, w.HWND] + [ctypes.c_int] * 4 + [w.UINT]
        u.SetWindowPos(win.hwnd, w.HWND(-1 if a.topmost else 0), a.x, a.y, C.GW, C.GH, 0x10)   # NOACTIVATE
        flip = C.CutFlip(win.hwnd, tear=not a.notear, par=C.CUT_X & 1)
        notes.append(f"CutFlip tear={flip.tear} {flip.note}")
    elif a.path == "p1":
        from neuro.dash import channel as ch
        import cv2

        class Pub(ch.Publisher):
            def frame_at(self, img, tick, t_ns):
                if not self.want_frame:
                    return False
                h = self.b["frame"].h
                h[ch.W_SEQ] += 1
                np.copyto(self.fimg, img)
                h[ch.W_TICK] = tick
                h[ch.W_TNS] = t_ns
                h[ch.W_SEQ] += 1
                return True
        if a.cv_threads is not None:
            cv2.setNumThreads(a.cv_threads)
        notes.append(f"cv2 threads {cv2.getNumThreads()}")
        pub = Pub(C.PREFIX)
        scratch = np.empty((C.GH, C.GW, 3), np.uint8)
    elif a.path == "p2":
        raw = C.RawBlock(create=True)
    if win is not None:
        u = ctypes.WinDLL("user32")
        u.GetWindowRect.argtypes = [w.HWND, ctypes.c_void_p]
        r = w.RECT()
        u.GetWindowRect(win.hwnd, ctypes.byref(r))
        notes.append(f"window rect {r.left},{r.top},{r.right},{r.bottom} hwnd {win.hwnd}")
    reader.start()
    t0, c0, y0 = time.perf_counter(), time.process_time(), C.proc_cycles()
    published = 0
    while time.perf_counter() - t0 < a.seconds:
        if win is not None:
            win.wait(reader.event)
            if win.closed:
                notes.append("window closed")
                break
        else:
            source.k32.WaitForSingleObject(source.w.HANDLE(reader.event), 100)
        f = reader.take()
        if pub is not None:
            pub.poll()
        if f is None:
            continue
        n, t, buf = f
        s = time.perf_counter()
        if flip is not None and a.path == "p0":
            flip.show(buf)
        elif flip is not None:
            fr = source.as_frame(buf)
            flip.show(fr[C.CUT_Y:C.CUT_Y + C.GH, C.CUT_X & ~1:(C.CUT_X & ~1) + C.GW + 2])
        elif pub is not None:
            if n % a.every:
                continue
            if not pub.want_frame:
                continue
            fr = source.as_frame(buf)
            cv2.cvtColor(fr[C.CUT_Y:C.CUT_Y + C.GH, C.CUT_X:C.CUT_X + C.GW], cv2.COLOR_YUV2BGR_YUY2, dst=scratch)
            pub.frame_at(scratch, n, int(t * 1e9))
            published += 1
        elif raw is not None:
            fr = source.as_frame(buf)
            raw.write(fr[C.CUT_Y:C.CUT_Y + C.GH, C.CUT_X & ~1:(C.CUT_X & ~1) + C.GW + 2], n, t)
        handled.append((n, t, s, time.perf_counter()))
    wall, cpu, cyc = time.perf_counter() - t0, time.process_time() - c0, C.proc_cycles() - y0
    stop.set()
    reader.close()
    out = {"path": a.path, "every": a.every, "topmost": a.topmost, "wall_s": wall, "cpu_pct": 100 * cpu / wall, "cycles": cyc,
           "arrivals": arrivals, "handled": handled, "notes": notes, "published": published,
           "reader_error": reader.error}
    if pub is not None:
        pub.close()
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh)
    print(json.dumps({k: v for k, v in out.items() if k not in ("arrivals", "handled")}), flush=True)


if __name__ == "__main__":
    main()
