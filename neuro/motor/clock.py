"""The key clock (PLAN-motor.md E2): a thread that sends each key event at its due time.

It holds the events to come - `at(due, key, up)` -> an id - sleeps until `spin_s` before the next one and spins the
rest (tools/brain/proto_motor_clock.py's loop), then sends it: `send(key, up)` = keyboard.Keyboard.send -> the board
(`--arduino`) or SendInput. Events due together go out in the order they were given. `cancel(ids)` and `release_all`
act at once, from any thread.

- No grid of its own: behind the board its 8 ms USB poll is the report grid. (The style file's 7.5 ms grid for the
  offline tests and the SendInput fallback is step M2's.)
- No repeat of its own behind a board (`repeat` None): Windows repeats the board's held key. Without a board
  (`repeat` = (delay s, period s), read from Windows' own keyboard settings: `windows_repeat`) the last key that
  went down is sent down again after the delay, every period, as a keyboard's own repeat.
- A key-down for a key that is down and a key-up for a key that is not are never sent.
- The focus guard: before every send, and every `idle_s` while nothing is due, `focused()` is asked (the game in
  front and the link alive: keyboard.Keyboard.focused). Not focused: every key up, every event dropped,
  `lost_focus` set and `on_lost()` called (the Motor forgets its wishes). Nothing comes back by itself. `dropped`
  counts the times there was something to let go of or to drop: it can be over before anybody else has looked.
  (`let_go`: that, from the Motor, when the board has let go of every key by itself: motor.py, THE BOARD ASKED AGAIN.)
- `log`: every send as (when written, key, up, how late after its due time in s) - the Motor drains it.

The wait is Windows' high-resolution waitable timer beside an event (what time.sleep uses since Python 3.11, but
one that a new earlier event can end); `threading.Event.wait` wakes on the 15.6 ms system timer (PLAN-motor
measurement 3). `pump(now)` does the work and is what tests drive (a fake clock, no thread).
"""
from __future__ import annotations

import ctypes
import heapq
import threading
import time
from collections import deque


def windows_repeat(default=(0.5, 0.033)) -> tuple:
    """(delay s, period s) of Windows' keyboard repeat, as set in its keyboard settings."""
    try:
        u = ctypes.WinDLL("user32")
        d, s = ctypes.c_int(), ctypes.c_uint()
        if not (u.SystemParametersInfoW(0x16, 0, ctypes.byref(d), 0)           # SPI_GETKEYBOARDDELAY: 0-3
                and u.SystemParametersInfoW(0x0A, 0, ctypes.byref(s), 0)):     # SPI_GETKEYBOARDSPEED: 0-31
            return default
        return 0.25 * (d.value + 1), 1.0 / (2.5 + s.value * 27.5 / 31)         # 250-1000 ms; 2.5-30 a second
    except Exception:                                                          # noqa: BLE001 - not Windows
        return default


class _Wait:
    """`wait(secs)` returns after `secs` or as soon as `wake()` is called, to a fraction of a millisecond."""

    def __init__(self):
        self._ev = threading.Event()
        self._k = self._h = None
        try:
            k = ctypes.WinDLL("kernel32", use_last_error=True)
            H = ctypes.c_void_p
            k.CreateWaitableTimerExW.restype, k.CreateWaitableTimerExW.argtypes = H, (H, H, ctypes.c_uint, ctypes.c_uint)
            k.CreateEventW.restype, k.CreateEventW.argtypes = H, (H, ctypes.c_int, ctypes.c_int, H)
            k.SetWaitableTimer.argtypes = (H, ctypes.POINTER(ctypes.c_longlong), ctypes.c_long, H, H, ctypes.c_int)
            k.WaitForMultipleObjects.argtypes = (ctypes.c_uint, ctypes.POINTER(H), ctypes.c_int, ctypes.c_uint)
            k.SetEvent.argtypes = k.CloseHandle.argtypes = (H,)
            timer = k.CreateWaitableTimerExW(None, None, 0x2, 0x1F0003)        # high resolution (Windows 10 1803+)
            event = k.CreateEventW(None, False, False, None)                   # auto-reset
            if timer and event:
                self._k, self._h = k, (H * 2)(event, timer)
        except Exception:                                                      # noqa: BLE001 - not Windows
            pass

    def wait(self, secs: float) -> None:
        if secs <= 0:
            return
        if self._k is None:
            self._ev.wait(secs)
            self._ev.clear()
            return
        due = ctypes.c_longlong(-max(1, int(secs * 1e7)))                      # relative, in 100 ns
        self._k.SetWaitableTimer(self._h[1], ctypes.byref(due), 0, None, None, 0)
        self._k.WaitForMultipleObjects(2, self._h, False, int(secs * 1000) + 100)

    def wake(self) -> None:
        if self._k is None:
            self._ev.set()
        else:
            self._k.SetEvent(self._h[0])

    def close(self) -> None:
        if self._k is not None:
            for h in self._h:
                self._k.CloseHandle(h)
            self._k = None


class KeyClock:
    def __init__(self, send, focused, clock=time.perf_counter, repeat=None, spin_s: float = 0.0015,
                 idle_s: float = 0.05, on_lost=None):
        """`send(key, up)` = one key event; `focused()` = keys may be sent; `repeat`: see the module's text."""
        self.send, self.focused, self.clock = send, focused, clock
        self.repeat, self.spin_s, self.idle_s, self.on_lost = repeat, spin_s, idle_s, on_lost
        self.lock = threading.RLock()          # the Motor decides under it too
        self._heap: list = []                  # (due, id)
        self._ev: dict = {}                    # id -> (key, up, due) of the events to come
        self._n = 0
        self.down: dict = {}                   # key -> when its key-down was written
        self._rep = None                       # [key, when its next repeat is due]
        self.log: deque = deque()              # (when written, key, up, late s)
        self.sent = 0
        self.lost_focus = False
        self.dropped = 0                       # times the guard found a key down or an event to come, and let go of it
        self._dirty = False                    # the events changed while the thread waited
        self._stop = threading.Event()
        self._wait = _Wait()
        self._thread = None

    # ---- any thread ------------------------------------------------------------------------------------------
    def at(self, due: float, key: str, up: bool) -> int:
        with self.lock:
            self._n += 1
            self._ev[self._n] = (key, up, due)
            heapq.heappush(self._heap, (due, self._n))
            self._dirty = True
            n = self._n
        self._wait.wake()
        return n

    def cancel(self, *ids) -> None:
        with self.lock:
            for i in ids:
                self._ev.pop(i, None)          # (its heap entry is skipped when its turn comes)

    def pending(self, i) -> bool:
        return i in self._ev

    def due_of(self, i):
        e = self._ev.get(i)
        return None if e is None else e[2]

    def release_all(self) -> None:
        """Every key up NOW, every event to come dropped."""
        with self.lock:
            self._ev.clear()
            self._heap.clear()
            now = self.clock()
            for k in list(self.down):
                self._send(k, True, now)

    def guard(self) -> bool:
        """The focus guard, now: False = not focused (everything released and dropped)."""
        with self.lock:
            if self.focused():
                self.lost_focus = False
                return True
            self.let_go()
            self.lost_focus = True
            return False

    def let_go(self) -> None:
        """Every key up, every event dropped, the Motor's wishes forgotten (the guard's; counted in `dropped`)."""
        with self.lock:
            if self.down or self._ev:
                self.dropped += 1
                self.release_all()
            if self.on_lost is not None:
                self.on_lost()

    # ---- the thread ------------------------------------------------------------------------------------------
    def pump(self, now: float):
        """Send whatever is due at `now`; returns when the next thing is due (None = nothing to come)."""
        with self.lock:
            if not self.guard():
                return None
            while self._heap and self._heap[0][0] <= now:
                due, i = heapq.heappop(self._heap)
                e = self._ev.pop(i, None)
                if e is not None and (e[0] in self.down) == e[1]:      # a down of a key that is up, or the reverse
                    self._send(e[0], e[1], due)
            r = self._rep
            if r is not None and r[0] in self.down and r[1] <= now:    # the keyboard's repeat: a key-down again
                self.send(r[0], False)
                self.sent += 1
                r[1] = now + self.repeat[1]
            while self._heap and self._heap[0][1] not in self._ev:     # cancelled ones at the front
                heapq.heappop(self._heap)
            nxt = self._heap[0][0] if self._heap else None
            if r is not None and r[0] in self.down:
                nxt = r[1] if nxt is None else min(nxt, r[1])
            return nxt

    def _send(self, key: str, up: bool, due: float) -> None:
        self.send(key, up)
        t = self.clock()
        self.sent += 1
        self.log.append((t, key, up, t - due))
        if up:
            self.down.pop(key, None)
            if self._rep is not None and self._rep[0] == key:
                self._rep = None
        else:
            self.down[key] = t
            if self.repeat is not None:
                self._rep = [key, t + self.repeat[0]]

    def start(self) -> "KeyClock":
        self._thread = threading.Thread(target=self._run, name="key-clock", daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        self._wait.wake()
        if self._thread is not None:
            self._thread.join(1.0)
        self.release_all()
        self._wait.close()

    def _run(self) -> None:
        while not self._stop.is_set():
            self._dirty = False
            nxt = self.pump(self.clock())
            if nxt is None:
                if not self._dirty:
                    self._wait.wait(self.idle_s)
                continue
            left = nxt - self.clock()
            if left > self.spin_s:
                if not self._dirty:
                    self._wait.wait(min(left - self.spin_s, self.idle_s))
                continue
            while self.clock() < nxt and not self._dirty:              # the last stretch: spin
                pass
