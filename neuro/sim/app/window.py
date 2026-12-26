"""THE WINDOW: the clock, the user's keys, the menu. What is played and drawn is session.py's; `python -m neuro sim` (app/__init__.py) starts it.

The user plays in real time; the bot is watched at 0.25 to 16 times it (left and right while he plays, or the menu).
A picture is begun by Windows' own beat (DwmFlush: once a composed desktop, 60 a second here), LATE_S after it, and shows the world at the moment it was begun.
KEYS come from Qt's events of this window alone and go into the simulated world alone.
STICKY KEYS   Windows opens its prompt at five presses of Shift while the setting's shortcut is on. This program only READS the setting: writing it changes it for all of Windows, and
              it stays changed when the program is killed."""
import ctypes
import gc
import threading
import time
from pathlib import Path

from PySide6.QtCore import QObject, QRect, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

from ..draw.art import H, W
from ..draw.paint import font, map_name
from ..players.keys import NAMES
from .menu import Menu, other_speed
from .session import Session

LATE_S = 0.006                          # after the beat: the later a picture is begun, the fresher it is when it is shown
SCALES = (1.0, 1.25, 1.5)               # F11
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


class Window(QWidget):
    def __init__(self, map_id: int, character: str, seed: int = 1, scale: float = 1.0, log: Path | None = None, beat: bool = True, who: str = "you", speed: float = 1.0):
        """`beat` False: nothing draws but `step`, called from outside (tests, the gate)."""
        super().__init__()
        self.folder, self.s, self.menu, self.picture, self.stopped, self.speed, self.said = log, None, None, None, None, 1.0, ""
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled, False)
        self.resize_to(scale)
        self.warn = sticky_shortcut()
        self.play(map_id, character, seed, who)
        self.pace(speed)
        self.beat = Beat() if beat else None
        if beat:
            self.beat.tick.connect(self.step, Qt.ConnectionType.QueuedConnection)
            self.beat.thread.start()

    def resize_to(self, scale: float) -> None:
        self.scale = scale
        self.setFixedSize(round(W * scale), round(H * scale))

    # ---- a run ----------------------------------------------------------------------------------------------------------
    def play(self, map_id: int, character: str, seed: int, who: str = "you") -> None:
        old = self.s
        if old:
            old.close()
        gc.unfreeze()
        self.s = Session(map_id, character, seed, self.folder, old if old and (map_id, character) == (old.w.settings.map, old.w.settings.character.profile) else None, who)
        self.setWindowTitle(f"SIMULATION - {character}{'' if who == 'you' else f', {who}'}, {map_name(map_id)} (not the game)")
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
        if self.s is None or name is None or e.isAutoRepeat() and self.menu is None:
            return
        if self.menu is not None:
            if down:
                self._chosen(self.menu.key(name))
        elif name == "esc":
            if down:
                self.pause(True)
                q = self.s.w
                self.menu = Menu(q.settings.map, q.settings.character.profile, q.seed, self.s.who, self.speed)
        elif name == "f11":
            if down:
                self.resize_to(SCALES[(SCALES.index(self.scale) + 1) % len(SCALES)] if self.scale in SCALES else 1.0)
        elif self.stopped is None and self.s.bot is not None:
            if down and name in ("left", "right"):
                self.pace(other_speed(self.speed, 1 if name == "right" else -1))
        elif self.stopped is None:
            self.s.press(self.time(), name, down)

    def _chosen(self, what: str | None) -> None:
        if what is None:
            return
        picked, speed, self.menu = self.menu.chosen, self.menu.speed, None
        if what == "quit":
            self.close()
            return
        if what == "restart":
            self.play(*picked)
        else:
            self.pause(False)
        self.pace(speed)

    def focusOutEvent(self, e) -> None:
        if self.s is not None and self.menu is None:
            self.pause(True)

    def focusInEvent(self, e) -> None:
        if self.s is not None and self.menu is None:
            self.pause(False)

    # ---- a picture ------------------------------------------------------------------------------------------------------
    def step(self) -> None:
        if self.s is not None:
            bot = self.s.bot is not None
            self.said = f"the bot plays, {self.speed:g} x (left, right)" if bot else ""
            self.picture = self.s.picture(self.time() if self.stopped is None else None, self._over if self.menu is not None or self.stopped is not None or self.warn else None,
                                          self.said)
            if bot and self.stopped is None and self.time() - self.s.w.t > BEHIND_S * self.speed:
                self._at(self.s.w.t)                                            # (this PC does not manage the speed asked for: it is watched as fast as it goes)
            a = now()
            self.repaint()
            if self.stopped is None:
                self.s.shown(1000 * (now() - a))
        if self.beat:
            self.beat.busy = False

    def _over(self, p: QPainter) -> None:
        if self.menu is not None or self.stopped is not None:
            p.fillRect(0, 0, W, H, QColor(0, 0, 0, 110))
        p.setPen(QColor(255, 255, 255))
        if self.menu is not None:
            rows = self.menu.items()
            r = QRect(W // 2 - 230, 220, 460, 24 + 41 * len(rows))
            p.fillRect(r, QColor(28, 30, 38))
            p.setFont(font(20))
            for i, text in enumerate(rows):
                if i == self.menu.at:
                    p.fillRect(r.x() + 10, r.y() + 14 + i * 41, r.width() - 20, 36, QColor(60, 90, 150))
                p.drawText(r.x() + 28, r.y() + 39 + i * 41, text)
        elif self.stopped is not None:
            p.setFont(font(26))
            p.drawText(QRect(0, 0, W, H), Qt.AlignmentFlag.AlignCenter, "paused - click here to go on")
        if self.warn:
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
        if self.s is not None:
            self.s.close()
            self.s = None
        gc.unfreeze()
        e.accept()


def run(win: Window, app) -> None:
    win.show()
    win.activateWindow()
    app.exec()
