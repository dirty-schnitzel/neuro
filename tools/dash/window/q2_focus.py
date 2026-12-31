"""Question 2: focus. The masked dashboard (q1_share's layout) beside the stand-in (standin.py, non-topmost, own
process, logging every foreground change with QPC times). Real SendInput clicks only over our own windows; no keys.

Part A, Qt.WindowDoesNotAcceptFocus (WS_EX_NOACTIVATE) on: the stand-in made foreground by a click on it; then
  20 clicks on a QPushButton (clicked fired? foreground before / after each), the wheel over a QPlainTextEdit (its
  scroll value), a drag of a child widget, a QMenu opened by a button and an item clicked, a QComboBox opened and an
  item clicked, a click into a QLineEdit (focus widget, foreground: typing needs the foreground, nothing is typed).
Part B, the flag switched off on click (QWindow.setFlag) + SetForegroundWindow(own) + the line edit focused, then
  SetForegroundWindow(stand-in) and the flag back on: 10 rounds, each call's result and the foreground after it.
Part C, no flag: 20 clicks on the button that hand the foreground back to the stand-in at once - 10 in the button's
  clicked (mouse up), 10 at QEvent.WindowActivate (mouse down) - and how long the stand-in was not foreground (ms,
  from the stand-in's EVENT_SYSTEM_FOREGROUND log).

    uivenv\\Scripts\\python.exe q2_focus.py [--popup-noact] [--only-a]
--popup-noact: the QMenu and the combo's popup also get Qt.WindowDoesNotAcceptFocus; --only-a: part A only.
Output: out\\q2_focus.json
"""
import ctypes
import json
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QPoint, Qt, QTimer
from PySide6.QtGui import QRegion
from PySide6.QtWidgets import QApplication, QComboBox, QLineEdit, QMenu, QPlainTextEdit, QPushButton

import common as C
from q1_share import Dash, Drag, Invoker

HERE = Path(__file__).resolve().parent
POPUP_NOACT = "--popup-noact" in sys.argv
ONLY_A = "--only-a" in sys.argv


class ActWatch(QObject):
    def __init__(self):
        super().__init__()
        self.handback = None
        self.events = []

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.WindowActivate and obj.isWindow():
            self.events.append(time.perf_counter())
            if self.handback:
                self.handback()
        return False


def main():
    if C.game_guard():
        print("game is foreground")
        return
    orig_fg = C.fg()
    app = QApplication(sys.argv)
    for e in (Qt.UI_AnimateMenu, Qt.UI_FadeMenu, Qt.UI_AnimateCombo, Qt.UI_AnimateTooltip, Qt.UI_FadeTooltip):
        QApplication.setEffectEnabled(e, False)
    inv = Invoker()
    flags = Qt.FramelessWindowHint | Qt.Window | Qt.WindowDoesNotAcceptFocus
    win = Dash(C.MON[0], C.MON[1], 1920, 1032, flags, "full")
    win.setMask(QRegion(0, 0, 1920, 1032) - QRegion(554, 0, C.W, C.H))
    btn = QPushButton("Pause", win)
    btn.setGeometry(20, 80, 200, 40)
    st = {"clicked": 0, "handback_clicked": False}
    btn.clicked.connect(lambda: st.__setitem__("clicked", st["clicked"] + 1))
    log = QPlainTextEdit(win)
    log.setGeometry(20, 140, 500, 300)
    log.setPlainText("\n".join(f"line {i}" for i in range(500)))
    edit = QLineEdit(win)
    edit.setGeometry(20, 460, 300, 30)
    drag = Drag(win)
    drag.setGeometry(300, 500, 100, 40)
    mbtn = QPushButton("Menu", win)
    mbtn.setGeometry(20, 560, 110, 30)
    menu = QMenu(mbtn)
    acts = [menu.addAction(f"item {i}") for i in range(5)]
    trig = []
    menu.triggered.connect(lambda a: trig.append(a.text()))
    mbtn.clicked.connect(lambda: menu.popup(mbtn.mapToGlobal(QPoint(0, mbtn.height()))))
    combo = QComboBox(win)
    combo.setGeometry(20, 820, 200, 30)
    combo.addItems([f"choice {i}" for i in range(6)])
    if POPUP_NOACT:
        menu.setWindowFlag(Qt.WindowDoesNotAcceptFocus, True)
        combo.view().window().setWindowFlag(Qt.WindowDoesNotAcceptFocus, True)
    watch = ActWatch()
    win.installEventFilter(watch)
    win.show()
    app.processEvents()
    res = {"errors": []}
    hwnd_file = C.OUT / "q2_standin.hwnd"
    fglog = C.OUT / "q2_fg.jsonl"
    for p in (hwnd_file, fglog):
        if p.exists():
            p.unlink()

    def gpos(w, fx=0.5, fy=0.5):
        return inv(lambda: (lambda p: (p.x(), p.y()))(w.mapToGlobal(QPoint(int(w.width() * fx), int(w.height() * fy)))))

    def driver():
        sp = None
        try:
            time.sleep(0.4)
            sp = subprocess.Popen([sys.executable, str(HERE / "standin.py"), "--hwnd-file", str(hwnd_file),
                                   "--fg-log", str(fglog), "--snap", "--seconds", "150"])
            for _ in range(100):
                if hwnd_file.exists() and hwnd_file.read_text(encoding="utf-8").strip():
                    break
                time.sleep(0.05)
            sh = int(hwnd_file.read_text(encoding="utf-8"))
            dh = int(win.winId())
            pids = {C.pid_of(sh), C.pid_of(dh)}
            res["dash_exstyle_noactivate"] = bool(C.wstate(dh)["exstyle"] & 0x08000000)
            time.sleep(0.4)
            stand = (C.HOLE[0] + 683, C.HOLE[1] + 384)
            with C.Cursor():
                C.click(*stand, pids)
                time.sleep(0.3)
                res["standin_fg_at_start"] = C.fg() == sh
                # ---- A
                A = {"clicks": []}
                for i in range(20):
                    b = C.fg()
                    c0 = st["clicked"]
                    C.click(*gpos(btn), pids)
                    time.sleep(0.12)
                    A["clicks"].append({"fired": st["clicked"] - c0, "fg_before_standin": b == sh,
                                        "fg_after_standin": C.fg() == sh})
                    if C.game_guard():
                        raise C.UnsafePoint("game foreground")
                v0 = inv(lambda: log.verticalScrollBar().value())
                C.wheel(*gpos(log), pids, clicks=-3)
                time.sleep(0.3)
                A["wheel"] = {"before": v0, "after": inv(lambda: log.verticalScrollBar().value()),
                              "fg_standin": C.fg() == sh}
                p0 = inv(lambda: (drag.x(), drag.y()))
                x, y = gpos(drag)
                C.press(x, y, pids)
                for k in range(1, 21):
                    C.move(x + k * 4, y + k * 2)
                    time.sleep(0.016)
                C.release()
                time.sleep(0.2)
                A["drag"] = {"before": p0, "after": inv(lambda: (drag.x(), drag.y())), "fg_standin": C.fg() == sh}
                C.click(*gpos(mbtn), pids)
                time.sleep(0.4)
                vis = inv(menu.isVisible)
                menu_open_fg_standin = C.fg() == sh
                mg = inv(lambda: menu.actionGeometry(acts[2]))
                ip = inv(lambda: (lambda p: (p.x(), p.y()))(menu.mapToGlobal(mg.center())))
                if vis:
                    C.click(*ip, pids)
                    time.sleep(0.3)
                A["menu"] = {"fg_standin_while_open": menu_open_fg_standin, "shown": vis, "triggered": list(trig), "fg_standin": C.fg() == sh,
                             "still_open": inv(menu.isVisible)}
                inv(menu.close)
                C.click(*gpos(combo), pids)
                time.sleep(0.4)
                pv = inv(lambda: combo.view().isVisible())
                combo_open_fg_standin = C.fg() == sh
                if pv:
                    r = inv(lambda: combo.view().visualRect(combo.model().index(3, 0)))
                    ip = inv(lambda: (lambda p: (p.x(), p.y()))(combo.view().viewport().mapToGlobal(r.center())))
                    C.click(*ip, pids)
                    time.sleep(0.3)
                A["combo"] = {"fg_standin_while_open": combo_open_fg_standin, "popup_shown": pv, "index_after": inv(combo.currentIndex), "fg_standin": C.fg() == sh,
                              "popup_open_after": inv(lambda: combo.view().isVisible())}
                inv(combo.hidePopup)
                C.click(*gpos(edit), pids)
                time.sleep(0.3)
                A["lineedit"] = {"has_focus": inv(edit.hasFocus),
                                 "focus_widget": inv(lambda: type(QApplication.focusWidget()).__name__),
                                 "app_active_window": inv(lambda: QApplication.activeWindow() is not None),
                                 "fg_standin": C.fg() == sh, "fg_dash": C.fg() == dh}
                A["standin_still_fg_after_all"] = C.fg() == sh
                res["A_noactivate"] = A
                if ONLY_A:
                    return
                # ---- B: take focus for typing, then give it back
                B = []
                for i in range(10):
                    C.click(*stand, pids)
                    time.sleep(0.2)
                    C.click(*gpos(edit), pids)
                    t0 = time.perf_counter()

                    def take():
                        win.windowHandle().setFlag(Qt.WindowDoesNotAcceptFocus, False)
                        ex = C.wstate(dh)["exstyle"]
                        ok = bool(C.user32.SetForegroundWindow(dh))
                        win.activateWindow()
                        edit.setFocus()
                        return ok, bool(ex & 0x08000000)
                    ok, still_noact = inv(take)
                    time.sleep(0.25)
                    r = {"take_setfg": ok, "exstyle_noactivate_after_flag_off": still_noact,
                         "fg_dash": C.fg() == dh, "edit_focus": inv(edit.hasFocus),
                         "hwnd_unchanged": int(win.winId()) == dh}

                    def give():
                        ok2 = bool(C.user32.SetForegroundWindow(sh))
                        win.windowHandle().setFlag(Qt.WindowDoesNotAcceptFocus, True)
                        return ok2
                    r["give_setfg"] = inv(give)
                    time.sleep(0.25)
                    r["fg_standin_after_give"] = C.fg() == sh
                    r["noactivate_back"] = bool(C.wstate(dh)["exstyle"] & 0x08000000)
                    B.append(r)
                    if C.game_guard():
                        raise C.UnsafePoint("game foreground")
                res["B_take_and_give"] = B
                # ---- C: no flag, hand back at once
                inv(lambda: win.windowHandle().setFlag(Qt.WindowDoesNotAcceptFocus, False))
                res["C_exstyle_noactivate"] = bool(C.wstate(dh)["exstyle"] & 0x08000000)
                Cr = []

                def hb():
                    return C.user32.SetForegroundWindow(sh)
                hbres = []
                btn.clicked.connect(lambda: st["handback_clicked"] and hbres.append(bool(hb())))
                for variant in ("on_clicked", "on_activate"):
                    st["handback_clicked"] = variant == "on_clicked"
                    watch.handback = (lambda: hbres.append(bool(hb()))) if variant == "on_activate" else None
                    for i in range(10):
                        C.click(*stand, pids)
                        time.sleep(0.25)
                        hbres.clear()
                        tc = time.perf_counter()
                        c0 = st["clicked"]
                        C.click(*gpos(btn), pids)
                        time.sleep(0.35)
                        Cr.append({"variant": variant, "t_click": tc, "fired": st["clicked"] - c0,
                                   "handback_ok": list(hbres), "fg_standin_after": C.fg() == sh})
                    watch.handback = None
                st["handback_clicked"] = False
                res["C_handback"] = Cr
                C.click(*gpos(log), pids)
                time.sleep(0.2)
                res["give_back_to_user"] = bool(C.user32.SetForegroundWindow(orig_fg))
        except Exception:                               # noqa: BLE001
            res["errors"].append(traceback.format_exc())
        finally:
            if sp:
                sp.terminate()
            time.sleep(0.3)
            ev = [json.loads(x) for x in fglog.read_text(encoding="utf-8").splitlines()] if fglog.exists() else []
            res["fg_log"] = ev
            # the stand-in's time not foreground around each C click
            for r in res.get("C_handback", []):
                fl = [e for e in ev if e["ev"] == "FOREGROUND" and e["t"] >= r["t_click"] - 0.01
                      and e["t"] <= r["t_click"] + 0.35]
                lost = next((e["t"] for e in fl if not e["ours"]), None)
                back = next((e["t"] for e in fl if e["ours"] and lost and e["t"] >= lost), None)
                r["ms_not_foreground"] = round((back - lost) * 1000, 2) if lost and back else None
                r["ms_click_to_lost"] = round((lost - r["t_click"]) * 1000, 2) if lost else None
            C.dump("q2_focus" + ("_popup_noact" if POPUP_NOACT else "") + ("_a" if ONLY_A else "") + ".json", res)

    th = threading.Thread(target=driver, daemon=True)
    th.start()
    poll = QTimer()
    poll.timeout.connect(lambda: (not th.is_alive()) and app.quit())
    poll.start(100)
    app.exec()


if __name__ == "__main__":
    main()
