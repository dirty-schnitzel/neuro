"""THE MENU over the picture, as rows and keys: no window and no drawing in it (board.py draws it, window.py feeds it the keys and the mouse).

    m = Menu(Setup, Lab, Prefs, who, speed)
    m.key("down");  m.key("x", "x")     a key-down, and the text it types -> what the window has to do: "go on", "play", "quit", "size", or None
    m.do("more", 3)                     a click: what board.py laid under the mouse
    m.rows() -> [Row]                   the page as it is now;  m.side() -> what stands beside it
    m.n                                 changes whenever something else is to be seen

THE PAGES   Play, Map, Character, Environment, The bot, Controls, Experiment, Results, Videos, Saved settings; over a page a sub-page can lie (a piece of gear, a kind of mob, a result) and a list to
            choose from, which is searched by typing.
EVERY VALUE shows what it is; when it is not what the game, the map or the character's file has, it is marked and what they have stands beside it: Backspace or a click there puts it back.
Nothing is played before "New run": until then the menu changes its own copy (setup.py). A run of an experiment that is watched is played from the result's own settings (`to_play`): the menu's
values stay as they are.
A CHARACTER can be saved under a name (page Character; lab.py `characters`), put into the menu on any map, and be a side of an experiment. The one chosen last is in the menu at the next start."""
import dataclasses
import json
import textwrap
import time

from .. import maps as M
from ..draw import build
from ..settings import Player, Settings, mob_name
from ..world import map_of
from . import setup as U
from .films import Films, Wish, guess
from .prefs import SCALES, Refusal, say
from .setup import PLAYERS, Choice, Field, Item, Number, Pick, Setup, Switch, Text

SPEEDS = (0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0)                                  # times real time, the bot's
PAGES = (("play", "Play"), ("map", "Map"), ("character", "Character"), ("environment", "Environment"), ("bot", "The bot"), ("controls", "Controls"), ("experiment", "Experiment"),
         ("results", "Results"), ("videos", "Videos"), ("saved", "Saved settings"))
ROOM = 22                               # rows on the plate
RUN_COST = 22 / 900                     # s of one core for a second of a run with the bot (step 6's speed rows: 19 to 22 s for 900 s)
EXPORT = "$env:DOTNET_ReadyToRun=0; pwsh -NoProfile -File tools\\cwdata\\export_look.ps1 -Ids {ids}; .venv\\Scripts\\python -m neuro assets look --parts"


def other_speed(speed: float, step: int) -> float:
    return SPEEDS[min(max(SPEEDS.index(speed) + step, 0), len(SPEEDS) - 1)]


@dataclasses.dataclass
class Row:
    kind: str                           # "head", "note", "value", "button", "open" (a line that opens something), "gauge"
    text: str = ""
    more: str = ""                      # beside it
    field: Field | None = None
    act: object = None                  # what Enter does
    warn: bool = False
    share: float | None = None          # a gauge's
    help: str = ""
    undo: object = None                 # of an "open" row: what puts it back ...
    real: str = ""                      # ... to this
    drop: object = None                 # what Delete does

    @property
    def lives(self) -> bool:
        return self.kind in ("value", "button", "open")

    def changed(self) -> bool:
        return self.field.changed() if self.field is not None else self.undo is not None


@dataclasses.dataclass
class Listing:
    """A list to choose from; what is typed searches it."""
    title: str
    find: object                        # (text) -> [Item]
    pick: object                        # (value) -> why not, or None
    page: bool = False                  # it is the page itself (Map)
    several: bool = False               # Enter marks, and the list stays
    drop: object = None                 # what Delete does: (value) -> why not, or None
    query: str = ""
    at: int = 0
    top: int = 0
    items: list = dataclasses.field(default_factory=list)

    def search(self, keep=False) -> None:
        self.items = self.find(self.query)
        self.at = min(self.at, max(0, len(self.items) - 1)) if keep else next((i for i, q in enumerate(self.items) if q.on), 0) if not self.query else 0
        self.show(ROOM - 2)

    def show(self, room: int) -> None:
        self.top = max(0, min(max(min(self.top, self.at), self.at - room + 1), max(0, len(self.items) - room)))


class Menu:
    def __init__(self, setup: Setup, lab, prefs, who: str = "you", speed: float = 1.0):
        self.q, self.lab, self.prefs, self.who, self.speed = setup, lab, prefs, who, speed
        self.n = 0
        self.page, self.sub, self.list, self.typing, self.binding = "play", [], None, None, None
        self.at, self.top = {}, {}                              # by page
        self.said, self.warns = prefs.said, bool(prefs.said)    # the line at the foot
        self._heard = ""                                        # what was said of the app's own file when the menu was opened the last time
        self.playing: Settings | None = None                    # the run that is on
        self.waits = ""                                         # what the program is busy with ("the pictures of ... are being built")
        self.sides, self.runs, self.first, self.workers, self.beside, self.keep, self.name = None, 40, 1, min(4, lab.workers), False, False, ""
        self.kept_as = ""
        self.films, self.wish = Films(lab.root), Wish()
        self.wanted: tuple | None = None                        # a run to be watched, not the menu's: (its settings, what it is called, that in short)
        self.watching = self.short = ""                         # ... and what the one that is on is called
        self.chosen: tuple | None = None                        # the saved character in the menu: (its name, Character)
        self.char_as, self._hello = "", ("", False)             # the name typed for the next; what is said when the menu opens for the first time
        self.now = None                                         # the window's: () -> (the log of the run that is on, how long it is by now)
        self.table, self.scroll, self.result = True, 0, None    # of a result
        self._sure = None                                       # what was asked "again?" of

    # ---- what the window asks -------------------------------------------------------------------------------------------
    def settings(self) -> Settings:
        return self.q.settings(self.who)

    def to_play(self) -> Settings:
        """What "play" means now: the menu's settings, or the run of an experiment that is to be watched."""
        return self.wanted[0] if self.wanted else self.settings()

    def played(self, well: bool) -> None:
        """The window has played it, or could not."""
        if well:
            self.watching, self.short = self.wanted[1:] if self.wanted else ("", "")
        self.wanted = None

    def waiting(self) -> bool:
        """Would a new run be another one than the run that is on?"""
        return self.playing is not None and _bare(self.playing) != _bare(self.settings())

    def say(self, text: str | None, warns: bool = True) -> None:
        self.said, self.warns, self.n = text or "", warns and bool(text), self.n + 1

    def open(self) -> None:
        """Shown again."""
        self.typing = self.binding = self._sure = None
        if self.page == "map":
            self.list = self._maps()
        self.prefs.look()
        text, warns = self._hello
        if self.prefs.said and (self.prefs.said != self._heard or not text):    # (what is to be said besides waits for the next time)
            text, warns = self.prefs.said, True
        else:
            self._hello = "", False
        self._heard = self.prefs.said
        self.say(text, warns)

    # ---- the pages ------------------------------------------------------------------------------------------------------
    def go(self, page: str) -> None:
        self.page, self.sub, self.list, self.typing, self.binding, self._sure = page, [], None, None, None, None
        self.say("")
        if page == "map":
            self.list = self._maps()
        if page == "results":
            self._entries = self.lab.all()
        if page == "videos":
            self._made = self.films.all()
            if self.wish.what is None:
                self.wish = dataclasses.replace(self.wish, what=("now",) if self.now else ("menu",))
        self._settle()

    @property
    def where(self):
        return self.sub[-1] if self.sub else self.page

    def title(self) -> str:
        if self.list is not None and not self.list.page:
            return self.list.title
        if self.sub:
            kind, i = self.sub[-1]
            return {"piece": lambda: "Gear: " + (self._piece(i) or "nothing"), "kind": lambda: f"Mobs: {mob_name(i)}", "result": lambda: f"Result: {i}"}[kind]()
        return dict(PAGES)[self.page]

    def rows(self) -> list:
        if self.sub:
            return getattr(self, f"_sub_{self.sub[-1][0]}")(self.sub[-1][1])
        return [] if self.page == "map" else getattr(self, f"_page_{self.page}")()          # (Map is a list)

    def _value(self, f: Field) -> Row:
        return Row("value", f.label, field=f, help=f.help)

    def _plain(self, id: str, label: str, get, put, help="", kind=Choice, **more) -> Row:
        """A value of the menu's own: nothing it could be put back to."""
        def write(v):
            put(v)
            self.n += 1
        return self._value(kind(id, label, get, get, write, help, **more))

    def _page_play(self) -> list:
        q, s = self.q, self.q.s
        off = self.waiting()
        n = q.changed()
        out = [Row("button", "Go on", "Esc", act=lambda: "go on", help="The run that is on, as it is."),
               Row("button", "New run with these settings", f"this menu's; what you watch now is {self.watching}" if self.watching else "not played yet: something was changed since" if off else "the same run from its start",
                   act=self._new_run, warn=off,
                   help="Starts the run anew with what the menu says now."),
               Row("head", "What is played"),
               self._plain("who", "who plays", lambda: self.who, self._set_who, "You with the character's keys, or the project's bot while you watch.", all_=lambda: list(PLAYERS)),
               self._plain("speed", "speed", lambda: self.speed, lambda v: setattr(self, "speed", v), "Of the bot: a quarter of real time to 16 times as fast. You play in real time.",
                           all_=lambda: list(SPEEDS) if self.who == "the bot" else [1.0], say=lambda v: f"{v:g} x" + ("" if self.who == "the bot" else "  (you play in real time)")),
               Row("open", "map", M.name(s.map), act=lambda: self.go("map"), help="Enter: the list of all maps."), self._value(self._who_field()), self._value(q.field("seed")),
               Row("head", f"Not as in the game: {len(n)} change{'s' if len(n) != 1 else ''}" if n else "Everything is as the game, the map and the character's file have it")]
        out += [self._value(f) for f in n]
        if n:
            out.append(Row("button", "Put everything back", act=self._all_back, help="Every value above, at once."))
        out += [Row("head", "The program"), Row("button", "Save these settings under a name", act=lambda: self.go("saved")),
                Row("button", "Save this character under a name", act=self._to_save, help="For any map, and as a side of an experiment."),
                Row("button", "Quit", "the experiment that runs is stopped; it can go on later" if self.lab.busy else "the film that is being made is given up" if self.films.busy else "", act=lambda: "quit",
                    warn=self.lab.busy or self.films.busy)]
        return out

    def _new_run(self) -> str:
        self.wanted = None
        return "play"

    def _to_save(self) -> None:
        self.go("character")
        self.at["character"] = next(i for i, r in enumerate(self.rows()) if r.text == "Save this character")

    def _set_who(self, v: str) -> None:
        self.who = v
        if v != "the bot":
            self.speed = 1.0

    def _all_back(self) -> None:
        self.q.undo_all()
        self._now_is(None)
        self.say("Everything is as in the game again.", False)

    def _who_field(self) -> Field:
        q = self.q
        return Pick("character.profile", "character", lambda: q.s.character.profile, lambda: q.s.character.profile, self._character,
                    "His own level, points, skills and gear come with him. The recorded ones are the characters as they were on that day.", find=self._characters)

    def _characters(self, text: str) -> list:
        out = []
        for c in M.characters():
            if text.lower() in c.lower():
                why = M.why_not(c)
                out.append(Item(c, c, "" if why else f"level {self._level(c)}", why or ("cannot be drawn: for experiments only" if M.no_picture(c) else ""), c == self.q.s.character.profile))
        return out

    @staticmethod
    def _level(name: str):
        from ... import profile
        return profile.load(name).level

    def _character(self, name: str) -> str | None:
        was = self.q.s.character
        why = self.q.choose_character(name)
        if not why and name != was.profile:
            self._now_is(None)
        if not why and was.changes:
            self.say(f"{name} has his own level, points and gear; {was.profile}'s changes are gone.", False)
        return why

    # ---- maps
    def _maps(self) -> Listing:
        out = Listing("Map", self._find_maps, self._map, page=True)
        out.search()
        return out

    def _find_maps(self, text: str) -> list:
        return [Item(m, M.name(m), M.street(m), on=m == self.q.s.map) for m in M.find(text)]

    def _map(self, m: int) -> str | None:
        s = self.q.s
        own = s.fill is not None or s.start is not None or bool(s.mobs.kinds) or "marks" in self.q.options
        why = self.q.choose_map(m)
        if not why:
            self.go("play")
            self.at["play"] = 1
            self.say(f"{M.name(m)}. Enter: a new run on it." + (" The number of mobs, the floors and the single kinds are the new map's again." if own else ""), False)
        return why

    # ---- the character
    def _page_character(self) -> list:
        q = self.q
        left = q.points_left()
        out = [self._value(self._who_field()), *self._saved_rows(), self._value(q.level()), *map(self._value, q.points()),
               Row("note", f"{left} points left to raise" if left > 0 else f"{-left} points more than level {q.level().shown()} gives" if left < 0 else "all points of his level are raised", warn=left != 0),
               self._value(q.exp()), Row("head", "Skills"), *map(self._value, q.skills()), Row("head", "Gear")]
        for i, slot, name, numbers in q.worn():
            f = q.piece(i)
            own = [n for n in (q.numbers(i) if name else ()) if n.changed()]
            real = f.real() if f.changed() else ", ".join(f"{n.label} {n.real()}" for n in own)
            out.append(Row("open", slot.lower(), f"{name or 'nothing'}   {U.told(numbers) if name else ''}", act=(lambda i=i: self._into("piece", i)) if name else (lambda i=i: self._pick(q.piece(i))),
                           help="Enter: another piece, and its numbers.", undo=(lambda f=f, own=own: self._undo_piece(f, own)) if f.changed() or own else None, real=real, warn=bool(self._cannot(name))))
        out.append(Row("button", "Put on something else ...", act=self._put_on, help="A search through everything the client has with numbers. It takes the place of what is worn there."))
        out.append(Row("head", "Throwing stars, in the order they are thrown"))
        for i in range(max(len(q.stacks()), len(q.base.stars))):
            out += map(self._value, q.stack(i))
        out.append(Row("button", "One more stack of stars ...", act=lambda: self._list("One more stack of stars", q.stars, q.add_stack)))
        if len(q.stacks()) > 1:
            out.append(Row("button", "Take the last stack away", act=lambda: q.drop_stack(len(q.stacks()) - 1)))
        out.append(Row("head", "Potions"))
        for r in q.potion_roles():
            out += map(self._value, q.potion(r))
        out += map(self._value, q.pet())
        out += [Row("head", "Buffs"), *map(self._value, q.always())]
        return out

    # ---- characters under a name
    def _now_is(self, chosen: tuple | None) -> None:
        self.chosen = chosen
        self.prefs.character = chosen[0] if chosen else ""

    def _saved_rows(self) -> list:
        c, prof = self.q.s.character, self.q.sheet.prof
        there = self.lab.characters()
        now = self.chosen[0] if self.chosen else ""
        out = [Row("button", "Choose a saved character ...", f"{now} is in the menu{'' if self.chosen[1] == c else ', changed since'}" if now else f"{len(there)} saved" if there else "none saved yet",
                   act=self._choose_character, help="He comes with all that was changed in him: level, points, skills, gear, stars, potions, buffs. The map and everything else stay."),
               self._plain("kept_as", "a name for him", lambda: self.char_as or now or f"{c.profile.replace('/', ' ')} {prof.level}", lambda v: setattr(self, "char_as", v), "Another one, if you like.", kind=Text),
               Row("button", "Save this character", "for any map, as he is on this page", act=self._save_character, help="His file in profiles/ stays as it is. At the next start he is in the menu again.")]
        return out + ([Row("button", f"Delete {now}", act=lambda: self._forget_character(now), help="The saved one. What the menu says now stays.")] if now in there else [])

    def _save_character(self) -> str | None:
        name = next(r for r in self._saved_rows() if r.field is not None).field.get()
        there = next((k for k in self.lab.characters() if k.lower() == name.lower()), None)                                 # (Windows takes them for one)
        if there and self._sure != ("save character", there):
            self._sure = "save character", there
            return f"{there!r} is there already: Enter once more writes over it."
        self._sure, name = None, there or name
        c = Settings.from_dict(self.q.s.to_dict()).character
        why = self.lab.keep_character(name, c)
        if not why:
            self._now_is((name, c))
            self.char_as = ""
            self.say(f"Saved as {name!r}. At the next start he is in the menu again; on the page Experiment he can be A or B.", False)
        return why

    def _choose_character(self) -> str | None:
        if not self.lab.characters():
            return "None is saved yet: Save this character, below, keeps him as he is on this page."
        self._list("Choose a saved character", self._find_saved, lambda k: self._take(k) if k else self._as_in_file())
        self.list.drop = lambda k: self._forget_character(k) if k else None
        self.list.at = 0 if self.chosen is None else self.list.at           # (on a saved one, not on what he is already)

    def _find_saved(self, text: str) -> list:
        out = []
        for k in self.lab.characters():
            if text.lower() in k.lower():
                try:
                    c = self.lab.character(k)
                    why = self.q.cannot_be(c)
                except ValueError as e:
                    why = str(e)
                out.append(Item(k, k, "" if why else f"{c.profile}: {_what_of(c)}", why or "", self.chosen is not None and self.chosen[0] == k))
        who = self.q.s.character
        return out + ([Item(None, f"{who.profile}, as his file has him", "nothing changed", on=not who.changes and not who.buffs)] if text.lower() in who.profile.lower() else [])

    def _saved_character(self, name: str):
        """Refused with a ValueError in words."""
        try:
            c = self.lab.character(name)
            why = self.q.cannot_be(c)
        except ValueError as e:
            why = str(e)
        if why:
            why = why if len(why) < 260 else f"{why[:250]} ..."
            raise ValueError(f"{name!r} cannot be taken: {why}{'' if why.endswith('.') else '.'}")
        return c

    def _take(self, name: str) -> str | None:
        try:
            c = self._saved_character(name)
        except ValueError as e:
            return str(e)
        why = self.q.take_character(c)
        if not why:
            self._now_is((name, c))
            self.say(f"{name!r} is in the menu now: page Play, New run.", False)
        return why

    def _as_in_file(self) -> str | None:
        who = self.q.s.character.profile
        why = self.q.change(lambda d: d.update(character={"profile": who}))
        if not why:
            self._now_is(None)
            self.say(f"{who} is as his file has him again.", False)
        return why

    def _forget_character(self, name: str) -> str | None:
        if self._sure != ("forget character", name):
            self._sure = "forget character", name
            return f"Delete {name!r}? Press it once more."
        self._sure = None
        try:
            self.lab.forget_character(name)
        except OSError as e:
            return f"{name!r} could not be deleted: {e}"
        if self.chosen and self.chosen[0] == name:
            self._now_is(None)
        self.say(f"{name!r} is gone. What the menu says stays.", False)

    def offer(self) -> None:
        """At the start: the saved character chosen last, when the one that was started is he and has nothing changed. The run that is on stays as it was asked for."""
        name, now = self.prefs.character, self.q.s.character
        if not name:
            return
        try:
            c = self._saved_character(name)
        except ValueError as e:
            self.prefs.character = ""                           # (told once)
            self._hello = str(e), True
            return
        if (c.profile, now.changes, now.buffs) != (now.profile, {}, []):
            self._hello = f"{name!r} is the character you chose last: page Character, Choose a saved character.", False
        elif not self._take(name):
            self._hello = f"{name!r}, the character you chose last, is in the menu: New run plays him. Put everything back: without his changes.", False

    def _undo_piece(self, f, own) -> str | None:
        return f.undo() if f.changed() else next((w for w in [n.undo() for n in own] if w), None)

    def _cannot(self, name: str | None) -> str:
        """What the character's sheet says against it."""
        return next((m for m in self.q.sheet.marks if name and m.startswith(f"{name}: ")), "")

    def _put_on(self) -> None:
        self._list("Put on something else", lambda text: self.q.gear(text), self.q.put_on)

    def _piece(self, i) -> str | None:
        return next((n for j, _, n, _ in self.q.worn() if j == i), None)

    def _sub_piece(self, i) -> list:
        q, name = self.q, self._piece(i)
        if name is None:
            return [Row("button", "Back", "Esc", act=self._back)]
        out = [Row("button", "Back to the character", "Esc", act=self._back), self._value(q.piece(i)), Row("head", "Its numbers"), *map(self._value, q.numbers(i))]
        if i is not None:
            out.append(Row("button", "Take it off", act=lambda: q.take_off(i) or self._back()))
        return out

    # ---- the environment
    def _page_environment(self) -> list:
        q, out = self.q, []
        by = {f.id: f for f in q.environment()}
        for head, ids in (("How many mobs, and when", ("fill", "spawning.capacity", "spawning.round_s", "spawning.block_px")),
                          ("All mobs", ("mobs.every.speed", "mobs.every.hp", "mobs.every.exp", "mobs.every.damage", "mobs.follow", "mobs.hop"))):
            out += [Row("head", head), *(self._value(by[k]) for k in ids)]
        out.append(Row("head", "One kind of mob"))
        for k in M.about(q.s.map).mobs:
            own = [f for f in q.kind(k.id) if f.changed()]
            out.append(Row("open", f"{k.name} (level {k.level})", ", ".join(f"{f.label.partition(' of ')[0]} {f.shown()}" for f in own) or "as all mobs", act=lambda k=k: self._into("kind", k.id),
                           help="Enter: its own speed, HP, EXP and damage.", undo=(lambda own=own: [f.undo() for f in own] and None) if own else None, real="as all mobs"))
        return out + [Row("head", "The run"), *(self._value(by[k]) for k in ("start", "seed", "seconds")), Row("head", "Delays"), *(self._value(by[k]) for k in ("delays.picture", "delays.hand"))]

    def _sub_kind(self, k: int) -> list:
        return [Row("button", "Back to the environment", "Esc", act=self._back), *map(self._value, self.q.kind(k))]

    # ---- the bot
    def _page_bot(self) -> list:
        q = self.q
        return [*map(self._value, q.bot()), Row("head", "Any other value of his"), *map(self._value, q.tuned()),
                Row("button", "Change another value ...", act=lambda: self._list("A value of the bot's config", q.tunable, self._tune), help="neuro/config.py has what each does. For experiments.")]

    def _tune(self, name: str) -> None:
        """Into the list, to be changed there."""
        f = self.q.tune(name)
        if isinstance(f, Switch):
            return f.step(1)
        self.q.options = {**self.q.options, "tune": {**self.q.options.get("tune", {}), name: f.get()}}
        rows = self.rows()
        self.at[self.page] = next(i for i, r in enumerate(rows) if r.field is not None and r.field.id == f.id)
        self.typing = ""

    # ---- the controls
    def _page_controls(self) -> list:
        prof, p = self.q.sheet.prof, self.prefs
        now, real, out = p.of(prof), p.real(prof), [Row("head", f"{prof.name}'s keys in this program")]
        for r, k in now.items():
            f = Text(f"key.{r}", say(r, prof), lambda k=k: k, lambda r=r: real[r], lambda v, r=r: self._bound(p.undo(prof, r)),
                     "Enter, then the new key. Only in here: his keys in the game and the bot's stay as they are.")
            f.how = "bind"
            out.append(self._value(f))
        return out + [Row("head", "The window"), self._plain("scale", "size", lambda: p.scale, self._size, "F11 does the same while you play.", all_=lambda: list(SCALES),
                                                             say=lambda v: f"{v:g} x   {round(1366 * v)} x {round(768 * v)}"),
                      Row("note", "Esc: this menu.   F11: the window's size.   While the bot plays: left and right change its speed.")]

    def _size(self, v: float) -> None:
        self.prefs.scale = v

    def _bound(self, told: str) -> str | None:
        """-> why not."""
        if isinstance(told, Refusal):
            return told
        self.say(told, False)

    # ---- experiments
    def _sources(self) -> list:
        return ["menu", "real", *(f"saved character: {k}" for k in self.lab.characters()), *(f"saved: {k}" for k in self.lab.kept())]

    def _source(self, k: str) -> Settings:
        """The settings of one side, the bot playing. A run of an experiment ends at a death."""
        q = self.q
        if k.startswith("saved: "):
            s = self.lab.of(k.removeprefix("saved: "))
            s = dataclasses.replace(s, player=Player("brain", s.player.options if s.player.name == "brain" else s.player.options or dict(U.START)))
        elif k.startswith("saved character: "):                 # (on this map, nothing else changed)
            s = Settings(q.s.map, self._saved_character(k.removeprefix("saved character: ")), player=Player("brain", dict(U.START)))
        elif k == "real":
            s = Settings(q.s.map, U.Character(q.s.character.profile), player=Player("brain", dict(U.START)))
        else:
            s = q.settings("the bot")
        return dataclasses.replace(s, seconds=q.s.seconds, seed=self.first, again_s=None)

    def _named(self, k: str | None) -> str:
        n = len(self.q.changed())
        return {None: "nothing: only A", "menu": f"this menu's settings ({n} change{'s' if n != 1 else ''})" if n else "this menu's settings", "real": "the same map and character, nothing changed"}.get(k, k)

    def _of_sides(self) -> tuple:
        if self.sides is None:
            return ("real", "menu") if self.q.changed() else ("menu", None)
        return self.sides

    def _side(self, i: int, v) -> None:
        a = list(self._of_sides())
        a[i] = v
        self.sides = tuple(a)

    def _seeds(self) -> list:
        return list(range(self.first, self.first + self.runs))

    def title_of_new(self) -> str:
        """A name for it when none is typed."""
        return self.name or f"{self.q.s.character.profile.replace('/', ' ')} {''.join(c for c in M.name(self.q.s.map) if c.isalnum() or c == ' ')} {time.strftime('%m-%d %H%M')}"

    def _page_experiment(self) -> list:
        a, b = self._of_sides()
        g, two = self.lab.look(), 1 + (b is not None)
        seconds = self.runs * two * self.q.s.seconds * RUN_COST / self.workers
        whole = dict(kind=Number, whole=True)
        at = lambda k, label, help="", **more: self._plain(k, label, lambda: getattr(self, k), lambda v: setattr(self, k, v), help, **more)                                # noqa: E731
        out = []
        if g is not None:
            t = f"{g.done} of {g.of} runs, {_time(g.seconds)}" + (f", about {_time(g.left)} left" if g.left is not None else "")
            out += [Row("head", f"{'It runs' if not g.over else 'Ended' if g.fault else 'Done'}: {g.name}"), Row("gauge", t, share=g.done / max(1, g.of))]
            if g.said or g.fault:
                out += [Row("note", t, warn=True) for t in textwrap.wrap(g.fault or g.said, 84)]
            if not g.over:
                out.append(Row("button", "Stop it", "the runs that are done are kept", act=self.lab.stop))
            if g.done and (self.lab.root / g.name / "result.json").exists():
                out.append(Row("button", "Show the result" if g.over else "Show what is there so far", act=lambda: self._show(g.name)))
        busy = self.lab.busy
        out += [Row("head", "Set one up: the bot plays the same luck with each setting"),
                self._plain("side.a", "A", lambda: a, lambda v: self._side(0, v), "One setting, or the first of two.", all_=self._sources, say=self._named),
                self._plain("side.b", "B, compared with A", lambda: b, lambda v: self._side(1, v), "The second setting on the same seeds: the result says what is different, and how sure that is.",
                            all_=lambda: [None, *self._sources()], say=self._named),
                at("runs", "runs of each", "40 runs of 600 s show a change of EXP an hour of 5 % or more. Fewer show only larger ones.", low=1, high=400, by=10, **whole), self._value(self.q.field("seconds")),
                at("first", "first seed", "The runs take this seed and the ones after it.", low=0, high=10 ** 9, **whole),
                at("workers", "programs at once", "Each on one core, at the lowest priority.", low=1, high=self.lab.workers, **whole),
                at("beside", "also beside a live hunt", "No: while the real bot or a recording runs, nothing starts and what runs waits. Yes: on with two at most.", kind=Switch),
                at("keep", "keep every run's folder", "Log, looks and events of each run, some 30 MB for 15 minutes.", kind=Switch),
                self._plain("name", "name", self.title_of_new, lambda v: setattr(self, "name", v), "Its folder's name in the recording bank under work\\sim.", kind=Text),
                Row("button", "Start", "one runs already" if busy else f"{self.runs * two} runs, about {_time(seconds)}", act=self.start, warn=busy)]
        return out

    def start(self) -> str | None:
        a, b = self._of_sides()
        if a == b:
            return "A and B are the same: choose another one for B, or none."
        try:
            sides = {"setting": self._source(a)} if b is None else {"A": self._source(a), "B": self._source(b)}
        except (ValueError, OSError) as e:
            return U.plain(e)
        name = self.title_of_new()
        why = self.lab.start(name, sides, self._seeds(), self.workers, self.beside, self.keep)
        if not why:
            self.name, self.top["experiment"] = "", 0           # (the mark not on "Stop it": one Enter too many would stop it)
            self.at["experiment"] = next(i for i, r in enumerate(self.rows()) if r.field is not None and r.field.id == "side.a")
            self.say(f"Started: {name}. You can go on playing; this page shows how far it is.", False)
        return why

    # ---- results
    def _page_results(self) -> list:
        v = self._entries
        if not v:
            return [Row("note", "No experiment lies here yet: the page Experiment starts one.")]
        return [Row("open", e.name, f"{e.what}   {e.done} of {e.of} runs, {time.strftime('%d.%m. %H:%M', time.localtime(e.when))}", act=lambda e=e: self._show(e.name), warn=e.done < e.of) for e in v]

    def _show(self, name: str) -> str | None:
        try:
            self.result = self.lab.read(name)
        except (OSError, ValueError, KeyError) as e:
            return f"{name} cannot be read: {e}"
        self.sub, self.table, self.scroll = [("result", name)], True, 0
        self.say("")

    def _sub_result(self, name: str) -> list:
        return []                                               # (board.py draws it from `self.result`)

    def _result_key(self, name: str) -> str | None:
        r, k = self.result, {"left": "table", "right": "table", "t": "table"}.get(name, name)
        sides = list(r.result["settings"])
        if k == "table":
            self.table, self.scroll = not self.table, 0
        elif k in ("up", "down", "pageup", "pagedown", "home", "end"):
            self.scroll = max(0, 0 if k == "home" else 10 ** 6 if k == "end" else self.scroll + {"up": -1, "down": 1, "pageup": -20, "pagedown": 20}[k])
        elif k == "e":
            self.say(f"Everything of it is in {self.lab.export(r.name)}", False)
        elif k == "g" and not r.whole:
            why = self.lab.go_on(r.name)
            self.say(why)
            if not why:
                self.go("experiment")
        elif k in ("a", "b") and ord(k) - 97 < len(sides):
            s = Settings.from_dict(r.result["settings"][sides[ord(k) - 97]])
            why = self.q.take(s)
            if not why:
                self.q.take_options(s.player.options)
                self.go("play")
                self.at["play"] = 1
            self.say(why or f"The settings of {r.name}{', ' + k.upper() if len(sides) > 1 else ''} are in the menu now. Enter: a new run with them.", bool(why))
        elif k == "w":                                          # one of its runs, seen
            return self._of_which("Which one do you want to watch?", self._watch)
        elif k == "v":                                          # ... or filmed
            return self._of_which("Which one is to be filmed?", self._film_side)
        return None

    def _of_which(self, title: str, then) -> str | None:
        """`then(side)` with the side that is meant: of two it is asked."""
        s = self.result.result["settings"]
        if len(s) == 1:
            return then(next(iter(s)))
        items = [Item(k, k, _what(Settings.from_dict(v))) for k, v in s.items()]
        self._list(title, lambda text: [i for i in items if i.text.lower().startswith(text.lower())], then)

    def _watch(self, side: str) -> str:
        """Its first run, to the field; the menu keeps what it says."""
        r = self.result
        s, two = Settings.from_dict(r.result["settings"][side]), len(r.result["settings"]) > 1
        self.wanted = dataclasses.replace(s, seed=r.result["seeds"][0], engine=None), f"{side} of {r.name}" if two else r.name, f"watching {side}" if two else ""
        return "play"

    def _film_side(self, side: str) -> None:
        self._film_of(("run", self.result.name, side))
        self.go("videos")

    # ---- videos
    def _film_of(self, what: tuple) -> None:
        """Another run: all of it, until something else is said."""
        self.wish = dataclasses.replace(self.wish, what=what, first=0.0, last=None, seed=self._of_run(what[1])["seeds"][0] if what[0] == "run" else None)

    def _of_run(self, name: str) -> dict:
        return json.loads((self.lab.root / name / "result.json").read_text(encoding="utf-8"))

    def _filmed(self, what: tuple) -> tuple:
        """-> (in words, how long it is or None)."""
        kind, *a = what
        if kind == "now":
            return "the run that is on, up to now", self.now()[1] if self.now else 0.0
        if kind == "menu":
            return f"the bot with this menu's settings, seed {self.q.s.seed}", self.q.s.seconds
        if kind == "run":
            s = self._of_run(a[0])["settings"]
            return f"{f'{a[1]} of ' if len(s) > 1 else ''}the experiment {a[0]}", s[a[1]]["seconds"]
        q = next((q for q in self.films.plays() if str(q.file) == a[0]), None)
        return (f"{q.character}, {q.map}, {q.who}, {time.strftime('%d.%m. %H:%M', time.localtime(q.when))}", q.seconds) if q else ("a play that is gone", None)

    def _find_films(self, text: str) -> list:
        """What can be filmed."""
        v = [(("now",), "the run that is on, up to now", _clock(self.now()[1]))] if self.now else []
        v.append((("menu",), "the bot with this menu's settings", f"{_clock(self.q.s.seconds)}, not played yet"))
        v += [(("play", str(q.file)), f"{q.character}, {q.map}", f"{time.strftime('%d.%m. %H:%M', time.localtime(q.when))}, {_clock(q.seconds)}, {q.who}") for q in self._plays]
        v += [(("run", e.name, k), f"{e.name}{f', {k}' if len(names) > 1 else ''}", f"an experiment's run: {_what(Settings.from_dict(names[k]))}") for e, names in self._runs for k in names]
        return [Item(what, a, b, on=what == self.wish.what) for what, a, b in v if text.lower() in f"{a} {b}".lower()]

    def _choose_film(self) -> None:
        self._plays, self._runs = self.films.plays(), [(e, self._of_run(e.name)["settings"]) for e in self.lab.all() if e.done]
        self._list("What is filmed", self._find_films, self._film_of)

    def _wished(self, k: str, label: str, kind, help="", **more) -> Row:
        return self._plain(f"film.{k}", label, lambda: getattr(self.wish, k), lambda v: setattr(self, "wish", dataclasses.replace(self.wish, **{k: v})), help, kind, **more)

    def _page_videos(self) -> list:
        g, w, out, busy = self.films.look(), self.wish, [], self.films.busy
        if g is not None:
            if g.over and not g.fault and not any(e.file == g.file for e in self._made):
                self._made = self.films.all()
            t = f"{g.done:,} of {g.of:,} pictures, {_time(g.seconds)}" + (f", about {_time(g.left)} left" if g.left is not None else "") if g.of else "it begins"
            out += [Row("head", "It is being made" if not g.over else "Not made" if g.fault else "Ready"), *([] if g.over and g.fault else [Row("gauge", t, share=g.done / max(1, g.of))])]
            for i in range(0, len(g.fault or g.said), 84):
                out.append(Row("note", (g.fault or g.said)[i:i + 84], warn=True))
            if not g.over:
                out.append(Row("button", "Stop it", "nothing of it stays", act=self.films.stop))
            elif g.hunt:
                out.append(Row("button", "Film beside the live hunt", "at idle priority; the hunt needs this PC's fast cores", act=lambda: self.films.start(dataclasses.replace(self.films.wish, beside=True), self.films.settings), warn=True))
        said, seconds = self._filmed(w.what)
        till = (seconds or 0.0) if w.last is None else w.last
        n, made, mb = guess(max(0.0, till - w.first), w.speed, 5.0 if w.results else 0.0)
        its = f"{w.what[2]}: {_what(Settings.from_dict(self._of_run(w.what[1])['settings'][w.what[2]]))}. " if w.what[0] == "run" else ""
        out += [Row("head", "Make one"), Row("open", "what is filmed", said, act=self._choose_film, help=its + "Enter: the run that is on, an earlier play, a run of an experiment, or the bot with this menu's settings. "
                    "It is played again, picture by picture, and is the same run to the last event; if the simulator has changed since, it says so.")]
        if w.what[0] == "run":
            seeds = self._of_run(w.what[1])["seeds"]
            out.append(self._wished("seed", "its seed", Choice, "Which of the experiment's runs.", all_=lambda: seeds))
        out += [self._wished("speed", "speed", Choice, "Below 1 the pictures between are drawn, none is shown twice. Above 2 a picture is one moment: what happens until the next one is not seen.",
                             all_=lambda: list(SPEEDS), say=lambda v: f"{v:g} x"),
                self._wished("first", "from", Number, "The second of the run it begins with.", high=max(0.0, till - 0.1), by=10.0, unit=" s"),
                self._wished("last", "to", Number, "The second it ends with. Backspace: the end of the run.", low=w.first + 0.1, high=seconds or 1e6, by=10.0, unit=" s", none=("the end", lambda: seconds or 0.0)),
                self._wished("results", "the figures on the picture", Switch, "The run's figures so far, and for five seconds at the end those of all of it."),
                Row("button", "Film it", "one is being made already" if busy else f"{n:,} pictures, about {_time(made)}, up to {mb:.0f} MB", act=self.film, warn=busy)]
        out += [Row("head", "Made"), *(Row("open", e.text, e.what, act=lambda e=e: self.films.open(e.file)) for e in self._made)]
        if not self._made:
            out.append(Row("note", "nothing yet"))
        return [*out, Row("button", "Open their folder", act=lambda: self.films.folder.mkdir(parents=True, exist_ok=True) or self.films.open(self.films.folder))]

    def film(self) -> str | None:
        w, s = self.wish, None
        if w.last is not None and w.last <= w.first:
            return "It ends before it begins: change from or to."
        if w.what == ("now",):
            file, seconds = self.now()
            if seconds < 0.1:
                return "The run that is on has not begun yet."
            w = dataclasses.replace(w, what=("play", str(file)))
        elif w.what == ("menu",):
            s = dataclasses.replace(self.q.settings("the bot"), again_s=None)                                               # (a death ends it, as in an experiment)
        why = self.films.start(w, s)
        if not why:
            self.at["videos"] = next(i for i, r in enumerate(self.rows()) if r.text == "what is filmed")                    # (not on "Stop it")
            self.say("Started. You can go on playing; this page shows how far it is.", False)
        return why

    # ---- saved settings
    def _page_saved(self) -> list:
        name = self._plain("kept_as", "name", lambda: self.kept_as, lambda v: setattr(self, "kept_as", v), "Type a name, then save.", kind=Text)
        out = [Row("head", "Save what the menu says now"), name, Row("button", "Save", act=self._save), Row("head", "Saved")]
        v = self.lab.kept()
        for k in v:
            out.append(Row("open", k, "Enter: into the menu.   Delete: away with it", act=lambda k=k: self._load(k), drop=lambda k=k: self._forget(k)))
        return out if v else [*out, Row("note", "nothing yet")]

    def _save(self) -> str | None:
        there = next((k for k in self.lab.kept() if k.lower() == self.kept_as.lower()), None)                               # (Windows takes them for one)
        if there and self._sure != ("save", there):
            self._sure = "save", there
            return f"{there!r} is there already: Enter once more writes over it."
        self._sure, name = None, there or self.kept_as
        why = self.lab.keep(name, self.q.settings(self.who)) if name else "It needs a name: type one in the line above."
        if not why:
            self.kept_as = name
            self.say(f"Saved as {name!r}. The command line takes it too: neuro sim run {self.lab.root / 'setups' / name}.json", False)
        return why

    def _load(self, name: str) -> str | None:
        try:
            s = self.lab.of(name)
        except (OSError, ValueError) as e:
            return f"{name}: {e}"
        why = self.q.take(s)
        if not why:
            self.q.take_options(s.player.options)
            self.who, self.kept_as = "the bot" if s.player.name == "brain" else "you", name
            self.say(f"{name!r} is in the menu now: page Play, New run.", False)
        return why

    def _forget(self, name: str) -> str | None:
        if self._sure != ("forget", name):
            self._sure = "forget", name
            return f"Delete {name!r}? Press Delete once more."
        self._sure = None
        try:
            self.lab.forget(name)
        except OSError as e:
            return f"{name!r} could not be deleted: {e}"
        self.say(f"{name!r} is gone.", False)

    # ---- moving about ---------------------------------------------------------------------------------------------------
    def _into(self, kind: str, i) -> None:
        self.sub.append((kind, i))
        self.at[self.where], self.top[self.where] = 1, 0
        self.say("")

    def _back(self) -> None:
        self.sub.pop()
        if self.page == "results" and not self.sub:
            self._entries = self.lab.all()
        self.say("")

    def _list(self, title: str, find, pick, several: bool = False) -> None:
        self.list = Listing(title, find, pick, several=several)
        self.list.search()
        self.say("")

    def _pick(self, f: Pick) -> None:
        if f.id.endswith(".marks"):
            def mark(i):
                v = set(self.q.options.get("marks") or ()) ^ {i}
                f.put(sorted(v) or None)
            return self._list("Floors he hunts on", f.find, mark, several=True)
        self._list(f"{f.label.strip().capitalize()}: {f.shown()}", f.find, f.put)

    def _settle(self) -> None:
        """The marked row is one that lives, and it is seen."""
        rows = self.rows()
        if not rows:
            return
        k = self.where
        at = min(self.at.get(k, 0), len(rows) - 1)
        if not rows[at].lives:
            at = next((i for i in (*range(at, len(rows)), *range(at, -1, -1)) if rows[i].lives), at)
        top = max(0, min(max(min(self.top.get(k, 0), at - 1), at - ROOM + 2), max(0, len(rows) - ROOM)))
        self.at[k], self.top[k] = at, max(0, top)

    def _move(self, n: int) -> None:
        rows, k = self.rows(), self.where
        live = [i for i, r in enumerate(rows) if r.lives]
        if not live:
            return
        at = self.at.get(k, 0)
        j = live.index(at) if at in live else 0
        self.at[k] = live[(j + n) % len(live)] if abs(n) == 1 else live[min(max(j + n, 0), len(live) - 1)]
        self.typing = self._sure = None

    def row(self) -> Row | None:
        """The marked one."""
        rows = self.rows()
        self._settle()
        r = rows[self.at.get(self.where, 0)] if rows else None
        return r if r is not None and r.lives else None

    # ---- keys -----------------------------------------------------------------------------------------------------------
    def key(self, name: str, text: str = "", shift: bool = False) -> str | None:
        """A key-down -> what the window has to do."""
        self.n += 1
        if self.waits:
            return None
        text = text if text.isprintable() else ""
        text = text or (name if len(name) == 1 else " " if name == "space" else "")
        if self.binding is not None:
            return self._bind(name)
        if self.typing is not None:
            return self._type(name, text)
        if name == "tab":
            order = [p for p, _ in PAGES]
            return self.go(order[(order.index(self.page) + (-1 if shift else 1)) % len(order)])
        if self.list is not None:
            return self._in_list(name, text)
        if name == "esc":
            return self._back() if self.sub else "go on"
        if self.sub and self.sub[-1][0] == "result":
            return self._result_key(name)
        if name in ("up", "down", "pageup", "pagedown", "home", "end"):
            self._move({"up": -1, "down": 1, "pageup": -10, "pagedown": 10, "home": -999, "end": 999}[name])
            return self._settle()
        r = self.row()
        if r is None:
            return None
        if name in ("left", "right"):
            return self._step(r, 1 if name == "right" else -1)
        if name in ("backspace", "delete"):
            return self._told(r.drop()) if r.drop is not None and name == "delete" else self._put_back(r)
        if name in ("enter", "space"):
            return self._enter(r)
        if text and r.field is not None and isinstance(r.field, (Number, Text)) and r.field.how != "bind":
            self.typing = text
            self.say("")
        return None

    def _told(self, why: str | None) -> None:
        """What a change was answered with."""
        if why:
            self.say(why)
        elif self.warns:
            self.say("")
        self._settle()

    def _step(self, r: Row, n: int) -> str | None:
        if r.field is None:
            return None
        before = self.prefs.scale
        self._told(r.field.step(n))
        return "size" if self.prefs.scale != before else None

    def _put_back(self, r: Row) -> None:
        if r.changed():
            self._told((r.undo or r.field.undo)())

    def _enter(self, r: Row) -> str | None:
        if r.kind in ("button", "open"):
            got = r.act()
            if got in ("go on", "play", "quit"):
                return got
            return self._told(got) if isinstance(got, str) else self._settle()
        f = r.field
        if f.how == "pick":
            return self._pick(f)
        if f.how == "bind":
            self.binding = f.id.removeprefix("key.")
            return self.say(f"Press the new key for {f.label} (Esc: leave it as it is).", False)
        if isinstance(f, (Number, Text)):
            v = f.get()
            self.typing = "" if v is None or isinstance(f, Number) else f.shown().strip("-") if isinstance(f, Text) else ""
            return self.say("Type it, then Enter (Esc: leave it as it is).", False)
        return self._step(r, 1)

    def _bind(self, name: str) -> None:
        role, self.binding = self.binding, None
        self.say("")
        if name != "esc":
            self._told(self._bound(self.prefs.bind(self.q.sheet.prof, role, name)))

    def _type(self, name: str, text: str) -> None:
        if name == "esc":
            self.typing = None
            self.say("")
        elif name == "backspace":
            self.typing = self.typing[:-1]
        elif name in ("enter", "up", "down", "tab"):
            r, typed, self.typing = self.row(), self.typing, None
            self.say("")
            if r is not None and r.field is not None and typed.strip():
                self._told(r.field.type(typed))
            if name in ("up", "down") and not self.warns:
                self._move(1 if name == "down" else -1)
        elif text:
            self.typing += text
        self._settle()

    def _in_list(self, name: str, text: str) -> str | None:
        v = self.list
        if name == "delete" and v.drop is not None:
            if v.items:
                why = v.drop(v.items[v.at].value)
                v.search(keep=True)
                self.say(why) if why else None
            return None
        self._sure = None
        if name == "esc":
            if v.query:
                v.query = ""
                v.search()
            elif v.page:
                return "go on"
            else:
                self.list = None
                self.say("")
                self._settle()
        elif name in ("up", "down", "pageup", "pagedown", "home", "end"):
            n = {"up": -1, "down": 1, "pageup": -(ROOM - 3), "pagedown": ROOM - 3, "home": -10 ** 6, "end": 10 ** 6}[name]
            v.at = min(max(v.at + n, 0), max(0, len(v.items) - 1))
            v.show(ROOM - 2)
        elif name == "backspace":
            v.query = v.query[:-1]
            v.search()
        elif name == "enter":
            return self._choose()
        elif text and (text != " " or v.query):
            v.query += text
            v.search()
        return None

    def _choose(self) -> str | None:
        v = self.list
        if not v.items:
            return None
        why = v.pick(v.items[v.at].value)
        if why == "play":
            self.list, self.n = None, self.n + 1
            return why
        if v.several:
            v.search(keep=True)
        elif not why and self.list is v:
            self.list = None
        self.say(why) if why else None
        self._settle() if self.list is None else None
        self.n += 1

    # ---- the mouse ------------------------------------------------------------------------------------------------------
    def do(self, what: str, i=None) -> str | None:
        """What lies under a click (board.py's hits)."""
        self.n += 1
        if self.waits:
            return None
        if what == "page":
            return self.go(i)
        if what == "key":                                       # a button that is a key
            return self.key(i, i if len(i) == 1 else "")
        if what == "item":
            again = self.list.at == i
            self.list.at = i
            return self._choose() if again or not self.list.page else None                                                  # (on the map page the first click shows it)
        if what in ("row", "less", "more", "undo"):
            self.binding = self.typing = None
            rows = self.rows()
            if i >= len(rows) or not rows[i].lives:
                return None
            self.at[self.where] = i
            r = rows[i]
            if what == "undo":
                return self._put_back(r)
            if what in ("less", "more"):
                return self._step(r, 1 if what == "more" else -1)
            return self._enter(r) if r.kind != "value" or r.field.how in ("pick", "bind", "flip", "type") or isinstance(r.field, Number) else None
        return None

    def wheel(self, n: int) -> None:
        """Rows down."""
        self.n += 1
        if self.list is not None:
            v = self.list
            v.at = min(max(v.at + n, 0), max(0, len(v.items) - 1))
            v.show(ROOM - 2)
        elif self.sub and self.sub[-1][0] == "result":
            self.scroll = max(0, self.scroll + n)
        elif self.typing is None:
            k, rows = self.where, self.rows()
            self.top[k] = max(0, min(self.top.get(k, 0) + n, max(0, len(rows) - ROOM)))
            live = [i for i, r in enumerate(rows) if r.lives and self.top[k] <= i < self.top[k] + ROOM]
            if live:
                self.at[k] = min(max(self.at.get(k, 0), live[0]), live[-1])

    # ---- beside the rows ------------------------------------------------------------------------------------------------
    def side(self) -> list:
        """[(what, ...)]: "title" t; "text" t, warns; "pair" name, now, was; "figure"; "map" id; "mobs" About; "floors" ids."""
        if self.list is not None:
            v = self.list.items[self.list.at] if self.list.items else None
            if v is None:
                return [("text", "nothing is called that", False)]
            if self.list.page:
                return self._about(v.value)
            out = [("title", v.text)] + ([("text", v.more, False)] if v.more else []) + ([("text", v.warn[:1].upper() + v.warn[1:] + ".", True)] if v.warn else [])
            return out + ([("floors", v.value)] if "floor" in self.list.title.lower() or v.text.startswith("floor ") else [])
        r = self.row() if self.where[0] != "result" else None
        out = []
        if r is not None:
            f = r.field
            out = [("title", (f.label if f else r.text).strip())]
            if r.help:
                out.append(("text", r.help, False))
            if r.changed():
                out.append(("text", f"As it really is: {r.real or f.real()}. Backspace puts it back.", True))
            if f is not None and f.id in ("start", "player.options.marks"):
                v = f.get()
                out.append(("floors", v if v else map_of(self.q.s.map).start if f.id == "start" else ()))
        if self.page == "character" or self.sub and self.sub[-1][0] == "piece":
            out += self._numbers()
        elif self.page == "play":
            out += [("title", "What the simulator does not do here")] +[("text", g.text, False) for g in M.about(self.q.s.map).gaps] + [("text", M.EVERYWHERE, False)]
        elif self.sub and self.sub[-1][0] == "kind":
            k = next(k for k in M.about(self.q.s.map).mobs if k.id == self.sub[-1][1])
            f = self.q.s.mobs.of(k.id)
            out += [("mobs", (k,)), *(("pair", name, say(v * x), say(v)) for name, v, x, say in (
                ("HP", k.hp, f.hp, lambda v: f"{v:,.0f}"), ("EXP", k.exp, f.exp, lambda v: f"{v:,.0f}"), ("speed", k.speed, f.speed, lambda v: f"{v:.0f} px/s"),
                ("its attack", k.damage, f.damage, lambda v: f"{v:,.0f}")))]
        elif self.page == "experiment":
            for k, side in zip("AB", self._of_sides()):
                if side is not None:
                    try:
                        out += [("title", f"{k}: {self._named(side)}"), ("text", _what(self._source(side)), False)]
                    except (ValueError, OSError) as e:
                        out += [("title", k), ("text", U.plain(e), True)]
        elif self.page == "environment" and not any(q[0] == "floors" for q in out):
            out += [("title", "Mobs of this map, as the game has them"), ("mobs", M.about(self.q.s.map).mobs)]
        return out

    def _about(self, m: int) -> list:
        a = M.about(m)
        census = [n for n in list(a.fills)[1:]]
        return [("title", a.name), ("text", f"{a.street}, {a.id}", False), ("map", m), ("mobs", a.mobs),
                ("text", f"Holds {a.fill} mobs by the formula{'; in real hunts ' + ' and '.join(map(str, census)) + ' were counted' if census else ''}; {a.points} spawn points.", False),
                *([("title", "What the simulator does not do here")] + [("text", g.text, False) for g in a.gaps] if a.gaps else [("text", "Nothing that belongs to this map alone is missing.", False)]), ("text", M.EVERYWHERE, False),
                *([] if build.have(m) else [("text", "Its pictures are built when it is played for the first time: a second or two.", False)])]

    def _numbers(self) -> list:
        """What the character is with all that, and what his file makes of him."""
        from ..draw.figure import look_of
        s, b = self.q.sheet, self.q.base
        n, m, out = s.now(tuple(s.always)), b.now(()), [("figure",)]
        one = lambda q: (lambda lo, hi: f"{lo:,} - {hi:,}")(*q.star_span())                                                 # noqa: E731
        for name, x, y in (("HP", f"{s.hp:,}", f"{b.hp:,}"), ("MP", f"{s.mp:,}", f"{b.mp:,}"), ("a star takes", one(s), one(b)), ("critical", f"{100 * s.stats.critical:.0f} %", f"{100 * b.stats.critical:.0f} %"),
                           ("STR DEX INT LUK", " ".join(map(str, s.stats[1:5])), " ".join(map(str, b.stats[1:5]))), ("accuracy, avoid", f"{s.stats.accuracy}, {s.stats.evasion}", f"{b.stats.accuracy}, {b.stats.evasion}"),
                           ("defence", str(s.stats.defence), str(b.stats.defence)), ("walks", f"{n.walk:.0f} px/s", f"{m.walk:.0f} px/s"), ("jumps at", f"{n.jump:.0f} px/s", f"{m.jump:.0f} px/s"),
                           ("throws every", f"{n.swing:.2f} s", f"{m.swing:.2f} s"), ("reaches", f"{s.reach:.0f} px", f"{b.reach:.0f} px")):
            out.append(("pair", name, x, y))
        out += [("text", t[:1].upper() + t[1:] + ".", t not in b.marks) for t in s.marks]
        why = M.no_picture(s.name)
        if why:
            return [q for q in out if q[0] != "figure"] + [("text", why[:1].upper() + why[1:] + ".", True)]
        missing = look_of(s)["not shown"]
        if missing:
            names = [name for name, i, _ in s.worn if f"{i:08d}" in missing]
            out.insert(1, ("text", f"Counts, but is not drawn: {', '.join(names)}. Its pictures are not taken out of the client yet: Ctrl+C copies the command that does it.", True))
        return out

    def command(self) -> str:
        """What gets the pictures of the gear that has none; empty: nothing is missing."""
        from ..draw.figure import look_of
        s = self.q.sheet
        missing = [] if M.no_picture(s.name) else look_of(s)["not shown"]
        return EXPORT.format(ids=",".join(missing)) if missing else ""

    def hint(self) -> str:
        """The keys, at the foot."""
        if self.binding is not None:
            return "press the key   Esc leave it"
        if self.typing is not None:
            return "Enter take it   Esc leave it"
        if self.list is not None:
            return f"type to search   Up Down   Enter {'mark' if self.list.several else 'choose'}   " + ("Delete away with it   " if self.list.drop else "") + ("Tab next page   Esc close" if self.list.page else "Esc back")
        if self.sub and self.sub[-1][0] == "result":
            return "Left Right table or chart   Up Down   Esc back"
        r = self.row()
        if r is None:
            return "Tab next page   Esc close"
        f = r.field
        what = "Enter do it" if r.kind == "button" else "Enter open" if r.kind == "open" else {"pick": "Enter choose", "bind": "Enter another key", "type": "type it", "flip": "Left Right change"}.get(
            f.how, "Left Right change   type a number" if isinstance(f, Number) else "Left Right change")
        return what + ("   Backspace put back" if r.changed() else "") + "   Up Down   Tab next page   Esc " + ("back" if self.sub else "close")


def _bare(s: Settings) -> dict:
    return {k: v for k, v in s.to_dict().items() if k not in ("engine", "again_s", "seconds")}


def _what(s: Settings) -> str:
    """What is changed in it, the bot's own options too."""
    real = {**U.OPTIONS, **U.START}
    v = [t.removeprefix("character.") for t in s.changed()] + [f"the bot's {k}: {q}" for k, q in {**U.OPTIONS, **s.player.options}.items() if q != real.get(k)]
    return "; ".join(v) or "nothing changed"


def _what_of(c) -> str:
    """Of a character alone, his level first."""
    s = Settings(0, c)
    v = [t.removeprefix("character.") for t in s.changed()]
    return "; ".join([f"level {c.changes['level']}" if "level" in c.changes else f"level {Menu._level(c.profile)}", *(t for t in v if not t.startswith("level: "))])


def _clock(s: float) -> str:
    return f"{int(s // 60)}:{int(s % 60):02d}"


def _time(s: float) -> str:
    return f"{s:.0f} s" if s < 90 else f"{s / 60:.0f} min" if s < 5400 else f"{s / 3600:.1f} h"
