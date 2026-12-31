"""WHAT IS ON SHOW: a world followed for its picture. Its camera is look.Eye's, and everything short-lived - a swing, stars in the air, a number - is kept from the world's events, so the
picture of a moment is the same however often one was made. The world's clock is this one's: after `Show(world)` run it and press its keys here.

    s = Show(world);  s.run(t) -> the events since the last call;  s.key(t, role, down) alike;  s.view() -> the picture's corner on the map
    s = Show(world, eye);  s.seen()        somebody else runs the world on, through that eye (the brain): what is new is taken"""
from typing import NamedTuple

from ..look import Eye
from ..world import World

KEEP_S = 6.0                            # nothing here is on the picture longer (a fighting stance: 5 s after the last act)


class Number(NamedTuple):
    t: float
    x: float                            # the middle of its mob or of us ...
    y: float                            # ... and the feet's height
    value: int | None                   # None: MISS
    colour: str                         # "red", "cri" (a critical), "violet" (a hit on us)
    kind: int | None                    # the mob's, None: we
    nr: int                             # the star of its cast


class Show:
    def __init__(self, world: World, eye: Eye | None = None):
        self.w, self.eye, self.read, self.kills = world, eye or Eye(world), 0, 0
        self.acts, self.flights, self.puffs, self.numbers = [], [], [], []
        self.run(world.t)

    @property
    def t(self) -> float:
        return self.w.t

    def view(self) -> tuple:
        x, y = self.eye.corner()
        return int(x), int(y)

    def run(self, t: float) -> list:
        self.eye.run(t)
        return self.seen()

    def key(self, t: float, role: str, down: bool) -> list:
        self.eye.key(t, role, down)
        return self.seen()

    def seen(self) -> list:
        """What the world told since the last call."""
        w, first = self.w, self.read
        for e in w.events[self.read:]:
            what = e.what
            if what == "act":
                self.acts.append(e)
            elif what == "release":
                self.flights.append(e)
            elif what == "star":
                m = w.mobs.get(e.mob)
                self.numbers += [Number(e.t, e.x, e.y, None if e.missed else e.number, "cri" if e.critical else "red", m.kind.id if m else None, e.nr)] if e.missed or e.number is not None else []
                if not e.missed and not e.punch:
                    self.puffs.append((e.t, e.x, e.y))
            elif what == "touch":
                self.numbers.append(Number(e.t, e.x, e.y, e.damage if e.hit else None, "violet", None, 1))
            elif what == "kill":
                self.kills += 1
        self.read = len(w.events)
        old = w.t - KEEP_S
        for q in (self.acts, self.flights, self.puffs, self.numbers):
            while q and q[0][0] < old:
                q.pop(0)
        return w.events[first:]
