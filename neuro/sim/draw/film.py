"""A RUN AS A VIDEO (PLAN-simulator step 9). Not a recording: the run is played again from what was kept of it, and every picture is drawn as the window draws it. A SIMULATION: nothing here
reads the game or sends it a key.

    python -m neuro sim film WHAT                       the whole of it at real time, into <corpus>\\work\\sim\\films
    python -m neuro sim film WHAT --speed 4 --results   four times as fast, with the figures so far on the picture and the whole run's at the end
    python -m neuro sim film WHAT --speed 0.25 --from 41 --to 51        ten seconds of it, slowly

WHAT       a play of yours: its log, <corpus>\\work\\sim\\play\\<date>_<time>_<character>_<map>.jsonl (the bot watched in the window has one too)
           a kept run: its folder, or the settings.json in it
           an experiment: its folder; --setting B --seed 7 say which of its runs (left out: the first setting, the first seed)
           a settings file: the bot plays it, for as long as the file says
           Of the first and the third the name alone is enough.
THE SAME RUN, OR NONE   the run is held against what was kept of it: every event (a log), or the digest of all events and keys (a kept run, an experiment's). When the engine or the character's
           file has changed since and something else happens, it says so and no film is left. --anew: film what the settings give now all the same; the picture then says that it is another run.
           (A settings file on its own promises nothing: there is nothing to compare.)
SPEED      0.25 to 16. The film has 60 pictures a second at any speed, each one moment of the run, none shown twice and none mixed of two. At 0.25 they are the moments between, 1/240 s apart
           (the camera moves every 30 ms, as the game's: the scenery goes on every seventh picture). At 16 there is one each 0.27 s of the run, and what happens between two is not seen, only counted.
--results  the figures so far (measures.py's), new once a second of the film; at its end the last picture stands CARD_S longer with those of the whole run.
THE FILE   H.264, yuv420p, x264 on the CPU, THREADS threads at idle priority, 15 to 35 MB a minute of film. Beside it <name>.json: what it is of. Its own notes say SIMULATED, and
           tools/data/corpus.py refuses a folder with such a file.
A LIVE HUNT   with one on nothing starts, and a film under way waits until it is over; --beside-a-hunt: go on, with half the threads."""
import argparse
import contextlib
import ctypes
import json
import math
import os
import queue
import re
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

from ...config import corpus_root
from .. import measures as M
from ..events import row
from ..experiment import IDLE, Gate, HuntOn
from ..look import HANDS_S, Eye
from ..run import MARK, Run, commit
from ..settings import Settings
from ..world import Fell, World
from .show import Show

FPS, SLOWEST, FASTEST = 60, 0.25, 16.0
THREADS, PRESET, CRF = 4, "veryfast", 18        # evidence D's
CARD_S = 5.0
CUT_S = 0.1                             # no longer without a look at what happened: a number on the picture is told while its mob is still there
AHEAD = 3                               # pictures drawn while one is on its way to the encoder
SAID_S = 1.0
IDLE_THREAD = -15                       # Windows' THREAD_PRIORITY_IDLE
SIMULATED = "SIMULATED, not the game"   # in the file's own notes; tools/data/corpus.py looks for it, as in a run's log
SHOWN = ("kills an hour", "EXP an hour", "hours to the next level", "casts a kill", "casts that hit nothing, %", "damage a cast", "touches a kill", "hits a minute", "potions an hour", "deaths",
         "mobs in view", "shooting, % of the time", "travelling, %", "walking up, %", "waiting, %", "on ropes, %")
HUNT_ON = 3                             # the command's code when a live hunt keeps it from starting


class Cannot(ValueError):
    """What cannot be filmed, and why."""


class Another(Cannot):
    """The run that was kept is not what comes out now."""


# ---- what is filmed ---------------------------------------------------------------------------------------------------------
class Kept(NamedTuple):
    """What was asked for, found."""
    settings: Settings
    seconds: float                      # how long the run is
    source: str                         # in words: where it is from
    keys: list | None = None            # [(t, role, down)] of a log; None: the bot plays
    events: list | None = None          # what a log says happened
    whole: bool = True                  # the log has its end (else it is still written, or its program was killed)
    lines: list | None = None           # the bot's own, of a log: [(t, text)]
    digest: str | None = None
    engine: str | None = None           # that it was played with

    @property
    def who(self) -> str:
        return "the bot" if self.settings.player.name == "brain" else "you"


def read_log(file: Path) -> Kept:
    """app/session.py's."""
    head, keys, events, lines, last, end = None, [], [], [], 0.0, None
    with open(file, encoding="utf-8") as f:
        for text in f:
            try:
                q = json.loads(text)
            except ValueError:                                  # (the last line, half written)
                break
            if "k" in q:
                t, _, role, down = q["k"]
                keys.append((t, role, bool(down)))
            elif "e" in q:
                events.append(q["e"])
            elif "p" in q:
                last = q["p"][0]
            elif "say" in q:
                lines.append(tuple(q["say"]))
            elif "head" in q:
                head = q["head"]
            elif "end" in q:
                end = q["end"]["seconds"]
    if head is None or "settings" not in head:
        raise Cannot(f"{file} is no log of a play: it has no settings in it")
    s = Settings.from_dict(head["settings"])
    if not (end or last):
        raise Cannot(f"{file}: nothing was played in it")
    return Kept(s, last if end is None else end, f"the play {file.stem}", keys, events, end is not None, lines if s.player.name == "brain" else None, engine=s.engine)


def _run_of(folder: Path) -> Kept:
    s, mark = Settings.load(folder / "settings.json"), json.loads((folder / MARK).read_text(encoding="utf-8"))
    told = folder / "events.jsonl"                              # (its first line is no event)
    events = [json.loads(x) for x in told.read_text(encoding="utf-8").splitlines()[1:]] if told.exists() else None
    return Kept(s, mark["seconds"], f"the run {folder.name}", events=events, digest=mark.get("digest"), engine=mark.get("engine"))


def _one_of(folder: Path, setting: str | None, seed: int | None) -> Kept:
    r = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    names, log = list(r["settings"]), folder / "runs.jsonl"
    name, seed = setting or names[0], r["seeds"][0] if seed is None else seed
    if name not in names or seed not in r["seeds"]:
        raise Cannot(f"{folder.name} has the settings {', '.join(names)} on the seeds {r['seeds'][0]} to {r['seeds'][-1]}: no {name}, seed {seed}")
    s = Settings.from_dict({**r["settings"][name], "seed": seed})
    rows = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.endswith("}")] if log.exists() else []
    q = next((q for q in rows if (q["setting"], q["seed"]) == (name, seed)), None)
    if q is None:
        raise Cannot(f"{folder.name}: the run of {name}, seed {seed} is not done yet")
    if q["error"] is not None:
        raise Cannot(f"{folder.name}: the run of {name}, seed {seed} broke off with a fault ({q['error']}) and cannot be played to an end")
    return Kept(s, q["seconds"], f"the experiment {folder.name}{f', {name}' if len(names) > 1 else ''}, seed {seed}", digest=q["digest"], engine=r["engine"])


def find(what, setting: str | None = None, seed: int | None = None, root: Path | None = None) -> Kept:
    """`root`: <corpus>\\work\\sim, where a name alone is looked for."""
    root, p = Path(root or corpus_root() / "work" / "sim"), Path(what)
    p = next((q for q in (p, root / p, root / "play" / p, root / "play" / f"{p}.jsonl", root / "setups" / f"{p}.json") if q.exists()), None)
    if p is None:
        raise Cannot(f"{what}: there is no such file or folder, and no play or experiment is called so in {root}")
    try:
        if p.is_dir():
            if (p / MARK).exists() and (p / "settings.json").exists():
                k = _run_of(p)
            elif (p / "result.json").exists():
                return _one_of(p, setting, seed)
            else:
                raise Cannot(f"{p}: neither a run's folder nor an experiment's")
        elif p.suffix == ".jsonl":
            k = read_log(p)
        elif p.name == "settings.json" and (p.parent / MARK).exists():
            k = _run_of(p.parent)
        else:
            s = Settings.load(p)
            k = Kept(s, s.seconds, f"the settings {p.name}")
    except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
        raise e if isinstance(e, Cannot) else Cannot(f"{p} cannot be read: {e}")
    if setting is not None or seed is not None:
        raise Cannot("--setting and --seed choose a run of an experiment; this is none")
    if k.keys is None and k.who == "you":
        raise Cannot(f"{p}: you play in these settings, and only the bot plays by himself. A play of yours is filmed from its log (the folder {root / 'play'})")
    return k


# ---- played again -----------------------------------------------------------------------------------------------------------
class Again:
    """The run once more, on to any moment of it: a `show` for the picture, `news` for the status line. `check` False: whatever comes is right."""

    def __init__(self, k: Kept, check: bool = True):
        self.k, self.check, self.seconds, self.ended, self.whole, self.other, self.end, self.digest = k, check, k.seconds, False, None, None, "", None
        if k.keys is None:
            try:
                self.r = Run(k.settings).watch()
            except (ValueError, LookupError) as e:
                raise Cannot(f"{k.source} cannot be played: {e}")
            self.w, eye, self.bot = self.r.world, self.r.eye, self.r.player
        else:
            self.r, self.bot, self.w = None, None, World(k.settings)
            eye = Eye(self.w)
            eye.track = M.Track(eye)
        self.eye, self.next, self.seen = eye, 0, 0
        self.show = Show(self.w, eye)

    def to(self, t: float, pressed=lambda w, role, t: None) -> list:
        """-> what happened since the last call. `pressed`: told of each key-down of a log before it is pressed."""
        first = len(self.w.events)
        try:
            while self.w.t < t - 1e-9 or not self.w.t:
                a = min(t, self.w.t + CUT_S)
                self._bot(a) if self.bot is not None else self._keys(a, pressed)
                self.show.seen()
                self._compare()
                if a >= t:
                    break
        except (KeyError, IndexError, TypeError, ArithmeticError, AttributeError) as e:
            raise Cannot(f"the bot broke off with a fault at {self.w.t:.1f} s: {e!r}")
        return self.w.events[first:]

    def _bot(self, t: float) -> None:
        r, p = self.r, self.bot
        while r.goes_on(self.k.seconds) and p.n / p.fps + HANDS_S <= t + 1e-9:
            r.step()
            self.show.seen()
        if r.goes_on(self.k.seconds) or r.fell is None:
            try:
                self._over() if not r.goes_on(self.k.seconds) else None
                return p.on(t)
            except Fell:                                        # (between two looks: the next one tells it)
                r.step()
        self._over()
        self.w.t = t                                            # (he is nowhere any more: the picture stands)

    def _over(self) -> None:
        """The bot's run is over, with nothing after it yet: the moment its digest and its figures are of."""
        if not self.ended:
            r = self.r
            self.ended, self.seconds, self.events, self.digest, self.whole = True, r.seconds, len(self.w.events), r.digest(), r.measures()["figures"]
            self.end = r.fell or r.stop or ("he died" if r.world.dead != math.inf else "")
            if self.k.digest is not None and self.k.digest != self.digest:
                self._differs(f"it ends after {self.seconds:g} s with {self.events:,} events, and they are not the ones that were kept")

    def _keys(self, t: float, pressed) -> None:
        keys = self.k.keys
        while self.next < len(keys) and keys[self.next][0] <= t:
            at, role, down = keys[self.next]
            if at > self.k.seconds:
                break
            self._safe(lambda at=at: self.show.run(at))
            pressed(self.w, role, at) if down else None
            self._safe(lambda at=at, role=role, down=down: self.show.key(max(at, self.w.t), role, down))
            self.next += 1
        self._safe(lambda: self.show.run(t))

    def _safe(self, go) -> None:
        """Who falls out of the map is put back, as in the window."""
        try:
            go()
        except Fell:
            self.w.again()
            go()

    def _compare(self) -> None:
        """What a log says happened, one event after the other."""
        if self.k.events is None:
            return
        for e in self.w.events[self.seen:]:
            was = self.k.events[self.seen] if self.seen < len(self.k.events) else None
            # (the bot's world goes on a moment after his last look, for the last picture: what comes then is not of the run, and the digest is taken before it)
            if self.other is None and (was is not None or self.k.whole and self.bot is None) and json.loads(json.dumps(row(e), default=float)) != was:
                self._differs(f"at {e.t:.2f} s there is now {_word(row(e))}, and then there was {_word(was)}")
            self.seen += 1

    def _differs(self, what: str) -> None:
        self.other = what
        if self.check:
            raise Another(f"NOT FILMED: {self.k.source} does not come out again as it was: {what}. It was played with the engine {self.k.engine or 'of no known commit'}, this is {commit()}: the rules, "
                          f"or the character's file, have changed since. --anew films what the same settings{' and keys' if self.k.keys is not None else ''} give now, marked so.")

    def finish(self) -> str:
        """On to the run's end without a picture, for the comparison. -> what is known now, in words."""
        k, self.events = self.k, len(self.w.events)
        if k.digest is None and k.events is None:
            return "what the settings give; there is no earlier run to compare it with"
        self.to(k.seconds)
        if k.keys is not None:
            self.events = len(self.w.events)
            due = len(k.events) if k.whole else sum(e[1] < k.seconds - CUT_S for e in k.events)                             # (of a log without an end the last ones may be told later)
            if self.other is None and self.seen < due:
                self._differs(f"{self.seen:,} events, and then there were {len(k.events):,}")
        if self.other is not None:
            return f"NOT the run that was kept: {self.other}"
        return f"the same run as {k.source}, to the last of its {self.events:,} events" + ("" if k.whole else " (its log has no end: as far as it goes)")

    def figures(self) -> dict:
        """measures.py's, of the run up to now; when it is over, of all of it."""
        if self.whole is not None:
            return self.whole
        q, lines = self.eye.track, self.r.lines if self.r is not None else self.k.lines
        t = self.w.t
        return M.measure(self.w.events, M.facts(self.w, t), q.looks, q.keys, lines)["figures"]

    def close(self) -> None:
        if self.r is not None:
            self.r.close()


def _word(e: list | None) -> str:
    return "nothing more" if e is None else f"{e[0]!r} at {e[1]:.2f} s"


# ---- the pictures -----------------------------------------------------------------------------------------------------------
def moments(first: float, last: float, speed: float) -> list:
    """The run's time of every picture."""
    return [first + k * speed / FPS for k in range(max(1, math.ceil((last - first) * FPS / speed - 1e-6)))]


def word(speed: float) -> str:
    """For the status line."""
    return f"film, {speed:g} x"


def note(speed: float) -> str:
    """Of a fast film, for the plate under who plays: what a picture of it is."""
    return f"{speed:g} x: one moment a picture, {speed / FPS:.2f} s apart" if speed > 2 else ""


class Plate:
    """The figures, over the picture's right side."""
    ROW, WIDE = 19, 268

    def __init__(self):
        self.q, self.at = None, None

    def put(self, title: str, figures: dict) -> None:
        from PySide6.QtGui import QFontMetrics

        from .paint import GREY, W, WHITE, YELLOW, font, plate
        fm, texts = QFontMetrics(font(13)), [(10, 19, title, YELLOW)]
        for i, k in enumerate(SHOWN):
            v, y = figures.get(k), 19 + self.ROW * (i + 1) + 4
            text = "-" if v is None else f"{v:,.{M.FIGURES[k]}f}"
            texts += [(10, y, k, GREY), (self.WIDE - 10 - fm.horizontalAdvance(text), y, text, WHITE)]
        self.q, self.at = plate((self.WIDE, 19 + self.ROW * len(SHOWN) + 14), texts, 13), W - self.WIDE - 8

    def draw(self, p) -> None:
        p.setOpacity(0.88)
        p.drawImage(self.at, 8, self.q)


def clock(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


class Film:
    """Every picture of it, in order: `for q in film.pictures()`; a QImage of the painter's, to be used before the next is asked for (`into`: or one's own to draw on)."""

    def __init__(self, k: Kept, speed: float = 1.0, first: float = 0.0, last: float | None = None, results: bool = False, check: bool = True, said: str | None = None):
        if not SLOWEST <= speed <= FASTEST:
            raise Cannot(f"--speed {speed:g}: from {SLOWEST:g} to {FASTEST:g} times real time")
        last = k.seconds if last is None else last
        if not 0 <= first < last <= k.seconds + 1e-6:
            raise Cannot(f"from {first:g} to {last:g} s: {k.source} is {k.seconds:g} s long")
        from ..maps import no_picture
        why = no_picture(k.settings.character.profile)
        if why:
            raise Cannot(why)
        from .art import Art
        from .paint import Painter, Panel
        self.k, self.speed, self.first, self.last, self.results = k, speed, first, last, results
        self.at = moments(first, last, speed)
        self.run = Again(k, check)
        self.word = word(speed) if said is None else said
        self.panel = Panel(note(speed) if said is None else "", rest="in the film's .json", first_of_all="" if check else f"played anew from {k.source}: it may be another run")
        self.art = Art(self.run.w)
        self.painter = Painter(self.art)
        self.plate = Plate() if results else None

    @property
    def count(self) -> int:
        """How many pictures."""
        return len(self.at) + (round(CARD_S * FPS) if self.results else 0)

    def pictures(self, into=None):
        told = -math.inf
        for i, t in enumerate(self.at):
            self.panel.news(self.run.to(t, self.panel.pressed))
            if self.run.ended and t >= self.run.seconds:        # (he died, or the bot stopped: there is no more of it)
                del self.at[max(i, 1):]
                self.last = self.run.seconds
                if i:
                    break
            if t - told >= self.speed - 1e-9 and self.plate:
                told = t
                self.plate.put(f"so far, {clock(t)} of {clock(self.k.seconds)}", self.run.figures())
            yield self._draw(into)
        if self.plate:
            self.run.to(self.last)
            self.plate.put(f"the whole run, {clock(self.last)}" if self.run.ended or self.last >= self.k.seconds - 1e-6 else f"from the start to {clock(self.last)}", self.run.figures())
            for _ in range(round(CARD_S * FPS)):
                yield self._draw(into)

    def _draw(self, into):
        if into is not None:
            self.painter.img = into()
        return self.painter.picture(self.art.compose(self.run.show), self.panel.get(self.run.show, self.word), None if self.plate is None else self.plate.draw)


# ---- the file ---------------------------------------------------------------------------------------------------------------
def encoder(out: Path, title: str, threads: int, size: tuple) -> list:
    """The command. Its colours are the ones a player takes a picture of this height for (BT.709), and the file says so."""
    return ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{size[0]}x{size[1]}", "-r", str(FPS), "-i", "-",
            "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", PRESET, "-crf", str(CRF), "-threads", str(threads), "-g", str(2 * FPS),
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart",
            "-metadata", f"title=SIMULATION: {title}", "-metadata", f"comment={SIMULATED}. Made by python -m neuro sim film", "-f", "mp4", str(out)]


class Encoder:
    """Fed by a thread of its own: `room()` -> a picture to draw on, when one is free; `put(q)`."""

    def __init__(self, out: Path, title: str, threads: int = THREADS):
        from PySide6.QtGui import QImage

        from .art import H, W
        try:
            self.p = subprocess.Popen(encoder(out, title, threads, (W, H)), stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=IDLE)
        except OSError as e:
            raise Cannot(f"ffmpeg is needed to write a video and could not be started: {e}")
        self.free, self.full, self.fault = queue.Queue(), queue.Queue(), None
        for _ in range(AHEAD):
            self.free.put(QImage(W, H, QImage.Format.Format_RGB32))
        self.thread = threading.Thread(target=self._write, daemon=True)
        self.thread.start()

    def _write(self) -> None:
        while (q := self.full.get()) is not None:
            if self.fault is None:
                try:
                    self.p.stdin.write(q.constBits())
                except OSError as e:
                    self.fault = e
            self.free.put(q)

    def room(self):
        q = self.free.get()
        if self.fault is not None:
            self.close()
        return q

    def put(self, q) -> None:
        self.full.put(q)

    def close(self) -> None:
        """The file is done, or why not."""
        self.full.put(None)
        self.thread.join()
        with contextlib.suppress(OSError):
            self.p.stdin.close()
        said = self.p.stderr.read().decode("utf-8", "replace").strip()
        if self.p.wait() or self.fault is not None:
            raise Cannot(f"ffmpeg could not write the video: {said[-400:] or self.fault}")

    def kill(self) -> None:
        self.p.kill()
        self.p.wait()


class Beside:
    """A live hunt that begins while a film is made: it waits (experiment.py's guard, asked in a thread of its own: a question takes half a second)."""

    def __init__(self, beside: bool, say, look=None):
        self.gate = Gate(1, beside, say=say, **({} if look is None else {"look": look}))
        try:
            self.gate.start()
        except HuntOn:
            raise HuntOn(f"{self.gate.hunt} is on: no film was begun (--beside-a-hunt: make it all the same)") from None
        self.open, self.over = threading.Event(), False
        self.open.set()
        threading.Thread(target=self._ask, daemon=True).start()

    def _ask(self) -> None:
        while not self.over:
            time.sleep(1.0)
            (self.open.set if self.gate.open_for(0) else self.open.clear)()


def name_of(k: Kept, speed: float) -> str:
    from .paint import map_name
    s = k.settings
    q = f"{s.character.profile}_{map_name(s.map)}_{'bot' if k.who == 'the bot' else 'played'}_seed{s.seed}_{speed:g}x_{datetime.now():%Y%m%d_%H%M%S}"
    return "_".join(re.sub(r"[^\w.\-]+", " ", q.replace("/", "-")).split())


def make(k: Kept, out: Path, speed: float = 1.0, first: float = 0.0, last: float | None = None, results: bool = False, check: bool = True, beside: bool = False, threads: int = THREADS, say=print,
         look=None) -> dict:
    """The film and the file beside it, whose content is given back. It appears under its name when it is whole and right."""
    from .paint import map_name, played
    guard = Beside(beside, say, look)
    part, begun = out.with_name(f"{out.stem}.part.mp4"), time.monotonic()
    enc = film = None
    k32 = ctypes.windll.kernel32
    me = ctypes.c_void_p(k32.GetCurrentThread())
    was = k32.GetThreadPriority(me)
    k32.SetThreadPriority(me, IDLE_THREAD)                      # (this thread draws; ffmpeg is idle as a whole)
    try:
        if check and k.digest is not None and k.events is None and k.engine != commit():
            say("the simulator has changed since that run: first, without pictures, whether it is still the same one")
            with contextlib.closing(Again(k)) as a:
                a.finish()
        film = Film(k, speed, first, last, results, check)
        out.parent.mkdir(parents=True, exist_ok=True)
        s, n, told = k.settings, 0, time.monotonic()
        say(f"into {out}")
        say(f"0 of {film.count} pictures, 0 s")
        enc = Encoder(part, f"{played(s, s.seed)}, {k.source}", max(1, threads // 2) if guard.gate.hunt else threads)
        for q in film.pictures(enc.room):
            enc.put(q)
            n += 1
            if time.monotonic() - told > SAID_S:
                told = time.monotonic()
                say(f"{n} of {film.count} pictures, {told - begun:.0f} s")
            while not guard.open.is_set():
                time.sleep(0.5)
        enc.close()
        checked = film.run.finish()
        seconds, size = n / FPS, part.stat().st_size
        r = {"simulated": True, "by": "python -m neuro sim film", "of": k.source, "who": k.who, "character": s.character.profile, "map": s.map, "map name": map_name(s.map), "seed": s.seed, "speed": speed,
             "from": first, "to": film.last, "run seconds": film.run.seconds, "pictures": n, "pictures a second": FPS, "of them the results, standing": n - len(film.at), "seconds": seconds,
             "ended": film.run.end, "checked": checked, "events": film.run.events, "digest": film.run.digest, "MB": round(size / 1e6, 1), "MB a minute": round(size / 1e6 * 60 / seconds, 1),
             "made in s": round(time.monotonic() - begun, 1), "engine": commit(), "engine of the run": k.engine, "changed": s.changed(), "figures": film.run.figures(), "settings": s.to_dict()}
        os.replace(part, out)
        out.with_suffix(".json").write_text(json.dumps(r, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
        return r
    except BaseException:
        if enc is not None:
            enc.kill()
        for _ in range(20):                                     # (Windows lets go of a killed program's file a moment later)
            try:
                part.unlink(missing_ok=True)
                break
            except OSError:
                time.sleep(0.1)
        raise
    finally:
        guard.over = True
        k32.SetThreadPriority(me, was)
        if film is not None:
            film.run.close()


def told(r: dict, out: Path) -> str:
    speed = f"at {r['speed']:g} times real time" if r["speed"] != 1 else "at real time"
    each = r["speed"] / FPS
    return "\n".join([
        f"SIMULATION: {r['character']}{', the bot' if r['who'] == 'the bot' else ''}, {r['map name']}, seed {r['seed']}; {r['of']}, from {r['from']:g} to {r['to']:g} s, {speed}",
        *([f"NOT THE REAL GAME'S: {'; '.join(r['changed'])}"] if r["changed"] else []),
        *([f"The run ended there: {r['ended']}"] if r["ended"] else []),
        f"Compared: {r['checked']}",
        f"{r['pictures']:,} pictures, {r['seconds']:.2f} s of film" + (f", the last {CARD_S:g} s of it the results" if r["of them the results, standing"] else "")
        + f"; a picture is a moment of the run, the next one {each:.4f} s later" + (" (what happens between the two is not seen)" if each > 1 / 30 else ""),
        f"{r['MB']:g} MB, {r['MB a minute']:g} MB a minute; made in {r['made in s']:g} s",
        str(out)])


# ---- the command ------------------------------------------------------------------------------------------------------------
def _speed(text: str) -> float:
    try:
        v = float(text)
    except ValueError:
        v = math.nan
    if not SLOWEST <= v <= FASTEST:
        raise argparse.ArgumentTypeError(f"{text!r}: from {SLOWEST:g} to {FASTEST:g} times real time")
    return v


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m neuro sim film", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("WHAT")
    ap.add_argument("--speed", type=_speed, default=1.0, metavar="X", help=f"{SLOWEST:g} to {FASTEST:g} times real time (1)")
    ap.add_argument("--results", action="store_true", help="the run's figures on the picture")
    ap.add_argument("--from", type=float, default=0.0, dest="first", metavar="S", help="from that second of the run on (0)")
    ap.add_argument("--to", type=float, default=None, dest="last", metavar="S", help="to that one (its end)")
    ap.add_argument("--setting", default=None, help="of an experiment: which of its settings")
    ap.add_argument("--seed", type=int, default=None, help="of an experiment: which of its runs")
    ap.add_argument("--out", type=Path, default=None, metavar="FILE.mp4", help="left out: a name of its own in <corpus>\\work\\sim\\films")
    ap.add_argument("--anew", action="store_true", help="also when it is not the run that was kept any more")
    ap.add_argument("--beside-a-hunt", action="store_true", help="also while a live hunt runs")
    a = ap.parse_args(argv)
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")       # (no window, and no screen is needed)
    from PySide6.QtGui import QGuiApplication

    from . import build
    try:
        k = find(a.WHAT, a.setting, a.seed)
        app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])                                                   # noqa: F841 (alive for as long as is drawn)
        if not build.have(k.settings.map):
            from ...gamedata import EXPORT
            build.build_look(EXPORT, [k.settings.map])
        out = (a.out or corpus_root() / "work" / "sim" / "films" / f"{name_of(k, a.speed)}.mp4").resolve()
        if out.suffix.lower() != ".mp4":
            raise Cannot(f"--out {out}: a video's name ends in .mp4")
        if out.exists():
            raise Cannot(f"{out} is there already")
        r = make(k, out, a.speed, a.first, a.last, a.results, not a.anew, a.beside_a_hunt)
    except HuntOn as e:
        print(e, file=sys.stderr)
        return HUNT_ON
    except (ValueError, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("stopped: nothing of it is kept", file=sys.stderr)
        return 1
    print(told(r, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
