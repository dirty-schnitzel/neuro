"""PLAN-dashboard step 5, the card half: where the switches of the bot's boxes would sit - drawn on a grab of the real
dashboard (1920x1080), for the user's word before they are built.

    .venv\\Scripts\\python tools\\dash\\layout\\boxes_place.py GRAB.png OUT_DIR     -> place_A.png, place_B.png"""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import QImage, QPainter, QPainterPath, QPen  # noqa: E402

from neuro.dash import board as B  # noqa: E402
from neuro.dash import widgets as W  # noqa: E402
from neuro.dash.boxes import LAYERS, OPEN  # noqa: E402

UNITS = {"mobs": 62, "us": 46, "target": 68, "throw": 92, "goto": 78, "floor": 62}


def row(p, x, y, w, h=22):
    W.text(p, (x, y, 44, h), "Boxes", "ink", 12, True)
    x0, gap = x + 48, 5
    wide = (w - 48 - gap * (len(LAYERS) - 1)) / sum(UNITS.values())
    for name, label, colour in LAYERS:
        cw, on = UNITS[name] * wide, OPEN[name]
        p.setOpacity(1.0 if on else 0.45)
        r = QRectF(x0 + 0.5, y + 0.5, cw - 1, h - 1)
        path = QPainterPath()
        path.addRoundedRect(r, 3, 3)
        p.fillPath(path, W.C("panel" if on else "base"))
        p.setPen(QPen(W.C("slate" if on else "grey"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        s = QRectF(x0 + 7.5, y + h / 2 - 4.5, 9, 9)
        if on:
            p.fillRect(s, W.C(colour))
        p.setPen(QPen(W.C("ink"), 1))
        p.drawRect(s)
        W.text(p, (x0 + 21, y, cw - 22, h), label, "ink", 11, on)
        p.setOpacity(1.0)
        x0 += cw + gap


def main():
    B.app()
    out = Path(sys.argv[2])
    for tag, (x, y, w) in {"A": (862, 798, 554), "B": (28, 366, 498)}.items():
        img = QImage(sys.argv[1]).convertToFormat(QImage.Format_RGB32)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        row(p, x, y, w)
        p.end()
        img.save(str(out / f"place_{tag}.png"))
        img.copy(max(0, x - 60), y - 70, 760, 300).save(str(out / f"place_{tag}_near.png"))
        print(out / f"place_{tag}.png")


if __name__ == "__main__":
    main()
