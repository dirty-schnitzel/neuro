"""Question 3: does a frameless 1920x1080 window on DISPLAY2 cover that monitor's taskbar (the bottom 48 rows)?
One window painted with a known pattern; mss grabs of rows 1032-1079 (desktop y 1293-1341) compared with the
window's own render, 1 s after each change, five grabs 0.2 s apart: (1) shown without activation, (2) activated by a
real click on it, (3) inactive again (the foreground handed back to the window that had it), (4) the same three with
Qt.WindowDoesNotAcceptFocus. The secondary taskbar's z-order relative to ours is logged (EnumWindows order).

    uivenv\\Scripts\\python.exe q3_taskbar.py
Output: out\\q3_taskbar.json (+ out\\q3_taskbar_<case>.png of the bottom rows)
"""
import sys
import threading
import time
import traceback

import numpy as np
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QApplication, QWidget

import common as C
from q1_share import Invoker, to_bgr


class Pat(QWidget):
    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(30, 40, 50))
        for i in range(0, 1920, 40):
            p.fillRect(i, 1000, 20, 80, QColor(200, 60 + (i // 40) * 3, 60))
        p.end()


def zorder(ours):
    order = []
    import ctypes
    from ctypes import wintypes

    def cb(h, lp):
        if h == ours:
            order.append("dashboard")
        else:
            c = ctypes.create_unicode_buffer(64)
            C.user32.GetClassNameW(h, c, 64)
            if c.value == "Shell_SecondaryTrayWnd":
                order.append("taskbar2")
        return True
    C.user32.EnumWindows(C._ENUM(cb), 0)
    return order


def main():
    if C.game_guard():
        print("game is foreground")
        return
    orig = C.fg()
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    inv = Invoker()
    res = {"cases": [], "errors": []}
    wins = {}

    def make(noact):
        f = Qt.FramelessWindowHint | Qt.Window | (Qt.WindowDoesNotAcceptFocus if noact else Qt.Widget)
        w = Pat(None, f)
        w.setAttribute(Qt.WA_ShowWithoutActivating)
        w.setGeometry(C.MON[0], C.MON[1], 1920, 1080)
        w.show()
        wins["w"] = w
        return int(w.winId())

    def check(name, h):
        time.sleep(1.0)
        out = []
        img = inv(lambda: to_bgr(wins["w"].grab().toImage()))
        for i in range(5):
            shot = C.mss_monitor()
            d = np.any(shot[1032:1080] != img[1032:1080], axis=2)
            out.append(int(d.sum()))
            if i == 0:
                import cv2
                cv2.imwrite(str(C.OUT / f"q3_taskbar_{name}.png"), np.ascontiguousarray(shot[1020:1080]))
            time.sleep(0.2)
        rec = {"case": name, "bottom48_pixels_differing": out, "of": 48 * 1920, "fg_is_dash": C.fg() == h,
               "zorder": zorder(h), "rect": C.rect(h), "exstyle": hex(C.wstate(h)["exstyle"])}
        res["cases"].append(rec)
        return rec

    def driver():
        try:
            pid = C.pid_of(int(C.user32.GetForegroundWindow()))
            for noact in (False, True):
                sfx = "_noact" if noact else ""
                h = inv(lambda: make(noact))
                pids = {C.pid_of(h)}
                check("shown" + sfx, h)
                with C.Cursor():
                    C.click(C.MON[0] + 300, C.MON[1] + 300, pids)
                check("clicked" + sfx, h)
                time.sleep(0.1)
                ok = bool(C.user32.SetForegroundWindow(orig))
                r = check("inactive" + sfx, h)
                r["handed_back"] = ok
                inv(lambda: wins["w"].close())
                time.sleep(0.3)
        except Exception:                               # noqa: BLE001
            res["errors"].append(traceback.format_exc())
        finally:
            C.dump("q3_taskbar.json", res)

    th = threading.Thread(target=driver, daemon=True)
    th.start()
    poll = QTimer()
    poll.timeout.connect(lambda: (not th.is_alive()) and app.quit())
    poll.start(100)
    app.exec()


if __name__ == "__main__":
    main()
