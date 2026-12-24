import math


class Bank:
    """WHEN a rest is due and how long it is (the module's text)."""

    def __init__(self, st, cfg, hz, L: float = 1.0):
        """`st`: the style's `rest` part; `cfg`: config.Utility; `hz`: the rests' own Humanizer; `L`: the likeness dial (0: never)."""
        self.st, self.c, self.hz, self.L = st, cfg, hz, L
        self.t = self.have = self.play = 0.0    # the time counted; the rest owed, s; the play since the last rest, waits not counted
        self.paid = False                       # some EXP since the last rest
        self.share, self.until = 0.0, 0.0       # the share aimed at now, until when
        self._ahead()

    def _ahead(self) -> None:
        """The next rest's length, drawn ahead, and what the bank must hold for it."""
        c, hz = self.c, self.hz
        if c.rest_test:
            self.length, self.need = hz.between(*c.rest_test_s), hz.between(*c.rest_test_play_s)
            return
        (mean, sd), (lo, hi) = self.st["length_ln"], c.rest_length_s
        self.length = math.exp(mean)
        while hz.jitter > 0:                    # over the cap or under the least: drawn again, never cut
            self.length = math.exp(hz.rng.gauss(mean, sd))
            if lo <= self.length <= hi:
                break
        self.need = self.length * (hz.between(*c.rest_early) if hz.jitter > 0 else 1.0)

    def fill(self, dt: float) -> None:
        """Time outside rests."""
        while dt > 0:
            if self.t >= self.until:
                self.share = self.hz.between(*self.c.rest_share)
                self.until = self.t + self.hz.between(*self.c.rest_share_s)
            step = min(dt, self.until - self.t)
            p = self.share * self.L
            self.have += step * p / (1.0 - p)
            self.t, dt = self.t + step, dt - step

    def run(self, dt: float, playing: bool, paid: bool = False) -> None:
        """`dt` s outside a rest; `playing`: not waiting for a mob; `paid`: EXP came."""
        self.fill(dt)
        self.play += dt if playing else 0.0
        self.paid = self.paid or paid

    @property
    def due(self) -> bool:
        if self.L <= 0.0:
            return False
        if self.c.rest_test:
            return self.play >= self.need
        return self.have >= self.need and self.play >= self.c.rest_play_s and self.paid

    def rested(self, secs: float) -> None:
        """A rest is over after `secs`: taken out of the bank, the next one drawn."""
        self.t += secs
        self.have -= secs
        self.play, self.paid = 0.0, False
        self._ahead()
