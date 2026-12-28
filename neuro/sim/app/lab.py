"""THE APP'S EXPERIMENTS AND SAVED SETTINGS. No second way to do either: an experiment is the command `python -m neuro sim run | compare` in a process of its own, started here with files
anybody can start it with; its result is read from its folder and shown by experiment.py's own functions.

    lab = Lab()                                             <recording bank>\\work\\sim
    lab.start("name", {"A": Settings, "B": Settings}, seeds=[1, 2, 3], workers=4)      one side: `run`, two: `compare`; -> why not, or None
                                                            refused: a folder that is there already, the app's own names (OWN, ASIDE). A start of which nothing began takes away what it made, no more
    lab.look() -> Going | None                              the one that runs: how many of its runs are done, what it said last. Asked as often as wanted
    lab.stop();  lab.go_on("name")                          a stopped one keeps its runs and goes on where it was; with other code than its runs were made with the command refuses (look().fault)
    lab.all() -> [Entry];  lab.read("name") -> Result       what lies in the folder, also the command line's
    lab.keep("name", Settings);  lab.kept() -> [names];  lab.of("name") -> Settings       settings under a name: setups\\<name>.json, which the command line reads as well
    lab.keep_character("name", Character);  lab.characters() -> [names];  lab.character("name") -> Character      a character alone, for any map: characters\\<name>.json

THE GUARD BESIDE A LIVE HUNT is the command's: with one on nothing starts and it says so."""
import csv
import dataclasses
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import NamedTuple

from ...config import corpus_root
from .. import experiment as X
from ..run import REPO
from ..settings import Character, Settings

FORBIDDEN = re.compile(r'[\\/:*?"<>|]|^\.|[. ]$')
OWN = {"characters", "setups", "play", "films", "exports", "exam", "app.json", "app.new", "chart_now.png"}    # under the root (here, films.py, session.py, prefs.py, ../exam.py)
ASIDE = "app.unread-"                   # ... and what begins so: prefs.py's damaged files put aside
SAID = 6                                # of the command's last lines


class Going(NamedTuple):
    name: str
    done: int
    of: int
    seconds: float                      # since it began
    left: float | None                  # about so much longer
    said: str                           # the command's last word that is no progress
    over: bool
    fault: str                          # why it ended, when it did not end well


class Entry(NamedTuple):
    name: str
    what: str
    done: int
    of: int
    when: float
    changed: bool                       # something in it is not the real game's


class Result(NamedTuple):
    name: str
    result: dict
    rows: list
    notes: list                         # experiment.notes
    head: list                          # experiment.shown
    body: list
    folder: Path
    whole: bool                         # every run is there


def begin(command: list, root: Path) -> tuple:
    """A command of this package in a process of its own, at idle priority. `root`: the bank's work\\sim. -> (it, what it says, line by line as it comes)."""
    env, said = {**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1", "MAPLE_CORPUS": str(root.parents[1])}, []
    p = subprocess.Popen([sys.executable, *command], cwd=REPO, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                         creationflags=X.IDLE, env=env)

    def hear() -> None:
        for line in p.stdout:
            if line.strip():
                said.append(line.rstrip())
                del said[1:-400]                                # (the first line stays)
    p.ear = threading.Thread(target=hear, daemon=True)
    p.ear.start()
    return p, said


def ended(p) -> int | None:
    """Its code when it is over and all it said is heard; else None."""
    code = p.poll()
    if code is not None and hasattr(p, "ear"):
        p.ear.join(2.0)
    return code


def kill(p) -> None:
    """With everything it has started."""
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, creationflags=X.IDLE)
    p.wait(10)


class Lab:
    def __init__(self, root: Path | None = None, workers: int = X.WORKERS):
        self.root = Path(root or corpus_root() / "work" / "sim")
        self.workers = workers
        self.p, self.name, self._said, self._from, self._first, self._ended = None, "", [], 0.0, 0, None
        self._lines: dict = {}                                  # an experiment's folder -> (its log's size, how many lines)
        self._going: Going | None = None
        self._made: list = []                                   # the files the start that runs has written

    # ---- one that runs --------------------------------------------------------------------------------------------------
    @property
    def busy(self) -> bool:
        return self.p is not None and self.p.poll() is None

    def refuse(self, name: str) -> str | None:
        if not name.strip() or FORBIDDEN.search(name):
            return f"{name!r} cannot be a folder's name (no \\ / : * ? \" < > | in it, no point at an end)."

    def start(self, name: str, sides: dict, seeds: list, workers: int = X.WORKERS, beside: bool = False, keep: bool = False) -> str | None:
        why = "One experiment runs already: stop it, or wait until it is over." if self.busy else self.refuse(name)
        if why:
            return why
        d = self.root / name
        if name.lower() in OWN or name.lower().startswith(ASIDE):       # (also before it is there: what is saved later would lie in the experiment)
            return f"{name!r} is a name the app needs for itself: give the experiment another name."
        if (d / "result.json").exists():
            return f"There is an experiment called {name!r} already: give this one another name."
        old = self._unbegun(d)
        if d.exists() and not old:
            return f"There is a folder called {name!r} already, and it is no experiment's: give this one another name."
        try:
            self._clear(d, old)
            d.mkdir(parents=True, exist_ok=bool(old))
        except OSError as e:
            return f"The folder {name!r} could not be made: {e}"
        files = [d / f"{k}.json" for k in sides]
        self._made = ["asked.json", *(f.name for f in files)]
        for f, s in zip(files, sides.values()):
            s.save(f)
        (d / "asked.json").write_text(json.dumps({"files": [f.name for f in files], "seeds": seeds, "workers": workers, "beside": beside, "keep": keep}) + "\n", encoding="utf-8", newline="\n")
        self._run(name)

    @staticmethod
    def _unbegun(d: Path) -> list:
        """The files of a start of ours that was stopped before anything of it began; none when the folder holds anything else: then it is not ours."""
        try:
            files = {"asked.json", *json.loads((d / "asked.json").read_text(encoding="utf-8"))["files"]}
            there = [p.name for p in d.iterdir()]
        except (OSError, ValueError, KeyError, TypeError):
            return []
        return there if files.issuperset(there) else []

    @staticmethod
    def _clear(d: Path, files: list) -> None:
        """These of its files, and the folder when nothing else lies in it."""
        for f in files:
            (d / f).unlink(missing_ok=True)
        if files and d.exists() and not any(d.iterdir()):
            d.rmdir()

    def go_on(self, name: str) -> str | None:
        """The same command once more: experiment.py leaves out what is there."""
        if self.busy:
            return "One experiment runs already: stop it, or wait until it is over."
        if not (self.root / name / "asked.json").exists():
            return "It was not started here: start its command again with the same --name to go on with it."
        self._made = []
        self._run(name)

    def command(self, name: str) -> list:
        """What is started: anybody can type it."""
        d = self.root / name
        q = json.loads((d / "asked.json").read_text(encoding="utf-8"))
        files, seeds = [str(d / f) for f in q["files"]], q["seeds"]
        return ["-m", "neuro", "sim", "run" if len(files) == 1 else "compare", *files, "--seeds", f"{seeds[0]}-{seeds[-1]}", "--workers", str(min(q["workers"], self.workers)), "--name", name,
                *(["--beside-a-hunt"] if q["beside"] else []), *(["--keep"] if q["keep"] else [])]

    def _run(self, name: str) -> None:
        self.name, self._from, self._first, self._ended = name, time.monotonic(), self._done(name), None
        self.p, self._said = begin(self.command(name), self.root)

    def stop(self) -> None:
        """The command and its workers, at once: the runs under way are lost, the others kept."""
        if self.busy:
            kill(self.p)
            self._ended = "stopped: its runs so far are kept, and it can go on"
            f = self.root / self.name / "runs.jsonl"
            if f.exists() and not (b := f.read_bytes()).endswith(b"\n"):        # (it was in the middle of a line)
                f.write_bytes(b[:b.rfind(b"\n") + 1])

    def _done(self, name: str) -> int:
        """How many runs lie there. (Only what is new is read.)"""
        f = self.root / name / "runs.jsonl"
        try:
            size = f.stat().st_size
        except OSError:
            return 0
        was, n = self._lines.get(name, (0, 0))
        if size != was:
            with open(f, "rb") as h:
                h.seek(was if size > was else 0)
                n = (n if size > was else 0) + h.read().count(b"\n")
                self._lines[name] = h.tell(), n         # (to where it was read: a line may have come after `size`)
        return n

    def look(self) -> Going | None:
        if self.p is None:
            return self._going
        code, name = ended(self.p), self.name
        q = json.loads((self.root / name / "asked.json").read_text(encoding="utf-8"))
        of, done, t = len(q["files"]) * len(q["seeds"]), self._done(name), time.monotonic() - self._from
        new = done - self._first
        words = [x for x in self._said if not re.match(r"\d+ of \d+ runs, ", x)]
        fault = ""
        if code is not None:
            fault = self._ended or ("" if code == 0 else (words or [f"it ended with code {code}"])[-1])
        left = None if code is not None or not new else t / new * (of - done)
        self._going = Going(name, done, of, t, left, "" if code is not None else (words or [""])[-1], code is not None, fault)
        if code is not None:
            self.p = None
            d = self.root / name
            if fault and not (d / "result.json").exists() and not self._ended:                 # (nothing of it began: the name is free again)
                try:
                    self._clear(d, self._made)
                except OSError:
                    pass                                        # (another program holds one of them)
        return self._going

    # ---- what is there --------------------------------------------------------------------------------------------------
    def all(self) -> list:
        """The newest first."""
        out = []
        for f in self.root.glob("*/result.json") if self.root.exists() else ():
            try:
                r = json.loads(f.read_text(encoding="utf-8"))
                sides = [Settings.from_dict(s) for s in r["settings"].values()]
                what = " against ".join(dict.fromkeys(f"{s.character.profile}, {X.map_of(s.map).graph.name or s.map}" for s in sides))
                out.append(Entry(f.parent.name, what + (": two settings" if len(sides) == 2 else ""), self._done(f.parent.name), len(sides) * len(r["seeds"]), f.stat().st_mtime, any(s.changed() for s in sides)))
            except (OSError, ValueError, KeyError, TypeError):
                continue                                        # (not one of these, or half written)
        return sorted(out, key=lambda e: -e.when)

    def read(self, name: str) -> Result:
        """As the command shows it, by its own functions; of one that is not over the runs so far."""
        d = self.root / name
        r = json.loads((d / "result.json").read_text(encoding="utf-8"))
        order, log = list(r["settings"]), d / "runs.jsonl"
        rows = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.endswith("}")] if log.exists() else []
        rows = sorted((q for q in rows if q["seed"] in r["seeds"]), key=lambda q: (q["seed"], order.index(q["setting"])))
        t = X.table(rows, order)
        head, body = X.shown(t, order)
        return Result(name, r, rows, X.notes(r, rows), head, body, d, len(rows) == len(order) * len(r["seeds"]))

    def chart(self, q: Result) -> Path:
        """Its picture: the command's; of one that is not over, or of an older one, drawn now."""
        f = q.folder / "chart.png"
        if q.whole and f.exists():
            return f
        from ..draw import chart
        names = list(q.result["settings"])
        chart.save(self.root / "chart_now.png", q.name, q.notes, q.rows, X.table(q.rows, names), names, X.M.FIGURES)
        return self.root / "chart_now.png"

    def export(self, name: str, to: Path | None = None) -> Path:
        """Everything another person needs, in one folder: the table (CSV, picture), the chart, the settings, the figures of every run as CSV."""
        q = self.read(name)
        if not q.whole:                                         # (what is over was told by the command itself)
            X.tell(q.result, q.rows, q.folder)
        to = Path(to or self.root / "exports" / name)
        to.mkdir(parents=True, exist_ok=True)
        for f in ("table.csv", "table.png", "chart.png", "runs.jsonl", "result.json"):
            if (q.folder / f).exists():
                shutil.copyfile(q.folder / f, to / f)
        for k, s in q.result["settings"].items():
            Settings.from_dict(s).save(to / f"settings_{k}.json")
        with open(to / "runs.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["setting", "seed", "seconds", *X.M.FIGURES])
            for r in q.rows:
                w.writerow([r["setting"], r["seed"], r.get("seconds"), *((r.get("figures") or {}).get(k) for k in X.M.FIGURES)])
        return to

    # ---- settings under a name ------------------------------------------------------------------------------------------
    def keep(self, name: str, s: Settings) -> str | None:
        return self._put(self.root / "setups", name, s.save)

    def _put(self, d: Path, name: str, write) -> str | None:
        """`write(file)`, first beside the place it belongs in: when that breaks off, what was there under the name stays whole. (kept() and characters() do not see a left-over .new.)"""
        why = self.refuse(name)
        if why:
            return why
        f = d / f"{name}.json"
        new = f.with_name(f"{f.name}.new")
        try:
            d.mkdir(parents=True, exist_ok=True)
            write(new)
            os.replace(new, f)
        except OSError as e:
            return f"{name!r} could not be written: {e}"

    def kept(self) -> list:
        d = self.root / "setups"
        return [p.stem for p in sorted(d.glob("*.json"), key=lambda p: p.name.lower())] if d.exists() else []

    def of(self, name: str) -> Settings:
        """Refused with a ValueError: a file that is none."""
        return Settings.load(self.root / "setups" / f"{name}.json")

    def forget(self, name: str) -> None:
        (self.root / "setups" / f"{name}.json").unlink(missing_ok=True)

    # ---- characters under a name ----------------------------------------------------------------------------------------
    def _of(self, name: str) -> Path:
        return self.root / "characters" / f"{name}.json"

    def keep_character(self, name: str, c: Character) -> str | None:
        return self._put(self._of(name).parent, name, lambda f: f.write_text(json.dumps(dataclasses.asdict(c), indent=1) + "\n", encoding="utf-8", newline="\n"))

    def characters(self) -> list:
        return sorted((p.stem for p in self._of("x").parent.glob("*.json")), key=str.lower)

    def character(self, name: str) -> Character:
        """Refused with a ValueError in words. (Whether there is such a skill or such a claw is setup.py's to say.)"""
        try:
            return Settings.from_dict({"map": 0, "character": json.loads(self._of(name).read_text(encoding="utf-8"))}).character
        except FileNotFoundError:
            raise ValueError("its file is gone") from None
        except (OSError, ValueError, TypeError, RecursionError) as e:
            raise ValueError(f"its file is broken ({e})") from None

    def forget_character(self, name: str) -> None:
        self._of(name).unlink(missing_ok=True)
