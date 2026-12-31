"""PLAN-dashboard card-first, the picture's paths: the REAL dashboard (neuro.dash.app.Dashboard, unchanged) in this
process, with hooks that log each picture it shows.

    python tools/dash/card/paths_dash.py --mode card|local --screen 1 --seconds S --measure M.json --log L.json
                                         [--p2 poll|event] [--notear] [--overlay]

  (P1) card mode as built: Picture.refresh / paintEvent wrapped -> per painted picture (tick, the frame's arrival from
       the block's time word, the paint's end): "the age at the paint"
  --p2 poll|event   P2: the picture widget replaced by a native child window (WA_NativeWindow + WA_PaintOnScreen, no Qt
       paint engine) with paths_common.CutFlip on it, fed from paths_common.RawBlock: `poll` = in the dashboard's own
       60-a-second tick; `event` = a thread waiting on the owner's named event -> per picture (n, arrival, Present back)
  --overlay  (P3c) a frameless, topmost, click-through, translucent Qt window over the hole, 20 rectangles moved and
       repainted 30 times a second, clear of the code squares
--measure: app.py's own (CPU % of one core = process_time / wall, the board's paint times).
"""
from __future__ import annotations

import argparse
import ctypes
import json
import random
import threading
import time

import paths_common as C  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="card")
    ap.add_argument("--screen", type=int, default=1)
    ap.add_argument("--prefix", default=C.PREFIX)
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--measure", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--p2", default="none", choices=("none", "poll", "event"))
    ap.add_argument("--notear", action="store_true")
    ap.add_argument("--overlay", action="store_true")
    a = ap.parse_args()
    from PySide6.QtCore import QRect, Qt, QTimer
    from PySide6.QtGui import QColor, QPainter, QPen
    from PySide6.QtWidgets import QApplication, QWidget
    from neuro.dash import app as A
    from neuro.dash import board as B

    painted, notes = [], []
    orig_refresh, orig_paint = B.Picture.refresh, B.Picture.paintEvent

    def refresh(self, view, changed):
        if "frame" in changed and view.frame is not None:
            self.t_ns = view.frame[1]
        orig_refresh(self, view, changed)

    def paint(self, e):
        orig_paint(self, e)
        painted.append((self.tick, getattr(self, "t_ns", 0) / 1e9, time.perf_counter()))
    B.Picture.refresh, B.Picture.paintEvent = refresh, paint

    ns = argparse.Namespace(mode=a.mode, character=None, screen=a.screen, prefix=a.prefix, seconds=a.seconds, dump=None,
                            dump_ticks=None, measure=a.measure)
    d = A.Dashboard(ns, say=lambda m: print(m, flush=True))
    t0, y0 = time.perf_counter(), C.proc_cycles()
    shown, stop = [], threading.Event()
    state = {"flip": None, "seq": 0}

    if a.p2 != "none":
        class NativePic(QWidget):
            def __init__(self, parent):
                super().__init__(parent)
                for at in (Qt.WA_NativeWindow, Qt.WA_PaintOnScreen, Qt.WA_NoSystemBackground, Qt.WA_OpaquePaintEvent):
                    self.setAttribute(at)
                self.setFixedSize(C.GW, C.GH)

            def paintEngine(self):
                return None

            def paintEvent(self, e):
                pass
        old = d.board.pic
        old.hide()
        old.setParent(None)
        d.board.pic = None
        npic = NativePic(d.board)
        npic.move(d.board.L.game.topLeft())
        raw = C.RawBlock(create=False)

        def draw():
            r = raw.read(state["seq"])
            if r is None:
                return
            state["seq"] = r[0]
            state["flip"].show(raw.dst)
            shown.append((r[1], r[2], time.perf_counter()))

        def start_flip():
            hwnd = int(npic.winId())
            try:
                state["flip"] = C.CutFlip(hwnd, tear=not a.notear, par=C.CUT_X & 1)
                notes.append(f"child hwnd {hwnd}: CutFlip tear={state['flip'].tear} {state['flip'].note}")
            except OSError as e:
                notes.append(f"child hwnd {hwnd}: CutFlip failed: {e}")
                return
            if a.p2 == "event":
                k32 = ctypes.WinDLL("kernel32")
                k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint]

                def run():
                    while not stop.is_set():
                        if k32.WaitForSingleObject(raw.event, 100) == 0:
                            draw()
                threading.Thread(target=run, name="p2-event", daemon=True).start()
        QTimer.singleShot(200, start_flip)
        if a.p2 == "poll":
            orig_tick = d.tick

            def tick():
                orig_tick()
                if state["flip"] is not None:
                    draw()
            d.timer.timeout.disconnect()
            d.timer.timeout.connect(tick)

    ov = None
    if a.overlay:
        class Overlay(QWidget):
            def __init__(self):
                super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                                 | Qt.WindowTransparentForInput)
                self.setAttribute(Qt.WA_TranslucentBackground)
                self.setAttribute(Qt.WA_ShowWithoutActivating)
                self.rects, self.rng, self.paints = [], random.Random(1), 0

            def step(self):
                self.rects = [QRect(self.rng.randint(300, 1250), self.rng.randint(80, 600), self.rng.randint(30, 90),
                                    self.rng.randint(30, 80)) for _ in range(20)]
                self.update()

            def paintEvent(self, e):
                p = QPainter(self)
                p.setPen(QPen(QColor(255, 60, 60), 2))
                for r in self.rects:
                    p.drawRect(r)
                p.end()
                self.paints += 1
        ov = Overlay()
        scr = QApplication.screens()[a.screen].geometry()
        ov.setGeometry(scr.x() + d.board.L.game.x(), scr.y(), C.GW, C.GH)
        ovt = QTimer()
        ovt.setTimerType(Qt.PreciseTimer)
        ovt.timeout.connect(ov.step)
        QTimer.singleShot(1500, lambda: (ov.show(), ovt.start(33)))

    orig_finish = d.finish

    def finish():
        stop.set()
        orig_finish()
        res = {"wall_s": time.perf_counter() - t0, "cycles": C.proc_cycles() - y0, "painted": painted, "shown": shown, "notes": notes, "overlay_paints": ov.paints if ov else 0,
               "board_hwnd": int(d.board.winId())}
        with open(a.log, "w", encoding="utf-8") as fh:
            json.dump(res, fh)
    d.finish = finish
    d.run()


if __name__ == "__main__":
    main()
