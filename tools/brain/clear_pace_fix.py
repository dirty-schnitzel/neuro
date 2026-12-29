"""REPAIRS TRIED FROM OUTSIDE on the frozen code (clear_pace_play.py --fix NAME; clear_pace_try.py): each a patch around the loaded classes, called once before the run. Nothing of neuro/ is edited.

THE FAULT they are for: nav/body.py's Follow runs three copies of our body, one of them `spread_s` (28 ms) ahead. With the pictures dated by their own lateness the delay left is 5 to 15 ms, so that copy reads our keys past
the moment the brain has been told of; an event told after its clock has passed is never read (`Body._keys`), and a key let go stays down in it. The middle copy - the one every forecast starts from - takes that copy's keys
when it goes astray and is set on the nearest (`Follow._as`)."""


def _wrong(b, keys) -> list:
    at = b.log.at(b.kt)
    return [k for k in keys if k in b.held and k not in at]


def climb_middle() -> None:
    """A climb key the middle copy still holds and our own log has up is let go of, before each look."""
    _before_look(lambda f: [b.held.pop(k) for b in f.copies[1:2] for k in _wrong(b, ("up", "down"))])


def climb_as() -> None:
    """The same, only when a copy is set on another."""
    from neuro.nav.body import Follow
    was = Follow._as

    def as_(self, b, lag):
        q = was(self, b, lag)
        for k in _wrong(q, ("up", "down")):
            q.held.pop(k)
        return q
    Follow._as = as_


def climb_all() -> None:
    """... of all three copies, before each look."""
    _before_look(lambda f: [b.held.pop(k) for b in f.copies for k in _wrong(b, ("up", "down"))])


def told_late() -> None:
    """Every key told after a copy's clock has passed it is taken then: down or up, all keys, all copies."""
    def heal(f):
        for b in f.copies:
            at = b.log.at(b.kt)
            if at.keys() != b.held.keys():
                b.held = at
    _before_look(heal)


def no_ahead() -> None:
    """The early copy is never ahead of what the brain has been told: as early as the delay lets it be."""
    from neuro.nav.body import Follow
    Follow._offs = property(lambda f: (-min(f.c.spread_s, max(0.0, f.lag)), 0.0, f.c.spread_s))


def reseat() -> None:
    """THE NET, whatever the cause: THROWN takes thrown away by their forecasts with none handed over since -> the model's body is taken from the picture again (its keys from our log)."""
    from neuro.brain.utility.mover import Mover
    again, go = Mover._again, Mover._go

    def _again(self, k):
        again(self, k)
        w = self.ways
        w.thrown = getattr(w, "thrown", 0) + 1
        if w.thrown >= THROWN:
            w.thrown = 0
            self.model.follow.copies = []

    def _go(self, *a, **k):
        self.ways.thrown = 0
        return go(self, *a, **k)
    Mover._again, Mover._go = _again, _go


THROWN = 12
EDGE_S = 0.25                           # s of walk: a floor's open end this near a landing is passed before the picture has shown us down and a jump could be handed over


def edge() -> None:
    """THE OTHER CIRCLE (rope -4 of the Swamp, floor 37): down by the model but not yet by the picture the walk key goes on toward the next take-off, and where the floor ends within EDGE_S it carries us off before
    that take-off can be handed over. There no walk key is held until the picture shows us; the take-off is then drawn from where we stand."""
    from neuro.brain.utility.mover import Mover
    was = Mover._ground

    def _ground(self, s, h, f, loose, again=0):
        was(self, s, h, f, loose, again)
        a = self.aim
        if not loose or again or a is None or a.back is not None or not a.link.side or a.link.kind not in ("jump", "grab") or f.node not in self.ways.map.floors:
            return
        q, net = self.ways.map.floors[f.node], self.ways.net
        end, free = (q.right, q.open_right) if a.side > 0 else (q.left, q.open_left)
        if free and (end - f.x) * a.side < EDGE_S * net.motion.walk and not net.joined(f.node, a.side):
            self._hold(h, ())
    Mover._ground = _ground


def _before_look(do) -> None:
    from neuro.nav.body import Follow
    was = Follow.look

    def look(self, t, at, place=1, node=0):
        do(self)
        return was(self, t, at, place, node)
    Follow.look = look


def edge_again() -> None:
    """`edge`, only on a ground this way has already walked off with its take-off still ahead (no cast since): the first time goes as it always did."""
    from neuro.brain.utility.mover import Mover, Ways
    ground, legs, cast = Mover._ground, Mover._legs, Ways.cast

    def _legs(self, node, pos):
        k = self.legs[0].link if self.legs else None
        if k is not None and self.fly is None and not self._forced and k.src > 0 and k.side and k.kind in ("jump", "grab") and self.start is not None and node > 0 and self.ways.net.ground.get(node, node) != self.start:
            self.ways.__dict__.setdefault("off", set()).add(self.start)
        return legs(self, node, pos)

    def _ground(self, s, h, f, loose, again=0):
        ground(self, s, h, f, loose, again)
        a, net = self.aim, self.ways.net
        if not loose or again or a is None or a.back is not None or not a.link.side or a.link.kind not in ("jump", "grab") or net.ground.get(f.node) not in self.ways.__dict__.get("off", ()):
            return
        q = self.ways.map.floors[f.node]
        end, free = (q.right, q.open_right) if a.side > 0 else (q.left, q.open_left)
        if free and (end - f.x) * a.side < EDGE_S * net.motion.walk and not net.joined(f.node, a.side):
            self._hold(h, ())

    def _cast(self):
        self.__dict__.pop("off", None)
        cast(self)
    Mover._legs, Mover._ground, Ways.cast = _legs, _ground, _cast
