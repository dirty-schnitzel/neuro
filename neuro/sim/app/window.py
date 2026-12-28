"""THE WINDOW: the clock, the user's keys, the menu. What is played and drawn is session.py's; `python -m neuro sim` (app/__init__.py) starts it.

The user plays in real time; the bot is watched at 0.25 to 16 times it (left and right while he plays, or the menu).
A picture is begun by Windows' own beat (DwmFlush: once a composed desktop, 60 a second here), LATE_S after it, and shows the world at the moment it was begun.
A FAULT OF THE CODE ends at most the run (session.py), never the window: the beat goes on whatever a picture did. One in the drawing or beside it is told once a run and place (`_fault`): on the
console, in the log, in words in the window. One out of a key's or the mouse's event is Qt's: it writes the traceback on the console and goes on.
KEYS come from Qt's events of this window alone and go into the simulated world alone.
STICKY KEYS   Windows opens its prompt at five presses of Shift while the setting's shortcut is on. This program only READS the setting: writing it changes it for all of Windows, and
              it stays changed when the program is killed."""
import ctypes
import gc
import os
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

from PySide6.QtCore import QObject, QRect, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter
from PySide6.QtWidgets import QWidget

from ...profile import load
from ..draw import build
from ..draw.art import H, W
from ..draw.paint import MARK, font, map_name
from ..look import Eye
from ..maps import no_picture
from ..players.keys import NAMES
from ..run import REPO, player_of
from ..settings import Settings
from ..world import World
from .board import Board, X, Y
from .lab import Lab
from .menu import Menu, other_speed
from .prefs import SCALES, Prefs
from .session import Session, where
from .setup import Setup

LATE_S = 0.006                          # after the beat: the later a picture is begun, the fresher it is when it is shown
NO_CONSOLE = 0x08000000
ASK_S = 0.5                             # so often a running experiment is looked at
BEHIND_S = 0.05                         # s of real time the bot's world may lie behind the clock before the clock is set back to it
now = time.perf_counter


def sticky_shortcut() -> bool:
    """Is Windows' five-times-Shift shortcut on? Read, never written."""
    class Setting(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_uint), ("flags", ctypes.c_uint)]
    s = Setting(ctypes.sizeof(Setting), 0)
    return bool(ctypes.windll.user32.SystemParametersInfoW(0x3A, s.cb, ctypes.byref(s), 0)) and bool(s.flags & 0x4)     # SPI_GETSTICKYKEYS, SKF_HOTKEYACTIVE


class Beat(QObject):
    """A thread on the desktop's beat: `tick` once a composed desktop, never a second one while the first is not done."""
    tick = Signal()

    def __init__(self):
        super().__init__()
        self.busy, self.on = False, True
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        """DwmFlush while it is regular. While it is not (a sleeping screen: Windows then wakes us on its 15.6 ms ticks) our own 60 a second, and a new look at it after 5, 10, 20 ...
        60 s. A faster screen: never more than 100 pictures a second."""
        dwm, k32 = ctypes.WinDLL("dwmapi"), ctypes.windll.kernel32
        k32.SetThreadPriority(ctypes.c_void_p(k32.GetCurrentThread()), 2)
        last, due, own, gaps, tired = 0.0, 0.0, 0.0, [], 5.0
        while self.on:
            ours = now() < own
            if ours:
                due = max(due + 1 / 60, now())
                time.sleep(max(0.0, due - now()))
                t = now()
            else:
                begun = now()
                ok = dwm.DwmFlush() == 0
                t = due = now()
                gaps.append(t - begun)
                if len(gaps) >= 60:
                    m = sorted(gaps)[30]
                    if sum(g > 1.6 * m + 0.002 for g in gaps) > 2:
                        own, tired = t + tired, min(60.0, 2 * tired)
                    else:
                        tired = 5.0
                    gaps = []
                if not ok:
                    own = t + 5.0
            if t - last < 0.010:
                continue
            last = t
            if not ours:
                time.sleep(LATE_S)
            if not self.busy:
                self.busy = True
                try:
                    self.tick.emit()
                except RuntimeError:                                            # (the window is gone)
                    return


class Builder:
    """The pictures of a map that is played for the first time: `python -m neuro assets look ID` in a process of its own, some seconds."""

    def __init__(self, map_id: int):
        self.map = map_id
        self.p = subprocess.Popen([sys.executable, "-m", "neuro", "assets", "look", str(map_id)], cwd=REPO, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                  encoding="utf-8", errors="replace", creationflags=NO_CONSOLE, env={**os.environ, "PYTHONUTF8": "1"})

    def done(self) -> str | None:
        """None: not yet; "": it is there; else why it is not."""
        if self.p.poll() is None:
            return None
        said = [x for x in self.p.stdout.read().splitlines() if x.strip()]
        return "" if build.have(self.map) else f"The pictures of {map_name(self.map)} could not be built: {(said or ['nothing was said'])[-1]}"


class Thinker:
    """The bot's own look at a map he has not played yet: his tables of the ways between its floors, for each state of his buffs (some 5 s, half a minute on the largest maps). Made in a thread,
    kept by his own code for the rest of the program: the run that is played then begins at once."""

    def __init__(self, s: Settings):
        self.fault = ""
        self.thread = threading.Thread(target=self._think, args=(s,), daemon=True)
        self.thread.start()

    def _think(self, s: Settings) -> None:
        try:
            player_of(Eye(World(s)), s).close()
        except (ValueError, OSError, LookupError) as e:
            self.fault = f"This cannot be played: {e}"

    def done(self) -> str | None:
        return None if self.thread.is_alive() else self.fault


class Window(QWidget):
    def __init__(self, settings: Settings, scale: float | None = None, log: Path | None = None, beat: bool = True, speed: float = 1.0, lab: Lab | None = None, prefs: Prefs | None = None):
        """`settings`: what is played first; its player's name says who plays. `scale`: None: as it was the last time. `beat` False: nothing draws but `step`, called from outside (tests, the
        gate), and who calls it gets the fault of a picture. `lab`, `prefs`: the app's own, or a test's in another folder."""
        super().__init__()
        self.folder, self.s, self.picture, self.stopped, self.speed, self.said = log, None, None, None, 1.0, ""
        self.lab, self.prefs, self.builder = lab or Lab(), prefs or Prefs(), None
        self.shown, self.asked, self.goes = False, 0.0, ""                      # is the menu open; when the experiment was looked at; its word in the status line ...
        self.seen_at, self.films_at = 0.0, ""                                   # ... and the film's
        self.heard = ""                                                         # what was wrong with the app's own file (prefs.py) when it was told the last time
        self.faults: set = set()                                                # the places whose fault was told in this run
        self.thought: set = set()                                               # what the bot has looked at already (Thinker)
        s = settings
        self.menu = Menu(Setup(s.map, s.character.profile, s.seed), self.lab, self.prefs, "the bot" if s.player.name == "brain" else "you", speed)
        why = self.menu.q.take(s)
        if why:
            raise ValueError(why)
        if s.player.options:
            self.menu.q.take_options(s.player.options)
        self.films, self.menu.now = self.menu.films, lambda: self.s.so_far()
        self.board = Board()
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled, False)
        self.setMouseTracking(True)
        if scale is not None:
            self.prefs.scale = scale if scale in SCALES else self.prefs.scale
        self.resize_to(scale or self.prefs.scale)
        self.warn = sticky_shortcut()
        why = self.play(self.menu.settings())
        if why:
            raise ValueError(why)
        self.pace(speed)
        self.menu.offer()
        self.beat = Beat() if beat else None
        if beat:
            self.beat.tick.connect(self.step, Qt.ConnectionType.QueuedConnection)
            self.beat.thread.start()

    def resize_to(self, scale: float) -> None:
        self.scale = scale
        self.setFixedSize(round(W * scale), round(H * scale))

    # ---- a run ----------------------------------------------------------------------------------------------------------
    def play(self, s: Settings) -> str | None:
        """Another run; -> why not, and then the old one stays."""
        old = self.s
        who = s.character.profile
        why = no_picture(who)
        if why:
            return f"{why[:1].upper()}{why[1:]}."
        try:
            new = Session(s, self.folder, old, self.prefs.roles(load(who)))
        except (ValueError, OSError, LookupError) as e:                         # (what cannot be played is said by who refuses it; a picture that is not there by its reader)
            return f"This cannot be played: {e}"
        if old:
            old.close()
        gc.unfreeze()
        self.s, self.menu.playing, self.faults = new, s, set()
        self.setWindowTitle(f"SIMULATION - {who}{'' if new.who == 'you' else f', {new.who}'}, {map_name(s.map)} (not the game)")
        gc.collect()
        gc.freeze()                                                             # (the pictures are never looked through again: a full collection took up to 100 ms)
        self.t0, self.stopped, self.speed = now(), None, 1.0

    def time(self) -> float:
        """The run's clock."""
        return ((self.stopped if self.stopped is not None else now()) - self.t0) * self.speed

    def _at(self, t: float) -> None:
        """The run's clock says t now."""
        self.t0 = (self.stopped if self.stopped is not None else now()) - t / self.speed

    def pace(self, speed: float) -> None:
        """The bot so many times as fast as real time; the user plays in it."""
        if self.s.bot is not None and speed != self.speed:
            t, self.speed = self.time(), speed
            self._at(t)

    def pause(self, on: bool) -> None:
        if on and self.stopped is None:
            self.s.release(self.time())
            self.stopped = now()
        elif not on and self.stopped is not None:
            self.t0 += now() - self.stopped
            self.stopped = None

    # ---- keys -----------------------------------------------------------------------------------------------------------
    def keyPressEvent(self, e) -> None:
        self._key(e, True)

    def keyReleaseEvent(self, e) -> None:
        self._key(e, False)

    def _key(self, e, down: bool) -> None:
        e.accept()
        name = NAMES.get(e.nativeVirtualKey())
        if self.s is None or name is None or e.isAutoRepeat() and not self.shown:
            return
        if self.shown:
            if down:
                m = e.modifiers()
                if m & Qt.KeyboardModifier.ControlModifier:                     # (a shortcut, no typing)
                    if name == "c" and self.menu.command():
                        QGuiApplication.clipboard().setText(self.menu.command())
                        self.menu.say("The command is copied: paste it into PowerShell in the repo's folder.", False)
                    return
                self._chosen(self.menu.key(name, e.text(), bool(m & Qt.KeyboardModifier.ShiftModifier)))
        elif name == "esc":
            if down:
                self.show_menu()
        elif name == "f11":
            if down:
                self.prefs.scale = SCALES[(SCALES.index(self.scale) + 1) % len(SCALES)] if self.scale in SCALES else 1.0
                self.resize_to(self.prefs.scale)
        elif self.stopped is None and self.s.bot is not None:
            if down and name in ("left", "right"):
                self.pace(other_speed(self.speed, 1 if name == "right" else -1))
        elif self.stopped is None:
            self.s.press(self.time(), name, down)

    def show_menu(self, page: str | None = None) -> None:
        self.pause(True)
        self.menu.speed, self.shown = self.speed if self.s.bot is not None and self.menu.who == "the bot" else self.menu.speed, True
        self.menu.open()
        if page:
            self.menu.go(page)
        if self.s.fault:
            self.menu.say(self.s.fault)

    def _chosen(self, what: str | None) -> None:
        """What the menu wants done."""
        m = self.menu
        if what == "size":
            self.resize_to(self.prefs.scale)
        elif what == "quit":
            self.close()
        elif what == "go on":
            self.shown = False
            if self.s.bot is None:                                              # (the keys may be others now)
                self.s.roles = self.prefs.roles(self.s.w.sheet.prof)
            self.pause(False)
            self.pace(m.speed if m.who == "the bot" else self.speed)            # (a run that is watched beside a menu of yours keeps its own)
        elif what == "play":
            s = m.to_play()
            if not build.have(s.map):
                return self._wait(Builder(s.map), f"The pictures of {map_name(s.map)} are being built, for the first time: some seconds ...")
            known = repr((s.map, s.character, s.player))
            if s.player.name == "brain" and known not in self.thought and not no_picture(s.character.profile):
                self.thought.add(known)
                return self._wait(Thinker(s), f"The bot looks at {map_name(s.map)}: some seconds, on a large map half a minute ...")
            why = self.play(s)
            m.played(not why)
            if why:
                m.say(why)
            else:
                self.shown = False
                self.pace(m.speed)
                if m.watching:
                    self.s.panel.say(f"you watch {m.watching}", 0.0)

    def _wait(self, who, said: str) -> None:
        self.builder, self.menu.waits = who, said
        self.menu.n += 1

    def _built(self) -> None:
        """Is there what it waits for?"""
        try:
            why = self.builder.done()
            if why is not None:
                self.builder, self.menu.waits = None, ""
                self.menu.say(why)
                if why:
                    self.menu.played(False)
                else:
                    self._chosen("play")
        except Exception:                                                       # (told by `_safe`; the menu takes keys again)
            self.builder, self.menu.waits = None, ""
            self.menu.played(False)
            raise

    # ---- the mouse, in the menu alone -----------------------------------------------------------------------------------
    def _at_menu(self, e) -> tuple:
        q = e.position()
        return int(q.x() / self.scale) - X, int(q.y() / self.scale) - Y

    def mousePressEvent(self, e) -> None:
        e.accept()
        if self.shown and self.s is not None and e.button() == Qt.MouseButton.LeftButton:
            hit = self.board.hit(self.menu, *self._at_menu(e))
            if hit is not None:
                self._chosen(self.menu.do(*hit))

    def mouseMoveEvent(self, e) -> None:
        if self.shown and self.s is not None:
            self.board.move(self.menu, *self._at_menu(e))

    def wheelEvent(self, e) -> None:
        e.accept()
        if self.shown and self.s is not None and not self.menu.waits:
            self.menu.wheel(-3 if e.angleDelta().y() > 0 else 3)

    def focusNextPrevChild(self, on: bool) -> bool:
        return False                                                            # (Tab is the menu's)

    def focusOutEvent(self, e) -> None:
        if self.s is not None and not self.shown:
            self.pause(True)

    def focusInEvent(self, e) -> None:
        if self.s is not None and not self.shown:
            self.pause(False)

    # ---- a picture ------------------------------------------------------------------------------------------------------
    def _tell(self) -> None:
        """Something new is wrong with the app's own file: the menu's line, or while a run is on a word in the panel (its line is short, and there for three seconds)."""
        if self.prefs.said != self.heard:
            self.heard = self.prefs.said
            if self.heard and self.shown:
                self.menu.say(self.heard)
            elif self.heard:
                self.s.panel.say("something is wrong with the file of your keys and the window's size: Esc, the menu says what", self.s.w.t)

    def step(self) -> None:
        """A picture. Whatever goes wrong in it, the next one is begun."""
        try:
            if self.s is not None:
                self._safe(self._news)
                fault = self._safe(self._draw)
                if fault:
                    self._instead(fault)
        finally:
            if self.beat:
                self.beat.busy = False

    def _safe(self, part) -> str:
        """That part of a picture; -> its fault in words, "" without one."""
        try:
            part()
            return ""
        except Exception as e:
            if self.beat is None:                                               # (who called `step` himself wants to know)
                raise
            self._fault(e)
            return where(e)

    def _fault(self, e: Exception) -> None:
        """Told once a run and place, however often a second it comes: on the console and in the log with its traceback, in words in the menu or the panel."""
        said = where(e)
        place = type(e), said.rpartition(" in ")[2]
        if place in self.faults:
            return
        self.faults.add(place)
        traceback.print_exception(e)
        if self.shown:
            self.menu.say(f"A fault of this program: {said}. All of it is on the console and in the run's log.")
        else:
            self.s.panel.say(f"a fault of this program, {type(e).__name__}: the console has it", self.s.w.t)
        try:
            self.s.wrong(e)
        except (OSError, ValueError):                                           # (the log itself may be what fails)
            pass

    def _instead(self, fault: str) -> None:
        """What is shown for a picture that could not be drawn: the reason, and the menu over it as ever."""
        q = QImage(W, H, QImage.Format.Format_RGB32)
        q.fill(QColor(28, 30, 38))
        p = QPainter(q)
        p.setPen(QColor(255, 200, 60))
        p.setFont(font(15))
        p.drawText(QRect(60, 200, W - 120, 200), Qt.AlignmentFlag.AlignHCenter | Qt.TextFlag.TextWordWrap, f"This picture could not be drawn: {fault}\nThe console and the run's log have all of it. "
                   "Esc: the menu, and out of it")
        p.drawImage(MARK[0], MARK[1], self.s.painter.mark)
        if self.shown:
            self._safe(lambda: p.drawImage(X, Y, self.board.image(self.menu)))
        p.end()
        self.picture = q
        self._safe(self.repaint)

    def _news(self) -> None:
        """What goes on beside the run: the app's own file, what the window waits for, an experiment, a film."""
        self._tell()
        if self.builder is not None:
            self._built()
        if self.lab.p is not None and now() - self.asked > ASK_S:               # (an experiment runs: how far is it?)
            self.asked, was, g = now(), self.lab._going, self.lab.look()
            if self.shown and (was is None or was[:3] != g[:3] or int(was.seconds) != int(g.seconds) or g.over):
                self.menu.n += 1
            self.goes = "" if g.over else f"experiment {g.done} of {g.of}"
            if g.over:
                self.s.panel.say(f"the experiment {g.name} {'ended: ' + g.fault if g.fault else 'is done'}", self.s.w.t)
        if self.films.p is not None and now() - self.seen_at > ASK_S:           # (a film is being made)
            self.seen_at, g = now(), self.films.look()
            self.menu.n += self.shown
            self.films_at = "" if g.over else f"film {100 * g.done // max(1, g.of)} %"
            if g.over:
                self.s.panel.say("no film: Esc, the page Videos says why" if g.fault else "the film is ready: Esc, the page Videos", self.s.w.t)

    def _draw(self) -> None:
        bot = self.s.bot is not None
        self.said = "    ".join(x for x in (f"{self.menu.short or 'the bot plays'}, {self.speed:g} x (left, right)" if bot else "", self.goes, self.films_at) if x)
        self.picture = self.s.picture(self.time() if self.stopped is None else None, self._over if self.shown or self.stopped is not None or self.warn else None, self.said)
        if bot and self.stopped is None and self.time() - self.s.w.t > BEHIND_S * self.speed:
            self._at(self.s.w.t)                                                # (this PC does not manage the speed asked for: it is watched as fast as it goes)
        a = now()
        self.repaint()
        if self.stopped is None:
            self.s.shown(1000 * (now() - a))

    def _over(self, p: QPainter) -> None:
        if self.shown:
            p.drawImage(X, Y, self.board.image(self.menu))
        elif self.stopped is not None:
            p.fillRect(0, 0, W, H, QColor(0, 0, 0, 110))
            p.setPen(QColor(255, 255, 255))
            p.setFont(font(26))
            p.drawText(QRect(0, 0, W, H), Qt.AlignmentFlag.AlignCenter, "paused - click here to go on")
        if self.warn and not self.shown:
            p.setPen(QColor(255, 255, 255))
            p.setFont(font(15))
            p.fillRect(360, 8, 880, 26, QColor(120, 60, 0))
            p.drawText(370, 26, "Windows' Sticky Keys shortcut is on: five presses of Shift open its window. Settings > Accessibility > Keyboard turns it off.")

    def paintEvent(self, e) -> None:
        if self.picture is None:
            return
        p = QPainter(self)
        if self.scale == 1.0:
            p.drawImage(0, 0, self.picture)
        else:
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.drawImage(self.rect(), self.picture)
        p.end()

    def closeEvent(self, e) -> None:
        if self.beat:
            self.beat.on = False
        self.lab.stop()                                                         # (its runs so far stay, and it can go on)
        self.films.stop()
        if self.s is not None:
            self.s.close()
            self.s = None
        gc.unfreeze()
        e.accept()


def run(win: Window, app) -> None:
    win.show()
    win.activateWindow()
    app.exec()
