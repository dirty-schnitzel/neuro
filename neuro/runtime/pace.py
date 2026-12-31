"""The bot's rate (the user, 2026-12-10): the live bot looks `bot_fps` times a second - 30 by default
(config.Perception.bot_fps, `--bot-fps N` on run / serve) - while the capture keeps delivering the game's 60.

The game draws 60 frames a second, so only a divisor of 60 gives evenly spaced looks (every 2nd frame at 30, every
3rd at 20); any other rate would alternate short and long gaps and is refused (`every`). Only 30 is gated
(docs/prompts/bot-fps.md); the others are experiments.

`Pacer.next()` is what every perceiving loop calls instead of grabbing (the hunt loop, serve's observe loop): it
takes the capture's frames ONE AT A TIME, hands EVERY one to the recording's tap (a recording stays at 60 whatever
the bot's rate) and returns every Nth to be perceived. The frames are numbered on the capture's own 60-a-second
clock:
  counted  the capture counts its frames (capture.Screen.grab_numbered: dxcam's committed-frame counter): the index
           is exact, a frame the loop was too busy to take shows as a jump in it;
  timed    no counter (the mss fallback has no frame clock, and a grab there costs ~10 ms): the loop waits for the
           DUE 1/60 s slot of its own clock and grabs once - paced by time. The tap gets only these frames: on mss
           a recording made during a hunt is at the bot's rate.
A frame is DUE every Nth index. The frame returned is the first one at or past the due index; past it = a LATE
tick: the work of the tick before ran past its slot (or the capture stalled), so the frame it should have perceived
was passed over. The next due index stays on the grid (0, N, 2N, ...): one late tick does not shift the rhythm.
`reset()` after a pause (the game not focused, the capture re-aimed: its counter starts again) - the next frame is
perceived at once and no gap is counted across it.
"""
import time

SOURCE_FPS = 60
RATES = tuple(r for r in range(SOURCE_FPS, 9, -1) if SOURCE_FPS % r == 0)     # 60, 30, 20, 15, 12, 10


def every(bot_fps) -> int:
    """Every how many of the capture's frames the bot looks at `bot_fps`; ValueError (naming the allowed rates)
    for a rate that does not divide 60."""
    if bot_fps not in RATES or int(bot_fps) != bot_fps:
        raise ValueError(f"the bot's rate must divide the game's {SOURCE_FPS} frames a second - one of "
                         f"{', '.join(map(str, RATES))} - got {bot_fps}")
    return SOURCE_FPS // int(bot_fps)


class Pacer:
    """`grab()` -> (frame, n): the capture's next frame and its count (None: not counted), raising whatever the
    loop's own checks raise (FocusLost). `tap(frame, t)`: the recording, given every frame; `clock` / `sleep`: for
    tests."""

    def __init__(self, grab, bot_fps: int = 30, tap=None, clock=None, sleep=None):
        self.grab, self.tap = grab, tap
        self.clock = clock or (lambda: time.perf_counter())     # (looked up at each call: tests patch `time`)
        self.sleep = sleep or (lambda s: time.sleep(s))
        self.bot_fps, self.every = int(bot_fps), every(bot_fps)
        self.ticks = self.late = self.frames = self.passed = 0
        self.gaps = []                  # seconds between perceived frames (not across a reset)
        self.reset()

    def reset(self) -> None:
        self._n0 = self._ref = self._k = self._last = None
        self._due = 0

    def _index(self, n, before: float) -> int:
        if self._k is None:                                 # the first frame (after a reset): index 0
            self._n0, self._ref = n, before
            return 0
        if n is not None and self._n0 is not None:
            return n - self._n0
        return int((before - self._ref) * SOURCE_FPS + 1e-6)     # timed: the slot that has begun

    def next(self):
        """-> (frame, t): the next frame to perceive and the clock's time when it was taken."""
        while True:
            timed = self._k is not None and self._n0 is None
            if timed:                                       # wait for the due 1/60 s slot
                wait = self._ref + self._due / SOURCE_FPS - self.clock()
                if wait > 0:
                    self.sleep(wait)
            before = self.clock()
            frame, n = self.grab()
            now = self.clock()
            k = self._index(n, before)
            if timed:
                k = max(k, self._due)                       # waited for: this grab is the due slot's
            if self._k is not None:
                if k < self._k:                             # the counter began again (the capture re-made): afresh
                    self.reset()
                    k = self._index(n, before)
            if self.tap is not None:
                self.tap(frame, now)
            self.frames += 1
            if self._k is not None and k - self._k > 1 and not timed:
                self.passed += k - self._k - 1              # frames of the capture nobody took
            self._k = k
            if k < self._due:
                continue
            self.ticks += 1
            self.late += k > self._due
            self._due += self.every * ((k - self._due) // self.every + 1)
            if self._last is not None:
                self.gaps.append(now - self._last)
            self._last = now
            return frame, now

    def reached(self) -> float:
        """The rate reached: perceived frames a second over the time perceiving (pauses left out)."""
        return len(self.gaps) / sum(self.gaps) if self.gaps else 0.0

    def line(self) -> str:
        """The hunt's end: the rate asked and reached, the gap between perceived frames, the late ticks."""
        if not self.gaps:
            return f"rate: asked {self.bot_fps} a second, no ticks"
        g = sorted(1000 * x for x in self.gaps)
        p50, p90 = g[len(g) // 2], g[int(0.9 * (len(g) - 1))]
        return (f"rate: asked {self.bot_fps} a second, reached {self.reached():.1f}; gap between perceived frames "
                f"p50 {p50:.1f} / p90 {p90:.1f} / max {g[-1]:.1f} ms; late ticks {self.late} of {self.ticks} = "
                f"{100 * self.late / max(1, self.ticks):.2f} % (a tick past its slot: its frame passed over); "
                f"frames taken {self.frames}, passed over by the loop {self.passed}")


def checked_grab(screen, kb):
    """The loops' grab for a Pacer: the next frame with its number, taken only while the game is focused and the
    capture aimed at its window - checked before and after, so the frame is the whole game picture (FocusLost
    otherwise: runtime/window.py). A screen that cannot number its frames (mss, a test's): None, paced by time."""
    from ..keyboard import FocusLost
    from . import window
    numbered = getattr(screen, "grab_numbered", None)

    def grab():
        if not kb.focused():
            raise FocusLost()
        window.guard(screen)
        out = numbered() if numbered is not None else (screen.grab(), None)
        if not kb.focused():
            raise FocusLost()
        window.guard(screen)
        return out

    return grab


def speed_line(speed) -> str:
    """'speed: tick p50 / p90 ms, parts p50' over the hunt's ticks - a tick's WORK (perceive + brain), without the
    wait for its frame (the rate: Pacer.line); compare with tools/perf/bench.py (the replay regression test's
    numbers; live adds the game's own GPU load)."""
    if not speed:
        return "speed: no ticks"
    ticks = sorted(t for t, _ in speed)
    names = {k for _, p in speed for k in p}
    med = {k: sorted(p.get(k, 0.0) for _, p in speed)[len(speed) // 2] for k in names}
    parts = ", ".join(f"{k} {v:.1f}" for k, v in sorted(med.items(), key=lambda kv: -kv[1]) if v >= 0.05)
    p50, p90 = ticks[len(ticks) // 2], ticks[int(0.9 * (len(ticks) - 1))]
    return f"speed: tick work p50 {p50:.1f} ms, p90 {p90:.1f} ms; perceive parts p50 [{parts}]"
