"""The hole's picture in card mode (PLAN-dashboard.md D6, step 6a) - no Qt here: the board gives a native child window's
handle, this draws the card's own bytes on it with the GPU.

    pres = Presenter(hwnd, prefix)    the swap chain made on the calling (GUI) thread: 1366 x 768, the texture 684 texels
                                      wide (neuro/card/view.py's Flip and shader, given the size and the column's parity)
    pres.start()                      a thread woken by the frame block's event (channel.Frames) copies the cut under the
                                      seqlock and presents it - never the dashboard's 60-a-second poll (D6: 11.31 ms p50
                                      in the poll against 2.26 woken by the event, arrival to the composed desktop)
    pres.form, pres.got, pres.last    what the block held last ("card" / "bgr"), when it was read (perf_counter s), and
                                      the last card picture's {n, t, x, y, corner, seen}: the GUI picks the hole's
                                      face by them
    pres.shown                        per picture presented: (the frame's number, its arrival, Present returned, x, y)

A BGR picture (the replayer, local mode) is not drawn here: step 2's Qt `Picture` paints it.
"""
from __future__ import annotations

import ctypes
import threading
import time
from collections import deque

from .channel import CARD_SHAPE, PREFIX, Frames

GW, GH = 1366, 768
SHOWN_N = 120_000                       # 33 minutes at 60 a second


class Presenter:
    def __init__(self, hwnd: int, prefix: str = PREFIX, tear: bool = True):
        from ..card.view import Flip
        self.flip = Flip(hwnd, False, tear, size=(GW, GH), texels=CARD_SHAPE[1] // 2, par=0, fallback=True)
        self.frames = Frames(prefix)
        self.form, self.got, self.last = None, 0.0, None
        self.shown = deque(maxlen=SHOWN_N)
        self.error, self.errors = "", 0
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, name="hole", daemon=True)

    @property
    def note(self) -> str:
        return self.flip.note

    def start(self):
        self.thread.start()
        return self

    def _run(self):
        k = ctypes.WinDLL("kernel32")
        k.GetCurrentThread.restype = ctypes.c_void_p
        k.SetThreadPriority.argtypes = [ctypes.c_void_p, ctypes.c_int]
        k.SetThreadPriority(k.GetCurrentThread(), 2)                    # THREAD_PRIORITY_HIGHEST, as the card's window
        while not self.stop.is_set():
            if not self.frames.wait(100):
                self.frames.open()
                continue
            try:
                r = self.frames.read()
                if r is None:
                    continue
                self.form, self.got = r["form"], time.perf_counter()
                if r["form"] != "card":
                    continue
                self.last = {k: r[k] for k in ("n", "t", "x", "y", "corner", "seen")}
                self.flip.set_par(r["x"] & 1)
                self.flip.show(r["cut"])
                self.shown.append((r["n"], r["t"], time.perf_counter(), r["x"], r["y"]))
            except Exception as e:                                       # noqa: BLE001 - said on the hole's face
                self.errors += 1
                self.error = f"{type(e).__name__}: {e}"
                if self.errors > 50:
                    return

    def close(self):
        self.stop.set()
        self.thread.join(1)
        self.frames.close()
