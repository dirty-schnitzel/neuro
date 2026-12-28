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
    pres.shown                        per picture presented: (the frame's number, its arrival, Present returned, x, y, the
                                      look whose boxes are on it - 0: none -, when that look's frame arrived)

THE BOT'S BOXES (step 5): `pres.boxes = Boxes(...)`, set by the GUI thread at each new snapshot, are drawn over the newest
picture in the same pass (overlay.py). The picture never waits for them, so they trail it a little. A picture is shown
without them while the game window is not seen on it, and once their snapshot is older than STALE_S: cleared, not frozen.
Their pass failing turns them off (`pres.off`: why); the picture goes on.

A BGR picture (the replayer, local mode) is not drawn here: step 2's Qt `Picture` paints it.
"""
from __future__ import annotations

import ctypes
import threading
import time
from collections import deque
from typing import NamedTuple

from .channel import CARD_SHAPE, PREFIX, Frames

GW, GH = 1366, 768
SHOWN_N = 120_000                       # 33 minutes at 60 a second
STALE_S = 0.2                           # a snapshot older than this: its boxes are cleared (D5)


class Boxes(NamedTuple):
    """What the bot's last snapshot puts on the picture."""
    tick: int                           # the look's number
    made: float                         # when the bot wrote the snapshot, perf_counter s
    frame: float                        # when the look's frame arrived, perf_counter s (0: not told)
    verts: object                       # boxes.triangles


class Presenter:
    def __init__(self, hwnd: int, prefix: str = PREFIX, tear: bool = True, digits=None):
        from ..card.view import Flip
        self.flip = Flip(hwnd, False, tear, size=(GW, GH), texels=CARD_SHAPE[1] // 2, par=0, fallback=True)
        self.frames = Frames(prefix)
        self.boxes, self.over, self.off = None, None, ""
        if digits is not None:
            from .overlay import Overlay
            try:
                self.over = Overlay(self.flip, digits)
            except OSError as e:
                self.off = f"{type(e).__name__}: {e}"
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

    def _draw(self, b):
        """The boxes `b` over the picture just drawn (Flip.show calls it)."""
        try:
            self.over.draw(b.verts)
        except Exception as e:                                           # noqa: BLE001 - the picture goes on without them
            self.off, self.over = f"{type(e).__name__}: {e}", None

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
                b = self.boxes
                if b is None or self.over is None or not r["seen"] or time.perf_counter() - b.made > STALE_S:
                    b = None
                self.flip.show(r["cut"], None if b is None else lambda: self._draw(b))
                self.shown.append((r["n"], r["t"], time.perf_counter(), r["x"], r["y"], b.tick if b else 0,
                                   b.frame if b else 0.0))
            except Exception as e:                                       # noqa: BLE001 - said on the hole's face
                self.errors += 1
                self.error = f"{type(e).__name__}: {e}"
                if self.errors > 50:
                    return

    def close(self):
        self.stop.set()
        self.thread.join(1)
        self.frames.close()
