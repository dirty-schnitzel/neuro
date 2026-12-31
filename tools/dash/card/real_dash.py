"""PLAN-dashboard card-first, the REAL card: the real dashboard (neuro.dash.app.Dashboard, card mode, unchanged) with its
picture widget replaced by the P2b path - a native child window in the hole drawing the owner's raw cut on the GPU
(real_common.CutFlipPar; the window's x parity from the block's header, the shader shifted by one column when odd),
woken by the owner's named event on its own thread. paths_dash.py's p2 event path, with the parity and an end file.

    python tools/dash/card/real_dash.py --screen 1 --log L.json --measure M.json --ready FILE --stop FILE [--seconds MAX]

--ready FILE: written once the child's swap chain is made. --stop FILE: the dashboard closes when it appears.
Output L.json: per picture (n, arrival, Present returned, x, y), the cycle samples (real_common.Sampler), notes; M.json:
app.py's own --measure (process_time CPU, the board's paint times).
"""
from __future__ import annotations

import argparse
import ctypes
import json
import threading
import time
from pathlib import Path

import paths_common as C  # noqa: E402
import real_common as R  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--screen", type=int, default=1)
    ap.add_argument("--seconds", type=float, default=900)
    ap.add_argument("--measure", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--ready", required=True)
    ap.add_argument("--stop", required=True)
    a = ap.parse_args()
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtWidgets import QWidget
    from neuro.dash import app as A

    ns = argparse.Namespace(mode="card", character=None, screen=a.screen, prefix=R.PREFIX, seconds=a.seconds, dump=None,
                            dump_ticks=None, measure=a.measure)
    d = A.Dashboard(ns, say=lambda m: print(m, flush=True))
    samp = R.Sampler().start()
    shown, notes, errors, stop = [], [], [], threading.Event()
    state = {"flip": None, "seq": 0}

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
    raw = R.RealBlock(create=False)

    def run(flip):
        k32 = ctypes.WinDLL("kernel32")
        k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        while not stop.is_set():
            if k32.WaitForSingleObject(raw.event, 100) != 0:
                continue
            try:
                r = raw.read(state["seq"])
                if r is None:
                    continue
                state["seq"] = r[0]
                flip.set_par(r[3] & 1)
                flip.show(raw.dst)
                shown.append((r[1], r[2], time.perf_counter(), r[3], r[4]))
            except Exception as e:                                   # noqa: BLE001
                errors.append((time.perf_counter(), f"{type(e).__name__}: {e}"))
                if len(errors) > 50:
                    return

    def start_flip():                                                # the swap chain made on the GUI thread
        hwnd = int(npic.winId())
        try:
            flip = R.CutFlipPar(hwnd, tear=True, par=0)
            notes.append(f"child hwnd {hwnd}: CutFlip tear={flip.tear} {flip.note}")
        except OSError as e:
            notes.append(f"child hwnd {hwnd}: CutFlip failed: {e}")
            return
        threading.Thread(target=run, args=(flip,), name="p2-event", daemon=True).start()
        Path(a.ready).write_text("ok", encoding="utf-8")
    QTimer.singleShot(200, start_flip)

    def check_stop():
        if Path(a.stop).exists():
            d.close()
    st = QTimer()
    st.timeout.connect(check_stop)
    st.start(250)

    orig_finish = d.finish

    def finish():
        stop.set()
        samp.close()
        orig_finish()
        res = {"shown": shown, "notes": notes, "errors": errors, "samples": samp.rows, "board_hwnd": int(d.board.winId()),
               "hole": [d.board.L.game.x(), d.board.L.game.y()]}
        with open(a.log, "w", encoding="utf-8") as fh:
            json.dump(res, fh)
    d.finish = finish
    d.run()


if __name__ == "__main__":
    main()
