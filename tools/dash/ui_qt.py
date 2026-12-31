"""Question 3b: the dashboard as a native PySide6 window (runs in the throwaway venv: PySide6 + numpy + psutil).

The same 120 game frames as ui_web.py (...\\ui\\frames), looped at 30 a second by a precise QTimer: each tick copies
the next frame into one numpy buffer (as a reader of shared memory would), wraps it in a QImage (Format_BGR888, no
copy) and repaints a 1366x768 widget at the window's top-right; the frame counter is drawn by QPainter on top. Ten
QLabels in the left column update at 10 a second. The window is placed on DISPLAY2 (-1920, 261), 1920x1032.
Achieved rate = paintEvents of the picture per second; paint ms = time inside paintEvent.

    uivenv\\Scripts\\python.exe tools\\dash\\ui_qt.py [--seconds 60]
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\ui")
W, H = 1366, 768


def load_frames():
    out = []
    for p in sorted((OUT / "frames").glob("*.png")):
        q = QImage(str(p)).convertToFormat(QImage.Format_BGR888)
        a = np.frombuffer(q.constBits(), np.uint8, q.sizeInBytes()).reshape(H, q.bytesPerLine())[:, :W * 3]
        out.append(np.ascontiguousarray(a.reshape(H, W, 3)))
    return out


class Pic(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.buf = np.zeros((H, W, 3), np.uint8)
        self.img = QImage(self.buf.data, W, H, W * 3, QImage.Format_BGR888)
        self.n = 0
        self.paints = []
        self.paint_ms = []
        self.setAttribute(Qt.WA_OpaquePaintEvent)

    def paintEvent(self, ev):
        t = time.perf_counter()
        p = QPainter(self)
        p.drawImage(0, 0, self.img)
        p.setPen(QColor(255, 255, 255))
        p.setFont(QFont("Consolas", 20))
        p.drawText(QRect(600, 10, 200, 40), 0, f"{self.n:06d}")
        p.end()
        self.paints.append(t)
        self.paint_ms.append((time.perf_counter() - t) * 1000)


def summary(xs):
    xs = np.asarray(xs, float)
    return {"n": int(len(xs)), "min": round(float(xs.min()), 3), "p50": round(float(np.median(xs)), 3),
            "p99": round(float(np.percentile(xs, 99)), 3), "max": round(float(xs.max()), 3),
            "mean": round(float(xs.mean()), 3)}


def main():
    seconds = float(sys.argv[sys.argv.index("--seconds") + 1]) if "--seconds" in sys.argv else 60
    app = QApplication(sys.argv)
    frames = load_frames()
    win = QWidget()
    win.setWindowTitle("dash qt test")
    win.setStyleSheet("background:#111;color:#ddd")
    win.setGeometry(-1920 + 8, 261 + 31, 1920 - 16, 1032 - 40)
    pic = Pic(win)
    pic.setGeometry(win.width() - W, 0, W, H)
    col = QWidget(win)
    col.setGeometry(0, 0, win.width() - W, 600)
    lay = QVBoxLayout(col)
    labels = [QLabel(col) for _ in range(10)]
    for lb in labels:
        lb.setFont(QFont("Consolas", 10))
        lay.addWidget(lb)
    win.show()
    tick_t = []

    def tick():
        np.copyto(pic.buf, frames[pic.n % len(frames)])
        pic.n += 1
        tick_t.append(time.perf_counter())
        pic.update()

    def text():
        t = time.time()
        for i, lb in enumerate(labels):
            lb.setText(f"widget {i}: {t * (i + 1) % 1000:9.3f}  seq {pic.n}")

    t1 = QTimer()
    t1.setTimerType(Qt.PreciseTimer)
    t1.timeout.connect(tick)
    t1.start(33)
    t2 = QTimer()
    t2.timeout.connect(text)
    t2.start(100)
    mon = subprocess.Popen([sys.executable, str(Path(__file__).with_name("ui_monitor.py")),
                            str(OUT / "qt_mon.json"), str(seconds), f"qt=@{os.getpid()}"])
    t0 = time.perf_counter()
    QTimer.singleShot(int(seconds * 1000), app.quit)
    app.exec()
    mon.wait(timeout=30)
    ps = np.array(pic.paints)
    ps = ps[ps > t0 + 5]
    per_s = [int(((ps >= t0 + s) & (ps < t0 + s + 1)).sum()) for s in range(5, int(seconds) - 1)]
    res = {"seconds": seconds, "ticks": len(tick_t), "paints": len(pic.paints),
           "paint_fps_per_s_after_5s": summary(per_s), "paint_ms": summary(pic.paint_ms),
           "tick_gap_ms": summary(np.diff(tick_t) * 1000),
           "frames_mb": round(sum(f.nbytes for f in frames) / 2**20, 1),
           "monitor": json.loads((OUT / "qt_mon.json").read_text(encoding="utf-8"))["summary"]}
    (OUT / "qt.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
