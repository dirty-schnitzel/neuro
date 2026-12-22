"""The channel between the bot and the dashboard (PLAN-dashboard.md D1): four blocks of named shared memory. The bot
never waits on the dashboard - no thread, no socket, no lock shared by the two processes - and runs the same without
one. No Qt here: the bot and the dashboard both import this file, and nothing else of each other.

ONE WRITER A BLOCK (names `<prefix>.<block>`, PREFIX by default; Windows file mappings of the login session):
  state  the bot        a header (below) and one JSON snapshot a tick, up to STATE_MAX bytes
  log    the bot        a ring of the last LOG_N slots of LOG_S bytes: every `say` line, numbered by slot (a line
                        longer than a slot goes on in the next one: nothing is cut)
  frame  the picture's  1366x768 BGR with its tick, OR (card mode, D6) the card's own bytes of the game window: 768
         owner          rows x 1368 columns x 2 (YUYV from the even column at or left of the window's x); copied only
                        while a dashboard asks for frames; the named event `<prefix>.frame.event` is set after each
  cmd    the dashboard  a ring of CMD_N commands (number, kind, time, argument), "frames wanted", its heartbeat

THE COMMON HEADER, 64 bytes of little-endian words (the W_ numbers): magic + version | the writer's start number |
seq | tick | time | length + process id | a | b. `time` = perf_counter_ns: one clock for every process of the PC.
seq is A SEQLOCK in state and frame: odd while the writer writes, +2 a write; a reader copies and takes the copy only
when seq was even and the same before and after. In log and cmd seq is the last number written, and every slot has a
seqlock word of its own (2k - 1 while number k is written, 2k when it is done). Tick 0 = nothing published yet.
  state: a = THE ACK, the last command number the bot is done with; b = the bot's heartbeat
  cmd:   a = frames wanted; time = the dashboard's heartbeat
  frame: the length word = the FORM (F_BGR / F_CARD, + F_UNSEEN: the game window not seen now, cut at its last place;
         + F_CORNER: never found yet, the card frame's top-right 1366x768 cut instead); card form: tick = the card
         frame's number, time = its ARRIVAL, a / b = the window's x / y
THE STATE HEADER'S SECOND PART (the X_ numbers, from byte 64), single aligned words, written outside the seqlock:
  status  the program, the phase, "keys up" (no key of the bot's is down and none will be pressed before the phase
          changes), a recording runs, F10's mode (`pack_status`) | since when that phase
  about   a small JSON with a seqlock of its own: the program, the character's file and whether it reads, the map ...
  the time of the last command acted on (a restarted bot does not act on it again)

LIFE. A block lives while any process holds it, so a killed bot's blocks stay readable to the dashboard and A
RESTARTED BOT TAKES THEM OVER: their numbers go on, the start number is new. `owner()` holds a named mutex for as long
as the process lives: a second writer of the same blocks gets Taken (two bots, two dashboards). A command older than
STALE_NS when the bot first sees the commands is skipped; the frames stop FRESH_NS after the dashboard's last beat.
Any process of the user can write the blocks (the plan's M1): accepted.

The bot: `Publisher` (frame, card, state, log, watch, poll, ack, status, about). The dashboard: `Reader` (frame, state,
lines, bot), `Commands` (send, beat) and `Frames` (the card form, for the picture's own thread: `wait` on the event,
`read`). Measured: tools/dash/gate_channel.py, tools/dash/card/gate_6a.py.
"""
import _winapi
import ctypes
import json
import mmap
import os
import struct
import threading
import time

import numpy as np

PREFIX = "neuro.dash.v1"
MAGIC = b"NDB1"
VERSION = 1
HDR = 64
STATE_AT = 2048                         # the snapshot's first byte in `state`: after both headers and `about`
ABOUT_AT, ABOUT_MAX = 128, STATE_AT - 128
STATE_MAX = 16 * 1024
FRAME_SHAPE = (768, 1366, 3)
LOG_N, LOG_S, LOG_TEXT = 1024, 512, 512 - 16
CMD_N, CMD_S, CMD_ARG = 64, 256, 256 - 24
FRESH_NS = 1_000_000_000                # a heartbeat older than this: the other side is gone, hung or busy
STALE_NS = 2_000_000_000                # at the bot's first sight of the commands: older ones are skipped
LOOK_S = 1.0                            # the bot looks for a dashboard's block this often
KINDS = ("hunt", "stop", "rec_start", "rec_stop", "mark", "mode", "flag", "abort", "quit",
         "control", "pc_view")         # (only appended; both: "on" / "off", empty = switch - PLAN-card-hunt C2-C4, C9)
PROGRAMS = ("none", "serve", "record", "replay")
PHASES = ("none", "starting up", "idle", "hunt starting", "hunting", "paused", "hunt ending", "marking a platform",
          "lie detector", "siren", "recording", "recording ending", "gone", "observing", "waiting for the game window",
          "asking the map", "control")  # (only appended: a dashboard of another age reads the numbers it knows)
CARD_SHAPE = (768, 1368, 2)             # the card form: the game window's rows, from the even column at or left of its x
F_BGR, F_CARD, F_CORNER, F_UNSEEN = 0, 1, 0x100, 0x200   # the frame block's form word
CORNER = (1920 - 1366, 0)               # the card frame's top-right 1366x768: where the user keeps the game's window
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateEventW.restype = ctypes.c_void_p
k32.CreateEventW.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_wchar_p)
k32.SetEvent.argtypes = (ctypes.c_void_p,)
k32.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint)
k32.CloseHandle.argtypes = (ctypes.c_void_p,)


def frame_event(prefix: str) -> int:
    """The frame block's named event (auto-reset: it wakes the one thread that waits), made or opened. (Not the block's
    own name: events and mappings share one name space.)"""
    h = k32.CreateEventW(None, 0, 0, f"Local\\{prefix}.frame.event")
    if not h:
        raise OSError(f"CreateEvent {ctypes.get_last_error()}")
    return h
MODES = ("auto", "platform")

W_GEN, W_SEQ, W_TICK, W_TNS, W_A, W_B = 1, 2, 3, 4, 6, 7
X_STATUS, X_SINCE, X_ABOUT, X_LEN, X_ACTED = 0, 1, 2, 3, 4
BLOCKS = ("frame", "state", "log")      # the bot's
SIZES = {"frame": HDR + int(np.prod(FRAME_SHAPE)), "state": STATE_AT + STATE_MAX, "log": HDR + LOG_N * LOG_S,
         "cmd": HDR + CMD_N * CMD_S}


class Taken(RuntimeError):
    """Another live process writes these blocks."""


def owner(name: str) -> int:
    """The right to write: a named mutex, gone with the process however it ends. -> its handle; Taken when another
    process (or this one) holds it."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.restype, k.CreateMutexW.argtypes = ctypes.c_void_p, (ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p)
    h = k.CreateMutexW(None, 0, name)
    err = ctypes.get_last_error()
    if not h or err == 183:                                 # 183: it exists; no handle: it exists and is not ours
        if h:
            _winapi.CloseHandle(h)
        raise Taken(name)
    return h


class Block:
    """A named mapping. `create`: made when missing; one that exists (a dashboard keeps a dead bot's alive) is
    opened. `readonly`: FILE_MAP_READ only."""

    def __init__(self, name: str, size: int, create: bool = False, readonly: bool = False):
        self.name, self.created = name, False
        try:
            _winapi.CloseHandle(_winapi.OpenFileMapping(_winapi.FILE_MAP_READ, False, name))
        except FileNotFoundError:
            if not create:
                raise
            self.created, readonly = True, False            # (mmap below makes it: zeros)
        self.mm = mmap.mmap(-1, size, tagname=name, access=mmap.ACCESS_READ if readonly else mmap.ACCESS_WRITE)
        self.buf = memoryview(self.mm)
        self.h = np.ndarray((8,), np.uint64, self.buf, 0)
        self.x = np.ndarray((8,), np.uint64, self.buf, HDR)

    def init(self, gen: int, seqlock: bool) -> None:
        """The writer takes the block: its start number and process id; the numbers go on in one that existed."""
        struct.pack_into("<I", self.buf, 44, os.getpid())
        if seqlock and int(self.h[W_SEQ]) & 1:              # a writer that died while it wrote left it odd
            self.h[W_SEQ] += 1
        self.h[W_GEN] = gen
        struct.pack_into("<4sI", self.buf, 0, MAGIC, VERSION)

    def ok(self) -> bool:
        return bytes(self.buf[0:4]) == MAGIC and struct.unpack_from("<I", self.buf, 4)[0] == VERSION

    @property
    def pid(self) -> int:
        return struct.unpack_from("<I", self.buf, 44)[0]

    def close(self) -> None:
        self.h = self.x = None
        self.buf.release()
        self.mm.close()


def later_than(blk: Block) -> int:
    """A start number no other start on this PC had: the performance counter (the wall clock stands still for up to
    16 ms on Windows: two starts in one such step got one number)."""
    return max(time.perf_counter_ns(), int(blk.h[W_GEN]) + 1)


def pack_status(program="none", phase="none", keys_up=False, rec=False, mode="auto") -> int:
    return (PHASES.index(phase) | PROGRAMS.index(program) << 8 | bool(keys_up) << 16 | bool(rec) << 17
            | MODES.index(mode) << 18)


def unpack_status(w: int) -> dict:
    at = lambda names, i: names[i] if i < len(names) else "?"           # noqa: E731
    return {"program": at(PROGRAMS, w >> 8 & 0xFF), "phase": at(PHASES, w & 0xFF), "keys_up": bool(w >> 16 & 1),
            "rec": bool(w >> 17 & 1), "mode": at(MODES, w >> 18 & 3)}


class Publisher:
    """The bot's side. Not for two threads at once, but for `log` (a line may come from any of the bot's threads) and
    `watch` (a card program's reader thread beats while its loop polls the commands)."""

    def __init__(self, prefix: str = PREFIX):
        self.prefix, self._own = prefix, owner(prefix + ".bot")
        self.b = {}
        try:
            for k in BLOCKS:
                self.b[k] = Block(f"{prefix}.{k}", SIZES[k], create=True)
        except OSError:
            self.close()
            raise
        self.gen = later_than(self.b["state"])
        for k, blk in self.b.items():
            blk.init(self.gen, seqlock=k != "log")
        if int(self.b["state"].x[X_ABOUT]) & 1:
            self.b["state"].x[X_ABOUT] += 1
        self.fimg = np.ndarray(FRAME_SHAPE, np.uint8, self.b["frame"].buf, HDR)
        self.fcard = np.ndarray(CARD_SHAPE, np.uint8, self.b["frame"].buf, HDR)
        self.event = frame_event(prefix)
        self.slot = int(self.b["log"].h[W_SEQ])             # (a block taken over: the numbering goes on)
        self.lock, self._open = threading.Lock(), threading.Lock()
        self.cmd, self._look, self._gen = None, 0.0, None
        self.seen = 0                                       # the last command handed out
        self.want_frame = self.watched = False              # a dashboard with a fresh beat: asks for frames / is there
        for k in ("frame", "state"):                        # the dead bot's last picture and snapshot are not ours
            h = self.b[k].h
            h[W_SEQ] += 1
            h[W_TICK] = 0
            h[W_SEQ] += 1
        self.status(pack_status())
        self.about({})

    # ---- what the bot shows
    def frame(self, img, tick: int) -> bool:
        if not self.want_frame:
            return False
        b = self.b["frame"]
        b.h[W_SEQ] += 1
        np.copyto(self.fimg, img)
        struct.pack_into("<I", b.buf, 40, F_BGR)
        b.h[W_TICK] = tick
        b.h[W_TNS] = time.perf_counter_ns()
        b.h[W_SEQ] += 1
        k32.SetEvent(self.event)
        return True

    def card(self, cut, n: int, arrival: float, x: int, y: int, seen: bool = True, corner: bool = False) -> bool:
        """The card form (D6): `cut` = the game window's rows from the even column at or left of x (up to 1368 columns;
        at the frame's right edge 1366), the card frame's number `n`, its arrival (perf_counter s), the window's place;
        `seen` False = not seen now; `corner` = the corner's cut, not a place it was found at. Only while a dashboard
        asks (`watch`)."""
        if not self.want_frame:
            return False
        b = self.b["frame"]
        b.h[W_SEQ] += 1
        np.copyto(self.fcard[:, :cut.shape[1]], cut)
        struct.pack_into("<I", b.buf, 40, F_CARD | (0 if seen else F_UNSEEN) | (F_CORNER if corner else 0))
        b.h[W_TICK] = n
        b.h[W_TNS] = int(arrival * 1e9)
        b.h[W_A], b.h[W_B] = x, y
        b.h[W_SEQ] += 1
        k32.SetEvent(self.event)
        return True

    def state(self, data: bytes, tick: int) -> None:
        n = len(data)
        if n > STATE_MAX:
            raise ValueError(f"a snapshot of {n} bytes, over {STATE_MAX}")
        b = self.b["state"]
        h = b.h
        h[W_SEQ] += 1
        b.buf[STATE_AT:STATE_AT + n] = data
        struct.pack_into("<I", b.buf, 40, n)
        h[W_TICK] = tick
        h[W_TNS] = time.perf_counter_ns()
        h[W_SEQ] += 1

    def status(self, word: int) -> None:
        x = self.b["state"].x
        x[X_SINCE] = time.perf_counter_ns()
        x[X_STATUS] = word

    def about(self, d: dict) -> None:
        raw = json.dumps(d, default=str).encode()
        if len(raw) > ABOUT_MAX:
            raise ValueError(f"`about` is {len(raw)} bytes, over {ABOUT_MAX}")
        b = self.b["state"]
        b.x[X_ABOUT] += 1
        b.buf[ABOUT_AT:ABOUT_AT + len(raw)] = raw
        b.x[X_LEN] = len(raw)
        b.x[X_ABOUT] += 1

    def log(self, line: str) -> None:
        raw = line.encode("utf-8", "replace")
        with self.lock:
            if not self.b:
                return                                      # (closed: a filing's last words)
            b = self.b["log"]
            for at in range(0, max(len(raw), 1), LOG_TEXT):
                part, k = raw[at:at + LOG_TEXT], self.slot + 1
                off = HDR + (k - 1) % LOG_N * LOG_S
                word = np.ndarray((1,), np.uint64, b.buf, off)
                word[0] = 2 * k - 1
                struct.pack_into("<II", b.buf, off + 8, len(part), int(at + LOG_TEXT < len(raw)))
                b.buf[off + 16:off + 16 + len(part)] = part
                word[0] = 2 * k
                b.h[W_SEQ] = self.slot = k

    # ---- what the dashboard asks
    def beat(self) -> None:
        self.b["state"].h[W_B] = time.perf_counter_ns()

    def watch(self) -> bool:
        """The heartbeat and whether a dashboard watches / asks for frames, without its commands (a card program's
        reader thread, every frame). With no dashboard its block is looked for once every LOOK_S. -> the block is open."""
        self.beat()
        if self.cmd is None:
            with self._open:                                # (a card program: its reader's thread and its loop)
                now = time.perf_counter()
                if self.cmd is None and now < self._look:
                    return False
                self._look = now + LOOK_S
                try:
                    self.cmd = self.cmd or Block(f"{self.prefix}.cmd", SIZES["cmd"], readonly=True)
                except OSError:
                    return False
        c = self.cmd
        self.watched = time.perf_counter_ns() - int(c.h[W_TNS]) < FRESH_NS
        self.want_frame = self.watched and bool(c.h[W_A])
        return True

    def poll(self) -> list:
        """The heartbeat, whether frames are wanted, and the commands written since the last call, in their order:
        [(number, kind, argument, time)]. With no dashboard its block is looked for once every LOOK_S."""
        if not self.watch():
            return []
        c, now = self.cmd, time.perf_counter_ns()
        gen, head = int(c.h[W_GEN]), int(c.h[W_SEQ])
        if gen != self._gen:
            if not c.ok():
                return []
            done = int(self.b["state"].x[X_ACTED])          # ours, or the bot's before us
            first, self._gen = self._gen is None, gen
            if head < self.seen:                            # (its numbers began again)
                self.seen = 0
            skip = 0
            for n in range(max(1, head - CMD_N + 1), head + 1):
                t = struct.unpack_from("<q", c.buf, HDR + (n - 1) % CMD_N * CMD_S + 16)[0]
                if t <= done or (first and now - t > STALE_NS):
                    skip = n
            self.seen = max(self.seen, skip)
            self.b["state"].h[W_A] = self.seen
        out = []
        for n in range(max(self.seen + 1, head - CMD_N + 1), head + 1):
            off = HDR + (n - 1) % CMD_N * CMD_S
            word = struct.unpack_from("<Q", c.buf, off)[0]
            kind, ln, t = struct.unpack_from("<IIq", c.buf, off + 8)
            arg = bytes(c.buf[off + 24:off + 24 + min(ln, CMD_ARG)])
            if word != 2 * n or struct.unpack_from("<Q", c.buf, off)[0] != word:
                break                                       # being written: at the next poll
            self.seen = n
            out.append((n, KINDS[kind] if kind < len(KINDS) else f"kind {kind}", arg.decode("utf-8", "replace"), t))
        return out

    def ack(self, n: int, t_ns: int = 0) -> None:
        """The bot is done with the commands up to `n` (written at `t_ns`)."""
        b = self.b["state"]
        if t_ns:
            b.x[X_ACTED] = max(int(b.x[X_ACTED]), t_ns)
        b.h[W_A] = n

    def close(self) -> None:
        with getattr(self, "lock", threading.Lock()):
            blocks, self.b = self.b, {}
            self.fimg = self.fcard = None
            if getattr(self, "event", None):
                k32.CloseHandle(self.event)
                self.event = None
            for blk in blocks.values():
                blk.close()
            if getattr(self, "cmd", None) is not None:
                self.cmd.close()
                self.cmd = None
            if self._own:
                _winapi.CloseHandle(self._own)
                self._own = 0


class Reader:
    """The dashboard's eyes: the bot's three blocks, read-only, opened when they appear (looked for every `retry_s`).
    A bot that restarts is noticed by its start number (`restarts`). `frame`, `state` and `lines` give what was not
    given yet."""

    def __init__(self, prefix: str = PREFIX, retry_s: float = 0.5, log_tail: int = LOG_N):
        self.prefix, self.retry_s, self.log_tail = prefix, retry_s, log_tail
        self.b, self._look = {}, 0.0
        self.gen, self.restarts = None, 0
        self.f_seq = self.s_seq = 0
        self.next_slot = None
        self.lost_lines = 0             # slots overwritten before we read them (over LOG_N behind)
        self.torn = 0                   # copies thrown away and made again
        self._part = b""
        self.dst = np.empty(FRAME_SHAPE, np.uint8)

    def attach(self) -> bool:
        if len(self.b) == len(BLOCKS):
            return True
        now = time.perf_counter()
        if now < self._look:
            return False
        self._look = now + self.retry_s
        try:
            for k in BLOCKS:
                if k not in self.b:
                    blk = Block(f"{self.prefix}.{k}", SIZES[k], readonly=True)
                    if not blk.ok():                        # (made this moment, or another version's)
                        blk.close()
                        return False
                    self.b[k] = blk
        except OSError:
            return False
        self._src = np.ndarray(FRAME_SHAPE, np.uint8, self.b["frame"].buf, HDR)
        self._same_bot()
        return True

    def _same_bot(self) -> None:
        g = int(self.b["state"].h[W_GEN])
        if g != self.gen:
            self.restarts += self.gen is not None
            self.gen = g
            if self.next_slot is None:
                self.next_slot = max(1, int(self.b["log"].h[W_SEQ]) - self.log_tail + 1)

    def bot(self) -> dict:
        """The header: alive (its heartbeat is fresh), age_ms, ack, pid, the status' parts, since_ms (the phase's)."""
        self._same_bot()
        b = self.b["state"]
        now = time.perf_counter_ns()
        age = now - int(b.h[W_B])
        return {"alive": age < FRESH_NS, "age_ms": age / 1e6, "ack": int(b.h[W_A]), "pid": b.pid, "start": self.gen,
                **unpack_status(int(b.x[X_STATUS])), "since_ms": (now - int(b.x[X_SINCE])) / 1e6}

    def about(self) -> dict | None:
        b = self.b["state"]
        for _ in range(3):
            s0 = int(b.x[X_ABOUT])
            raw = bytes(b.buf[ABOUT_AT:ABOUT_AT + min(int(b.x[X_LEN]), ABOUT_MAX)])
            if not s0 & 1 and int(b.x[X_ABOUT]) == s0:
                return json.loads(raw) if raw else {}
        return None

    def _read(self, blk, last, copy):
        h = blk.h
        for _ in range(3):
            s0 = int(h[W_SEQ])
            if s0 == last or s0 & 1:
                return None
            out, tick, t = copy(), int(h[W_TICK]), int(h[W_TNS])
            if int(h[W_SEQ]) == s0:
                return s0, tick, t, out
            self.torn += 1
        return None

    def frame(self):
        """-> (tick, time, picture: this reader's own buffer) or None. The BGR form only: the card form is `Frames`'."""
        self._same_bot()
        blk = self.b["frame"]
        if struct.unpack_from("<I", blk.buf, 40)[0] & 0xFF != F_BGR:
            return None

        def copy():
            np.copyto(self.dst, self._src)
            return struct.unpack_from("<I", blk.buf, 40)[0] & 0xFF      # (inside the seqlock: the form copied)
        r = self._read(blk, self.f_seq, copy)
        if r is None:
            return None
        self.f_seq = r[0]
        return (r[1], r[2], self.dst) if r[1] and r[3] == F_BGR else None

    def form(self) -> int:
        """The frame block's form word as it is now (F_BGR / F_CARD, + F_CORNER, F_UNSEEN)."""
        return struct.unpack_from("<I", self.b["frame"].buf, 40)[0]

    def state(self):
        """-> (tick, time, the snapshot's bytes) or None."""
        self._same_bot()
        b = self.b["state"]
        r = self._read(b, self.s_seq,
                       lambda: bytes(b.buf[STATE_AT:STATE_AT + min(struct.unpack_from("<I", b.buf, 40)[0], STATE_MAX)]))
        if r is None:
            return None
        self.s_seq = r[0]
        return (r[1], r[2], r[3]) if r[1] else None

    def lines(self) -> list:
        """-> [(the number of its last slot, text)]; what was overwritten before we came is counted, never skipped in
        silence."""
        self._same_bot()
        b = self.b["log"]
        head, k, out = int(b.h[W_SEQ]), self.next_slot, []
        if head - k + 1 > LOG_N:
            self.lost_lines += head - LOG_N + 1 - k
            k, self._part = head - LOG_N + 1, b""
        while k <= head:
            off = HDR + (k - 1) % LOG_N * LOG_S
            word = struct.unpack_from("<Q", b.buf, off)[0]
            n, more = struct.unpack_from("<II", b.buf, off + 8)
            raw = bytes(b.buf[off + 16:off + 16 + min(n, LOG_TEXT)])
            if word != 2 * k or struct.unpack_from("<Q", b.buf, off)[0] != word:
                self.lost_lines += 1                        # overwritten while we read
                self._part = b""
            else:
                self._part += raw
                if not more:
                    out.append((k, self._part.decode("utf-8", "replace")))
                    self._part = b""
            k += 1
        self.next_slot = k
        return out

    def close(self) -> None:
        self._src = None
        for blk in self.b.values():
            blk.close()
        self.b = {}


class Frames:
    """The dashboard's picture thread: the `frame` block and its event, read-only, for ONE thread. `open()` when the
    block exists (looked for every `retry_s`); `wait(ms)` until the event or the time; `read()` -> the newest picture
    not read yet or None: {"seq", "form": "card" | "bgr", "n", "t" (arrival / write, perf_counter s), "x", "y",
    "corner", "seen", "cut": this reader's own (768, 1368, 2) copy (card form only)}. A restarted owner writes into the same block."""

    def __init__(self, prefix: str = PREFIX, retry_s: float = 0.25):
        self.prefix, self.retry_s, self._look = prefix, retry_s, 0.0
        self.blk, self.seq, self.torn = None, 0, 0
        self.event = frame_event(prefix)
        self.cut = np.empty(CARD_SHAPE, np.uint8)

    def open(self) -> bool:
        if self.blk is not None:
            return True
        now = time.perf_counter()
        if now < self._look:
            return False
        self._look = now + self.retry_s
        try:
            blk = Block(f"{self.prefix}.frame", SIZES["frame"], readonly=True)
        except OSError:
            return False
        if not blk.ok():
            blk.close()
            return False
        self.blk, self._src = blk, np.ndarray(CARD_SHAPE, np.uint8, blk.buf, HDR)
        return True

    def wait(self, ms: int) -> bool:
        """-> True when the event was set (a picture was written) within `ms`."""
        return k32.WaitForSingleObject(self.event, int(ms)) == 0

    def read(self):
        if not self.open():
            return None
        b, h = self.blk, self.blk.h
        for _ in range(3):
            s0 = int(h[W_SEQ])
            if s0 == self.seq or s0 & 1:
                return None
            form = struct.unpack_from("<I", b.buf, 40)[0]
            if form & 0xFF == F_CARD:
                np.copyto(self.cut, self._src)
            n, t, x, y = int(h[W_TICK]), int(h[W_TNS]), int(h[W_A]), int(h[W_B])
            if int(h[W_SEQ]) == s0:
                self.seq = s0
                if not n:
                    return None
                card = form & 0xFF == F_CARD
                return {"seq": s0, "form": "card" if card else "bgr", "n": n, "t": t / 1e9, "x": x if card else 0,
                        "y": y if card else 0, "corner": bool(form & F_CORNER),
                        "seen": not form & F_UNSEEN, "cut": self.cut if card else None}
            self.torn += 1
        return None

    def close(self) -> None:
        if self.blk is not None:
            self._src = None
            self.blk.close()
            self.blk = None
        if self.event:
            k32.CloseHandle(self.event)
            self.event = None


class Commands:
    """The dashboard's hand: the `cmd` block's only writer (a second dashboard: Taken)."""

    def __init__(self, prefix: str = PREFIX):
        self._own = owner(prefix + ".dashboard")
        self.blk = Block(f"{prefix}.cmd", SIZES["cmd"], create=True)
        self.n = int(self.blk.h[W_SEQ])                     # (a block the bot kept alive: the numbers go on)
        self.beat(False)
        self.blk.init(later_than(self.blk), seqlock=False)

    def beat(self, want_frame: bool) -> None:
        self.blk.h[W_A] = int(bool(want_frame))
        self.blk.h[W_TNS] = time.perf_counter_ns()

    def send(self, kind: str, arg: str = "") -> int:
        """-> the command's number: done once the bot's ack has reached it."""
        n, b = self.n + 1, self.blk
        off = HDR + (n - 1) % CMD_N * CMD_S
        raw = arg.encode("utf-8")[:CMD_ARG]
        word = np.ndarray((1,), np.uint64, b.buf, off)
        word[0] = 2 * n - 1
        struct.pack_into("<IIq", b.buf, off + 8, KINDS.index(kind), len(raw), time.perf_counter_ns())
        b.buf[off + 24:off + 24 + len(raw)] = raw
        word[0] = 2 * n
        b.h[W_SEQ] = self.n = n
        return n

    def close(self) -> None:
        self.blk.close()
        _winapi.CloseHandle(self._own)
