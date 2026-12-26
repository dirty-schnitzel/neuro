"""EVERYTHING THAT DEFINES A RUN, to and from one JSON file saved with its result (PLAN-simulator D2).

    s = Settings(map=10001011, character=Character("Neuralz"), fill=13, seed=3)
    s.save(path);  Settings.load(path) == s
    s.changed()      -> what is not the real game's, in words: shown on every result, picture and video

A field this file does not know, or a value that cannot be, is refused by name. The map's and the character's own numbers are not here but in their files."""
import dataclasses
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

from . import rules


class Wrong(ValueError):
    """Settings that cannot be."""


@dataclass
class Character:
    profile: str                                                # a profile's name: "Neuralz", "recorded/Beeperz-2026-12-22"
    changes: dict = field(default_factory=dict)                 # level, points, weapon, gear, stars, skills, potions: sheet.py says how each is written
    buffs: list = field(default_factory=list)                   # the buffs that run all the time, by their names
    exp: int = 0                                                # how much EXP into his level he starts with (no file says where he is)


@dataclass
class Spawning:
    round_s: float = rules.ROUND_S
    block_px: float = rules.BLOCK_PX
    capacity: float = 1.0                                       # x the map's formula, for a `fill` of None


@dataclass
class Factors:
    speed: float = 1.0
    hp: float = 1.0
    exp: float = 1.0
    damage: float = 1.0


@dataclass
class Mobs:
    every: Factors = field(default_factory=Factors)
    kinds: dict = field(default_factory=dict)                   # {the client's mob id: Factors}, on top of `every`
    follow: bool = True                                         # a mob we hit comes at us
    hop: bool = True                                            # the jumping kinds hop

    def of(self, kind: int) -> Factors:
        a, b = self.every, self.kinds.get(kind) or Factors()
        return Factors(*(getattr(a, f.name) * getattr(b, f.name) for f in dataclasses.fields(Factors)))


@dataclass
class Delays:
    picture: float | None = None                                # s: the world -> what a player sees; None: as measured (look.py's, step 3)
    hand: float | None = None                                   # s: a key -> its effect in the world; None: as measured (the registry's us.takeoff_lag_s)


@dataclass
class Drops:
    """The floor taken away under us, to ask a player for its way home: a test's, nothing of the game's."""
    seconds: float | None = None                                # between two; None: never
    floors: list | None = None                                  # only on these (None: on any)


@dataclass
class Player:
    name: str | None = None                                     # who presses the keys, and its own options: players/ (step 3)
    options: dict = field(default_factory=dict)


@dataclass
class Settings:
    map: int
    character: Character
    fill: int | None = None                                     # the mobs the map is filled up to; None: the capacity's formula
    spawning: Spawning = field(default_factory=Spawning)
    mobs: Mobs = field(default_factory=Mobs)
    delays: Delays = field(default_factory=Delays)
    start: int | None = None                                    # the floor we start on; None: the one with the most spawn points
    seed: int = 1
    seconds: float = 300.0
    player: Player = field(default_factory=Player)

    drops: Drops = field(default_factory=Drops)
    step: float = 1 / 60                                        # s: the world's grid - a held key's cast out of a landing, a mob's turn towards us
    engine: str | None = None                                   # the engine's commit, written by who saves a run
    again_s: float | None = None                                # s: at 0 HP he lies dead this long, then starts again on the first floor (the window's: the user, 2026-12-26);
    #                                                             None: the run goes on (today's rule; step 5: it ends there)

    def __post_init__(self):
        self._check()

    def _check(self) -> None:
        m, c = self.mobs, self.character
        if isinstance(c.exp, bool) or not isinstance(c.exp, int) or c.exp < 0:
            raise Wrong(f"character.exp = {c.exp!r}: a whole number, 0 or more")
        for name, f in [("mobs.every", m.every), *((f"mobs.kinds.{k}", v) for k, v in m.kinds.items())]:
            for k, v in vars(f).items():
                if not _number(v) or v < 0 or k in ("speed", "hp") and v == 0:
                    raise Wrong(f"{name}.{k} = {v!r}")
        for name, v, low in (("spawning.round_s", self.spawning.round_s, 0.1), ("spawning.block_px", self.spawning.block_px, 0), ("spawning.capacity", self.spawning.capacity, 0),
                             ("fill", self.fill, 0), ("step", self.step, 0.001), ("seconds", self.seconds, 0), ("delays.picture", self.delays.picture, 0),
                             ("delays.hand", self.delays.hand, 0), ("drops.seconds", self.drops.seconds, 0), ("again_s", self.again_s, 0)):
            if v is not None and not (_number(v) and v >= low):
                raise Wrong(f"{name} = {v!r}: a number of {low} or more")

    # ---- what is not the real game's
    def changed(self) -> list:
        out, sp, m = [], self.spawning, self.mobs
        for name, v, real in (("a round every", sp.round_s, rules.ROUND_S), ("blocking distance", sp.block_px, rules.BLOCK_PX)):
            if v != real:
                out.append(f"spawning: {name} {v:g} instead of {real:g}")
        if sp.capacity != 1.0:
            out.append(f"spawning.capacity x {sp.capacity:g}")
        for name, f in [("mobs", m.every), *((f"mob {k}", v) for k, v in m.kinds.items())]:
            out += [f"{name}.{k} x {v:g}" for k, v in vars(f).items() if v != 1.0]
        if not m.follow:
            out.append("mobs.follow off")
        if not m.hop:
            out.append("mobs.hop off")
        out += [f"character.{k}: {v}" for k, v in self.character.changes.items()]
        out += [f"delays.{k} {v:g} s" for k, v in vars(self.delays).items() if v is not None]
        if self.drops.seconds is not None:
            out.append(f"the floor taken away every {self.drops.seconds:g} s")
        return out

    # ---- the file
    def to_dict(self) -> dict:
        d = dataclasses.asdict(self)
        d["mobs"]["kinds"] = {str(k): v for k, v in d["mobs"]["kinds"].items()}
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Settings":
        return _build(cls, d, "settings")

    def save(self, path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), indent=1) + "\n", encoding="utf-8", newline="\n")

    @classmethod
    def load(cls, path) -> "Settings":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


PARTS = {"character": Character, "spawning": Spawning, "mobs": Mobs, "delays": Delays, "drops": Drops, "player": Player, "every": Factors}


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _build(cls, d: dict, where: str):
    if not isinstance(d, dict):
        raise Wrong(f"{where} = {d!r}: not a table")
    known = {f.name: f for f in dataclasses.fields(cls)}
    for k in d:
        if k not in known:
            raise Wrong(f"{where}.{k}: no such setting ({', '.join(known)})")
    missing = [k for k, f in known.items() if k not in d and f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING]
    if missing:
        raise Wrong(f"{where}: {', '.join(missing)} is missing")
    out = dict(d)
    for k, v in d.items():
        if k in PARTS:
            out[k] = _build(PARTS[k], v, f"{where}.{k}")
        elif cls is Mobs and k == "kinds":
            out[k] = {int(i): _build(Factors, f, f"{where}.kinds.{i}") for i, f in v.items()}
    return cls(**out)
