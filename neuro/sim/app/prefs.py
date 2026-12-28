"""WHAT THE APP KEEPS FOR ITSELF, in a file of its own (<recording bank>\\work\\sim\\app.json): the window's size, the name of the saved character you chose last, and the keys you gave a
character's actions in here. The profiles, and with them the keys in the game and the bot's, stay as they are.

    p = Prefs()
    p.roles(prof) -> {key: role}        as players/keys.py `roles`, with your own keys in it
    p.bind(prof, "attack", "x")         -> what is to be told (two actions that changed places), or a Refusal
    p.undo(prof, "attack");  p.character = "Beeperz 35";  p.scale = 1.25"""
import json
import os
from pathlib import Path

from ...config import corpus_root
from ..players.keys import NAMES, roles

OURS = ("esc", "f11")                   # the program's own keys
SCALES = (1.0, 1.25, 1.5)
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


class Prefs:
    def __init__(self, file: Path | None = None):
        self.file, self.said = Path(file or corpus_root() / "work" / "sim" / "app.json"), ""
        self._scale, self._character, self.keys = 1.0, "", {}
        try:
            d = json.loads(self.file.read_text(encoding="utf-8"))
            self._scale = d["scale"] if d.get("scale") in SCALES else 1.0
            self._character = d["character"] if isinstance(d.get("character"), str) else ""
            self.keys = {str(n): {str(r): str(k) for r, k in q.items() if k in NAMES.values()} for n, q in (d.get("keys") or {}).items()}
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError, KeyError, TypeError) as e:
            self.said = f"{self.file} could not be read ({e}): the keys are the characters' own"
            self._scale, self._character, self.keys = 1.0, "", {}

    def _save(self) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        new = self.file.with_suffix(".new")
        new.write_text(json.dumps({"scale": self._scale, "character": self._character, "keys": self.keys}, indent=1) + "\n", encoding="utf-8", newline="\n")
        os.replace(new, self.file)

    @property
    def scale(self) -> float:
        return self._scale

    @scale.setter
    def scale(self, v: float) -> None:
        if v != self._scale:
            self._scale = v
            self._save()

    @property
    def character(self) -> str:
        """The saved character (lab.py) that was chosen last; "": none."""
        return self._character

    @character.setter
    def character(self, v: str) -> None:
        if v != self._character:
            self._character = v
            self._save()

    # ---- keys -----------------------------------------------------------------------------------------------------------
    def of(self, prof) -> dict:
        """{role: key}, in the profile's order."""
        own = self.keys.get(prof.name, {})
        return {r: own.get(r, k) for k, r in roles(prof).items()}

    def roles(self, prof) -> dict:
        return {k: r for r, k in self.of(prof).items()}

    def real(self, prof) -> dict:
        return {r: k for k, r in roles(prof).items()}

    def bind(self, prof, role: str, key: str) -> str:
        now, real = self.of(prof), self.real(prof)
        if key in OURS:
            return Refusal(f"{key} is the program's own key (Esc: the menu, F11: the window's size).")
        other, told = next((r for r, k in now.items() if k == key and r != role), None), ""
        if other is not None:
            told = f"{key} was {say(other, prof)}: that is on {now[role]} now."
            now[other] = now[role]
        now[role] = key
        mine = {r: k for r, k in now.items() if k != real[r]}
        self.keys = {n: q for n, q in {**self.keys, prof.name: mine}.items() if q}
        self._save()
        return told

    def undo(self, prof, role: str) -> str:
        return self.bind(prof, role, self.real(prof)[role])
