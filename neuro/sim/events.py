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


class Act(NamedTuple):
    """Something holds our body from now: a throw's swing or a buff's action, by its name. `cast`: the throw's number, 0: a swing with no star, or a buff."""
    t: float
    name: str
    until: float
    facing: int
    cast: int


class Cast(NamedTuple):
    """A throw begins. A held key's next cast has the time of the swing's end before it. `node`: the floor stood on last."""
    t: float
    cast: int
    held: bool
    facing: int
    x: float
    y: float
    swing: float
    air: bool
    node: int


class Target(NamedTuple):
    """The game took the attack key and gave the throw, or the punch it became, a mob; a cast that finds none has no Target. `lands`: when each blow of it arrives."""
    t: float
    cast: int
    mob: int
    distance: float
    lands: tuple


class Release(NamedTuple):
    """The stars of a cast leave our hand (told at the grid step after it; `x`, `y`: our feet there). `mob` None: nobody, they fly to `distance`, the band's end. `star`: the
    client's id of the stars thrown."""
    t: float
    cast: int
    x: float
    y: float
    facing: int
    mob: int | None
    distance: float
    lands: tuple
    star: int


class Star(NamedTuple):
    """The star number `nr` of a cast is at its living mob, whose feet are at `x`, `y`; or our fist, a `punch`. `number`: its damage, a `critical` one or not; None: it `missed`."""
    t: float
    cast: int
    mob: int
    nr: int
    missed: bool
    x: float
    y: float
    number: int | None = None
    critical: bool = False
    punch: bool = False


class Hit(NamedTuple):
    """The first star of a cast that does something to a mob, or our fist; it is thrown back when the damage is its kind's `pushed` or more. `hp`: what that star left of it."""
    t: float
    cast: int
    mob: int
    kind: int
    hp: int


class Kill(NamedTuple):
    """`casts`: how many it took, the ones that hit it."""
    t: float
    cast: int
    mob: int
    kind: int
    exp: int
    casts: int


class Level(NamedTuple):
    """A new `level`: HP and MP are full."""
    t: float
    level: int


class Touch(NamedTuple):
    """A mob's body on us, our feet at `x`, `y`. `hit` False: the purple MISS. `lost`: what it took of our HP, less than the `damage` when we had less."""
    t: float
    mob: int
    kind: int
    hit: bool
    damage: int
    x: float
    y: float
    lost: int


class Buff(NamedTuple):
    """A buff begins, is made longer, or (`until` None) ends."""
    t: float
    name: str
    until: float | None


class Drink(NamedTuple):
    """What the potion on the key `role` ("hp", "mp", "mp:2") gives, or the pet's ("pet:hp", "pet:mp"); `got_hp`, `got_mp`: what there was room for."""
    t: float
    role: str
    hp: int
    mp: int
    got_hp: int
    got_mp: int


class Recover(NamedTuple):
    """What came back by itself: the MP's beat, HP while we stand still, the skill Recovery. Told only when there was room for it."""
    t: float
    hp: int
    mp: int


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


class Back(NamedTuple):
    """We start again on the first floor after a death (Settings.again_s)."""
    t: float


for _c in (Birth, Act, Cast, Target, Release, Star, Hit, Kill, Level, Touch, Buff, Drink, Recover, Landing, Drop, Death, Back):
    _c.what = _c.__name__.lower()


def row(e) -> list:
    return [e.what, *e]
