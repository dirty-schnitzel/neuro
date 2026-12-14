"""PROTOTYPE (PLAN-dashboard): the dashboard's side of the link (tools/dash/pub/publisher.py has the layout).

Reader  - opens the bot's frame / state / log blocks READ-ONLY when they appear (looks again every `retry_s` while
          the bot is not there), and notices a bot restart (a new `gen` in the header): `frame()`, `state()`,
          `lines()`, `bot()` (alive?, the last ack, its tick).
Dashboard - creates and writes the cmd block: `send(kind, arg)` -> the command number; `beat(want_frame)` the
          heartbeat and the "frames wanted" flag (call it at the dashboard's own rate).
A module, not a script: tools/dash/pub/measure.py and lifecycle.py run it.
"""
import struct
import time

import numpy as np

from publisher import (CMD_ARG, CMD_N, CMD_S, FRAME_SHAPE, FRESH_NS, HDR, KINDS, LOG_N, LOG_S, SIZES, W_A, W_B,
                       W_GEN, W_SEQ, W_TICK, W_TNS, Block, name_of)


class Reader:
    def __init__(self, prefix="neuro.dash.v1", retry_s=0.5, log_tail=LOG_N):
        self.prefix, self.retry_s, self.log_tail = prefix, retry_s, log_tail
        self.b = {}
        self._look = 0.0
        self.gen = None
        self.restarts = 0
        self.f_seq = self.s_seq = 0
        self.next_line = None
        self.lost_lines = 0            # lines overwritten before this reader got them (fell behind > LOG_N)
        self.torn_retries = 0
        self.dst = np.empty(FRAME_SHAPE, np.uint8)

    def attach(self):
        """True once the three blocks are open; a failed look is retried after retry_s."""
        if len(self.b) == 3:
            return True
        now = time.perf_counter()
        if now < self._look:
            return False
        self._look = now + self.retry_s
        try:
            for k in ("frame", "state", "log"):
                if k not in self.b:
                    self.b[k] = Block(name_of(self.prefix, k), SIZES[k], readonly=True)
        except FileNotFoundError:
            return False
        self._check_gen()
        return True

    def _check_gen(self):
        g = int(self.b["state"].h[W_GEN])
        if g != self.gen:
            if self.gen is not None:
                self.restarts += 1
            self.gen = g
            head = int(self.b["log"].h[W_SEQ])
            if self.next_line is None:
                self.next_line = max(1, head - self.log_tail + 1)
            self.f_seq = self.s_seq = 0

    def bot(self):
        """-> (alive, ack, tick, heartbeat age ms)."""
        h = self.b["state"].h
        age = (time.perf_counter_ns() - int(h[W_B])) / 1e6
        return age * 1e6 < FRESH_NS, int(h[W_A]), int(h[W_TICK]), age

    def _seqlocked(self, blk, last, copy, tries=3):
        h = blk.h
        for _ in range(tries):
            s0 = int(h[W_SEQ])
            if s0 == last or s0 & 1:
                return None
            out = copy()
            tick, t_ns = int(h[W_TICK]), int(h[W_TNS])
            if int(h[W_SEQ]) == s0:
                return s0, out, tick, t_ns
            self.torn_retries += 1
        return None

    def frame(self):
        """-> (tick, t_ns, picture) for a frame not yet returned, else None (the picture is this reader's buffer)."""
        self._check_gen()
        b = self.b["frame"]
        src = np.ndarray(FRAME_SHAPE, np.uint8, b.buf, HDR)
        r = self._seqlocked(b, self.f_seq, lambda: np.copyto(self.dst, src))
        if r is None:
            return None
        self.f_seq = r[0]
        return r[2], r[3], self.dst

    def state(self):
        """-> (tick, t_ns, bytes) for a snapshot not yet returned, else None."""
        self._check_gen()
        b = self.b["state"]

        def copy():
            n = struct.unpack_from("<I", b.buf, 40)[0]
            return bytes(b.buf[HDR:HDR + min(n, SIZES["state"] - HDR)])
        r = self._seqlocked(b, self.s_seq, copy)
        if r is None:
            return None
        self.s_seq = r[0]
        return r[2], r[3], r[1]

    def lines(self):
        """-> [(number, text, cut)] every line since the last call; lines overwritten meanwhile are counted in
        `lost_lines` (never returned twice, never silently skipped)."""
        self._check_gen()
        b = self.b["log"]
        head = int(b.h[W_SEQ])
        out = []
        k = self.next_line
        if head - k + 1 > LOG_N:                       # fell behind by more than the ring
            self.lost_lines += head - LOG_N + 1 - k
            k = head - LOG_N + 1
        while k <= head:
            off = HDR + ((k - 1) % LOG_N) * LOG_S
            s0 = struct.unpack_from("<Q", b.buf, off)[0]
            if s0 < 2 * k:                               # a hole (head is set after the slot is done): lost
                self.lost_lines += 1
                k += 1
                continue
            if s0 > 2 * k:                               # overwritten by a later line before we got it
                self.lost_lines += 1
                k += 1
                continue
            ln, cut = struct.unpack_from("<II", b.buf, off + 8)
            raw = bytes(b.buf[off + 16:off + 16 + min(ln, LOG_S - 16)])
            if struct.unpack_from("<Q", b.buf, off)[0] != s0:
                self.lost_lines += 1
                k += 1
                continue
            out.append((k, raw.decode("utf-8", "replace"), bool(cut)))
            k += 1
        self.next_line = k
        return out

    def close(self):
        for blk in self.b.values():
            blk.close()
        self.b = {}


class Dashboard:
    """The cmd block's writer (one dashboard process at a time)."""

    def __init__(self, prefix="neuro.dash.v1"):
        self.blk = Block(name_of(prefix, "cmd"), SIZES["cmd"], create=True)
        self.blk.init(time.time_ns(), seqlock=False)               # numbering goes on in a block the bot kept alive
        self.n = int(self.blk.h[W_SEQ])
        self.beat(False)

    def beat(self, want_frame):
        self.blk.h[W_A] = int(bool(want_frame))
        self.blk.h[W_TNS] = time.perf_counter_ns()

    def send(self, kind, arg=""):
        n = self.n + 1
        b = self.blk
        off = HDR + ((n - 1) % CMD_N) * CMD_S
        sl = np.ndarray((1,), np.uint64, b.buf, off)
        raw = arg.encode("utf-8")[:CMD_ARG]
        sl[0] = 2 * n - 1
        struct.pack_into("<IIq", b.buf, off + 8, KINDS.index(kind), len(raw), time.perf_counter_ns())
        b.buf[off + 24:off + 24 + len(raw)] = raw
        sl[0] = 2 * n
        b.h[W_SEQ] = n
        self.n = n
        return n

    def close(self):
        self.blk.close()
