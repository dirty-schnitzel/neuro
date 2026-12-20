"""The card programs' channel to the dashboard (PLAN-dashboard.md D6, step 6a): `record --card` and `serve --card
--observe` open it the same way, and the card's picture goes to the dashboard's hole from here.

    sh = Share("record" | "serve", say)     the channel taken (another program has it: said, and off); the header says
                                            the program, its phase ("recording" / "observing"), keys up, `about` card
    source.Reader(frames, [sh.tap, ...])    THE FIRST TAP, before the recorder's video: on the reader's thread, every
                                            frame - the heartbeat and "frames wanted"; while a dashboard asks, the game
                                            window's rows (768 x 1368 x 2 from the even column at or left of its x)
                                            copied into the `frame` block with the frame's number and ARRIVAL, then
                                            the block's event set. The owner waits for nothing.
    sh.finder = source.Window(...)          where the window is; not seen -> the corner's cut (the frame's top-right
                                            1366x768, where the user keeps the game's window) and the form says so
    sh.close()                              the phase "gone", the channel freed

The log, the commands and the snapshot are step 6b's. Measured: D6 (the copy 0.16 / 0.25 / 0.68 / 1.34 ms a frame,
min / p50 / p99 / max, on the real card).
"""
from __future__ import annotations

from ..dash.channel import CARD_SHAPE, CORNER, PREFIX
from ..dash.link import open_link
from . import source

GH, CW = CARD_SHAPE[0], CARD_SHAPE[1]


class Share:
    def __init__(self, program: str, say=print, prefix: str = PREFIX):
        self.link = open_link(program, say, prefix)
        self.finder, self.copies = None, 0
        self.link.set(rec=program == "record")
        self.link.phase("recording" if program == "record" else "observing", True)
        self.link.about(card=True)

    @property
    def on(self) -> bool:
        return self.link.on

    def tap(self, n: int, t: float, f) -> None:
        """The reader's first tap: (the frame's number, its arrival, its bytes)."""
        if not self.link.on or not self.link.watch():
            return
        at = getattr(self.finder, "where", None)
        x, y = at if at is not None else CORNER
        x0 = x & ~1
        fr = source.as_frame(f)
        if self.link.card(fr[y:y + GH, x0:x0 + CW], n, t, x, y, at is not None):
            self.copies += 1

    def close(self) -> None:
        self.link.close()
