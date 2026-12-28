"""THE SIDE WE FACE, from our own walk keys and swings: the game's rule in one place (docs/game_rules.md A5, measured). He faces the side of the walk
key that is down ALONE; both down, or none: he keeps his side; while a swing runs he keeps it too, and turns at its end to the key that is down alone
then. So a key's release turns us as much as a press does, and a key tapped while the other is held turns nobody. (The game looks at the keys once in 30 ms:
a key alone for less than that may go unseen. Not in here.) A belief all the same: a key the game never got is not known.

    changes = alone(presses)            what is down alone from when, out of the presses planned (the Motor's: [down, up, .., key])
    side_at(t, changes, swings, side)   the side at t; `side`: before the first change
    Faces()                             ... of key events as they come: `key(t, key, down)`, `swing(t, until)`, `at(t)` -> -1 / +1, 0 not known"""
from __future__ import annotations

SIDES = {"left": -1, "right": 1}
KEPT = 24                               # changes of the walk keys, and swings, the side is worked out from: many seconds of play


def alone(presses) -> list:
    """[(from when, the key down alone, or None)], by time. A press: its first two are its down and its up, its last the key."""
    down: set = set()
    out = []
    for t, up, key in sorted([(e[0], False, e[-1]) for e in presses] + [(e[1], True, e[-1]) for e in presses]):
        (down.discard if up else down.add)(key)
        out.append((t, next(iter(down)) if len(down) == 1 else None))
    return out


def side_at(t: float, changes, swings=(), side=None):
    """`changes` = [(from when, the side of the walk key down alone; None / 0: none is)], `swings` = [(from, to)], both by time."""
    last = len(changes) - 1
    for i, (when, to) in enumerate(changes):
        if when > t:
            break
        if to and to != side:
            for a, b in swings:
                if a <= when < b:
                    when = b
            if when <= t and (i == last or when < changes[i + 1][0]):
                side = to
    return side


class Faces:
    """The side we face, of our key events as they come (by time) and our casts as they become known."""

    def __init__(self, side: int = 0):
        self.side = side                # before the changes kept
        self.down: set = set()
        self.changes: list = []
        self.swings: list = []

    def key(self, t: float, key: str, down: bool) -> None:
        if key not in SIDES:
            return
        (self.down.add if down else self.down.discard)(key)
        self.changes.append((t, ("right" in self.down) - ("left" in self.down)))
        if len(self.changes) > KEPT:
            self.side = side_at(self.changes[1][0], self.changes[:2], self.swings, self.side)
            del self.changes[0]

    def swing(self, t: float, until: float) -> None:
        """A swing of ours ran from t: told when it is known, it still puts off the turns inside it."""
        self.swings = [*self.swings[1 - KEPT:], (t, until)]

    def at(self, t: float, begins: bool = False) -> int:
        """The side at t. `begins`: a cast begins at t, so the swings before it are over."""
        return side_at(t, self.changes, [(a, min(b, t)) for a, b in self.swings] if begins else self.swings, self.side)
