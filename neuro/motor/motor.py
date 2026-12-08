"""The Motor (PLAN-motor.md E1, E4): the brain's one door to the keys. Step M1: its shell - the KeyDriver's verbs
(runtime/keys.py) on the key clock (clock.py), so brain v2, `goto` and the movement skills run on it unchanged.
The gestures, the anchors and the hand rules are step M2's.

    motor.hold({"right", "up"})        the SET of keys to keep down (replaces the last set)
    motor.tap("space", 0.13)           a press of ~0.13 s (varied), returns at once
    motor.tap("z", 0.09, after=0.1)    ... starting ~0.1 s from now
    motor.busy(key), motor.cancel_taps(key), motor.held(), motor.release_all(), motor.want, motor.sent, motor.lost_focus
    motor.tick(t)                      once a tick of the hunt loop: see below

What a verb does is decided when it is called: each key event gets its due time there and goes to the clock, which
writes it at that time (the KeyDriver decided in its thread's `pump`, which woke on Windows' 15.6 ms timer). The
timing rules are the KeyDriver's (config `Humanize`): a new key goes down after a short random reaction pause, a
dropped one comes up after its own small pause, so two keys changed together never change at the same instant;
every tap's length is varied; taps of one key never overlap - the next goes down a varied gap after the last one's
key-up; a tap of a held key, or of a key that has a tap waiting, is refused; a key held while its tap is down stays
down. (One difference: a tap still waiting when its key is asked held is dropped - the KeyDriver played it after
the hold ended.)

`tick(t)`, once a tick, `t` = the frame's time on the run's clock:
- THE DEAD-MAN's first link: when the last tick was over `deadman_s` ago, everything is released first (the loop
  hung; behind the board its own dead-man has let go already).
- the focus guard (the clock asks it before every send too): not focused, or the link lost -> every key up.
- THE HEARTBEAT of the board (`link.beat()`, at most every `beat_s`): while the Motor has keys to send the link's
  own free-running heartbeat is off (`link.own_beat`), so a hunt loop that hangs stops feeding the board, which
  lets go of every key 1 s later - as when the bot dies or the cable is out. `release_all` gives the heartbeat
  back to the link (nothing of ours is down: a pause, the time between two hunts); the next verb or tick takes it.
- what the clock wrote since the last tick -> `keys.jsonl` (the recorder's format: `t`, `key`, `down`, `"inj":
  true` = the bot's own key, `late` in ms when the write was `late_s` or more after its due time) and -> the
  return value: our key events up to `t`, for the tracker (track/us.py, measure.py, events.py).
  "Sent" (`t`) = the write + `link_ms` behind a board (PLAN-motor measurement 5: 5.3 ms at the median, the poll's
  phase is not known per key), on the run's clock (`t0`).
"""
from __future__ import annotations

import json
import sys
import time

from ..humanize import Humanizer
from .clock import KeyClock, windows_repeat


class Motor:
    def __init__(self, send, focused, hz: Humanizer | None = None, hcfg=None, clock=time.perf_counter, link=None,
                 mcfg=None, t0: float = 0.0, log_path=None):
        """`send(key, up)` = one key event (keyboard.Keyboard.send); `focused()` = the game is in front and the
        link is alive; `link` = the board (leonardo.Leonardo: `beat()`, `own_beat`) or None = SendInput."""
        from ..config import Humanize
        from ..config import Motor as MotorCfg
        self.hcfg, self.cfg = hcfg or Humanize(), mcfg or MotorCfg()
        self.hz = hz or Humanizer(self.hcfg.jitter, self.hcfg.seed)
        self.clock, self.link, self.t0 = clock, link, t0
        self.keys = KeyClock(send, focused, clock, repeat=None if link is not None else windows_repeat(
            (self.hcfg.repeat_delay_s, self.hcfg.repeat_s)), spin_s=self.cfg.spin_s, on_lost=self._forget)
        self.lock = self.keys.lock
        self.want: set = set()                 # the brain's held set
        self.due: dict = {}                    # key -> (the clock's id of its pending down (+1) / up (-1), +1 | -1)
        self.taps: list = []                   # [key, id of its down, id of its up]: waiting or down
        self.tap_free: dict = {}               # key -> earliest time the next tap of it may go down
        self.sent_events: list = []            # our key events not handed out yet: {"t", "key", "down"}
        self.late: list = []                   # every write's lateness (s) of this run: the hunt's line
        self.hung = 0                          # ticks that came over deadman_s after the last one
        self._tick_t = self._beat_t = None
        self._own = True                       # the link's own heartbeat runs
        self._switch, self._timer = None, 0
        self._path, self._f = log_path, None

    # ---- the brain's side ------------------------------------------------------------------------------------
    def hold(self, keys) -> None:
        keys = set(keys)
        with self.lock:
            self._mine()
            now, c = self.clock(), self.keys
            for k in keys - self.want:
                self._undue(k)                             # a pending release of it is cancelled
                tap = next((t for t in self._live() if t[0] == k), None)
                if tap is not None:
                    self.taps.remove(tap)
                    if not c.pending(tap[1]):              # mid-tap: its key-up is cancelled, it stays down
                        c.cancel(tap[2])
                        continue
                    c.cancel(tap[1], tap[2])
                if k not in c.down:
                    self.due[k] = (c.at(now + self._react(), k, False), +1)
            for k in self.want - keys:
                self._undue(k)                             # wanted and dropped before it ever went down
                if k in c.down:
                    self.due[k] = (c.at(now + self._release_pause(), k, True), -1)
            self.want = keys

    def tap(self, key: str, secs: float, after: float = 0.0) -> bool:
        """A press. Refused (False) if the key is held, or has a tap waiting (no pile-ups when the brain asks
        again next tick)."""
        with self.lock:
            c = self.keys
            if key in self.want or any(t[0] == key and c.pending(t[1]) for t in self._live()):
                return False
            self._mine()
            t = max(self.clock() + after + self._react(), self.tap_free.get(key, 0.0))
            d = self.due.get(key)
            if d is not None and d[1] < 0 and c.pending(d[0]):        # let go by a hold: after that key-up
                t = max(t, c.due_of(d[0]) + self.hz.vary(self.hcfg.tap_gap_s))
            secs = self.hz.vary(secs)
            self.taps.append([key, c.at(t, key, False), c.at(t + secs, key, True)])
            self.tap_free[key] = t + secs + self.hz.vary(self.hcfg.tap_gap_s)
        return True

    def busy(self, key: str | None = None) -> bool:
        """A tap of `key` (any key if None) is waiting or still down."""
        with self.lock:
            return any(key is None or t[0] == key for t in self._live())

    def cancel_taps(self, key: str | None = None) -> int:
        """Drop the taps (of `key`, or all) that have not gone down yet; one already down finishes normally."""
        with self.lock:
            gone = [t for t in self._live() if self.keys.pending(t[1]) and (key is None or t[0] == key)]
            for t in gone:
                self.keys.cancel(t[1], t[2])
                self.taps.remove(t)
            return len(gone)

    def held(self) -> set:
        with self.lock:
            return set(self.keys.down)

    def release_all(self) -> None:
        """Everything up NOW (no pauses) and every wish forgotten: stops, pauses, the end of a hunt."""
        with self.lock:
            self.keys.release_all()
            self._forget()
            self._beats(own=True)

    @property
    def sent(self) -> int:
        return self.keys.sent

    @property
    def lost_focus(self) -> bool:
        return self.keys.lost_focus

    # ---- once a tick -----------------------------------------------------------------------------------------
    def tick(self, t: float | None = None) -> list:
        """See the module's text. -> our key events sent up to `t` (None: all of them), oldest first."""
        now = self.clock()
        with self.lock:
            last, self._tick_t = self._tick_t, now
            if last is not None and now - last > self.cfg.deadman_s and (self.keys.down or self.want or self.taps):
                self.hung += 1
                self.release_all()
            self.keys.guard()
            if self.keys.down or self.want or self.taps:
                self._mine()
        if self.link is not None and not self._own and (self._beat_t is None or now - self._beat_t >= self.cfg.beat_s):
            self._beat_t = now
            self.link.beat()
        self._drain()
        n = len(self.sent_events) if t is None else sum(1 for k in self.sent_events if k["t"] <= t)
        out, self.sent_events = self.sent_events[:n], self.sent_events[n:]
        return out

    def _drain(self) -> None:
        log, lag = self.keys.log, (self.cfg.link_ms / 1000.0 if self.link is not None else 0.0)
        while log:
            tw, key, up, late = log.popleft()
            self.late.append(late)
            rec = {"t": round(tw + lag - self.t0, 4), "key": key, "down": not up, "inj": True}
            if late >= self.cfg.late_s:
                rec["late"] = round(1000 * late, 2)
            self.sent_events.append(rec)
            if self._f is not None:
                self._f.write(json.dumps(rec) + "\n")

    def late_line(self) -> str:
        """'motor: N key events, written late p50 / p99 / max ms, N late' for the hunt's log."""
        v = sorted(self.late)
        if not v:
            return "motor: no key events"
        q = lambda p: 1000 * v[min(len(v) - 1, int(p * len(v)))]      # noqa: E731
        return (f"motor: {len(v)} key events, written after their due time p50 {q(0.5):.3f} ms, p99 {q(0.99):.3f}, "
                f"max {1000 * v[-1]:.3f}; {sum(1 for x in v if x >= self.cfg.late_s)} late by "
                f"{1000 * self.cfg.late_s:g} ms or more; ticks after a gap over {self.cfg.deadman_s:g} s: {self.hung}")

    # ---- start / stop ----------------------------------------------------------------------------------------
    def start(self) -> "Motor":
        if self._path is not None:
            self._f = open(self._path, "w", buffering=1, encoding="utf-8")
        if self.cfg.switch_s:                              # the clock's thread gets the interpreter sooner
            self._switch = sys.getswitchinterval()
            sys.setswitchinterval(self.cfg.switch_s)
        if self.cfg.timer_ms:                              # ... and its timed wait for it is not rounded to 15.6 ms
            try:
                import ctypes
                ctypes.WinDLL("winmm").timeBeginPeriod(self.cfg.timer_ms)
                self._timer = self.cfg.timer_ms
            except (OSError, AttributeError):
                pass
        self.keys.start()
        return self

    def stop(self) -> None:
        self.keys.stop()
        with self.lock:
            self._forget()
            self._beats(own=True)
        self._drain()
        if self._switch is not None:
            sys.setswitchinterval(self._switch)
            self._switch = None
        if self._timer:
            import ctypes
            ctypes.WinDLL("winmm").timeEndPeriod(self._timer)
            self._timer = 0
        if self._f is not None:
            self._f.close()
            self._f = None

    # ---- inside ----------------------------------------------------------------------------------------------
    def _live(self) -> list:
        """The taps still waiting or down (the finished ones dropped)."""
        self.taps = [t for t in self.taps if self.keys.pending(t[2])]
        return self.taps

    def _undue(self, k) -> None:
        d = self.due.pop(k, None)
        if d is not None:
            self.keys.cancel(d[0])

    def _forget(self) -> None:
        self.want = set()
        self.due.clear()
        self.taps.clear()

    def _mine(self) -> None:
        self._beats(own=False)

    def _beats(self, own: bool) -> None:
        """Who feeds the board's dead-man: the link's own thread (`own`), or `tick`."""
        if self.link is not None and own != self._own:
            self._own = self.link.own_beat = own
            if not own:
                self._beat_t = None

    def _react(self) -> float:
        return self.hz.between(self.hcfg.react_min_s, self.hcfg.react_max_s)

    def _release_pause(self) -> float:
        return self.hz.between(self.hcfg.release_min_s, self.hcfg.release_max_s)
