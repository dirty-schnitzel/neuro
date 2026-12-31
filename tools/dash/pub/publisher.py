"""PROTOTYPE (PLAN-dashboard, not built in neuro/): the bot's side of the dashboard link - named shared-memory blocks,
no thread, no socket, nothing that can wait on the dashboard.

Blocks (names `<prefix>.<block>`, prefix default "neuro.dash.v1"; Windows named file mappings in the session's
namespace). ONE WRITER PER BLOCK, so an elevated bot and a non-elevated dashboard never need to write into each
other's objects:
  frame  bot writes:  64 B header + 768 x 1366 x 3 BGR picture; a seqlock (seq odd while writing)
  state  bot writes:  64 B header + a snapshot (JSON bytes, up to STATE_MAX); a seqlock. The header also holds the
                      command ack (the last command number acted on) and a heartbeat (perf_counter_ns), written
                      as single aligned 8-byte stores outside the seqlock
  log    bot writes:  64 B header (seq = the last line number written) + LOG_N slots of LOG_S bytes; each slot has
                      its own seqlock word (2k-1 while line k is written, 2k when done): a late reader gets the last
                      LOG_N lines, a reader that fell behind by more than LOG_N lines KNOWS how many it lost
  cmd    DASHBOARD writes: 64 B header (seq = the last command number; t_ns = the dashboard's heartbeat; `a` =
                      "frames wanted") + CMD_N command slots (per-slot seqlock as the log's): number, kind, time, arg.
                      Created by the dashboard; the bot opens it (read-write not needed: it only reads it) when it
                      exists, looking again once a second when it does not.

Header (little-endian, 64 B): magic 4s | version u32 | gen u64 (the writer's boot id) | seq u64 | tick u64 |
t_ns i64 | len u32 | pid u32 | a u64 | b u64.  state: a = ack (last command number acted on), b = heartbeat ns.

Publisher's per-tick calls: `frame(img, tick)` (copies only when a dashboard asked for frames and its heartbeat is
fresh, unless `always=True`), `state(bytes, tick)`, `log(line)`, `poll(tick)` -> new commands [(n, kind, arg)] and
the heartbeat; `ack(n)` after acting. A module, not a script: tools/dash/pub/measure.py and lifecycle.py run it.
"""
import _winapi
import mmap
import os
import struct
import time

import numpy as np

MAGIC = b"NDB1"
VERSION = 1
HDR = 64
FRAME_SHAPE = (768, 1366, 3)
STATE_MAX = 64 * 1024
LOG_N, LOG_S = 1024, 512                 # 1024 lines of up to 512 - 16 bytes (longer lines are cut, flagged)
CMD_N, CMD_S = 64, 256
CMD_ARG = CMD_S - 24
FRESH_NS = 1_000_000_000                 # a heartbeat older than this = the other side is gone / hung
STALE_NS = 2_000_000_000                 # at the bot's FIRST sight of a cmd block: older commands are not acted on
KINDS = ("hunt", "stop", "rec_start", "rec_stop", "mark", "mode", "note", "abort", "quit")

SIZES = {"frame": HDR + int(np.prod(FRAME_SHAPE)), "state": HDR + STATE_MAX,
         "log": HDR + LOG_N * LOG_S, "cmd": HDR + CMD_N * CMD_S}

# header u64 word indexes (np.uint64 view over the first 64 bytes)
W_GEN, W_SEQ, W_TICK, W_TNS, W_A, W_B = 1, 2, 3, 4, 6, 7


def name_of(prefix, block):
    return f"{prefix}.{block}"


class Block:
    """A named mapping. `readonly`: opened with FILE_MAP_READ only (what a non-elevated reader can be granted on an
    elevated writer's object). `create`: create when missing; an existing one (another process still holds it:
    an old bot's block kept alive by a dashboard) is opened and reused."""

    def __init__(self, name, size, create=False, readonly=False):
        self.name, self.size, self.created = name, size, False
        try:
            h = _winapi.OpenFileMapping(_winapi.FILE_MAP_READ, False, name)      # exists? (no side effect)
            _winapi.CloseHandle(h)
            exists = True
        except FileNotFoundError:
            exists = False
        if not exists and not create:
            raise FileNotFoundError(name)
        if not exists:
            h = _winapi.CreateFileMapping(_winapi.INVALID_HANDLE_VALUE, _winapi.NULL, _winapi.PAGE_READWRITE,
                                          (size >> 32) & 0xFFFFFFFF, size & 0xFFFFFFFF, name)
            self.created = _winapi.GetLastError() != _winapi.ERROR_ALREADY_EXISTS
            try:
                self.mm = mmap.mmap(-1, size, tagname=name)
            finally:
                _winapi.CloseHandle(h)
        else:
            self.mm = mmap.mmap(-1, size, tagname=name, access=mmap.ACCESS_READ if readonly else mmap.ACCESS_WRITE)
        self.buf = memoryview(self.mm)
        self.h = np.ndarray((8,), np.uint64, self.buf, 0)          # header words (read-only view if readonly)

    def init(self, gen, keep_seq=True, seqlock=True):
        """The writer takes the block: magic, version, its generation; seq kept (a reused block's readers see the
        numbers go on) unless keep_seq=False."""
        if self.buf.readonly:
            raise PermissionError("read-only block")
        struct.pack_into("<4sI", self.buf, 0, MAGIC, VERSION)
        struct.pack_into("<I", self.buf, 44, os.getpid())
        if not keep_seq or (seqlock and self.h[W_SEQ] & 1):         # a writer that died mid-write left it odd
            self.h[W_SEQ] = (int(self.h[W_SEQ]) + 1) & ~1 if keep_seq else 0
        self.h[W_GEN] = gen

    def ok(self):
        return bytes(self.buf[0:4]) == MAGIC and struct.unpack_from("<I", self.buf, 4)[0] == VERSION

    def close(self):
        self.h = None
        self.buf.release()
        self.mm.close()


class Publisher:
    def __init__(self, prefix="neuro.dash.v1", always_frame=False):
        self.prefix, self.always_frame = prefix, always_frame
        self.gen = time.time_ns()
        self.b = {k: Block(name_of(prefix, k), SIZES[k], create=True) for k in ("frame", "state", "log")}
        for k, blk in self.b.items():
            blk.init(self.gen, seqlock=(k != "log"))   # log: seq = a line count
        self.fimg = np.ndarray(FRAME_SHAPE, np.uint8, self.b["frame"].buf, HDR)
        self.line_n = int(self.b["log"].h[W_SEQ])                    # a reused log block: numbering goes on
        self.cmd = None
        self._cmd_look = 0
        self._cmd_gen = None
        self.acted = 0
        self.want_frame = False

    # ---- frame
    def frame(self, img, tick):
        if not (self.always_frame or self.want_frame):
            return False
        b = self.b["frame"]
        h = b.h
        h[W_SEQ] += 1
        np.copyto(self.fimg, img)
        h[W_TICK] = tick
        h[W_TNS] = time.perf_counter_ns()
        h[W_SEQ] += 1
        return True

    # ---- state
    def state(self, data: bytes, tick):
        b = self.b["state"]
        n = len(data)
        if n > STATE_MAX:
            raise ValueError(f"snapshot {n} B > {STATE_MAX}")
        h = b.h
        h[W_SEQ] += 1
        b.buf[HDR:HDR + n] = data
        struct.pack_into("<I", b.buf, 40, n)
        h[W_TICK] = tick
        h[W_TNS] = time.perf_counter_ns()
        h[W_SEQ] += 1

    # ---- log
    def log(self, line: str):
        b = self.b["log"]
        raw = line.encode("utf-8", "replace")
        cut = len(raw) > LOG_S - 16
        if cut:
            raw = raw[:LOG_S - 16]
        k = self.line_n + 1
        off = HDR + ((k - 1) % LOG_N) * LOG_S
        sl = np.ndarray((1,), np.uint64, b.buf, off)
        sl[0] = 2 * k - 1
        struct.pack_into("<II", b.buf, off + 8, len(raw), int(cut))
        b.buf[off + 16:off + 16 + len(raw)] = raw
        sl[0] = 2 * k
        b.h[W_SEQ] = k
        self.line_n = k

    # ---- commands
    def poll(self, tick):
        """Once a tick and between hunts: the heartbeat + ack; the commands the dashboard wrote since the last poll.
        No dashboard: the cmd block is looked for once a second (an OpenFileMapping that fails)."""
        st = self.b["state"].h
        st[W_B] = time.perf_counter_ns()
        st[W_A] = self.acted
        if self.cmd is None:
            now = time.perf_counter()
            if now < self._cmd_look:
                return []
            self._cmd_look = now + 1.0
            try:
                self.cmd = Block(name_of(self.prefix, "cmd"), SIZES["cmd"], readonly=True)
            except FileNotFoundError:
                return []
        c = self.cmd
        gen, head = int(c.h[W_GEN]), int(c.h[W_SEQ])
        fresh = time.perf_counter_ns() - int(c.h[W_TNS]) < FRESH_NS
        self.want_frame = bool(c.h[W_A]) and fresh
        if gen != self._cmd_gen:                     # first sight of a cmd block: commands older than STALE_NS
            if self._cmd_gen is None:                # (clicked before this bot ran) are skipped, never acted on
                now_ns = time.perf_counter_ns()
                for n in range(max(1, head - CMD_N + 1), head + 1):
                    off = HDR + ((n - 1) % CMD_N) * CMD_S
                    if now_ns - struct.unpack_from("<q", c.buf, off + 16)[0] > STALE_NS:
                        self.acted = max(self.acted, n)
                st[W_A] = self.acted
            self._cmd_gen = gen
        out = []
        if head > self.acted:
            for n in range(max(self.acted + 1, head - CMD_N + 1), head + 1):
                off = HDR + ((n - 1) % CMD_N) * CMD_S
                s0 = struct.unpack_from("<Q", c.buf, off)[0]
                if s0 != 2 * n:
                    break                            # not finished yet: next poll
                kind, ln, t_ns = struct.unpack_from("<IIq", c.buf, off + 8)
                arg = bytes(c.buf[off + 24:off + 24 + min(ln, CMD_ARG)])
                if struct.unpack_from("<Q", c.buf, off)[0] != s0:
                    break
                out.append((n, KINDS[kind] if kind < len(KINDS) else kind, arg.decode("utf-8", "replace"), t_ns))
        return out

    def ack(self, n):
        self.acted = max(self.acted, n)
        self.b["state"].h[W_A] = self.acted

    def close(self):
        for blk in self.b.values():
            blk.close()
        if self.cmd is not None:
            self.cmd.close()
