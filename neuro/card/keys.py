"""The keys the user plays through `neuro forward`, in a card recording's keys.jsonl (PLAN-card-perception step 1,
finding 6: forward's hook swallows them, and the game is on the other PC, so no key log of this PC sees them).

Two processes meet through one small file (`RENDEZVOUS`, in this user's temp folder): `forward` keeps the board's port
and its hook, `record --card` keeps the card. One clock: perf_counter (QueryPerformanceCounter, the same in every
process; PLAN-second-pc P4).

  record --card   `Announce(out, t0)`: the file names the recording's keys.jsonl and its t = 0. At the end
                  `end(t_end)`: the file gets "until"; forward writes what came before it, closes every key still
                  down at t_end, writes keys.json (its counts) and the recording removes the file.
  neuro forward   `KeyTap`: the hook notes every key event the board is told to make (`note`, on the hook's thread:
                  only an append) - the time is the hook's own moment, under 0.1 ms before the command is written. The
                  forward loop's `poll` (every 30 ms) reads the file when it changed and writes the notes into the
                  recording; the notes of the last KEEP_S are kept while no recording runs, so its first keys are
                  not lost to the poll. No file = nothing written anywhere: forward behaves as before.

keys.jsonl's lines are runtime/keylog.py's: {"t": seconds from t0, "key": name, "down": bool}, one per key going down
or up (repeats are never sent to the board twice); a key-up the board made by itself is marked: "deadman" (its
dead-man let go of everything), "refused" (the board refused the key-down: it never went down), "end" (still down at
the recording's end).
"""
from __future__ import annotations

import ctypes
import json
import os
import tempfile
import time
from collections import deque
from pathlib import Path

from ..runtime.keylog import NAMES, KeyState

RENDEZVOUS = Path(tempfile.gettempdir()) / "neuro-card-keys.json"
KEEP_S = 5.0                     # the notes kept while no recording runs (the poll comes every 30 ms)


def name_of(key: tuple) -> str:
    """(scan, extended) as the hook reports it -> the key's name in keys.jsonl."""
    scan, ext = key
    return NAMES.get((scan, ext)) or f"sc{scan:02x}{'e' if ext else ''}"


def _alive(pid: int) -> bool:
    k = ctypes.WinDLL("kernel32")
    h = k.OpenProcess(0x1000, False, pid)                     # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code = ctypes.c_ulong()
    ok = k.GetExitCodeProcess(h, ctypes.byref(code))
    k.CloseHandle(h)
    return bool(ok) and code.value == 259                     # STILL_ACTIVE


class Announce:
    """The recording's side: the rendezvous file while it runs."""

    def __init__(self, out: Path, t0: float, path: Path = RENDEZVOUS):
        self.out, self.t0, self.path = Path(out), t0, Path(path)
        self.keys = self.out / "keys.jsonl"
        self._write({"keys": str(self.keys), "t0": t0, "pid": os.getpid()})

    def _write(self, d: dict) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(d), encoding="utf-8")
        os.replace(tmp, self.path)

    def heard(self) -> bool:
        """Has a forward taken the recording (its keys.jsonl exists)?"""
        return self.keys.exists()

    def end(self, t_end: float, wait_s: float = 2.0) -> dict | None:
        """The recording ends at `t_end` (perf_counter): forward closes its log. -> its counts (keys.json), or None
        when no forward answered within `wait_s`."""
        self._write({"keys": str(self.keys), "t0": self.t0, "pid": os.getpid(), "until": t_end})
        done = self.out / "keys.json"
        stop = time.perf_counter() + (wait_s if self.heard() else 0.1)   # (no forward took it: none will answer)
        while not done.exists() and time.perf_counter() < stop:
            time.sleep(0.02)
        try:
            self.path.unlink()
        except OSError:
            pass
        try:
            return json.loads(done.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None


class KeyTap:
    """forward's side: `note` from the hook, `poll` from forward's loop, `close` when forward ends."""

    def __init__(self, path: Path = RENDEZVOUS, clock=time.perf_counter, alive=_alive, say=print):
        self.path, self.clock, self.alive, self.say = Path(path), clock, alive, say
        self.notes: deque = deque()                 # (t, key, up, why)
        self.stamp = None                           # the rendezvous file as last read (mtime, size)
        self.rec = None                             # the recording being written: {keys, t0, pid, until}
        self._f, self._state, self._n, self._pid_at = None, None, 0, 0.0

    def note(self, key: tuple, up: bool, t: float, why: str = "") -> None:
        self.notes.append((t, key, up, why))

    def poll(self) -> None:
        try:
            self._poll()
        except OSError as e:                            # the log's drive gone, its folder deleted: forward goes on
            self._drop(e)

    def close(self) -> None:
        """forward ends: a recording still running gets every note and its keys' ends now."""
        try:
            if self.rec is not None:
                while self.notes:
                    self._write(*self.notes.popleft())
                self._close(self.clock())
        except OSError as e:
            self._drop(e)

    # ---- inside
    def _drop(self, e: OSError) -> None:
        """The recording's key log can't be written: said, given up; forward and the board are not touched."""
        self.say(f"the card recording's key log failed ({e}): no more keys written to it")
        if self._f is not None:
            try:
                self._f.close()
            except OSError:
                pass
        self.rec, self._f, self._state = None, None, None

    def _poll(self) -> None:
        now = self.clock()
        self._read()
        if self.rec is not None and now - self._pid_at > 1.0:
            self._pid_at = now
            if not self.alive(int(self.rec.get("pid", 0))):
                self.say("the card recording's process is gone: its key log is closed")
                self._close(now)
        if self.rec is None:
            while self.notes and now - self.notes[0][0] > KEEP_S:
                self.notes.popleft()
            return
        until = self.rec.get("until")
        while self.notes and (until is None or self.notes[0][0] <= until):
            self._write(*self.notes.popleft())
        if until is not None:
            self._close(until)

    def _read(self) -> None:
        try:
            st = self.path.stat()
        except OSError:
            if self.rec is not None:                    # the file removed before "until" was read
                while self.notes:
                    self._write(*self.notes.popleft())
                self._close(self.clock())
            self.stamp = None
            return
        stamp = (st.st_mtime_ns, st.st_size)
        if stamp == self.stamp:
            return
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return                                      # (being written: the next poll reads it)
        self.stamp = stamp
        if self.rec is not None and d.get("keys") == self.rec["keys"]:
            self.rec = d                                # "until" came
            return
        if self.rec is not None:                        # another recording: what came before it is the last one's
            while self.notes and self.notes[0][0] < d["t0"]:
                self._write(*self.notes.popleft())
            self._close(min(self.clock(), d["t0"]))
        if d.get("until") is not None:                  # a recording that ended before we saw it
            return
        if not self.alive(int(d.get("pid", 0))):        # left by a recording that was killed: not a live one
            self.say(f"{self.path}: left by a card recording whose process is gone - not used")
            return
        try:
            self._f = open(d["keys"], "a", buffering=1, encoding="utf-8")
        except OSError as e:
            self.say(f"the card recording's key log {d.get('keys')}: {e}")
            return
        self.rec, self._state, self._n, self._pid_at = d, KeyState(), 0, self.clock()
        while self.notes and self.notes[0][0] < d["t0"]:
            self.notes.popleft()
        self.say(f"a card recording runs: your keys -> {d['keys']}")

    def _write(self, t: float, key: tuple, up: bool, why: str) -> None:
        name = name_of(key)
        if not self._state.feed(name, up, True):
            return
        rec = {"t": round(t - self.rec["t0"], 4), "key": name, "down": not up}
        if why:
            rec[why] = True
        self._f.write(json.dumps(rec) + "\n")
        self._n += 1

    def _close(self, t: float) -> None:
        held = sorted(self._state.down)
        for name in held:
            self._f.write(json.dumps({"t": round(t - self.rec["t0"], 4), "key": name, "down": False, "end": True})
                          + "\n")
        self._f.close()
        out = Path(self.rec["keys"]).parent
        (out / "keys.json").write_text(json.dumps({"by": "neuro forward", "lines": self._n + len(held),
                                                   "held_at_end": held}), encoding="utf-8")
        self.say(f"the card recording's key log closed: {self._n + len(held)} key events")
        self.rec, self._f, self._state = None, None, None
