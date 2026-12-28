"""WHAT THE MENU CHANGES: a copy of a run's settings, value by value. No picture, no keys, no file of profiles/ is ever written.

    q = Setup(map_id, "Beeperz")
    q.settings("the bot")           the whole of it as settings.Settings, to play, to save, for an experiment
    f = q.field("mobs.every.speed")     one value: f.shown() "x 1.2", f.real() "x 1", f.changed()
    f.step(+1), f.type("1.5"), f.put(1.5), f.undo()     -> None, or in plain words why not; then nothing is changed
    q.changed() -> [Field]          everything that is not as the game, the map and the character's file have it;  q.undo_all()

A FIELD'S NAME is its path in the settings file. What is refused: a number out of its range (said here), and whatever settings.py or sheet.py refuses. A value put back to what it
really is leaves no trace in the file."""
import copy
import dataclasses
import functools
import math

from ... import profile
from ...config import Config
from .. import maps as M
from .. import rules as R
from ..draw.figure import has_picture
from ..look import PICTURE_S
from ..settings import Character, Player, Settings, Wrong, fills, mob_name
from ..sheet import LEVELS, POTIONS, SEVERAL, Refused, Sheet, _equips, find
from ..world import map_of

PLAYERS = ("you", "the bot")
# the bot's own options as players/brain.py's `Options` has them (a test holds the two together; that file loads the bot's hands)
OPTIONS = {"marks": None, "likeness": 1.0, "buffs": False, "rests": False, "style": "user", "humanize": True, "trust": True, "fps": 30.0, "tune": {}}
START = {"buffs": True}                 # what the app starts with: the bot casts his buffs himself
TUNED = ("utility", "motor", "body", "nav", "humanize", "track", "events", "combat")        # the parts of the config a run of the bot reads
NUMBERS = {"incWAT": "weapon attack", "incSTR": "STR", "incDEX": "DEX", "incINT": "INT", "incLUK": "LUK", "incPDD": "defence", "incACC": "accuracy", "incEVA": "avoid", "incMHP": "HP",
           "incMMP": "MP", "incSpeed": "Speed", "incJump": "Jump", "incCRT": "critical chance, %", "incCRD": "critical damage, %"}
ORDER = ("Cap", "Accessory", "Coat", "Longcoat", "Pants", "Shoes", "Glove", "Cape", "Shield", "Ring")
APART = {"Longcoat": ("Coat", "Pants"), "Coat": ("Longcoat",), "Pants": ("Longcoat",)}              # what cannot be worn together
FACTORS = {"speed": "speed", "hp": "HP", "exp": "EXP", "damage": "damage"}


def plain(e: Exception) -> str:
    """A refusal without the file's words."""
    t = str(e)
    for a in ("character.changes: ", "'s changes"):
        t = t.replace(a, "")
    return t[:1].upper() + t[1:]


class Field:
    """One value. `get`, `real`: raw; `write(raw)` -> why not, or None."""
    how = "step"                        # what a key does to it: "step" (left, right, typing), "flip", "pick" (a list opens)

    def __init__(self, id: str, label: str, get, real, write, help: str = ""):
        self.id, self.label, self.get, self._real, self._write, self.help = id, label, get, real, write, help

    def say(self, v) -> str:
        return str(v)

    def shown(self) -> str:
        return self.say(self.get())

    def real(self) -> str:
        return self.say(self._real())

    def changed(self) -> bool:
        return self.get() != self._real()

    def put(self, v) -> str | None:
        return self._write(v)

    def undo(self) -> str | None:
        return self._write(self._real())

    def step(self, n: int) -> str | None:
        return None

    def type(self, text: str) -> str | None:
        return f"{self.label}: this is not typed"


class Number(Field):
    def __init__(self, id, label, get, real, write, help="", low=0.0, high=math.inf, by=1.0, whole=False, unit="", x=1.0, before="", none=None):
        """`x`: shown = raw * x. `none`: what is said of a value of None; `none_is`: the number it stands for."""
        super().__init__(id, label, get, real, write, help)
        self.low, self.high, self.by, self.whole, self.unit, self.x, self.before, self.none = low, high, by, whole, unit, x, before, none

    def say(self, v) -> str:
        if v is None:
            return self.none[0]
        return f"{self.before}{round(v * self.x, 4):,g}{self.unit}" if not self.whole else f"{self.before}{v:,}{self.unit}"

    def range(self) -> str:
        n = lambda v: f"{self.before}{round(v * self.x, 4):,.10g}{self.unit}"                                               # noqa: E731
        name = self.label.strip()
        name = name[:1].upper() + name[1:]
        if self.low == -math.inf:
            return f"{name}: a number"
        return f"{name}: {n(self.low)} or more" if self.high == math.inf else f"{name}: from {n(self.low)} to {n(self.high)}"

    def put(self, v) -> str | None:
        if v is not None and not (math.isfinite(v) and self.low - 1e-9 <= v <= self.high + 1e-9):
            return f"{self.range()}."
        return self._write(v if v is None else int(v) if self.whole else round(float(v), 6))

    def step(self, n: int) -> str | None:
        v = self.get()
        v = self.none[1]() if v is None else v
        at = v / self.by                                                                                                    # (on the steps' own grid)
        to = (math.floor(at + 1e-6) + n if n > 0 else math.ceil(at - 1e-6) + n) * self.by
        return self.put(min(max(to, self.low), self.high))

    def type(self, text: str) -> str | None:
        try:
            v = float(text.replace(",", ".").strip().lstrip("x").strip()) / self.x
        except ValueError:
            return f"{text!r} is no number. {self.range()}."
        if self.whole and v != int(v):
            return f"{self.range()}, a whole number."
        return self.put(v)


class Switch(Field):
    how = "flip"

    def __init__(self, id, label, get, real, write, help="", words=("no", "yes")):
        super().__init__(id, label, get, real, write, help)
        self.words = words

    def say(self, v) -> str:
        return self.words[bool(v)]

    def step(self, n: int) -> str | None:
        return self.put(not self.get())


class Choice(Field):
    """One of a few: left and right go through them."""

    def __init__(self, id, label, get, real, write, help="", all_=None, say=str):
        super().__init__(id, label, get, real, write, help)
        self.all, self._say = all_, say

    def say(self, v) -> str:
        return self._say(v)

    def step(self, n: int) -> str | None:
        q = self.all()
        return self.put(q[(q.index(self.get()) + n) % len(q)] if self.get() in q else q[0])


class Text(Field):
    how = "type"

    def say(self, v) -> str:
        return str(v) if v else "-"

    def type(self, text: str) -> str | None:
        return self.put(text.strip())


class Numbers(Text):
    """A few numbers that belong together (from - to), typed as they are shown: 1.5, 3"""

    def say(self, v) -> str:
        return ", ".join(f"{x:g}" for x in v)

    def type(self, text: str) -> str | None:
        n = len(self._real())
        try:
            v = [float(x) for x in text.replace(";", ",").split(",")]
        except ValueError:
            v = []
        if len(v) != n or not all(map(math.isfinite, v)):
            return f"{self.label}: {n} numbers with commas between them."
        return self.put([int(x) if x == int(x) and isinstance(r, int) else x for x, r in zip(v, self._real())])


class Pick(Field):
    """One of many: a list opens. `find(text)` -> [Item]."""
    how = "pick"

    def __init__(self, id, label, get, real, write, help="", find=None, say=str):
        super().__init__(id, label, get, real, write, help)
        self.find, self._say = find, say

    def say(self, v) -> str:
        return self._say(v)


@dataclasses.dataclass(frozen=True)
class Item:
    """A line of a list."""
    value: object
    text: str
    more: str = ""
    warn: str = ""                      # what is wrong with it, in short
    on: bool = False                    # it is the one now


class Setup:
    def __init__(self, map_id: int, character: str, seed: int = 1):
        """Refused: a character nobody can play (sheet.Refused says why)."""
        self.n = 0                                      # changes at every change
        self.options = dict(START)                      # the bot's, whoever plays
        self._sheets: dict = {}
        self._now: tuple = (None, None, None)           # these settings, their character's sheet, his file's
        self._worn: tuple = (None, [])                  # a sheet, `worn` of it
        self.s = self._fits(Settings(map_id, Character(character), seed=seed))

    # ---- the whole ------------------------------------------------------------------------------------------------------
    def settings(self, who: str) -> Settings:
        return Settings.from_dict({**self.s.to_dict(), "player": {"name": "brain" if who == "the bot" else "user", "options": self.options}})

    def take(self, s: Settings) -> str | None:
        """Another file's settings."""
        try:
            s = Settings.from_dict({**s.to_dict(), "engine": None, "player": {}})
            self._fits(s)
        except (Wrong, Refused, ValueError, OSError) as e:
            return plain(e)
        self.s, self.n = s, self.n + 1

    def take_options(self, options: dict) -> None:
        self.options, self.n = {k: v for k, v in options.items() if k in OPTIONS}, self.n + 1

    def _fits(self, s: Settings) -> Settings:
        self._sheet(s.character)
        if s.start is not None and s.start not in map_of(s.map).terrain.floors:
            raise Wrong(f"start = {s.start}: no floor of this map")
        return s

    def _sheet(self, c: Character) -> Sheet:
        k = repr(c)
        if k not in self._sheets:
            if len(self._sheets) > 40:
                self._sheets.clear()
            self._sheets[k] = Sheet(c.profile, c.changes, tuple(c.buffs))
        return self._sheets[k]

    @property
    def sheet(self) -> Sheet:
        if self._now[0] is not self.s:                  # (settings are never changed in place: every change makes new ones)
            self._now = self.s, self._sheet(self.s.character), self._sheet(Character(self.s.character.profile))
        return self._now[1]

    @property
    def base(self) -> Sheet:
        """The character as his file has him."""
        return self._now[2] if self.sheet is not None else None

    def change(self, f) -> str | None:
        """`f(settings as a dict)` changes it; -> why the result cannot be, and then nothing is changed."""
        d = self.s.to_dict()
        f(d)
        try:
            s = self._fits(Settings.from_dict(d))
        except (Wrong, Refused, ValueError) as e:
            return plain(e)
        self.s, self.n = s, self.n + 1

    def choose_map(self, map_id: int) -> str | None:
        """What belongs to the old map goes with it: the number of mobs, the kinds' own factors, the floors."""
        if map_id == self.s.map:
            return None
        there = set(map_of(map_id).files)

        def f(d):
            d["map"], d["fill"], d["start"] = map_id, None, None
            d["mobs"]["kinds"] = {k: v for k, v in d["mobs"]["kinds"].items() if int(k) in there}
        self.options.pop("marks", None)
        return self.change(f)

    def choose_character(self, name: str) -> str | None:
        """His own level, points and gear come with him."""
        if name == self.s.character.profile:
            return None
        return M.why_not(name) or self.change(lambda d: d.update(character={"profile": name}))

    def cannot_be(self, c: Character) -> str | None:
        """Why a character out of a file cannot be taken: whatever is wrong with it, in words."""
        try:
            why = M.why_not(c.profile)
            if why:
                return why
            q = copy.copy(self)
            q.s = q._fits(Settings.from_dict({**self.s.to_dict(), "character": dataclasses.asdict(c)}))
            for f in q.character_fields():                                  # (all the page Character reads of him)
                f.shown(), f.real()
        except (Wrong, Refused, ValueError, OSError) as e:
            return plain(e)
        except (TypeError, LookupError, AttributeError) as e:
            return f"its file is broken ({e})"

    def take_character(self, c: Character) -> str | None:
        """A saved one, with all that was changed in him; the map and the rest stay."""
        return self.cannot_be(c) or self.change(lambda d: d.update(character=dataclasses.asdict(c)))

    def undo_all(self) -> None:
        """The game's: that map, that character, that seed and length."""
        s = self.s
        self.s, self.options, self.n = Settings(s.map, Character(s.character.profile), seed=s.seed, seconds=s.seconds), dict(START), self.n + 1

    # ---- the values of the environment ----------------------------------------------------------------------------------
    def _at(self, path: str, real, label: str, help: str, kind=Number, **more) -> Field:
        *way, last = path.split(".")

        def get():
            q = self.s
            for k in path.split("."):
                q = getattr(q, k)
            return q

        def write(v):
            def f(d):
                for k in way:
                    d = d[k]
                d[last] = v
            return self.change(f)
        return kind(path, label, get, real if callable(real) else lambda: real, write, help, **more)

    def environment(self) -> list:
        return [self.field(k) for k in ("fill", "spawning.capacity", "spawning.round_s", "spawning.block_px", "start", *(f"mobs.every.{k}" for k in FACTORS), "mobs.follow", "mobs.hop",
                                        "delays.picture", "delays.hand", "seed", "seconds")]

    def kind(self, k: int) -> list:
        return [self.field(f"mobs.kinds.{k}.{x}") for x in FACTORS]

    def field(self, id: str) -> Field:
        s = lambda: self.s                                                                                                  # noqa: E731
        real_fill = lambda: next(iter(fills(s().map)))                                                                      # noqa: E731
        x = dict(low=0.1, high=20.0, by=0.1, before="x ")
        if id == "fill":
            census = list(fills(s().map))[1:]
            f = self._at(id, None, "mobs on the map", "How many mobs the map is filled up to at each round. The game's number comes from a formula." +
                         (f" In real hunts on this map {' and '.join(map(str, census))} were counted; that is not marked as a change either." if census else ""),
                         low=0, high=200, whole=True, none=("the formula", lambda: round(real_fill() * s().spawning.capacity)))
            write = f._write
            f._write = lambda v: write(None if v == real_fill() else v)
            f.say = lambda v: f"{real_fill()}  (the formula)" if v is None else f"{v}  (counted in a hunt)" if v in fills(s().map) else str(v)
            return f
        if id == "spawning.capacity":
            return self._at(id, 1.0, "that number, times", "Multiplies the formula's number. It does nothing while you have set the number of mobs yourself.", **x)
        if id == "spawning.round_s":
            return self._at(id, R.ROUND_S, "a spawn round every", "New mobs come together, once a round.", low=0.5, high=600, by=0.5, unit=" s")
        if id == "spawning.block_px":
            return self._at(id, R.BLOCK_PX, "no new mob nearer than", "A spawn point stays empty while a mob of its own kind stands this near to it.", low=0, high=5000, by=10, unit=" px")
        if id == "start":
            n = lambda: map_of(s().map).start                                                                               # noqa: E731
            f = self._at(id, None, "you start on", "The floor the run begins on. By itself the one with the most spawn points.", Pick, find=lambda text: self.floors(text, n() if s().start is None else s().start),
                         say=lambda v: self.floor_name(n() if v is None else v))
            write = f._write
            f._write = lambda v: write(None if v == n() else v)
            return f
        if id.startswith("mobs.every."):
            k = id.rpartition(".")[2]
            return self._at(id, 1.0, f"{FACTORS[k]} of all mobs", f"Times the {FACTORS[k]} the mobs have in the game.", **{**x, **({} if k in ("speed", "hp") else {"low": 0.0})})
        if id.startswith("mobs.kinds."):
            return self._factor(id, x)
        if id == "mobs.follow":
            return self._at(id, True, "a mob you hit comes at you", "As in the game: a mob that was hit follows you on its floor.", Switch)
        if id == "mobs.hop":
            return self._at(id, True, "mobs that can hop do", "As in the game.", Switch)
        if id == "delays.picture":
            return self._at(id, None, "the bot sees the picture after", "How old a picture is when the bot gets it. You see the world as it is now: this changes nothing for you.",
                            low=0, high=2.0, by=0.005, x=1000, unit=" ms", none=(f"{1000 * PICTURE_S:g} ms  (measured)", lambda: PICTURE_S))
        if id == "delays.hand":
            lag = lambda: self.base.key_lag                                                                                 # noqa: E731
            return self._at(id, None, "a key acts after", "From a key to what it does in the world: a jump, a throw.", low=0, high=2.0, by=0.005, x=1000, unit=" ms",
                            none=(f"{1000 * lag():g} ms  (measured)", lag))
        if id == "seed":
            return self._at(id, lambda: s().seed, "seed", "It fixes all the luck of a run: the same seed, settings and keys give the same run again.", low=0, high=10 ** 9, whole=True)
        if id == "seconds":
            return self._at(id, lambda: s().seconds, "a run lasts", "The length of a run in an experiment. In the window you play as long as you like.", low=1, high=36000, by=60, unit=" s")
        raise KeyError(id)

    def _factor(self, id: str, x: dict) -> Field:
        """A kind's own, on top of all mobs'. A kind with nothing changed is not in the file."""
        k, what = int(id.split(".")[2]), id.rpartition(".")[2]

        def get():
            f = self.s.mobs.kinds.get(k)
            return getattr(f, what) if f else 1.0

        def write(v):
            def f(d):
                q = d["mobs"]["kinds"].setdefault(str(k), {n: 1.0 for n in FACTORS})
                q[what] = v
                if set(q.values()) == {1.0}:
                    del d["mobs"]["kinds"][str(k)]
            return self.change(f)
        return Number(id, f"{FACTORS[what]} of {mob_name(k)}", get, lambda: 1.0, write, "On top of the factor for all mobs.", **{**x, **({} if what in ("speed", "hp") else {"low": 0.0})})

    # ---- floors ---------------------------------------------------------------------------------------------------------
    def _points(self) -> dict:
        n: dict = {}
        for *_, node in map_of(self.s.map).points:
            n[node] = n.get(node, 0) + 1
        return n

    def floor_name(self, i: int) -> str:
        f = map_of(self.s.map).terrain.floors[i]
        return f"floor {i}: x {f.left:.0f} to {f.right:.0f}, y {f.y((f.left + f.right) / 2):.0f}"

    def floors(self, text: str, now=()) -> list:
        """Highest first."""
        fs, n = map_of(self.s.map).terrain.floors, self._points()
        now = {now} if isinstance(now, int) else set(now or ())
        ids = sorted(fs, key=lambda i: (fs[i].y((fs[i].left + fs[i].right) / 2), fs[i].left))
        out = [Item(i, self.floor_name(i), f"{n.get(i, 0)} spawn points" if n.get(i) else "no spawn points", on=i in now) for i in ids]
        return [q for q in out if all(w in q.text.lower() for w in text.lower().split())]

    # ---- the character --------------------------------------------------------------------------------------------------
    def _changes(self, f) -> str | None:
        """`f(changes)` on the character's own; an empty one leaves nothing."""
        def g(d):
            c = d["character"]["changes"]
            f(c)
            for k in [k for k, v in c.items() if v in ({}, [], None) and k != "stars"]:
                del c[k]
        return self.change(g)

    def level(self) -> Field:
        def write(v):
            return self._changes(lambda c: c.pop("level", None) if v == self.base.prof.level else c.update(level=v))
        return Number("character.changes.level", "level", lambda: self.sheet.prof.level, lambda: self.base.prof.level, write,
                      "Another level moves the points the way you raise them (DEX every fifth level, the rest LUK), unless you have set them yourself.", low=LEVELS[0], high=LEVELS[1], whole=True)

    def _right_points(self):
        p = self.sheet.prof
        return self.base.prof.points if p.level == self.base.prof.level else profile.Points(*R.points(p.level))

    def points(self) -> list:
        def one(k):
            def write(v):
                new = self.sheet.prof.points._replace(**{k: v})
                return self._changes(lambda c: c.pop("points", None) if new == self._right_points() else c.update(points=new._asdict()))
            return Number(f"character.changes.points.{k}", k.upper(), lambda: getattr(self.sheet.prof.points, k), lambda: getattr(self._right_points(), k), write,
                          "The points raised, without the gear's.", low=4, high=999, whole=True)
        return [one(k) for k in profile.Points._fields]

    def points_left(self) -> int:
        p = self.sheet.prof
        return R.points_to_give(p.level) - sum(p.points)

    def exp(self) -> Field:
        top = R.exp_to_next(self.sheet.prof.level) - 1
        return self._at("character.exp", 0, "EXP into his level at the start", f"No file says how far he is. {top + 1:,} EXP make this level.", low=0, high=top, by=max(1, (top + 1) // 20), whole=True)

    def skills(self) -> list:
        """His own, and the passives his job could have."""
        data = self.sheet.skills
        p, b = self.sheet.prof, self.base.prof
        names = [s.name for s in b.skills] + sorted(d["name"] for d in data.values() if d.get("job") in b.job_tree() and d["passive"] and all(d["name"] != s.name for s in b.skills))

        def one(n):
            d = b.skill_data(n, data)
            of = lambda q: (lambda s: 0 if s is None else s.level)(q.skill(n))                                              # noqa: E731

            def write(v):
                def f(c):
                    q = c.setdefault("skills", {})
                    q.pop(n, None) if v == of(self.base.prof) else q.update({n: v})
                return self._changes(f)
            s = p.skill(n)
            text = (d["levels"].get(str(of(self.sheet.prof))) or {}).get("h") or ""
            return Number(f"character.changes.skills.{n}", n, lambda: of(self.sheet.prof), lambda: of(self.base.prof), write, text or ("A passive skill." if d["passive"] else ""),
                          low=0, high=int(d["master"]), whole=True, none=("not known", lambda: 0), unit=f" / {d['master']}") if s is not None or d["passive"] else None
        return [f for f in map(one, names) if f is not None]

    def always(self) -> list:
        """Each of his buffs: does it run all the time?"""
        def one(n):
            def write(v):
                def f(d):
                    q = [b for b in d["character"]["buffs"] if b != n]
                    d["character"]["buffs"] = q + [n] if v else q
                return self.change(f)
            return Switch(f"character.buffs.{n}", f"{n} runs all the time", lambda: n in self.s.character.buffs, lambda: False, write, "In the game he has to cast it. On: he always has it, for nothing.")
        return [one(s.name) for s in self.base.prof.skills if s.use == "buff"]

    # ---- gear -----------------------------------------------------------------------------------------------------------
    def worn(self) -> list:
        """[(place, slot, name, its numbers with the changed ones)]: the place in the list; None: the weapon, last; a slot's name: his file has something there, and he wears nothing."""
        s, out = self.sheet, []
        if self._worn[0] is s:
            return self._worn[1]
        for i, (name, _, q) in enumerate(s.worn[:-1]):
            out.append((i, q["slot"], name, q))
        full = {r[1] for r in out}
        for slot in dict.fromkeys(q["slot"] for _, _, q in self.base.worn[:-1]):
            if slot not in full and not full & set(APART.get(slot, ())):
                out.append((slot, slot, None, {}))
        out.sort(key=lambda r: ORDER.index(r[1]) if r[1] in ORDER else 99)
        self._worn = s, out + [(None, "Weapon", s.worn[-1][0], s.worn[-1][2])]
        return self._worn[1]

    def _put_worn(self, pieces) -> str | None:
        b = self.base.prof.gear or ()

        def f(c):
            g = c.setdefault("gear", {})
            if sorted(pieces) == sorted(b):
                g.pop("worn", None)
            else:
                g["worn"] = [q.name if not q.changed else {"name": q.name, **dict(q.changed)} for q in pieces]
        return self._changes(f)

    def piece(self, i) -> Field:
        """What he wears there (`i`: worn's place): Enter opens the search."""
        slot, name = next((s, n) for j, s, n, _ in self.worn() if j == i)
        if i is None:
            def write(v):
                def f(c):
                    g = c.setdefault("gear", {})
                    g.pop("weapon", None)                                       # (its changed numbers were the other one's)
                    c.pop("weapon", None) if v == self.base.prof.weapon else c.update(weapon=v)
                return self._changes(f)
            return Pick("character.changes.weapon", "weapon", lambda: self.sheet.prof.weapon, lambda: self.base.prof.weapon, write, "Enter: another claw.",
                        lambda text: self.gear(text, ("Weapon",), name))
        slots = {"Coat": ("Coat", "Longcoat"), "Longcoat": ("Longcoat", "Coat")}.get(slot, (slot,))
        f = Pick(f"character.changes.gear.worn.{i}", slot.lower(), lambda: name, lambda: self._was(slot, i), lambda v: self.put_on(v, i if isinstance(i, int) and slot in SEVERAL else None),
                 "Enter: search for another one.", lambda text: self.gear(text, slots, name), say=lambda v: v or "nothing")
        f.undo = lambda: self._back(slot, i)
        return f

    def _own(self, name: str) -> profile.Piece:
        """The piece of that name as his file has it, else as the client has it."""
        return next((q for q in self.base.prof.gear or () if q.name == name), profile.Piece(name))

    def _was(self, slot: str, i) -> str | None:
        """What his file has in that place: of several rings the one with the same number; under an overall a coat and pants."""
        was = [n for n, _, q in self.base.worn[:-1] if q["slot"] == slot]
        if slot in SEVERAL:
            mine = [j for j, (_, _, q) in enumerate(self.sheet.worn[:-1]) if q["slot"] == slot]
            k = mine.index(i) if i in mine else 0
            return was[k] if k < len(was) else None
        return ", ".join(was or [n for n, _, q in self.base.worn[:-1] if q["slot"] in APART.get(slot, ())]) or None

    def _back(self, slot: str, i) -> str | None:
        """What his file has there, on again."""
        if slot in SEVERAL:
            was = self._was(slot, i)
            return self.put_on(was, i if isinstance(i, int) else None) if was else self.take_off(i)
        of = lambda q: find("worn", q.name)[1]["slot"]                                                                      # noqa: E731
        was = [q for q in self.base.prof.gear if of(q) == slot] or [q for q in self.base.prof.gear if of(q) in APART.get(slot, ())]
        gone = {slot, *(s for q in was for s in (of(q), *APART.get(of(q), ())))}
        return self._put_worn([q for q in self.sheet.prof.gear if of(q) not in gone] + was)

    def put_on(self, name: str, i: int | None = None) -> str | None:
        """Another piece: it takes the place of the one in its slot (of several: the one at `i`, or none), and what cannot be worn with it goes."""
        of = lambda q: find("worn", q.name)[1]["slot"]                                                                      # noqa: E731
        slot = find("worn", name)[1]["slot"]
        gone = set(APART.get(slot, ())) | (set() if slot in SEVERAL else {slot})
        p, new = [], self._own(name)
        for j, q in enumerate(self.sheet.prof.gear):
            if j == i or of(q) in gone:
                p += [new] if new not in p else []      # (in its place)
            else:
                p.append(q)
        return self._put_worn(p if new in p else [*p, new])

    def take_off(self, i: int) -> str | None:
        p = list(self.sheet.prof.gear)
        del p[i]
        return self._put_worn(p)

    def numbers(self, i: int | None) -> list:
        """The numbers of one piece."""
        name = next(n for j, _, n, _ in self.worn() if j == i)
        client = find("worn", name)[1]
        own = dict(self.base.prof.weapon_changed if i is None and name == self.base.prof.weapon else self._own(name).changed if i is not None else ())

        def one(k):
            get = lambda: next(q for j, _, _, q in self.worn() if j == i).get(k, 0)                                         # noqa: E731

            def write(v):
                p = self.sheet.prof
                new = dict(p.weapon_changed if i is None else p.gear[i].changed)
                new.pop(k, None) if v == client.get(k, 0) else new.update({k: v})
                if i is not None:
                    q = list(p.gear)
                    q[i] = profile.Piece(name, tuple(sorted(new.items())))
                    return self._put_worn(q)

                def f(c):
                    g = c.setdefault("gear", {})
                    g.pop("weapon", None) if new == own else g.update(weapon=new)
                return self._changes(f)
            path = "character.changes.gear.weapon" if i is None else f"character.changes.gear.worn.{i}"
            return Number(f"{path}.{k}", NUMBERS[k], get, lambda: own.get(k, client.get(k, 0)), write, f"{name}: {NUMBERS[k]}.", low=-99, high=999, whole=True)
        return [one(k) for k in NUMBERS]

    def gear(self, text: str, slots=None, now: str = "") -> list:
        """The client's equips with numbers (not the cash shop's clothes, which only look like something): what he can wear first."""
        have = self.sheet.stats
        words, out = text.lower().split(), []
        for i, name, q in _wearables():
            if slots is not None and q["slot"] not in slots or not all(w in name.lower() for w in words):
                continue
            warn = []
            if q.get("reqJob", 0) > 0 and not q["reqJob"] & 8:
                warn.append("another class")
            warn += [f"{f[3:].replace('Level', 'level')} {q[f]}" for f, v in (("reqLevel", have.level), ("reqSTR", have.str), ("reqDEX", have.dex), ("reqINT", have.int), ("reqLUK", have.luk)) if q.get(f, 0) > v]
            out.append(Item(name, name, told(q) + ("" if q["slot"] == "Ring" or has_picture(i) else "   (counts, is not drawn)"), "" if not warn else f"needs {', '.join(warn)}" if warn[0] != "another class" else ", ".join(warn), name == now))
        return sorted(out, key=lambda r: ("another class" in r.warn, bool(r.warn)))

    # ---- stars and potions ----------------------------------------------------------------------------------------------
    def stacks(self) -> list:
        """[[name, how many or None: they never end]]"""
        return [[s.name, s.many] for s in self.sheet.stars]

    def _put_stacks(self, v: list) -> str | None:
        was = [[s.name, s.many] for s in self.base.stars]
        return self._changes(lambda c: c.pop("stars", None) if v == was else c.update(stars=[n if many is None else [n, many] for n, many in v])) if v else "He needs at least one stack of stars."

    def stack(self, i: int) -> list:
        """[which stars, how many]"""
        was = [[s.name, s.many] for s in self.base.stars]
        real = lambda k: was[i][k] if i < len(was) else None                                                                # noqa: E731

        def write(k):
            def f(v):
                q = self.stacks()
                if v is None and k == 0:                # (a stack his file does not have)
                    del q[i]
                elif i >= len(q):                       # (one of his file's he does not carry now)
                    q.append(was[i])
                else:
                    q[i][k] = v
                return self._put_stacks(q)
            return f
        now = lambda k: (self.stacks()[i:i + 1] or [[None, None]])[0][k]                                                    # noqa: E731
        most = int(find("Stars", now(0))[1].get("slotMax") or 500) if now(0) else 0
        kind = Pick(f"character.changes.stars.{i}", f"stack {i + 1}", lambda: now(0), lambda: real(0), write(0),
                    "Thrown in this order: the next stack when one is empty.", lambda text: self.stars(text, now(0)), say=lambda v: v or "nothing")
        return [kind] if now(0) is None else [
            kind, Number(f"character.changes.stars.{i}.many", "    how many", lambda: now(1), lambda: real(1), write(1), f"A full stack is {most}. Nobody has said how many he carries, so by "
                         "itself a stack never ends. After the last star the attack key does nothing.", low=0, high=100000, by=100, whole=True, none=("it never ends", lambda: 0))]

    def add_stack(self, name: str) -> str | None:
        return self._put_stacks([*self.stacks(), [name, int(find("Stars", name)[1].get("slotMax") or 500)]])

    def drop_stack(self, i: int) -> str | None:
        q = self.stacks()
        del q[i]
        return self._put_stacks(q)

    def stars(self, text: str, now: str = "") -> list:
        p = self.sheet.prof
        rows = sorted((q for q in _equips()["equips"].values() if q["slot"] == "Stars"), key=lambda q: (q["incWAT"], q["name"]))
        return [Item(q["name"], q["name"], f"weapon attack {q['incWAT']}, a stack of {q.get('slotMax', '?')}", f"needs level {q['reqLevel']}" if q.get("reqLevel", 0) > p.level else "", q["name"] == now)
                for q in rows if all(w in q["name"].lower() for w in text.lower().split())]

    def potion(self, role: str) -> list:
        """[which, how many]"""
        of = lambda s, k: (lambda q: (None, 0)[k] if q is None else q[0] if k == 0 else q.many)(s.potions.get(role))         # noqa: E731

        def write(k):
            def f(v):
                q = [of(self.sheet, 0), POTIONS if of(self.sheet, 0) is None else of(self.sheet, 1)]
                q[k] = v
                was = [of(self.base, 0), of(self.base, 1)]
                if q[0] is None and v is not None:
                    return "Say first which potion it is."

                def g(c):
                    p = c.setdefault("potions", {})
                    p.pop(role, None) if q == was or q[0] is None else p.update({role: q[0] if q[1] == POTIONS else q})
                return self._changes(g)
            return f
        kind = {"hp": "HP", "mp": "MP"}.get(role.partition(":")[0], role)
        label = f"{kind} potion{' ' + role.partition(':')[2] if ':' in role else ''}"
        return [Pick(f"character.changes.potions.{role}", label, lambda: of(self.sheet, 0), lambda: of(self.base, 0), write(0), "What his potion key holds.",
                     lambda text: self.drinks(text, of(self.sheet, 0), kind), say=lambda v: v or "not known: the key does nothing"),
                Number(f"character.changes.potions.{role}.many", "    how many", lambda: of(self.sheet, 1), lambda: of(self.base, 1), write(1), f"{POTIONS} at the start of a run, unless you say another number.",
                       low=0, high=9999, by=10, whole=True)]

    def pet(self) -> list:
        """[is it out], for a character who has one."""
        if not self.base.pet:
            return []
        does = lambda s: "; ".join(f"{q.name} under {100 * q.under:.0f} % {k.upper()}" for k, q in s.pet.items())                                                      # noqa: E731
        f = Switch("character.changes.pet", "his pet drinks for him", lambda: does(self.sheet), lambda: does(self.base), lambda v: self._changes(lambda c: c.pop("pet", None) if v else c.update(pet=False)),
                   "As in the bot's last hunts: one potion after a touch or a cast that leaves him under that share.")
        f.say = lambda v: f"yes: {v}" if v else "no"
        return [f]

    def potion_roles(self) -> list:
        """hp, mp, mp:2 ... as sheet.py names his potion keys."""
        out = []
        for i in self.base.prof.items:
            if i.use in ("hp", "mp"):
                role, n = i.use, 2
                while role in out:
                    role, n = f"{i.use}:{n}", n + 1
                out.append(role)
        return out

    def drinks(self, text: str, now: str | None = None, first: str = "HP") -> list:
        seen, out = set(), []
        for q in _equips()["potions"].values():
            if q["name"] not in seen and all(w in q["name"].lower() for w in text.lower().split()):
                seen.add(q["name"])
                out.append((q, Item(q["name"], q["name"], ", ".join(f"{q[k]:+} {k.upper()}" for k in ("hp", "mp") if q.get(k)), on=q["name"] == now)))
        return [i for _, i in sorted(out, key=lambda r: (not r[0].get(first.lower()), r[0].get("hp", 0) + r[0].get("mp", 0)))]

    # ---- the bot --------------------------------------------------------------------------------------------------------
    def bot(self) -> list:
        o = lambda k: (lambda: self.options.get(k, OPTIONS[k]))                                                             # noqa: E731

        def write(k):
            def f(v):
                q = dict(self.options)
                q.pop(k, None) if v == OPTIONS[k] and k not in START else q.update({k: v})
                self.options, self.n = q, self.n + 1
            return f
        at = lambda kind, k, label, help, **more: kind(f"player.options.{k}", label, o(k), lambda: START.get(k, OPTIONS[k]), write(k), help, **more)                       # noqa: E731
        return [at(Pick, "marks", "where he hunts", "The whole map, or only the floors you mark (Enter marks a floor or takes the mark away).", find=lambda text: self.floors(text, self.options.get("marks")),
                   say=lambda v: "the whole map" if not v else f"{len(v)} floor{'s' if len(v) > 1 else ''}: {', '.join(map(str, v))}"),
                at(Number, "likeness", "likeness to you", "1: he chooses as your recordings do. 0: he only follows the EXP.", low=0.0, high=1.0, by=0.1),
                at(Switch, "buffs", "he casts his buffs himself", "Off: he has only the buffs that run all the time (page Character)."),
                at(Switch, "rests", "he takes rests", "Pauses, as you make them. Resting time does not count in an hour's figures."),
                at(Switch, "humanize", "his timing varies", "Every press a little different, as a hand's. Off: the same times always."),
                at(Switch, "trust", "he trusts the measured facts", "Off: he starts without the numbers a hunt has taught him."),
                at(Choice, "fps", "looks a second", "How often he looks and decides. Only 30 was tested against the game.", all_=lambda: [15.0, 20.0, 30.0, 60.0], say=lambda v: f"{v:g}"),
                at(Choice, "style", "style", "Whose habits he has: styles/<name>.brain.json.", all_=_styles)]

    def tuned(self) -> list:
        """The other values of his that were changed."""
        return [self.tune(k) for k in self.options.get("tune", {})]

    def tune(self, name: str) -> Field:
        """Any value of the bot's config."""
        real, get = _tunable()[name], lambda: self.options.get("tune", {}).get(name, _tunable()[name])

        def write(v):
            q = {k: x for k, x in self.options.get("tune", {}).items() if k != name}
            q |= {} if v == real else {name: v}
            self.options = {**{k: x for k, x in self.options.items() if k != "tune"}, **({"tune": q} if q else {})}
            self.n += 1
        help = "A value of the bot's own config (neuro/config.py says what it does)."
        id = f"player.options.tune.{name}"
        if isinstance(real, bool):
            return Switch(id, name, get, lambda: real, write, help)
        if isinstance(real, list):
            return Numbers(id, name, get, lambda: real, write, help)
        if isinstance(real, str):
            return Text(id, name, get, lambda: real, write, help)
        by = 1 if isinstance(real, int) else 10.0 ** math.floor(math.log10(abs(real)) - 0.5) if real else 0.1
        return Number(id, name, get, lambda: real, write, help, low=-math.inf, by=by, whole=isinstance(real, int))

    def tunable(self, text: str) -> list:
        mine = self.options.get("tune", {})
        return [Item(k, k, self.tune(k).shown(), on=k in mine) for k, v in _tunable().items() if all(w in k for w in text.lower().split())]

    # ---- what is changed ------------------------------------------------------------------------------------------------
    def character_fields(self) -> list:
        out = [self.level(), *self.points(), self.exp(), *self.skills(), *self.always()]
        for i, _, name, _ in self.worn():
            out += [self.piece(i), *(self.numbers(i) if name else ())]
        for i in range(max(len(self.stacks()), len(self.base.stars))):
            out += self.stack(i)
        for r in self.potion_roles():
            out += self.potion(r)
        return out + self.pet()

    def changed(self) -> list:
        """The fields, in the menu's order."""
        q = self.environment() + [f for k in map_of(self.s.map).files for f in self.kind(k)] + self.character_fields() + self.bot() + self.tuned()
        return [f for f in q if f.changed()]


def told(q: dict) -> str:
    """An equip's numbers."""
    return ", ".join(f"{q[k]:+}{' %' if n.endswith('%') else ''} {n.removesuffix(', %')}" for k, n in NUMBERS.items() if q.get(k)) or "no numbers"


@functools.lru_cache(1)
def _wearables() -> list:
    """[(id, name, its numbers)] by level and name; a name that stands for several with other numbers cannot be told apart and is left out."""
    names: dict = {}
    for i, q in _equips()["equips"].items():
        if q["slot"] != "Stars" and q["name"]:
            names.setdefault(q["name"], []).append((int(i), q))
    claws = {n["name"] for n in profile_weapons().values() if n.get("class") == "claw"}
    out = []
    for name, v in names.items():
        i, q = v[0]
        if any(r != q for _, r in v) or q["slot"] == "Weapon" and name not in claws or q.get("cash") and not any(k in q for k in NUMBERS):
            continue
        out.append((i, name, q))
    return sorted(out, key=lambda r: (r[2].get("reqLevel", 0), r[1]))


@functools.lru_cache(1)
def profile_weapons() -> dict:
    from ...gamedata import load_weapons
    return load_weapons()


@functools.lru_cache(1)
def _tunable() -> dict:
    cfg = Config()
    few = lambda v: isinstance(v, (list, tuple)) and v and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v)                                  # noqa: E731
    return {f"{p}.{k}": list(v) if few(v) else v for p in TUNED for k, v in sorted(vars(getattr(cfg, p)).items()) if isinstance(v, (bool, int, float, str)) or few(v)}


@functools.lru_cache(1)
def _styles() -> list:
    from ..run import REPO
    return sorted(p.name.removesuffix(".brain.json") for p in (REPO / "styles").glob("*.brain.json"))


__all__ = ["Setup", "Field", "Number", "Switch", "Choice", "Text", "Pick", "Item", "PLAYERS", "OPTIONS", "START", "told", "plain"]
