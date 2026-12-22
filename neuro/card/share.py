"""The card programs' channel to the dashboard (PLAN-dashboard.md D6, step 6a): `record --card` and `serve --card
--observe` open it the same way, and the card's picture goes to the dashboard's hole from here.

    sh = Share("record" | "serve", say)     the channel taken (another program has it: said, and off); the header says
                                            the program, its phase ("recording" / "observing"), keys up, `about` card
    source.Reader(frames, [sh.tap, ...])    THE FIRST TAP, before the recorder's video: on the reader's thread, every
                                            frame - the heartbeat and "frames wanted"; while a dashboard asks, the game
                                            window's rows (768 x 1368 x 2 from the even column at or left of its x)
                                            copied into the `frame` block with the frame's number and ARRIVAL, then
                                            the block's event set. The owner waits for nothing.
    sh.finder = source.Window(...)          where the window is: the cut is its HELD place, also while it is not seen
                                            (step 11; the form says so); before the first find the corner's cut (the
                                            frame's top-right 1366x768, where the user keeps the game's window)
    sh.place()                              `about`'s window place, from the program's loop
    sh.link                                 the rest (step 6b): the phases, every `say` line, the commands, a look's
                                            snapshot - live.py and record.py use it as serve and record do
    sh.close()                              the phase "gone", the channel freed

Measured: D6 (the copy 0.16 / 0.25 / 0.68 / 1.34 ms a frame, min / p50 / p99 / max, on the real card). The tap's time
is not counted in a look's `parts.publish` (link.py `_safe(apart=True)`): it is the reader thread's.
"""
from __future__ import annotations

from ..dash.channel import CARD_SHAPE, CORNER, PREFIX
from ..dash.link import open_link
from . import source

GH, CW = CARD_SHAPE[0], CARD_SHAPE[1]


class Share:
    def __init__(self, program: str, say=print, prefix: str = PREFIX, phase: str | None = None):
        self.link = open_link(program, say, prefix)
        self.finder, self.copies = None, 0
        self.link.set(rec=program == "record")
        self.link.phase(phase or ("recording" if program == "record" else "observing"), True)
        self.link.about(card=True, window=None)

    @property
    def on(self) -> bool:
        return self.link.on

    def place(self) -> None:
        """`about`'s window: where the game window is SEEN on the card's picture, or None (not seen). From the program's
        loop, never from the finder's thread: `about` has one writer."""
        at = getattr(self.finder, "where", None)
        self.link.about(window=None if at is None else [int(at[0]), int(at[1])])

    def tap(self, n: int, t: float, f) -> None:
        """The reader's first tap: (the frame's number, its arrival, its bytes)."""
        if not self.link.on or not self.link.watch():
            return
        fd = self.finder
        at, seen = (None, False) if fd is None else (fd.held, fd.where is not None)
        x, y = at if at is not None else CORNER
        x0 = x & ~1
        fr = source.as_frame(f)
        if self.link.card(fr[y:y + GH, x0:x0 + CW], n, t, x, y, seen, corner=at is None):
            self.copies += 1

    def close(self) -> None:
        self.link.close()
