"""Shared parts of the two layout prototypes (proto_docks.py, proto_grid.py): the L's geometry, the theme, the first
version's widgets with placeholder contents, the in-window widget menu, the synthetic feed, and the measuring helpers.

Nothing here is the layout system itself: its line count is not part of either prototype's cost (point 10).
Runs in the throwaway venv: F:\\dev\\maple-corpus\\work\\dashboard-plan\\uivenv\\Scripts\\python.exe
"""
import json
import math
import random
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontDatabase, QImage, QPainter, QPixmap, QRegion
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QFrame, QGridLayout, QHBoxLayout,
                               QHeaderView, QLabel, QPlainTextEdit, QPushButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

HERE = Path(__file__).resolve().parent
OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\layout")
FRAMES = Path(r"F:\dev\maple-corpus\work\dashboard-plan\ui\frames")
TITLE_FONT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\title\fonts\PressStart2P\PressStart2P-Regular.ttf")
GW, GH = 1366, 768
SIZES = [(1920, 1080), (2560, 1440), (3440, 1440), (3840, 2160)]


# ---------------------------------------------------------------------------------------------- the L
class LGeom:
    """The screen (W x H, less a taskbar at the bottom), the game rect at its top-right, the column and the strip."""

    def __init__(self, w, h, taskbar=0):
        self.w, self.h = w, h - taskbar
        self.game = QRect(w - GW, 0, GW, GH)
        self.column = QRect(0, 0, w - GW, self.h)
        self.strip = QRect(w - GW, GH, GW, self.h - GH)
        self.screen = QRect(0, 0, w, self.h)

    def fits(self, r):
        """r lies inside the screen and does not touch the game rect."""
        return self.screen.contains(r) and not self.game.intersects(r)

    def region(self):
        return QRegion(self.screen).subtracted(QRegion(self.game))

    def as_dict(self):
        return {"screen": rect_list(self.screen), "game": rect_list(self.game),
                "column": rect_list(self.column), "strip": rect_list(self.strip)}


def rect_list(r):
    return [r.x(), r.y(), r.width(), r.height()]


# ---------------------------------------------------------------------------------------------- theme
def load_theme(path=None):
    """The theme dict. Offscreen, Qt sees no system fonts: the theme's fonts are registered from C:\\Windows\\Fonts."""
    import os
    if os.environ.get("QT_QPA_PLATFORM", "").startswith("offscreen") and QApplication.instance():
        for f in ("segoeui.ttf", "segoeuib.ttf", "consola.ttf", "consolab.ttf", "tahoma.ttf", "tahomabd.ttf"):
            if (Path(r"C:\Windows\Fonts") / f).exists():
                QFontDatabase.addApplicationFont(str(Path(r"C:\Windows\Fonts") / f))
    t = json.loads(Path(path or HERE / "theme.json").read_text(encoding="utf-8"))
    return {k: (v[0] if isinstance(v, list) else v) for k, v in t.items() if not k.startswith("_")}


def qss(t):
    """One stylesheet from the theme dict: every visible part of both prototypes takes its colours and font here."""
    return f"""
    * {{ font-family: "{t['font']}"; font-size: {t['font_px']}px; color: {t['ink']}; }}
    QMainWindow, #board {{ background: {t['dark']}; }}
    QMainWindow::separator {{ background: {t['grey']}; width: 4px; height: 4px; }}
    QMainWindow::separator:hover {{ background: {t['accent']}; }}
    QDockWidget {{ color: {t['strip_ink']}; titlebar-close-icon: none; }}
    QDockWidget::title {{ background: {t['strip']}; padding: 2px 6px; text-align: left; }}
    QDockWidget > QWidget {{ background: {t['base']}; }}
    QTabBar::tab {{ background: {t['panel']}; color: {t['ink']}; padding: 3px 10px; border: 1px solid {t['grey']}; }}
    QTabBar::tab:selected {{ background: {t['base']}; border-bottom: 2px solid {t['accent']}; }}
    #tile {{ background: {t['base']}; border: 1px solid {t['grey']}; }}
    #tilestrip {{ background: {t['strip']}; }}
    #tilestrip QLabel {{ color: {t['strip_ink']}; font-weight: bold; }}
    #tilestrip QPushButton {{ background: {t['strip']}; color: {t['strip_ink']}; border: none; padding: 0 4px; }}
    #pane {{ background: {t['base']}; }}
    QTableWidget {{ background: {t['base']}; gridline-color: {t['panel']}; border: none; font-family: "{t['mono']}";
                   font-size: {t['mono_px']}px; }}
    QTableWidget::item:selected {{ background: {t['accent']}; color: {t['ink']}; }}
    QHeaderView::section {{ background: {t['panel']}; color: {t['ink']}; border: none;
                           border-right: 1px solid {t['grey']}; padding: 1px 4px; font-weight: bold; }}
    QPlainTextEdit {{ background: {t['base']}; border: none; font-family: "{t['mono']}"; font-size: {t['mono_px']}px; }}
    QPushButton {{ background: {t['panel']}; border: 1px solid {t['grey']}; border-radius: 3px; padding: 4px; }}
    QPushButton[role="blue"] {{ background: {t['blue']}; color: {t['strip_ink']}; }}
    QPushButton[role="red"] {{ background: {t['red']}; color: {t['strip_ink']}; }}
    QPushButton[role="yellow"] {{ background: {t['yellow']}; color: {t['ink']}; }}
    QPushButton[role="grey"] {{ background: {t['grey']}; color: {t['strip_ink']}; }}
    QPushButton[role="dark"] {{ background: {t['dark']}; color: {t['strip_ink']}; }}
    QPushButton:pressed {{ background: {t['accent']}; }}
    #status {{ background: {t['dark']}; color: {t['strip_ink']}; font-family: "{t['mono']}"; padding: 2px 6px; }}
    #menu {{ background: {t['panel']}; border: 2px solid {t['accent']}; }}
    QCheckBox {{ color: {t['ink']}; }}
    QScrollBar {{ background: {t['panel']}; width: 10px; height: 10px; }}
    QScrollBar::handle {{ background: {t['grey']}; }}
    """


# ---------------------------------------------------------------------------------------------- widgets
class TitleArt(QWidget):
    """Placeholder for the title picture (~540 x 280): NEUROMAPLE in Press Start 2P over 8-bit platforms."""

    def __init__(self, theme):
        super().__init__()
        self.t = theme
        self.cache = None
        fid = QFontDatabase.addApplicationFont(str(TITLE_FONT)) if TITLE_FONT.exists() else -1
        fams = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
        self.family = fams[0] if fams else theme["mono"]
        self.setMinimumSize(200, 100)

    def paintEvent(self, ev):
        if self.cache is None or self.cache.size() != self.size():
            pm = QPixmap(self.size())
            p = QPainter(pm)
            w, h = self.width(), self.height()
            for y in range(0, h, 8):          # banded 8-bit sky
                k = y / max(h, 1)
                p.fillRect(0, y, w, 8, QColor(int(110 + 90 * k), int(170 + 50 * k), 235))
            rnd = random.Random(7)
            for i in range(6):                # platforms
                pw = rnd.randint(w // 6, w // 3)
                px, py = rnd.randint(0, w - pw), int(h * 0.45 + i * h * 0.09)
                p.fillRect(px, py, pw, 8, QColor(96, 160, 60))
                p.fillRect(px, py + 8, pw, 8, QColor(120, 82, 46))
            f = QFont(self.family)
            f.setPixelSize(max(10, w // 14))
            p.setFont(f)
            p.setPen(QColor(self.t["dark"]))
            p.drawText(QRect(3, 3, w, int(h * 0.42)), Qt.AlignCenter, "NEUROMAPLE")
            p.setPen(QColor(self.t["strip_ink"]))
            p.drawText(QRect(0, 0, w, int(h * 0.42)), Qt.AlignCenter, "NEUROMAPLE")
            p.end()
            self.cache = pm
        p = QPainter(self)
        p.drawPixmap(0, 0, self.cache)
        p.end()

    def feed(self, k):
        pass


BUTTONS = [("Hunt F7", "blue"), ("Stop F8", "dark"), ("Record F5", "yellow"), ("Rec stop F6", "yellow"),
           ("Mark F9", "grey"), ("Mode F10", "grey"), ("Note F12", "grey"), ("Abort", "red"), ("Exit", "dark")]


class Buttons(QWidget):
    """The bot's controls; the last button, Layout, opens the in-window widget menu."""

    def __init__(self, theme):
        super().__init__()
        g = QGridLayout(self)
        g.setContentsMargins(6, 6, 6, 6)
        g.setSpacing(5)
        self.btn = {}
        for i, (name, role) in enumerate(BUTTONS + [("Layout", "")]):
            b = QPushButton(name)
            b.setFocusPolicy(Qt.NoFocus)
            if role:
                b.setProperty("role", role)
            b.setMinimumHeight(30)
            g.addWidget(b, i // 5, i % 5)
            self.btn[name] = b
        self.setMinimumSize(300, 80)

    def feed(self, k):
        pass


class LogView(QPlainTextEdit):
    MSGS = ["combat: shot ground at Stump#{i} dx {dx} px, gain {g:.2f}, chosen of {n}",
            "potion: HP {hp}% < 50% -> key-down, HUD step expected in 0.5 s",
            "goal switch Combat -> Rest (urge {g:.2f}, nothing within 400 px for {n} s)",
            "tracker: Dark Stump#{i} spawned at node 47 (x {dx}), seen 0.82 s after the fade-in started"]

    def __init__(self, theme):
        super().__init__()
        self.setReadOnly(True)
        self.setMaximumBlockCount(500)
        self.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.setFocusPolicy(Qt.NoFocus)
        self.setMinimumSize(200, 60)
        for k in range(12):
            self.feed(k)

    def feed(self, k):
        m = self.MSGS[k % len(self.MSGS)].format(i=k % 40, dx=(k * 37) % 400 - 200, g=(k % 97) / 31, n=k % 9 + 1,
                                                 hp=40 + k % 10)
        self.appendPlainText(f"{time.strftime('%H:%M:%S')}.{k % 1000:03d}  {m}")


class ScoreTable(QTableWidget):
    def __init__(self, theme, cols, nrows, mark_col):
        super().__init__(nrows, len(cols))
        self.t = theme
        self.mark_col = mark_col
        self.setHorizontalHeaderLabels(cols)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.horizontalHeader().setHighlightSections(False)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setSelectionMode(QAbstractItemView.NoSelection)
        self.setFocusPolicy(Qt.NoFocus)
        self.verticalHeader().setDefaultSectionSize(20)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        for r in range(nrows):
            for c in range(len(cols)):
                self.setItem(r, c, QTableWidgetItem(""))
        self.setMinimumSize(200, 22 + 20 * 2)
        self.hl = QColor(theme["yellow"])
        self.plain = QColor(theme["base"])


class Goals(ScoreTable):
    NAMES = ["Potion", "Combat", "Loot", "Rest", "Buff", "Travel"]

    def __init__(self, theme):
        super().__init__(theme, ["goal", "G", "V", "urge", "urgent", "best option"], 6, 0)
        self.feed(0)

    def feed(self, k):
        act = (k // 60) % 6
        for r, n in enumerate(self.NAMES):
            v = [n, f"{math.sin(k / 20 + r) * 3:.2f}", f"{abs(math.cos(k / 13 + r)) * 9:.1f}",
                 f"{(k * (r + 1)) % 100 / 100:.2f}", "yes" if (k + r) % 17 == 0 else "",
                 ["ground Stump#3", "potion HP", "drop #12", "rope 778", "Haste", "->node 47"][r]]
            for c, s in enumerate(v):
                self.item(r, c).setText(("> " if r == act and c == 0 else "") + s)
                self.item(r, c).setBackground(self.hl if r == act else self.plain)


class Combat(ScoreTable):
    OPTS = ["ground", "jump-shot", "back-shot", "moving", "walk-in", "turn", "wait", "punch"]

    def __init__(self, theme):
        super().__init__(theme, ["option", "gain", "secs", "V", "habit", "u", "p", "chosen", "target"], 8, 0)
        self.feed(0)

    def feed(self, k):
        ch = (k // 15) % 8
        for r, n in enumerate(self.OPTS):
            v = [n, f"{abs(math.sin(k / 9 + r)) * 40:.1f}", f"{0.4 + r * 0.11:.2f}", f"{math.cos(k / 7 + r):.2f}",
                 f"{(r * 13 + k) % 50 / 50:.2f}", f"{math.sin(k / 5 + r):.2f}", f"{(k + r) % 10 / 10:.1f}",
                 "*" if r == ch else "", f"Stump#{(k // 30 + r) % 9}"]
            for c, s in enumerate(v):
                self.item(r, c).setText(s)
                self.item(r, c).setBackground(self.hl if r == ch else self.plain)


class Status(QLabel):
    def __init__(self, theme):
        super().__init__()
        self.setObjectName("status")
        self.setMinimumSize(200, 24)
        self.t0 = time.time()
        self.feed(0)

    def feed(self, k):
        s = int(time.time() - self.t0)
        self.setText(f"Perion Street Corner | JenkinsJob2 | HP {800 - k % 300}/800  MP {400 - k % 90}/400  "
                     f"EXP {(k * 0.013) % 100:5.2f}% | tick {15 + (k % 37) / 10:4.1f} ms | run {s // 60:02d}:{s % 60:02d}")


class HeatMap(QWidget):
    """A widget of a 'later version' (the graph's heat map): the saved layouts of the tests do not know it."""

    def __init__(self, theme):
        super().__init__()
        self.t = theme
        self.k = 0
        self.setMinimumSize(200, 120)

    def paintEvent(self, ev):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(self.t["base"]))
        for i in range(12):
            c = QColor.fromHsv(int((i * 30 + self.k) % 120), 200, 220)
            p.fillRect(10 + i * (self.width() - 20) // 12, 20 + (i * 37) % max(1, self.height() - 40),
                       (self.width() - 20) // 14, 6, c)
        p.end()

    def feed(self, k):
        self.k = k
        self.update()


# specs: id -> (title, factory, preferred (w, h) at FHD, in the first version?)
SPECS = {
    "title": ("Title", TitleArt, (554, 280), True),
    "status": ("Status", Status, (554, 44), True),
    "buttons": ("Controls", Buttons, (554, 104), True),
    "goals": ("Goals", Goals, (554, 170), True),
    "combat": ("Combat", Combat, (554, 210), True),
    "log": ("Log", LogView, (1366, 312), True),
    "heatmap": ("Heat map (v2)", HeatMap, (554, 200), False),
}
FIRST = [k for k, v in SPECS.items() if v[3]]


# ---------------------------------------------------------------------------------------------- the picture
def load_frames(limit=None):
    out = []
    for p in sorted(FRAMES.glob("*.png"))[:limit]:
        q = QImage(str(p)).convertToFormat(QImage.Format_BGR888)
        a = np.frombuffer(q.constBits(), np.uint8, q.sizeInBytes()).reshape(GH, q.bytesPerLine())[:, :GW * 3]
        out.append(np.ascontiguousarray(a.reshape(GH, GW, 3)))
    return out


class GamePic(QWidget):
    """The game picture as the dashboard's own widget (card mode), from a numpy buffer as shared memory would give."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.buf = np.zeros((GH, GW, 3), np.uint8)
        self.img = QImage(self.buf.data, GW, GH, GW * 3, QImage.Format_BGR888)
        self.n = 0
        self.paint_ms = []
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        self.setFixedSize(GW, GH)

    def paintEvent(self, ev):
        t = time.perf_counter()
        p = QPainter(self)
        p.drawImage(0, 0, self.img)
        p.end()
        self.paint_ms.append((time.perf_counter() - t) * 1000)


def still(pic):
    """One real frame into the picture (for renders and the self tests)."""
    f = load_frames(1)
    if f:
        np.copyto(pic.buf, f[0])
        pic.update()


class Hole(QWidget):
    """Local mode: the place of the real game window. The top-level window is masked so this rect is not ours."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(GW, GH)


# ---------------------------------------------------------------------------------------------- the menu
class MenuPanel(QFrame):
    """The widget menu as an in-window child panel (no QMenu: a popup is a top-level window that could reach the hole).
    One check box per widget (buttons is pinned: it holds the Layout button), then Preset / Save / Load / Close."""

    def __init__(self, parent, ids, is_visible, set_visible, actions):
        super().__init__(parent)
        self.setObjectName("menu")
        v = QVBoxLayout(self)
        v.setContentsMargins(8, 8, 8, 8)
        v.addWidget(QLabel("<b>Widgets</b>"))
        self.boxes = {}
        for i in ids:
            cb = QCheckBox(SPECS[i][0])
            cb.setFocusPolicy(Qt.NoFocus)
            cb.setChecked(is_visible(i))
            cb.setEnabled(i != "buttons")
            cb.toggled.connect(lambda on, i=i: set_visible(i, on))
            v.addWidget(cb)
            self.boxes[i] = cb
        h = QHBoxLayout()
        for name, fn in actions:
            b = QPushButton(name)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(fn)
            h.addWidget(b)
        v.addLayout(h)
        self.adjustSize()
        self.hide()

    def sync(self, is_visible):
        for i, cb in self.boxes.items():
            cb.blockSignals(True)
            cb.setChecked(is_visible(i))
            cb.blockSignals(False)


# ---------------------------------------------------------------------------------------------- guards
class NoPopups(QObject):
    """App-wide filter: swallows tooltip and what's-this requests (QToolTip is a top-level QTipLabel)."""

    def eventFilter(self, obj, ev):
        return ev.type() in (QEvent.ToolTip, QEvent.WhatsThis, QEvent.QueryWhatsThis)


def visible_toplevels(main):
    """Every visible top-level widget and QWindow other than the main window: what could reach the hole."""
    out = []
    for w in QApplication.topLevelWidgets():
        if w is not main and w.isVisible():
            g = w.geometry()
            out.append(f"{type(w).__name__}:{w.objectName()}@{g.x()},{g.y()},{g.width()}x{g.height()}")
    mh = main.windowHandle()
    for win in QApplication.topLevelWindows():
        if win is not mh and win.isVisible() and not any(w.windowHandle() is win for w in QApplication.topLevelWidgets()):
            out.append(f"QWindow:{type(win).__name__}")
    return out


# ---------------------------------------------------------------------------------------------- feed + cost
class SynthFeed:
    """Every data widget fed at 30 a second (the log too: a worst case, the real log is 7-10 lines a minute);
    the picture repainted at 58.8 a second (17 ms precise timer) from the 120 frames."""

    def __init__(self, widgets, pic=None, frames=None):
        self.widgets, self.pic, self.frames, self.k = widgets, pic, frames, 0
        self.t1 = QTimer()
        self.t1.setTimerType(Qt.PreciseTimer)
        self.t1.timeout.connect(self.data)
        self.t2 = QTimer()
        self.t2.setTimerType(Qt.PreciseTimer)
        self.t2.timeout.connect(self.frame)

    def start(self):
        self.t1.start(33)
        if self.pic is not None and self.frames:
            self.t2.start(17)

    def data(self):
        self.k += 1
        for w in self.widgets.values():
            if w.isVisible():
                w.feed(self.k)

    def frame(self):
        np.copyto(self.pic.buf, self.frames[self.pic.n % len(self.frames)])
        self.pic.n += 1
        self.pic.update()


class FrameTimer(QObject):
    """Times the top-level window's UpdateRequest: Qt paints every dirty child in that one pass, so its duration is
    the whole window's paint time per frame (backing-store flush included)."""

    def __init__(self, win):
        super().__init__()
        self.win, self.ms, self.busy = win, [], False
        win.installEventFilter(self)

    def eventFilter(self, obj, ev):
        if obj is self.win and ev.type() == QEvent.UpdateRequest and not self.busy:
            self.busy = True
            t = time.perf_counter()
            type(obj).event(obj, ev)
            self.ms.append((time.perf_counter() - t) * 1000)
            self.busy = False
            return True
        return False


def summary(xs):
    xs = np.asarray(xs, float)
    if not len(xs):
        return {"n": 0}
    return {"n": int(len(xs)), "min": round(float(xs.min()), 3), "p50": round(float(np.median(xs)), 3),
            "p99": round(float(np.percentile(xs, 99)), 3), "max": round(float(xs.max()), 3),
            "mean": round(float(xs.mean()), 3), "over_8ms": int((xs > 8).sum())}


def run_cost(app, win, feed, pic, seconds):
    import psutil
    proc = psutil.Process()
    ft = FrameTimer(win)
    feed.start()
    app.processEvents()
    t0 = time.perf_counter()
    c0 = proc.cpu_times()
    QTimer.singleShot(int(seconds * 1000), app.quit)
    app.exec()
    wall = time.perf_counter() - t0
    c1 = proc.cpu_times()
    cpu = (c1.user - c0.user + c1.system - c0.system) / wall * 100
    return {"seconds": round(wall, 2), "cpu_pct_of_one_core": round(cpu, 2), "data_ticks": feed.k,
            "pic_frames": pic.n if pic else 0, "frame_paint_ms": summary(ft.ms),
            "pic_paint_ms": summary(pic.paint_ms) if pic else None,
            "note": "offscreen platform: QImage backing store, no compositor, no GPU flush"}


def common_args(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--screen", type=int, default=None)
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--taskbar", type=int, default=0)
    ap.add_argument("--mode", choices=["card", "local"], default="card")
    ap.add_argument("--shot")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--cost", type=float, default=0)
    ap.add_argument("--layout", help="a saved layout JSON to load (interactive)")
    a = ap.parse_args(argv)
    a.w, a.h = map(int, a.size.lower().split("x"))
    return a


def save_png(widget, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    widget.grab().save(str(path))
