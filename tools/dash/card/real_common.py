"""PLAN-dashboard card-first, the REAL card: the parts shared by `real_owner.py`, `real_dash.py` and `real_run.py`.

  RealBlock   paths_common.RawBlock with the game window's place in the header: `write(cut, n, arrival, x, y)` (x, y in
              the free words W_A, W_B; the cut starts at the even column x & ~1), `read(last)` -> (seq, n, arrival, x, y)
  CutFlipPar  paths_common.CutFlip whose parity constant can change between pictures: `set_par(par)`
              (UpdateSubresource on the constant buffer, on the drawing thread)
  Sampler     a thread: every `every_s` (perf_counter, this process' cycles, process_time) -> `rows`
  cpu(rows, t_lo, t_hi, hz)  -> {"cycles_pct", "process_time_pct", "wall_s"} over the samples inside [t_lo, t_hi]
Nothing here runs by itself.
"""
from __future__ import annotations

import ctypes
import threading
import time
from ctypes import wintypes as w

import numpy as np

import paths_common as C  # noqa: E402

RAW_NAME = "neuro.dash.cardfirst-real.raw"
EVENT_NAME = "Local\\neuro.dash.cardfirst-real.ev"
PREFIX = "neuro.dash.cardfirst-real"


class RealBlock:
    def __init__(self, create: bool):
        from neuro.dash import channel as ch
        self.ch = ch
        size = ch.HDR + int(np.prod(C.RAW_SHAPE))
        self.blk = ch.Block(RAW_NAME, size, create=create, readonly=not create)
        if create:
            self.blk.init(ch.later_than(self.blk), seqlock=True)
        self.img = np.ndarray(C.RAW_SHAPE, np.uint8, self.blk.buf, ch.HDR)
        self.dst = np.empty(C.RAW_SHAPE, np.uint8)
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateEventW.restype = w.HANDLE
        k32.CreateEventW.argtypes = [ctypes.c_void_p, w.BOOL, w.BOOL, w.LPCWSTR]
        k32.SetEvent.argtypes = [w.HANDLE]
        self.k32 = k32
        self.event = k32.CreateEventW(None, False, False, EVENT_NAME)

    def write(self, cut, n: int, arrival: float, x: int, y: int) -> None:
        h, ch = self.blk.h, self.ch
        h[ch.W_SEQ] += 1
        np.copyto(self.img[:, :cut.shape[1]], cut)
        h[ch.W_TICK] = n
        h[ch.W_TNS] = int(arrival * 1e9)
        h[ch.W_A] = x
        h[ch.W_B] = y
        h[ch.W_SEQ] += 1
        self.k32.SetEvent(self.event)

    def read(self, last: int):
        h, ch = self.blk.h, self.ch
        for _ in range(3):
            s0 = int(h[ch.W_SEQ])
            if s0 == last or s0 & 1:
                return None
            np.copyto(self.dst, self.img)
            n, t, x, y = int(h[ch.W_TICK]), int(h[ch.W_TNS]), int(h[ch.W_A]), int(h[ch.W_B])
            if int(h[ch.W_SEQ]) == s0:
                return s0, n, t / 1e9, x, y
        return None


class CutFlipPar(C.CutFlip):
    def __init__(self, hwnd, tear: bool = True, par: int = 0, latency: int = 1):
        super().__init__(hwnd, tear=tear, par=par, latency=latency)
        self.par = par
        self._cbuf = (ctypes.c_int * 4)(par, 0, 0, 0)

    def set_par(self, par: int) -> None:
        if par == self.par:
            return
        P, U = ctypes.c_void_p, ctypes.c_uint
        self._cbuf[0] = par
        self.v.call(self.ctx, 48, self.cb, 0, None, ctypes.cast(self._cbuf, P), 0, 0,
                    types=(P, U, P, P, U, U), res=None)                          # UpdateSubresource
        self.par = par


class Sampler:
    def __init__(self, every_s: float = 0.5):
        self.every_s, self.rows, self.stop = every_s, [], threading.Event()
        self.thread = threading.Thread(target=self._run, name="sampler", daemon=True)

    def take(self):
        self.rows.append((time.perf_counter(), C.proc_cycles(), time.process_time()))

    def start(self):
        self.take()
        self.thread.start()
        return self

    def _run(self):
        while not self.stop.wait(self.every_s):
            self.take()

    def close(self):
        self.stop.set()
        self.thread.join(2)
        self.take()


def cpu(rows, t_lo: float, t_hi: float, hz: float) -> dict:
    r = [x for x in rows if t_lo <= x[0] <= t_hi]
    if len(r) < 2:
        return {"wall_s": 0, "cycles_pct": None, "process_time_pct": None, "n_samples": len(r)}
    wall = r[-1][0] - r[0][0]
    return {"wall_s": round(wall, 1), "cycles_pct": round(100 * (r[-1][1] - r[0][1]) / hz / wall, 2),
            "process_time_pct": round(100 * (r[-1][2] - r[0][2]) / wall, 2), "n_samples": len(r)}
