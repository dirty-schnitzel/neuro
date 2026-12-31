"""WHAT THE APP KEEPS FOR ITSELF, in a file of its own (<recording bank>\\work\\sim\\app.json): the window's size, the name of the saved character you chose last, and the keys you gave a
character's actions in here. The profiles, and with them the keys in the game and the bot's, stay as they are.

    p = Prefs()
    p.roles(prof) -> {key: role}        as players/keys.py `roles`, with your own keys in it
    p.bind(prof, "attack", "x")         -> what is to be told (two actions that changed places), or a Refusal
    p.undo(prof, "attack");  p.character = "Beeperz 35";  p.scale = 1.25
    p.said                              what is wrong with the file, "": nothing. The menu shows it, and the window says that there is something
    p.look()                            the file again, when it could not be opened the last time

A CHANGE goes into the file as it is at that moment, and changes nothing else in it: the keys another window of the app has written meanwhile stay, and so does what this app does not know (a
newer one's fields; its size, or its name of a key, until you choose that very value anew).
A DAMAGED file, or one with a bad part (`keys`, or a character's entry in it, is no table), is put aside before the first change is written: app.unread-<n>.json beside it, byte for byte, never
over an earlier one. What can be read of it counts and stays. If it cannot be put aside, nothing is written.
A HELD file (another program has it open, or Windows refuses it) is not damaged: it is asked for again for WAITS_S, and then left as it is. The change counts in here, and goes into the file with
the next one, or when the menu is opened. Nothing of this throws."""
import itertools
import json
import os
import time
from contextlib import suppress
from pathlib import Path

from ...config import corpus_root
from ..players.keys import NAMES, roles

OURS = ("esc", "f11")                   # the program's own keys
SCALES = (1.0, 1.25, 1.5)
WAITS_S = (0.02, 0.05, 0.1)             # between two tries at a file that is held (a virus scanner, the other window's look at it)
SAYS = {"left": "walk left", "right": "walk right", "up": "climb up", "down": "lie down, climb down", "attack": "throw", "jump": "jump", "hp": "HP potion", "mp": "MP potion", "hide": "hide",
        "basic": "plain throw (not built)", "loot": "pick up (nothing drops here)"}


class Refusal(str):
    """Why not."""


def say(role: str, prof=None) -> str:
    """An action in words."""
    kind, _, more = role.partition(":")
    if role == "hide" and prof is not None:
        return next((s.name for s in prof.skills if s.use == "hide"), "hide")
    if role == "attack" and prof is not None:
        return next((f"throw ({s.name})" for s in prof.skills if s.use == "single" and s.key), "throw")
    return more if kind in ("buff", "skill") else f"{SAYS[kind]} {more}" if more else SAYS.get(role, role)


def _patient(do):
    """`do()`, again after a moment while Windows refuses it."""
    for wait in WAITS_S:
        try:
            return do()
        except PermissionError:
            time.sleep(wait)
    return do()


def _sound(d: dict) -> str:
    """Takes the bad parts out of d; -> what they are, "": none. (One value that is not known is no bad part: it is not used, and it stays.)"""
    keys = d.get("keys")
    if keys is None or isinstance(keys, dict):
        bad = [n for n, q in (keys or {}).items() if not isinstance(q, dict)]
        d["keys"] = {n: q for n, q in (keys or {}).items() if n not in bad}
        return f"the keys of {', '.join(bad)[:60]}" if bad else ""
    d["keys"] = {}
    return "the keys"


def _keys(d: dict) -> dict:
    """{character: {role: key}}, the ones there are."""
    out = {n: {r: k for r, k in q.items() if k in NAMES.values()} for n, q in d.get("keys", {}).items()}
    return {n: q for n, q in out.items() if q}


def _of(d: dict, prof) -> dict:
    own = _keys(d).get(prof.name, {})
    return {r: own.get(r, k) for k, r in roles(prof).items()}


def _bind(d: dict, prof, role: str, key: str) -> str:
    """The key given to the role, in d; -> what is to be told."""
    now, real, told = _of(d, prof), {r: k for k, r in roles(prof).items()}, ""
    other = next((r for r, k in now.items() if k == key and r != role), None)
    new = {role: key}
    if other is not None:
        told = f"{key} was {say(other, prof)}: that is on {now[role]} now."
        new[other] = now[role]
    mine = {**d.get("keys", {}).get(prof.name, {}), **new}
    mine = {r: k for r, k in mine.items() if r not in new or k != real[r]}
    d["keys"] = {n: q for n, q in {**d.get("keys", {}), prof.name: mine}.items() if q}
    return told


class Prefs:
    def __init__(self, file: Path | None = None):
        self.file, self.said = Path(file or corpus_root() / "work" / "sim" / "app.json"), ""
        self._d: dict = {}                                      # what the file says, with the changes made in here
        self._todo: list = []                                   # the changes that are not in the file yet: (d) -> what is to be told
        self._shut, self._aside = False, ""                     # could it not be opened, or not be written, the last time? What is said of the one put aside
        self._sync()
        self._scale = self._d["scale"] if self._d.get("scale") in SCALES else 1.0
        self._character = self._d["character"] if isinstance(self._d.get("character"), str) else ""

    def look(self) -> None:
        if self._shut:
            self._sync()

    def _read(self) -> tuple:
        """-> (what the file says, None: nothing; its bytes when not all of it could be read; what is said of that)."""
        try:
            raw = _patient(self.file.read_bytes)
        except FileNotFoundError:
            return None, None, ""
        try:
            d = json.loads(raw)
            if not isinstance(d, dict):
                raise ValueError("it is no table")
        except (ValueError, RecursionError) as e:
            return None, raw, f"{self.file} could not be read ({str(e)[:80]})"
        bad = _sound(d)
        return d, raw if bad else None, f"{self.file}: {bad} could not be read, all else could" if bad else ""

    def _sync(self, do=None) -> str:
        """The file read, the changes that are not in it yet put into what it says (`do`: one more), and written if there are any; -> what `do` tells."""
        told = ""
        try:
            d, bad, why = self._read()
        except OSError as e:
            if do:
                told = do(self._d)
                self._todo.append(do)
            self._shut = True
            self.said = f"{self.file} cannot be opened now ({e.strerror or e}). It is left as it is: " + (
                "what you change in here is not written yet." if self._todo else "until it can be, the keys are the characters' own.")
            return told
        self._todo += [do] if do else []
        if d is not None:
            self._d = d
            for f in self._todo:
                told = f(d)
        elif do:                                                # (nothing to go by: what is known in here, which has the earlier changes)
            told = do(self._d)
        self._shut = False
        if self._todo:
            self._write(bad, why)
        else:
            self.said = f"{why}. The characters' own keys count there; the file is put aside before anything is written." if why else self._aside
        return told

    def _write(self, bad: bytes | None, why: str) -> None:
        new, aside = self.file.with_suffix(".new"), None
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            new.write_text(json.dumps(self._d, indent=1) + "\n", encoding="utf-8", newline="\n")
            aside = self._put_aside(bad) if bad is not None else None
            _patient(lambda: os.replace(new, self.file))
        except (OSError, RecursionError) as e:
            if aside:                                           # (the file is still there itself)
                with suppress(OSError):
                    aside.unlink()
            self._shut = True
            self.said = f"{why or f'{self.file} cannot be written now'}. Your changes count in here and are not written: {getattr(e, 'strerror', None) or e}."
            return
        self._todo = []
        if aside:
            self._aside = f"{why}. It is kept beside the new one as {aside.name}."
        self.said = self._aside

    def _put_aside(self, raw: bytes) -> Path:
        for n in itertools.count(1):
            f = self.file.with_name(f"{self.file.stem}.unread-{n}{self.file.suffix}")
            if f.is_dir():                                      # (Windows would refuse it, as a held file)
                continue
            try:
                out = open(f, "xb")
            except FileExistsError:
                continue
            try:
                with out:
                    out.write(raw)
            except OSError:
                with suppress(OSError):
                    f.unlink()
                raise
            return f

    @property
    def scale(self) -> float:
        return self._scale

    @scale.setter
    def scale(self, v: float) -> None:
        if v != self._scale:
            self._scale = v
            self._sync(lambda d: d.update(scale=v) or "")

    @property
    def character(self) -> str:
        """The saved character (lab.py) that was chosen last; "": none."""
        return self._character

    @character.setter
    def character(self, v: str) -> None:
        if v != self._character:
            self._character = v
            self._sync(lambda d: d.update(character=v) or "")

    # ---- keys -----------------------------------------------------------------------------------------------------------
    @property
    def keys(self) -> dict:
        """{character: {role: key}}: what is not as in his profile."""
        return _keys(self._d)

    def of(self, prof) -> dict:
        """{role: key}, in the profile's order."""
        return _of(self._d, prof)

    def roles(self, prof) -> dict:
        return {k: r for r, k in self.of(prof).items()}

    def real(self, prof) -> dict:
        return {r: k for k, r in roles(prof).items()}

    def bind(self, prof, role: str, key: str) -> str:
        if key in OURS:
            return Refusal(f"{key} is the program's own key (Esc: the menu, F11: the window's size).")
        return self._sync(lambda d: _bind(d, prof, role, key))

    def undo(self, prof, role: str) -> str:
        return self.bind(prof, role, self.real(prof)[role])
