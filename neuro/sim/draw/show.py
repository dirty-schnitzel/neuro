"""WHAT IS ON SHOW: a world followed for its picture. The camera goes on its own 30 ms (nav/camera.py) and everything short-lived - a swing, stars in the air, a number - is kept from the
world's events, so the picture of a moment is the same however often one was made. The world's clock is this one's: after `Show(world)` run it and press its keys here.

    s = Show(world);  s.run(t) -> the events since the last call;  s.key(t, role, down) alike;  s.view() -> the picture's corner on the map"""
from typing import NamedTuple

from ...nav.camera import TICK_S, Camera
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
    def __init__(self, world: World):
        self.w, self.camera, self.read, self.kills = world, Camera(world.map.graph.bounds), 0, 0
        self.acts, self.flights, self.puffs, self.numbers = [], [], [], []
        self.camera.t = world.t
        self.run(world.t)

    @property
    def t(self) -> float:
        return self.w.t

    def view(self) -> tuple:
        return int(self.camera.x), int(self.camera.y)

    def run(self, t: float) -> list:
        w, c, first = self.w, self.camera, self.read
        if c.x is None:
            self._look(c.t)
        while c.t + TICK_S <= t + 1e-9:
            w.run(c.t + TICK_S)
            self._take()
            self._look(c.t + TICK_S)
        w.run(t)
        self._take()
        return w.events[first:]

    def key(self, t: float, role: str, down: bool) -> list:
        first = self.read
        self.run(t)
        self.w.key(t, role, down)
        self._take()
        return self.w.events[first:]

    def _look(self, t: float) -> None:
        b = self.w.body_now()
        self.camera.run(t, b.x, b.y)

    def _take(self) -> None:
        w = self.w
        for e in w.events[self.read:]:
            what = e.what
            if what == "act":
                self.acts.append(e)
            elif what == "release":
                self.flights.append(e)
            elif what == "star":
                m = w.mobs.get(e.mob)
                self.numbers += [Number(e.t, e.x, e.y, None if e.missed else e.number, "cri" if e.critical else "red", m.kind.id if m else None, e.nr)] if e.missed or e.number is not None else []
                if not e.missed:
                    self.puffs.append((e.t, e.x, e.y))
            elif what == "touch":
                self.numbers.append(Number(e.t, e.x, e.y, e.damage if e.hit else None, "violet", None, 1))
            elif what == "kill":
                self.kills += 1
            elif what == "back":        # (another place: the camera is there at once, as on a new map; its beat goes on)
                self.camera.x = None
                self._look(self.camera.t)
        self.read = len(w.events)
        old = w.t - KEEP_S
        for q in (self.acts, self.flights, self.puffs, self.numbers):
            while q and q[0][0] < old:
                q.pop(0)
