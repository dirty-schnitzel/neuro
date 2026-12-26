"""What the world tells, in the order it happens (World.events): the results, the logs, the numbers on a picture and the tracker's facts are all made from these.
`e.what` is the event's name; `row(e)` a plain list for a file. `cast` is a cast's number in the run (1, 2, ...), `mob` a mob's id, `kind` the client's mob id."""
from typing import NamedTuple


class Birth(NamedTuple):
    t: float
    mob: int
    kind: int
    x: float
    y: float
    node: int


class Cast(NamedTuple):
    """A throw begins. A held key's next cast has the time of the swing's end before it."""
    t: float
    cast: int
    held: bool
    facing: int
    x: float
    y: float
    swing: float


class Target(NamedTuple):
    """The game took the attack key and gave the throw a mob; a cast that finds none has no Target. `lands`: when each blow of it arrives."""
    t: float
    cast: int
    mob: int
    distance: float
    lands: tuple


class Star(NamedTuple):
    """The star number `nr` of a cast is at its living mob. `number` and `critical`: its damage, None until damage is calculated."""
    t: float
    cast: int
    mob: int
    nr: int
    missed: bool
    number: int | None = None
    critical: bool = False


class Hit(NamedTuple):
    """The mob is knocked back. `left`: the casts it still takes."""
    t: float
    cast: int
    mob: int
    kind: int
    left: int


class Kill(NamedTuple):
    t: float
    cast: int
    mob: int
    kind: int
    exp: int
    casts: int


class Touch(NamedTuple):
    """A mob's body on us. `hit` False: the purple MISS."""
    t: float
    mob: int
    kind: int
    hit: bool
    damage: int


class Buff(NamedTuple):
    """A buff begins, is made longer, or (`until` None) ends."""
    t: float
    name: str
    until: float | None


class Drink(NamedTuple):
    t: float
    use: str
    amount: int


class Landing(NamedTuple):
    """Our feet come down, told at the next moment the world looks (its grid, a key). `after`: what the flight was (nav/body.py `why`). `node` None: a jump key still down
    took us off again at once."""
    t: float
    node: int | None
    x: float
    y: float
    after: str


class Drop(NamedTuple):
    """The floor `node` was taken away under us (Settings.drops)."""
    t: float
    node: int


class Death(NamedTuple):
    """Our HP came to 0."""
    t: float


for _c in (Birth, Cast, Target, Star, Hit, Kill, Touch, Buff, Drink, Landing, Drop, Death):
    _c.what = _c.__name__.lower()


def row(e) -> list:
    return [e.what, *e]
