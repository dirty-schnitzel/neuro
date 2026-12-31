"""THE APP'S VIDEOS. No second way to make one: a film is the command `python -m neuro sim film` in a process of its own (draw/film.py), started here; what is there is read from its folder.

    q = Films(lab.root)                                     <recording bank>\\work\\sim; the films lie in its folder films
    q.start(Wish(("play", log), speed=4.0)) -> why not, or None
    q.start(Wish(("menu",)), Settings)                      the bot plays these settings
    q.look() -> Going | None                                the one that is made: how far it is. Asked as often as wanted
    q.stop()                                                nothing of it stays
    q.all() -> [Entry];  q.plays() -> [Play];  q.open(file) in this PC's own player

BESIDE A LIVE HUNT the command starts nothing; `Going.hunt` says so, the menu asks, and only `Wish.beside` makes it."""
import dataclasses
import json
import os
import re
import subprocess
import time
from pathlib import Path
from typing import NamedTuple

from ..draw.film import FPS, HUNT_ON, clock
from ..maps import name as map_name
from ..settings import Settings
from .lab import begin, ended, kill

PER_S = 300                             # pictures made in a second (evidence D; step 9's gate: 300 to 350)
MB_A_MINUTE = 35                        # of film, at most
MOST = 200                              # plays that are listed


@dataclasses.dataclass(frozen=True)
class Wish:
    what: tuple | None = None           # ("now",) the run that is on; ("menu",) the bot with the menu's settings; ("play", a log); ("run", an experiment, one of its settings)
    speed: float = 1.0
    first: float = 0.0
    last: float | None = None           # None: to the end
    results: bool = False
    seed: int | None = None             # of an experiment's run
    beside: bool = False                # a live hunt


class Going(NamedTuple):
    done: int                           # pictures
    of: int
    seconds: float                      # since it began
    left: float | None
    said: str
    over: bool
    fault: str
    hunt: bool                          # nothing began: a live hunt is on
    file: Path | None


class Entry(NamedTuple):
    text: str
    what: str
    file: Path
    when: float


class Play(NamedTuple):
    file: Path
    who: str
    character: str
    map: str
    seconds: float
    when: float


class Films:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.folder = self.root / "films"
        self.p, self.wish, self.settings, self._said, self._from, self._ended = None, None, None, [], 0.0, ""
        self._going: Going | None = None
        self._read: dict = {}                                   # a log -> (its size, Play)

    @property
    def busy(self) -> bool:
        return self.p is not None and self.p.poll() is None

    def start(self, wish: Wish, settings: Settings | None = None) -> str | None:
        """`settings`: of ("menu",)."""
        if self.busy:
            return "A film is being made already: stop it, or wait until it is ready."
        if wish.what[0] == "menu":
            self.folder.mkdir(parents=True, exist_ok=True)
            settings.save(self.folder / "menu.json")
        self.wish, self.settings, self._from, self._ended, self._going = wish, settings, time.monotonic(), "", None
        self.p, self._said = begin(self.command(wish), self.root)

    def command(self, w: Wish) -> list:
        kind, *a = w.what
        what = {"menu": lambda: self.folder / "menu.json", "play": lambda: a[0], "run": lambda: self.root / a[0]}[kind]()
        return ["-m", "neuro", "sim", "film", str(what), "--speed", f"{w.speed:g}", "--from", f"{w.first:g}", *(["--to", f"{w.last:g}"] if w.last is not None else []),
                *(["--results"] if w.results else []), *(["--setting", a[1], *(["--seed", str(w.seed)] if w.seed is not None else [])] if kind == "run" else []), *(["--beside-a-hunt"] if w.beside else [])]

    def stop(self) -> None:
        if self.busy:
            kill(self.p)
            self._ended = "stopped: nothing of it is kept"
            f = self._file()
            for _ in range(20):
                try:
                    f.with_name(f"{f.stem}.part.mp4").unlink(missing_ok=True) if f else None
                    break
                except OSError:                                 # (Windows lets go of it a moment later)
                    time.sleep(0.05)

    def _file(self) -> Path | None:
        return next((Path(x.removeprefix("into ")) for x in list(self._said) if x.startswith("into ")), None)

    def look(self) -> Going | None:
        if self.p is None:
            return self._going
        code, t = ended(self.p), time.monotonic() - self._from
        said = list(self._said)
        n = [re.match(r"(\d+) of (\d+) pictures, ", x) for x in said]
        done, of = next(((int(q[1]), int(q[2])) for q in reversed(n) if q), (0, 0))
        words = [x for x, q in zip(said, n) if not q and not x.startswith("into ")]
        fault = "" if code in (None, 0) else self._ended or (words or [f"it ended with code {code}"])[-1]
        left = t / done * (of - done) if code is None and done > 60 else None
        self._going = Going(of if code == 0 else done, of, t, left, "" if code is not None else (words or [""])[-1], code is not None, fault, code == HUNT_ON, self._file())
        if code is not None:
            self.p = None
        return self._going

    # ---- what is there --------------------------------------------------------------------------------------------------
    def all(self) -> list:
        """The newest first."""
        out = []
        for f in self.folder.glob("*.mp4") if self.folder.exists() else ():
            try:
                q, when = json.loads(f.with_suffix(".json").read_text(encoding="utf-8")), f.stat().st_mtime
                out.append(Entry(f"{time.strftime('%d.%m. %H:%M', time.localtime(when))}  {q['character']}",
                                 f"{q['map name']}, {q['who']}, {q['speed']:g} x, {clock(q['seconds'])}, {q['MB']:.0f} MB", f, when))
            except (OSError, ValueError, KeyError, TypeError):
                continue                                        # (no film of ours, or one under way)
        return sorted(out, key=lambda e: -e.when)

    def plays(self) -> list:
        """The logs of the window's runs, the newest first."""
        d = self.root / "play"
        files = sorted(((f.stat(), f) for f in d.glob("*.jsonl")), key=lambda q: -q[0].st_mtime)[:MOST] if d.exists() else []
        out = []
        for st, f in files:
            if self._read.get(f, (None,))[0] != st.st_size:
                self._read[f] = st.st_size, _play(f, st)
            if self._read[f][1] is not None:
                out.append(self._read[f][1])
        return out

    @staticmethod
    def open(file: Path) -> None:
        os.startfile(file)


def _play(f: Path, st) -> Play | None:
    """Its first line and its last ones; None: nothing was played, or it is no log."""
    try:
        with open(f, "rb") as h:
            s = json.loads(h.readline())["head"]["settings"]
            h.seek(max(0, st.st_size - 4096))
            tail = h.read().split(b"\n")[:-1]
        t = 0.0
        for x in reversed(tail):
            q = json.loads(x) if x.startswith((b'{"end"', b'{"p"')) else {}
            t = q["end"]["seconds"] if "end" in q else q["p"][0] if "p" in q else 0.0
            if t:
                break
        return Play(f, "the bot" if s["player"]["name"] == "brain" else "you", s["character"]["profile"], map_name(s["map"]), t, st.st_mtime) if t else None
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None


def guess(seconds: float, speed: float, card: float) -> tuple:
    """-> (pictures, s to make them, MB)."""
    n = round(seconds * FPS / speed + card * FPS)
    return n, 1.5 + n / PER_S, n / FPS / 60 * MB_A_MINUTE


__all__ = ["Films", "Wish", "Going", "Entry", "Play", "guess"]
