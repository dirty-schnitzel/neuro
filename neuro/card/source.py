"""The card's frames (PLAN-card-perception step 1): its raw YUY2 bytes, the newest frame and its time, and where the game
window is in them.

card_frames(name)   every frame as it arrives: (perf_counter, the packet: 1920 x 1080 x 2 bytes, Y0 U Y1 V). Through
                    PyAV (ffmpeg's library, its DirectShow input) inside this process: no pipe, no decoder, no clock of
                    its own. P4 (PLAN-second-pc): 18,032 frames, gaps p50 16.66 / p99 16.89 / max 18.08 ms, none dropped
                    (cv2 gives converted BGR, never the raw bytes; an ffmpeg pipe delivers them unevenly - finding 6).
Reader              runs a source on its own thread and keeps ONLY the newest frame: `take()` (the window: consumes it),
                    `latest()` (a look: leaves it), `taps` called with every frame on the reader's thread (the recorder).
                    A frame's time is its arrival: the card's 60 a second wander slowly against this PC's clock (P4's
                    5-minute run: +-8 ms over minutes), but within any 2 s they lie on a steady beat to 1.3 ms - so the
                    arrival itself is the beat's time, and no clock of our own is laid over it.
Locator             the game window found by itself, at any place and any column: the hotkey bar's own pixels (the
                    client's picture, slots.Pack.panel: its opaque pixels outside the 8 cells and above the status bar's
                    shadow, 593 px; the bar is the HUD picture every capture shows) as the card shows them, searched over
                    the whole frame on the brightness, which does not depend on the column's parity; then every one of
                    them checked, brightness and colour, and of the places that pass the one with the smallest error
                    taken (the bar's lines are long: 1 px to the side still matches 70 % of its pixels).
Window              the Locator on its own thread, a few looks a second: `where` = the window while its bar is SEEN,
                    looked for again when it is gone (dragged, covered), every change told (`on_change`): the looks and
                    the guard read it. `held` = the last place found, kept while the bar is not seen (a menu, the Cash
                    Shop, a portal's fade): the dashboard's hole reads it (PLAN-dashboard step 11).
"""
from __future__ import annotations

import ctypes
import threading
import time
from ctypes import wintypes as w

import numpy as np

from . import space

W, H = 1920, 1080                                # the card's frame
CARD = "USB3 Video"                              # the MS2130's DirectShow name

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateEventW.restype = w.HANDLE
k32.SetEvent.argtypes = [w.HANDLE]


def card_frames(name: str = CARD):
    """Yields each frame of the card as it arrives: (perf_counter, the packet - a buffer of W * H * 2 bytes, YUYV)."""
    import av
    c = av.open(f"video={name}", format="dshow", options={
        "pixel_format": "yuyv422", "video_size": f"{W}x{H}", "framerate": "60", "rtbufsize": "200M",
        "fflags": "nobuffer", "probesize": "32", "analyzeduration": "0"})
    try:
        for p in c.demux(video=0):
            t = time.perf_counter()
            if p.size == W * H * 2:
                yield t, p
    finally:
        c.close()


def as_frame(buf) -> np.ndarray:
    """A packet (or any buffer of one frame) -> the (H, W, 2) uint8 view of it, no copy."""
    return np.frombuffer(buf, np.uint8).reshape(H, W, 2)


class Reader:
    """Runs a source on its own thread and keeps the newest frame: `take()` -> (number, arrival, frame) or None.
    `event` (a Windows event) is set at each frame; `taps` are called with every frame, on the reader's thread."""

    def __init__(self, frames, taps=()):
        self.frames, self.taps = frames, list(taps)
        self.event = k32.CreateEventW(None, False, False, None)
        self.events = [self.event]
        self.newest, self.n, self.error, self.ended = None, 0, "", False
        self._last = None
        self.stop = False
        self.thread = threading.Thread(target=self._run, name="card", daemon=True)

    def start(self):
        self.thread.start()
        return self

    def subscribe(self):
        """One more event set at each frame (`event` wakes one waiter only: the window's)."""
        self.events = self.events + [k32.CreateEventW(None, False, False, None)]
        return self.events[-1]

    def _wake(self):
        for e in self.events:
            k32.SetEvent(e)

    def _run(self):
        try:
            for t, f in self.frames:
                if self.stop:
                    break
                self.n += 1
                self.newest = self._last = (self.n, t, f)
                self._wake()
                for tap in self.taps:
                    tap(self.n, t, f)
        except Exception as e:                        # noqa: BLE001 - told by whoever reads
            self.error = f"{type(e).__name__}: {e}"
        close = getattr(self.frames, "close", None)
        if close:
            close()
        self.ended = True
        self._wake()

    def take(self):
        """The newest frame if it was not taken yet (the window shows each frame once), else None."""
        f, self.newest = self.newest, None
        return f

    def latest(self):
        """The newest frame, taken or not (a look of the perception)."""
        return self._last

    def close(self):
        self.stop = True
        self.thread.join(3)


class Locator:
    """Where the game window is in a card frame (H, W, 2): `find(frame)` -> (x, y) of its corner on the desktop, or
    None; `check(frame, x, y)` -> (share of the bar's pixels whose brightness is within `tol`, the same for colour)."""

    def __init__(self, tol: int = 3, need: float = 0.9, samples: int = 48, rows: int = 2):
        from ..perception import slots
        p = slots.pack(rows)
        self.tol, self.need, self.bx = tol, need, slots.BX
        panel = p.panel                                              # (114, 151, 4) BGRA, its corner at (BX, BY)
        ph, pw = panel.shape[:2]
        known = panel[..., 3] == 255
        for x, y in p.pcells:                                        # what a cell holds changes
            known[y:y + slots.CELL, x:x + slots.CELL] = False
        known[slots.SIG_BOTTOM:] = False                             # the status bar's shadow
        ys, xs = np.nonzero(known)                                   # in the panel picture
        kp = np.pad(known, ((0, 0), (2, 2)))
        near = lambda d: kp[ys, xs + 2 + d]                          # noqa: E731
        ok_y = near(-1) & near(1)
        rgb = np.ascontiguousarray(panel[..., 2::-1])
        y_all = space.card_int(rgb)[0].astype(np.int16)
        self.py, self.px = (ys[ok_y] + slots.BY).astype(np.intp), (xs[ok_y] + slots.BX).astype(np.intp)   # in the window
        self.vy = y_all[ys[ok_y], xs[ok_y]]
        # colour: per parity of the panel's first desktop column, each pixel's sample and its 3 taps known
        self.uv = []
        for par in (0, 1):
            _, u, v = space.card_int(rgb, par)
            col = xs - ((xs + par) & 1)                              # the sample's column in the panel
            ok = (col >= 1) & (col + 1 < pw) & kp[ys, col + 1] & kp[ys, col + 2] & kp[ys, col + 3]
            s = (col[ok] - par) // 2
            self.uv.append(((ys[ok] + slots.BY).astype(np.intp), (xs[ok] + slots.BX).astype(np.intp),
                            u[ys[ok], s].astype(np.int16), v[ys[ok], s].astype(np.int16)))
        pick = np.linspace(0, len(self.vy) - 1, min(samples, len(self.vy))).round().astype(int)
        self.sy, self.sx, self.sv = self.py[pick], self.px[pick], self.vy[pick]

    def check(self, frame: np.ndarray, x: int, y: int) -> tuple:
        if not (0 <= x <= W - space.W and 0 <= y <= H - space.H):
            return 0.0, 0.0
        yy = frame[y + self.py, x + self.px, 0].astype(np.int16)
        sy = float((np.abs(yy - self.vy) <= self.tol).mean())
        cy, cx, u, v = self.uv[(x + self.bx) & 1]
        dx = x + cx
        su = frame[y + cy, dx & ~1, 1].astype(np.int16)
        sv = frame[y + cy, (dx & ~1) + 1, 1].astype(np.int16)
        suv = float(((np.abs(su - u) <= self.tol) & (np.abs(sv - v) <= self.tol)).mean())
        return sy, suv

    def find(self, frame: np.ndarray):
        """The whole frame searched: the window's corner (x, y) whose bar's brightness matches best, if `need` of its
        pixels do; else None."""
        f = np.asarray(frame)
        Y = f[..., 0]
        nx, ny = W - space.W + 1, H - space.H + 1
        votes = np.zeros((ny, nx), np.int16)
        for py, px, v in zip(self.sy, self.sx, self.sv):
            votes += np.abs(Y[py:py + ny, px:px + nx].astype(np.int16) - v) <= self.tol
        best = None
        for cy, cx in zip(*np.nonzero(votes >= 0.8 * len(self.sv))):
            cx, cy = int(cx), int(cy)
            if self.check(f, cx, cy)[0] >= self.need:
                e = self.error(f, cx, cy)
                if best is None or e < best[0]:
                    best = (e, cx, cy)
        return None if best is None else (best[1], best[2])

    def error(self, frame: np.ndarray, x: int, y: int) -> float:
        """The mean brightness difference over the bar's pixels at (x, y) (0 on the card: its brightness is exact)."""
        return float(np.abs(frame[y + self.py, x + self.px, 0].astype(np.int16) - self.vy).mean())


class Window:
    """Follows the game window in the reader's newest frame, on its own thread every `every_s`: `where` = (x, y) or
    None; `on_change(n, t, where)` at each change (the frame's number and arrival, where the window is from it on).
    The bar missed on `lose` looks in a row (a cursor or a dialog over it for a moment does not count) = `where` is
    what a search of the whole frame gives; found elsewhere = moved. `held` = the last place found, None only before
    the first find: every missed look searches (12 ms), so a dragged window's new place is held at the first look that
    sees its bar there."""

    def __init__(self, reader: Reader, on_change=None, every_s: float = 0.25, lose: int = 3, locator=None):
        self.reader, self.on_change, self.every_s, self.lose = reader, on_change, every_s, lose
        self.loc = locator or Locator()
        self.where, self.misses, self.searches, self.looks = None, 0, 0, 0
        self.held = None
        self.share = (0.0, 0.0)                       # the bar's pixels as the model's at `where`: brightness, colour
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, name="card-window", daemon=True)

    def start(self):
        self.thread.start()
        return self

    def look(self, n: int, t: float, frame) -> None:
        """One look at one frame (the thread's, or a test's)."""
        f = as_frame(frame) if not isinstance(frame, np.ndarray) or frame.ndim != 3 else frame
        self.looks += 1
        if self.where is not None:
            sy, _ = self.loc.check(f, *self.where)
            if sy >= self.loc.need:
                self.misses = 0
                return
            self.misses += 1
        self.searches += 1
        found = self.loc.find(f)
        if found is not None:
            self.held = found
        if self.where is not None and self.misses < self.lose:
            return
        if found is not None:
            self.share = self.loc.check(f, *found)
        if found != self.where:
            self.where, self.misses = found, 0
            if self.on_change:
                self.on_change(n, t, found)

    def _run(self):
        seen = 0
        while self.reader.latest() is None and not self.stop.wait(0.005):    # the first look at the first frame
            pass
        while not self.stop.is_set():
            got = self.reader.latest()
            if got is None or got[0] == seen:
                self.stop.wait(self.every_s)
                continue
            seen = got[0]
            try:
                self.look(*got)
            except Exception as e:                    # noqa: BLE001 - the window is then not seen; said by the user
                self.where = None
                self.reader.error = self.reader.error or f"window search: {type(e).__name__}: {e}"
            self.stop.wait(self.every_s)

    def close(self):
        self.stop.set()
        self.thread.join(3)
