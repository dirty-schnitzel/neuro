"""The board (PLAN-dashboard.md D2): ONE window the size of the screen; every widget is its child, in the approved
mock-up's fixed layout (mockup14_1920x1080.png, tools/dash/layout/mockup.py `arrange`); nothing of ours is ever a
second top-level window. Borderless and locked: no title strips, no lines between widgets - the white part is drawn
as one raised quickslot key (`Rim`). The edit mode (drag, resize, the pool of widgets) is step 7's.

THE HOLE (the game's 1366x768 rectangle, the screen's top-right corner) by the window's mode:
  card    a frameless full-screen window; the hole is drawn from the `frame` block: its card form on `GpuHole` (a native
          child, hole.Presenter's GPU picture, D6), a BGR block on `Picture` (the replayer), else `Face` (the reason)
  local   a frameless full-screen window MASKED to the L: the hole is not ours (the game's own window sits there;
          snapping it there, the focus and the popup guard are step 3's)
  window  a plain window of the same size, for development: the picture widget as in card mode
The picture's source and the window's mode stay apart from the widgets: a widget reads `View` only.
"""
import json
from pathlib import Path

import numpy as np
from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QFontDatabase, QImage, QPainter, QPainterPath, QPen, QRegion
from PySide6.QtWidgets import QApplication, QWidget

from . import widgets as W
from .boxes import LAYERS

GW, GH = 1366, 768
ASSETS = W.ASSETS
SPECS = {  # id -> (widget class, (w, h)) at 1920x1080: the mock-up's
    "title": (W.Title, (522, 244)), "buttons": (W.Controls, (510, 84)), "status": (W.Status, (518, 58)),
    "exp": (W.Exp, (518, 46)), "keyboard": (W.Keyboard, (450, 192)), "keylog": (W.KeyLog, (100, 192)),
    "tick": (W.Tick, (518, 200)), "combat": (W.Combat, (814, 256)), "log": (W.Log, (456, 256)),
}
SLOW = ("combat", "tick", "status", "exp")                   # numbers to read: refreshed on a common beat (app.SLOW_S)
RIM = {"top": 1, "side": 3, "bottom": 8, "foot": 2}          # the quickslot key's edges, made deeper; the foot = its dark line
RIM_R = 7                                                    # the white face's corner radius (2 at the game's corner)
SPACE = 28                                                   # the white space between widgets and at the edges
INSET = {"title": 12, "buttons": 6, "status": 10, "exp": 10, "keyboard": 0, "tick": 10, "combat": 6, "log": 8}
INK = {"title": (8, 212), "buttons": (6, 71), "status": (8, 46), "exp": (8, 34), "tick": (7, 188)}
SYSTEM_FONTS = ("tahoma.ttf", "tahomabd.ttf", "consola.ttf", "consolab.ttf")


def load_theme() -> dict:
    """The theme (assets/dash/theme.json): name -> hex; every colour an entry of assets/dash/palette.json."""
    t = json.loads((ASSETS / "theme.json").read_text(encoding="utf-8"))
    W.T.update({k: (v[0] if isinstance(v, list) else v) for k, v in t.items() if not k.startswith("_")})
    return W.T


def fonts() -> None:
    """Tahoma and Consolas from the system's folder (an offscreen Qt sees no system fonts)."""
    for f in SYSTEM_FONTS:
        if (Path(r"C:\Windows\Fonts") / f).exists():
            QFontDatabase.addApplicationFont(str(Path(r"C:\Windows\Fonts") / f))


def digits() -> np.ndarray:
    """The digits' picture for the bot's boxes (boxes.py, overlay.py): ten cells side by side, uint8 (h, w, 4): red = the
    digit's own cover, green = with its dark edge."""
    from .boxes import DIGIT_H, DIGIT_W, DIGITS
    w = DIGIT_W * len(DIGITS)
    out = np.zeros((DIGIT_H, w, 4), np.uint8)
    for ch, edge in ((0, False), (1, True)):
        img = QImage(w, DIGIT_H, QImage.Format_Grayscale8)
        img.fill(0)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        for k, d in enumerate(DIGITS):
            path = QPainterPath()
            path.addText(QPointF(k * DIGIT_W + 1, DIGIT_H - 3), W.F(11, True), d)
            if edge:
                p.strokePath(path, QPen(Qt.white, 2.4))
            p.fillPath(path, Qt.white)
        p.end()
        out[..., ch] = np.frombuffer(img.constBits(), np.uint8).reshape(DIGIT_H, -1)[:, :w]
    return out


class LGeom:
    """The screen (w x h), the game rect at its top-right, the L = the rest."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.game = QRect(w - GW, 0, GW, GH)
        self.screen = QRect(0, 0, w, h)

    def fits(self, r) -> bool:
        return self.screen.contains(r) and not self.game.intersects(r)

    def region(self) -> QRegion:
        return QRegion(self.screen).subtracted(QRegion(self.game))


class Picture(QWidget):
    """The game's picture (card and window modes), from the `frame` block: copied on each new frame, then painted."""

    def __init__(self, parent):
        super().__init__(parent)
        self.buf = np.zeros((GH, GW, 3), np.uint8)
        self.img = QImage(self.buf.data, GW, GH, GW * 3, QImage.Format_BGR888)
        self.tick, self.paints = None, 0
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        self.setFixedSize(GW, GH)

    def refresh(self, view, changed) -> None:
        if "frame" in changed and view.frame is not None:
            np.copyto(self.buf, view.frame[2])
            self.tick = view.frame[0]
            self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.drawImage(0, 0, self.img)
        p.end()
        self.paints += 1


class GpuHole(QWidget):
    """Card mode's picture (D6): a native child window in the hole that Qt never paints - hole.Presenter draws the
    card's bytes on it with the GPU, from its own thread."""

    def __init__(self, parent):
        super().__init__(parent)
        for at in (Qt.WA_NativeWindow, Qt.WA_PaintOnScreen, Qt.WA_NoSystemBackground, Qt.WA_OpaquePaintEvent):
            self.setAttribute(at)
        self.setFixedSize(GW, GH)

    def paintEngine(self):
        return None

    def paintEvent(self, e):
        pass


class Face(QWidget):
    """The hole when no fresh picture comes: a plain face with the reason."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        self.setFixedSize(GW, GH)
        self.reason = ""

    def say(self, reason: str) -> None:
        if reason != self.reason:
            self.reason = reason
            self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), W.C("hole"))
        W.text(p, (0, 0, GW, GH), self.reason, "white", 16, True, align=Qt.AlignCenter)
        p.end()


class Rim(QWidget):
    """The white part as ONE raised quickslot key: a white face with round corners, the key's flat grey rim around
    it (thin on top, wider at the sides, deep at the bottom) and a dark foot. Beside the game it is the same key's
    edge, beside its pixels and never on them."""

    def __init__(self, board, L):
        super().__init__(board)
        self.L = L
        self.setGeometry(0, 0, L.w, L.h)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def shape(self, top, side, bottom):
        L = self.L
        gx, gy = L.game.left(), L.game.bottom() + 1
        pts = [(side, top), (gx - side, top), (gx - side, gy + top), (L.w - side, gy + top),
               (L.w - side, L.h - bottom), (side, L.h - bottom)]
        path = QPainterPath()
        for i, (x, y) in enumerate(pts):
            (ax, ay), (bx, by) = pts[i - 1], pts[(i + 1) % len(pts)]
            r = 2 if i == 2 else RIM_R

            def toward(tx, ty):
                d = abs(tx - x) + abs(ty - y)
                return QPointF(x + (tx - x) * r / d, y + (ty - y) * r / d)
            path.lineTo(toward(ax, ay)) if i else path.moveTo(toward(ax, ay))
            path.quadTo(QPointF(x, y), toward(bx, by))
        path.closeSubpath()
        return path

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setClipRegion(self.L.region())
        p.fillRect(self.rect(), W.C("slate"))
        p.fillPath(self.shape(0, 0, RIM["foot"]), W.C("grey"))
        p.fillPath(self.shape(RIM["top"], RIM["side"], RIM["bottom"]), W.C("base"))
        p.end()


class NoPopups(QObject):
    """App-wide: swallows tooltip and what's-this requests (a tooltip is a top-level window)."""

    def eventFilter(self, obj, ev):
        return ev.type() in (QEvent.ToolTip, QEvent.WhatsThis, QEvent.QueryWhatsThis)


class Board(QWidget):
    def __init__(self, mode: str = "window", size=(1920, 1080)):
        super().__init__()
        self.mode = mode
        self.L = L = LGeom(*size)
        self.setObjectName("board")
        self.setWindowTitle("neuro dashboard")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet(f"#board {{ background: {W.T['base']}; }}")
        if mode in ("card", "local"):
            self.setWindowFlags(Qt.FramelessWindowHint)
        self.setFixedSize(L.w, L.h)
        self.rim = Rim(self, L)
        self.pic = Picture(self) if mode in ("card", "window") else None
        self.gpu = self.face = None
        self.shows = None                                        # what the hole shows: "card", "bgr", "face"
        if self.pic is not None:
            self.pic.move(L.game.topLeft())
            self.gpu, self.face = GpuHole(self), Face(self)
            self.gpu.move(L.game.topLeft())
            self.face.move(L.game.topLeft())
            self.hole("face", "no picture: no card program runs (record --card or serve --card --observe)")
        if mode == "local":
            self.setMask(L.region())
        self.w = {k: cls() for k, (cls, _) in SPECS.items()}
        self.waiting = set()                                     # what changed since the slow widgets' last beat
        for k, w in self.w.items():
            w.setParent(self)
        self.overlay = W.Overlay(LAYERS)                         # the Overlay button's list, closed
        self.overlay.setParent(self)
        self.overlay.hide()
        self.arrange()

    def arrange(self) -> None:
        """White space only: every widget's CONTENT starts on the same margins, the column's gaps are equal."""
        L, w = self.L, self.w
        col = ("title", "buttons", "status", "exp", "tick")
        gap = (L.game.bottom() + 1 - sum(INK[i][1] for i in col)) / len(col)
        y = SPACE
        for i in col:
            w[i].setGeometry(SPACE - INSET[i], round(y) - INK[i][0], *SPECS[i][1])
            y += INK[i][1] + gap
        top = L.game.bottom() + 1 + SPACE                        # the bottom row: Combat, the keyboard, the log
        h = L.h - SPACE - top
        w["combat"].setGeometry(SPACE - INSET["combat"], top - 6, SPECS["combat"][1][0], h + 12)
        x = w["combat"].geometry().right() + 1 - 4 + SPACE
        w["keyboard"].setGeometry(x, top + (h - SPECS["keyboard"][1][1]) // 2, *SPECS["keyboard"][1])
        k = w["keyboard"].geometry()
        w["keylog"].setGeometry(k.right() + 1 + 6, k.y(), *SPECS["keylog"][1])
        x = w["keylog"].geometry().right() + 1 - 6 + SPACE - INSET["log"]
        w["log"].setGeometry(x, top - 6, L.w - SPACE - x, h + 12)
        self.rim.lower()

    def open_overlay(self, on: bool) -> None:
        """Overlay's list: over its button, up towards the title, so that it covers no other button."""
        b, o = self.w["buttons"].btn["overlay"], self.overlay
        if on:
            at = b.mapTo(self, QPoint(0, 0))
            o.move(at.x(), at.y() - 4 - o.height())
            o.raise_()
        o.setVisible(on)

    def hole(self, shows: str, reason: str = "") -> None:
        """The hole's face: "card" (the GPU's picture), "bgr" (the Qt picture of a BGR block) or "face" (the reason)."""
        if self.face is None:
            return
        if shows == "face":
            self.face.say(reason)
        if shows != self.shows:
            self.shows = shows
            for wd, on in ((self.gpu, shows == "card"), (self.pic, shows == "bgr"), (self.face, shows == "face")):
                wd.setVisible(on)

    def refresh(self, view, changed, beat: bool = True) -> None:
        """`beat`: the SLOW widgets take what changed since their last one (app.SLOW_S); between two they keep what they
        show. A widget that shows nothing yet does not wait."""
        self.waiting |= changed
        for k, wd in self.w.items():
            if k not in SLOW:
                wd.refresh(view, changed)
            elif beat or wd.model is None:
                wd.refresh(view, self.waiting)
        if beat:
            self.waiting = set()
        if self.pic is not None:
            self.pic.refresh(view, changed)


def app(argv=None) -> QApplication:
    """The QApplication with the theme, the fonts, no UI effects and no popups."""
    a = QApplication.instance() or QApplication(argv or [])
    for eff in (Qt.UI_AnimateMenu, Qt.UI_FadeMenu, Qt.UI_AnimateCombo, Qt.UI_AnimateTooltip, Qt.UI_FadeTooltip,
                Qt.UI_AnimateToolBox):
        QApplication.setEffectEnabled(eff, False)
    if not hasattr(a, "_nopopups"):
        a._nopopups = NoPopups()
        a.installEventFilter(a._nopopups)
    load_theme()
    fonts()
    return a
