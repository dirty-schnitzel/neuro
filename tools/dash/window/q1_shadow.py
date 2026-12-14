"""Question 1, popups: how far beyond its own geometry does a Qt popup change the screen (its drop shadow)?
A plain dashboard fills DISPLAY2 (no stand-in); a QMenu, a QComboBox popup and a tooltip are shown in the middle of
the column, the monitor grabbed with mss with and without the popup, and the changed pixels' extent outside the
popup's frameGeometry measured, per variant: default; Qt.NoDropShadowWindowHint; DWMWA_NCRENDERING_POLICY disabled
(set on the popup's HWND in its Show event); both. 3 repeats each. No clicks, no keys.

    uivenv\\Scripts\\python.exe q1_shadow.py
Output: out\\q1_shadow.json (+ out\\q1_shadow_<variant>_<kind>.png of the first repeat).
"""
import ctypes
import sys
import time

import numpy as np
from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QApplication, QComboBox, QMenu, QToolTip, QWidget

import common as C

dwm = ctypes.WinDLL("dwmapi")


class Plain(QWidget):
    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(30, 40, 50))
        p.end()


class Fix(QObject):
    def __init__(self):
        super().__init__()
        self.noshadow = False
        self.ncr = False

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Show and isinstance(obj, QWidget) and obj.isWindow() \
                and obj.windowType() in (Qt.Popup, Qt.ToolTip):
            h = int(obj.winId())
            if self.ncr:
                v = ctypes.c_int(1)                  # DWMNCRP_DISABLED
                dwm.DwmSetWindowAttribute(h, 2, ctypes.byref(v), 4)
                v = ctypes.c_int(1)                  # DONOTROUND
                dwm.DwmSetWindowAttribute(h, 33, ctypes.byref(v), 4)
        return False


def pump(app, s):
    end = time.perf_counter() + s
    while time.perf_counter() < end:
        app.processEvents()
        time.sleep(0.005)


def main():
    if C.game_guard():
        print("game is foreground")
        return
    app = QApplication(sys.argv)
    fix = Fix()
    app.installEventFilter(fix)
    w = Plain(None, Qt.FramelessWindowHint | Qt.Window | Qt.WindowDoesNotAcceptFocus)
    w.setAttribute(Qt.WA_ShowWithoutActivating)
    w.setGeometry(C.MON[0], C.MON[1], 1920, 1032)
    combo = QComboBox(w)
    combo.setGeometry(100, 300, 200, 30)
    combo.addItems([f"choice {i}" for i in range(8)])
    w.show()
    pump(app, 1.0)
    res = {}
    for variant in ("default", "nodropshadow_hint", "dwm_ncrendering_off", "both"):
        fix.ncr = variant in ("dwm_ncrendering_off", "both")
        hint = variant in ("nodropshadow_hint", "both")
        menu = QMenu(w)
        if hint:
            menu.setWindowFlag(Qt.NoDropShadowWindowHint, True)
            combo.view().window().setWindowFlag(Qt.NoDropShadowWindowHint, True)
        else:
            combo.view().window().setWindowFlag(Qt.NoDropShadowWindowHint, False)
        for i in range(6):
            menu.addAction(f"menu item {i}")
        kinds = {
            "menu": (lambda: menu.popup(w.mapToGlobal(QPoint(150, 100))), menu.close, lambda: menu),
            "combo": (combo.showPopup, combo.hidePopup, lambda: combo.view().window()),
            "tooltip": (lambda: QToolTip.showText(w.mapToGlobal(QPoint(150, 700)), "a tooltip text"),
                        QToolTip.hideText, None),
        }
        for kind, (show, hide, getw) in kinds.items():
            reps = []
            for rep in range(3):
                hide()
                pump(app, 0.6)
                base = C.mss_monitor()
                show()
                pump(app, 0.8)
                shot = C.mss_monitor()
                if getw is None:
                    tl = [x for x in app.topLevelWidgets() if x.windowType() == Qt.ToolTip and x.isVisible()]
                    pw = tl[0] if tl else None
                else:
                    pw = getw()
                g = pw.frameGeometry() if pw else None
                hide()
                d = np.any(shot != base, axis=2)
                if g is not None:                       # only near the popup: other agents' windows elsewhere
                    nb = np.zeros_like(d)
                    gx0, gy0 = g.x() - C.MON[0], g.y() - C.MON[1]
                    nb[max(0, gy0 - 150):gy0 + g.height() + 150, max(0, gx0 - 150):gx0 + g.width() + 150] = True
                    d &= nb
                r = {"changed": int(d.sum())}
                if pw is not None:
                    r["native_rect"] = [a - b for a, b in zip(C.rect(int(pw.winId())), C.MON[:2] * 2)]
                    r["dwm_ext"] = None
                if g is not None and d.any():
                    gx0, gy0 = g.x() - C.MON[0], g.y() - C.MON[1]
                    gx1, gy1 = gx0 + g.width(), gy0 + g.height()
                    ys, xs = np.where(d)
                    r["popup"] = [gx0, gy0, gx1, gy1]
                    r["changed_box"] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
                    r["beyond_ltrb"] = [gx0 - int(xs.min()), gy0 - int(ys.min()), int(xs.max()) + 1 - gx1,
                                        int(ys.max()) + 1 - gy1]
                    inside = np.zeros_like(d)
                    inside[max(gy0, 0):gy1, max(gx0, 0):gx1] = True
                    r["changed_outside"] = int((d & ~inside).sum())
                    if rep == 0:
                        import cv2
                        y0, y1 = max(0, gy0 - 80), min(1080, gy1 + 80)
                        x0, x1 = max(0, gx0 - 80), min(1920, gx1 + 80)
                        cv2.imwrite(str(C.OUT / f"q1_shadow_{variant}_{kind}.png"),
                                    np.ascontiguousarray(shot[y0:y1, x0:x1]))
                reps.append(r)
            res.setdefault(variant, {})[kind] = reps
        menu.deleteLater()
        pump(app, 0.2)
    w.close()
    C.dump("q1_shadow.json", res)
    import json
    print(json.dumps(res, indent=0)[:5000])


if __name__ == "__main__":
    main()
