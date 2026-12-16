"""Question 1: how a PySide6 dashboard shares DISPLAY2 with the game's 1366x768 client (the stand-in, standin.py, in
its own process, client at (-1366, 261)). A grabber thread checks the client against the painted pattern on every
new dxcam frame and every 4th loop with mss (common.Grabber), tagged by phase. A driver thread runs the phases with
real SendInput clicks / drags (only over our own windows; the cursor is put back).

    uivenv\\Scripts\\python.exe q1_share.py --mode mask|below|below_top|bottom|two [--noact] [--height 1032]

Modes: mask = one frameless window over the monitor, setMask cutting the hole; below = one full frameless window,
the stand-in (non-topmost) above it; below_top = the same, the stand-in topmost; bottom = the full window with
Qt.WindowStaysOnBottomHint; two = a column window (554 wide) + a strip window (under the hole).
Phases: shown, standin_fg (a click on the stand-in), dash_click_empty, button, drag (a child widget dragged to and
past the hole's border, then down along it), menu / tooltip / combo / strip_combo naive, the same with a guard that
moves any popup out of the hole before it is shown, repaint30 (3 s), and band checks (the dashboard's pixels within
40 px of the hole vs. its own render: the stand-in's frame / shadow on it). Output: out\\q1_<mode>[_noact].json + PNGs.
"""
import argparse
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

import numpy as np
from PySide6.QtCore import QEvent, QObject, QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QRegion
from PySide6.QtWidgets import (QApplication, QComboBox, QFrame, QLabel, QLineEdit, QMenu, QPlainTextEdit,
                               QPushButton, QToolTip, QWidget)

import common as C

FILL = QColor(30, 40, 50)
HOLE = QRect(C.HOLE[0], C.HOLE[1], C.W, C.H)


class Invoker(QObject):
    sig = Signal(object)

    def __init__(self):
        super().__init__()
        self.sig.connect(self._run, Qt.QueuedConnection)

    def _run(self, job):
        fn, box, ev = job
        try:
            box.append(fn())
        except Exception as e:                      # noqa: BLE001
            box.append(e)
        ev.set()

    def __call__(self, fn, timeout=10):
        box, ev = [], threading.Event()
        self.sig.emit((fn, box, ev))
        ev.wait(timeout)
        r = box[0] if box else TimeoutError("ui call")
        if isinstance(r, Exception):
            raise r
        return r


class Drag(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.setStyleSheet("background: rgb(200,60,60);")
        self.off = None

    def mousePressEvent(self, e):
        self.off = e.position().toPoint()

    def mouseMoveEvent(self, e):
        if self.off is not None:
            self.move(self.mapToParent(e.position().toPoint() - self.off))

    def mouseReleaseEvent(self, e):
        self.off = None


class Dash(QWidget):
    def __init__(self, x, y, w, h, flags, parts):
        super().__init__(None, flags)
        self.setGeometry(x, y, w, h)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.parts = parts
        self.clicks = 0

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), FILL)
        p.end()


class Guard(QObject):
    """Moves a popup / tooltip out of the hole before its native window is shown (QEvent.Show comes first)."""

    def __init__(self, margin=16):
        super().__init__()
        self.on = False
        self.margin = margin
        self.moves = []

    def eventFilter(self, obj, ev):
        if self.on and ev.type() == QEvent.Show and isinstance(obj, QWidget) and obj.isWindow() \
                and obj.windowType() in (Qt.Popup, Qt.ToolTip):
            g = obj.frameGeometry()
            m = self.margin                          # the popups' Win11 shadow reaches ~63 px on the bright pattern
            hole = HOLE.adjusted(-m, -m, m, m)
            if g.intersects(hole):
                dx = hole.left() - g.right() - 1           # move left of the hole
                dy = hole.bottom() + 1 - g.top()           # move below the hole
                if abs(dx) <= abs(dy) or g.left() + dx >= C.MON[0]:
                    obj.move(obj.x() + dx, obj.y())
                else:
                    obj.move(obj.x(), obj.y() + dy)
                self.moves.append({"cls": type(obj).__name__, "from": [g.x(), g.y(), g.width(), g.height()],
                                   "to": [obj.x(), obj.y()]})
        return False


def to_bgr(qimg):
    q = qimg.convertToFormat(QImage.Format_RGB888)
    a = np.frombuffer(q.constBits(), np.uint8, q.sizeInBytes()).reshape(q.height(), q.bytesPerLine())
    return a[:, :q.width() * 3].reshape(q.height(), q.width(), 3)[:, :, ::-1].copy()


ORIG_FG = 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["mask", "below", "below_top", "bottom", "two"])
    ap.add_argument("--noact", action="store_true")
    ap.add_argument("--height", type=int, default=1032)
    ap.add_argument("--margin", type=int, default=80)
    ap.add_argument("--no-effects", action="store_true")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    tag = f"q1_{a.mode}" + ("_noact" if a.noact else "") + a.tag
    if C.game_guard():
        print("game is foreground - not starting")
        return
    global ORIG_FG
    ORIG_FG = C.fg()
    app = QApplication(sys.argv)
    inv = Invoker()
    guard = Guard(a.margin)
    if a.no_effects:
        for e in (Qt.UI_AnimateMenu, Qt.UI_FadeMenu, Qt.UI_AnimateCombo, Qt.UI_AnimateTooltip, Qt.UI_FadeTooltip):
            QApplication.setEffectEnabled(e, False)
    app.installEventFilter(guard)
    flags = Qt.FramelessWindowHint | Qt.Window
    if a.noact:
        flags |= Qt.WindowDoesNotAcceptFocus
    if a.mode == "bottom":
        flags |= Qt.WindowStaysOnBottomHint
    X0, Y0, DH = C.MON[0], C.MON[1], a.height
    wins = []
    if a.mode == "two":
        col = Dash(X0, Y0, 554, DH, flags, "col")
        strip = Dash(X0 + 554, Y0 + C.H, C.W, DH - C.H, flags, "strip")
        wins = [col, strip]
        cpar, cof = col, QPoint(0, 0)
        spar, sof = strip, QPoint(-554, -C.H)
    else:
        full = Dash(X0, Y0, 1920, DH, flags, "full")
        if a.mode == "mask":
            full.setMask(QRegion(0, 0, 1920, DH) - QRegion(554, 0, C.W, C.H))
        wins = [full]
        cpar, cof, spar, sof = full, QPoint(0, 0), full, QPoint(0, 0)

    def place(w, par, of, x, y, ww, hh):
        w.setParent(par)
        w.setGeometry(x + of.x(), y + of.y(), ww, hh)
        return w

    ticker = place(QLabel("0", cpar), cpar, cof, 20, 20, 200, 30)
    ticker.setStyleSheet("color: white; font: 16px Consolas;")
    btn = place(QPushButton("Pause", cpar), cpar, cof, 20, 80, 200, 40)
    state = {"clicked": 0}
    btn.clicked.connect(lambda: state.__setitem__("clicked", state["clicked"] + 1))
    log = place(QPlainTextEdit(cpar), cpar, cof, 20, 140, 500, 300)
    log.setPlainText("\n".join(f"line {i}" for i in range(500)))
    place(QLineEdit(cpar), cpar, cof, 20, 460, 300, 30)
    drag = place(Drag(cpar), cpar, cof, 440, 500, 100, 40)
    mbtn = place(QPushButton("Menu", cpar), cpar, cof, 440, 560, 110, 30)
    menu = QMenu(mbtn)
    for i in range(8):
        menu.addAction(f"a fairly long menu item number {i}")
    mbtn.clicked.connect(lambda: menu.popup(mbtn.mapToGlobal(QPoint(mbtn.width(), 0))))
    combo = place(QComboBox(cpar), cpar, cof, 400, 620, 150, 30)
    combo.addItems([f"choice {i} with a long long long name" for i in range(10)])
    combo.view().setMinimumWidth(420)
    tipw = place(QLabel("tip", cpar), cpar, cof, 500, 680, 50, 30)
    tipw.setStyleSheet("color: white;")
    scombo = place(QComboBox(spar), spar, sof, 554 + 600, C.H + 20, 200, 30)
    scombo.addItems([f"strip choice {i}" for i in range(40)])
    scombo.setMaxVisibleItems(40)
    sbtn = place(QPushButton("Strip", spar), spar, sof, 554 + 300, C.H + 20, 120, 30)
    sclicks = {"n": 0}
    sbtn.clicked.connect(lambda: sclicks.__setitem__("n", sclicks["n"] + 1))

    n = {"k": 0}

    def tick():
        n["k"] += 1
        ticker.setText(str(n["k"]))
    tt = QTimer()
    tt.timeout.connect(tick)
    tt.start(33)
    rep = QTimer()
    rep.timeout.connect(lambda: [w.update() for w in wins])
    for w in wins:
        w.show()
    app.processEvents()

    res = {"margin": a.margin, "no_effects": a.no_effects, "mode": a.mode, "noact": a.noact, "height": DH, "phases": [], "errors": []}
    grabber = C.Grabber(tag)
    here = Path(__file__).resolve().parent
    hwnd_file = C.OUT / f"{tag}_standin.hwnd"
    fglog = C.OUT / f"{tag}_fg.jsonl"
    for p in (hwnd_file, fglog):
        if p.exists():
            p.unlink()
    sargs = [sys.executable, str(here / "standin.py"), "--hwnd-file", str(hwnd_file), "--fg-log", str(fglog),
             "--snap", "--seconds", "90"] + (["--topmost"] if a.mode == "below_top" else [])

    def driver():
        sp = None
        try:
            time.sleep(0.5)
            sp = subprocess.Popen(sargs)
            for _ in range(100):
                if hwnd_file.exists() and hwnd_file.read_text(encoding="utf-8").strip():
                    break
                time.sleep(0.05)
            sh = int(hwnd_file.read_text(encoding="utf-8"))
            pids = {C.pid_of(sh), C.pid_of(int(wins[0].winId()))}
            res["standin"] = C.wstate(sh)
            res["dash_hwnds"] = [int(w.winId()) for w in wins]
            res["dash_states"] = [C.wstate(int(w.winId())) for w in wins]
            grabber.standin, grabber.pids = sh, pids
            grabber.start()
            grabber.ready.wait(10)
            time.sleep(0.5)

            def phase(name, secs=0.8):
                if C.game_guard():
                    raise C.UnsafePoint("game became foreground")
                grabber.set_phase(name)
                time.sleep(secs)
                rec = {"phase": name, "fg_is_standin": C.fg() == sh,
                       "fg_is_dash": C.fg() in res["dash_hwnds"], "fg_title": C.title(C.fg()),
                       "standin_topmost": C.wstate(sh)["topmost"]}
                res["phases"].append(rec)
                return rec

            def band(name):
                """the dashboard's own pixels within 40 px of the hole vs its render: foreign pixels."""
                shot = C.mss_monitor()
                out = {}
                for w in wins:
                    img = inv(lambda w=w: to_bgr(w.grab().toImage()))
                    g = inv(lambda w=w: w.geometry())
                    ox, oy = g.x() - C.MON[0], g.y() - C.MON[1]
                    scr = shot[oy:oy + img.shape[0], ox:ox + img.shape[1]]
                    d = np.any(scr != img, axis=2)
                    m = np.zeros_like(d)
                    yy, xx = np.mgrid[0:d.shape[0], 0:d.shape[1]]
                    gx, gy = xx + ox, yy + oy                     # monitor coords
                    inhole = (gx >= 554) & (gy < C.H)
                    near = (gx >= 554 - 40) & (gy < C.H + 40) & ~inhole
                    m = d & near
                    # leave out the ticker, the drag box and widgets that change between grab and render
                    m[(gx < 554 - 40)] = False
                    out[w.parts] = int(m.sum())
                    if m.any():
                        import cv2
                        ys, xs = np.where(m)
                        out[w.parts + "_box_monitor"] = [int(xs.min() + ox), int(ys.min() + oy),
                                                         int(xs.max() + ox), int(ys.max() + oy)]
                        cv2.imwrite(str(C.OUT / f"{tag}_band_{name}_{w.parts}.png"),
                                    np.ascontiguousarray(shot[max(0, oy):oy + img.shape[0], :, :]))
                res.setdefault("band", {})[name] = out

            def gpos(w, fx=0.5, fy=0.5):
                return inv(lambda: (lambda p: (p.x(), p.y()))(w.mapToGlobal(QPoint(int(w.width() * fx),
                                                                                      int(w.height() * fy)))))

            phase("shown")
            band("shown")
            with C.Cursor():
                C.click(C.HOLE[0] + 683, C.HOLE[1] + 384, pids)          # the stand-in = "the user clicks the game"
                phase("standin_fg")
                band("standin_fg")
                C.click(*gpos(log, 0.5, 0.5), pids)                       # empty-ish area: the log widget
                phase("dash_click")
                band("dash_click")
                c0 = state["clicked"]
                fb = C.fg()
                C.click(*gpos(btn), pids)
                r = phase("button")
                r.update(clicked=state["clicked"] - c0, fg_before_is_standin=(fb == sh))
                # drag the red box right to and past the hole's left border, then down along it, into the strip
                x, y = gpos(drag)
                C.press(x, y, pids)
                grabber.set_phase("drag")
                for k in range(1, 31):
                    C.move(x + k * 5, y)
                    time.sleep(0.016)
                for k in range(1, 41):
                    C.move(x + 150, y + k * 8)
                    time.sleep(0.016)
                for k in range(1, 21):
                    C.move(x + 150 - k * 3, y + 320)
                    time.sleep(0.016)
                C.release()
                r = phase("drag", 0.4)
                r["drag_box_global"] = inv(lambda: (lambda p: [p.x(), p.y()])(drag.mapToGlobal(QPoint(0, 0))))
                inv(lambda: drag.move(440 + cof.x(), 500 + cof.y()))
                for g in (False, True):
                    sfx = "_guarded" if g else ""
                    guard.on = g
                    C.click(*gpos(mbtn), pids)
                    r = phase("menu" + sfx)
                    r["menu_geom"] = inv(lambda: (lambda q: [q.x(), q.y(), q.width(), q.height()])(menu.frameGeometry()))
                    inv(menu.close)
                    phase("menu_closed" + sfx, 0.4)
                    inv(lambda: QToolTip.showText(tipw.mapToGlobal(QPoint(45, 10)),
                                                  "a tooltip next to the hole's border, long enough to cross it"))
                    r = phase("tooltip" + sfx, 1.0)
                    inv(QToolTip.hideText)
                    phase("tooltip_closed" + sfx, 0.6)
                    inv(combo.showPopup)
                    r = phase("combo" + sfx)
                    r["popup_geom"] = inv(lambda: (lambda q: [q.x(), q.y(), q.width(), q.height()])(
                        combo.view().window().frameGeometry()))
                    inv(combo.hidePopup)
                    phase("combo_closed" + sfx, 0.4)
                    inv(scombo.showPopup)
                    r = phase("strip_combo" + sfx)
                    r["popup_geom"] = inv(lambda: (lambda q: [q.x(), q.y(), q.width(), q.height()])(
                        scombo.view().window().frameGeometry()))
                    inv(scombo.hidePopup)
                    phase("strip_combo_closed" + sfx, 0.4)
                guard.on = False
                s0 = sclicks["n"]
                C.click(*gpos(sbtn), pids)
                r = phase("strip_button")
                r["clicked"] = sclicks["n"] - s0
                inv(lambda: rep.start(33))
                phase("repaint30", 3.0)
                inv(rep.stop)
                band("end")
                C.click(C.HOLE[0] + 683, C.HOLE[1] + 384, pids)
                phase("standin_fg_again")
                band("standin_fg_again")
                C.click(*gpos(log, 0.5, 0.5), pids)
                time.sleep(0.2)
                res["give_back_to_user"] = bool(C.user32.SetForegroundWindow(ORIG_FG))
        except Exception as e:                              # noqa: BLE001
            res["errors"].append(traceback.format_exc())
        finally:
            grabber.stop_ev.set()
            if sp:
                sp.terminate()
            res["guard_moves"] = guard.moves
            res["frames"] = grabber.summary()
            C.dump(f"{tag}.json", res)

    th = threading.Thread(target=driver, daemon=True)
    th.start()
    # make sure the app quits when the driver is done
    poll = QTimer()
    poll.timeout.connect(lambda: (not th.is_alive()) and app.quit())
    poll.start(100)
    app.exec()
    print(C.OUT / f"{tag}.json")


if __name__ == "__main__":
    main()
