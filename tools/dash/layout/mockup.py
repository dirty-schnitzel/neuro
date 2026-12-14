"""The dashboard's first-version mock-up: the snapping board (proto_grid.Board) dressed in the game's own colours and
filled with ONE real tick of the live run utility_step2b1b_2 (tick 12545, t 427.58 s), rendered offscreen.

Inputs (F:\\dev\\maple-corpus\\work\\dashboard-plan\\mock\\): frame.png (the game picture), u.json (the brain's
decision log), tick.json (the whole tick record), status.json, log_tail.txt, u_series.json (300 ticks of G);
the palette ...\\look\\palette.json (every colour of theme.json is checked against it before drawing); the title's
fonts and 8-bit map art ...\\title\\ (tools\\dash\\title\\title_fonts.py / title_art.py draw them); the map's
footholds and the mobs' sprite boxes from assets\\mcw (client data).

The bot's drawings over the game picture (--no-boxes leaves them out): every mob of the tracker
(timings.track.mobs, map -> screen by facts.scene_cam) as its sprite frame's box (assets/mcw/mobs/<kind>/mob.json
lt / rb of the pose the fit record saw, mirrored when facing right); the target (u.json choices[0].target) in gold;
us (timings.track.us) in cyan with our facing; meowdb's throw band ahead of our feet (65..430 px, centre 28 px
above the feet, half height 12.25 + d / 4 px); the floor under us = the map's foothold chain under our feet
(assets/mcw/maps/10004040/map.json), clipped to the picture.

    uivenv\\Scripts\\python.exe tools\\dash\\layout\\mockup.py                 # the three standard renders
    uivenv\\Scripts\\python.exe tools\\dash\\layout\\mockup.py --size 1920x1080 [--taskbar 48] [--no-boxes]
        [--font PressStart2P] [--map-art F:\\...\\title\\maps\\hg1_footholds.txt] [--out OUT.png] [--screen N]
--screen N shows it on a real monitor (never used by the renders, which run with QT_QPA_PLATFORM=offscreen).
Outputs: F:\\dev\\maple-corpus\\work\\dashboard-plan\\mock\\mockup_1920x1080.png, mockup_1920x1080_noboxes.png,
mockup_1920x1032.png.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.append(str(ROOT / "tools" / "dash" / "title"))
if "--screen" not in sys.argv:
    os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PIL import Image  # noqa: E402
from PySide6.QtCore import QPointF, QRect, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (QBrush, QColor, QFont, QFontDatabase, QFontMetrics, QImage, QLinearGradient,  # noqa: E402
                           QPainter, QPainterPath, QPen, QPixmap, QPolygonF)
from PySide6.QtWidgets import QApplication, QPushButton, QWidget  # noqa: E402

import widgets as W  # noqa: E402

MOCK = Path(r"F:\dev\maple-corpus\work\dashboard-plan\mock")
TITLE = Path(r"F:\dev\maple-corpus\work\dashboard-plan\title")
PALETTE = Path(r"F:\dev\maple-corpus\work\dashboard-plan\look\palette.json")
MCW = ROOT / "assets" / "mcw"
EXP_PCT = 95.90  # NOT in the record: read by eye off the game's own HUD in frame.png ("EXP. 5,236 [95.90%]")
T = {}          # the theme (hex strings), filled in main()
D = {}          # the tick's data


# ------------------------------------------------------------------------------------------------ helpers
def C(name, alpha=255):
    c = QColor(T[name])
    c.setAlpha(alpha)
    return c


def F(px, bold=False, mono=False):
    f = QFont(T["mono"] if mono else T["font"])
    f.setPixelSize(px)
    f.setBold(bold)
    return f


def text(p, rect, s, color="ink", px=11, bold=False, mono=False, align=Qt.AlignLeft | Qt.AlignVCenter, alpha=255):
    p.setFont(F(px, bold, mono))
    p.setPen(C(color, alpha))
    p.drawText(QRectF(*rect) if not isinstance(rect, (QRect, QRectF)) else rect, align, s)


def outlined_text(p, x, y, s, color, px=11, bold=True):
    p.setFont(F(px, bold))
    path = QPainterPath()
    path.addText(QPointF(x, y), F(px, bold), s)
    p.setPen(QPen(C("black", 220), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawPath(path)
    p.setPen(Qt.NoPen)
    p.setBrush(C(color))
    p.drawPath(path)


def gauge(p, r, frac, kind):
    """A gauge the way the game draws it: a flat fill over the trough, then the cover (1 px white frame, a white
    highlight row at alpha 122 near the top, black shading rising to alpha 151 at the bottom)."""
    r = QRectF(r)
    p.fillRect(r, C("trough"))
    if frac is not None and frac > 0:
        fr = QRectF(r.x(), r.y(), r.width() * min(1.0, frac), r.height())
        if kind == "hp":
            p.fillRect(fr, C("hp"))
        else:
            g = QLinearGradient(r.left(), 0, r.right(), 0)
            g.setColorAt(0, C("mp_l" if kind == "mp" else "exp_l"))
            g.setColorAt(1, C("mp_r" if kind == "mp" else "exp_r"))
            p.fillRect(fr, QBrush(g))
    p.fillRect(QRectF(r.x() + 1, r.y() + 2, r.width() - 2, 1), C("white", 122))
    sh = QLinearGradient(0, r.y() + r.height() * 0.45, 0, r.bottom())
    sh.setColorAt(0, C("black", 0))
    sh.setColorAt(1, C("black", 151))
    p.fillRect(QRectF(r.x() + 1, r.y() + r.height() * 0.45, r.width() - 2, r.height() * 0.55), QBrush(sh))
    p.setPen(QPen(C("white"), 1))
    p.setBrush(Qt.NoBrush)
    p.drawRect(r.adjusted(0.5, 0.5, -0.5, -0.5))


def chip(p, x, y, s, bg, fg, px=10):
    p.setFont(F(px, True))
    w = QFontMetrics(F(px, True)).horizontalAdvance(s) + 10
    r = QRectF(x, y, w, 15)
    p.setPen(Qt.NoPen)
    p.setBrush(C(bg))
    p.drawRoundedRect(r, 3, 3)
    p.setPen(C(fg))
    p.drawText(r, Qt.AlignCenter, s)
    return w


def bracket(p, x, y, inner, px=11):
    """The game's gauge numbers: white digits in bracket-green brackets."""
    f = F(px)
    fm = QFontMetrics(f)
    for part, col in (("[", "green"), (inner, "white"), ("]", "green")):
        text(p, (x, y, fm.horizontalAdvance(part) + 2, 16), part, col, px)
        x += fm.horizontalAdvance(part) + 1
    return x


def fmt(v, nd=2):
    return "-" if v is None else f"{v:.{nd}f}"


# ------------------------------------------------------------------------------------------------ the buttons
STYLES = {  # face (one colour or two for a vertical gradient), top line, two bottom lines, text colour
    "blue": (["blue"], "blue_top", ["blue_b1", "blue_b2"], "white"),
    "black": (["plate"], "slate", ["dark", "dark"], "white"),
    "green": (["exp_l", "exp_r"], "exp_light", ["exp_r", "exp_r"], "ink"),
    "grey": (["chat"], "chat_light", ["chat_frame", "chat_frame"], "white"),
    "red": (["red"], "red_top", ["red_b1", "red_b2"], "white"),
    "slate": (["slate"], "strip_top", ["strip", "strip"], "white"),
    "key": (["base"], "white", ["grey", "grey"], "ink"),
}


class GameButton(QPushButton):
    def __init__(self, label, key, style, px=12):
        super().__init__(label)
        self.label, self.key, self.style, self.px = label, key, style, px
        self.setFocusPolicy(Qt.NoFocus)

    def paintEvent(self, e):
        face, top, bots, ink = STYLES[self.style]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, 3, 3)
        if len(face) == 2:
            g = QLinearGradient(0, 0, 0, self.height())
            g.setColorAt(0, C(face[0]))
            g.setColorAt(1, C(face[1]))
            p.fillPath(path, QBrush(g))
        else:
            p.fillPath(path, C(face[0]))
        p.setClipPath(path)
        p.fillRect(QRectF(1, 1, self.width() - 2, 1), C(top))
        p.fillRect(QRectF(1, self.height() - 3, self.width() - 2, 1), C(bots[0]))
        p.fillRect(QRectF(1, self.height() - 2, self.width() - 2, 1), C(bots[1]))
        p.setClipping(False)
        p.setPen(QPen(C(bots[1] if self.style != "key" else "grey"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        fb, fk = F(self.px, True), F(self.px - 2)
        wb = QFontMetrics(fb).horizontalAdvance(self.label)
        wk = QFontMetrics(fk).horizontalAdvance(self.key) + 5 if self.key else 0
        x = (self.width() - wb - wk) / 2
        p.setFont(fb)
        p.setPen(C(ink))
        p.drawText(QRectF(x, 0, wb + 2, self.height() - 1), Qt.AlignVCenter | Qt.AlignLeft, self.label)
        if self.key:
            p.setFont(fk)
            p.setPen(C(ink, 190))
            p.drawText(QRectF(x + wb + 5, 1, wk, self.height() - 1), Qt.AlignVCenter | Qt.AlignLeft, self.key)
        p.end()


class Controls(QWidget):
    ROWS = [[("Hunt", "F7", "blue", 3), ("Stop", "F8", "black", 3), ("Record", "F5", "green", 3),
             ("Rec stop", "F6", "grey", 3), ("Exit", "", "slate", 2)],
            [("Abort", "", "red", 4), ("Mark", "F9", "blue", 2), ("Mode: auto", "F10", "blue", 3),
             ("Layout", "", "key", 2)]]

    def __init__(self, theme):
        super().__init__()
        self.btn = {}
        for row in self.ROWS:
            for label, key, style, _ in row:
                b = GameButton(label, key, style, 12 if style in ("blue", "red", "black", "green") and
                               label not in ("Mark", "Mode: auto") else 11)
                b.setParent(self)
                self.btn[label] = b
        self.setMinimumSize(200, 60)

    def resizeEvent(self, e):
        m, gap = 6, 5
        h = (self.height() - 2 * m - gap) // 2
        for k, row in enumerate(self.ROWS):
            units = sum(r[3] for r in row)
            x = m
            avail = self.width() - 2 * m - gap * (len(row) - 1)
            for j, (label, _, _, u) in enumerate(row):
                w = avail * u // units if j < len(row) - 1 else self.width() - m - x
                self.btn[label].setGeometry(x, m + k * (h + gap), w, h)
                x += w + gap

    def feed(self, k):
        pass


# ------------------------------------------------------------------------------------------------ status
class Status(QWidget):
    def __init__(self, theme):
        super().__init__()
        self.setMinimumSize(200, 80)

    def paintEvent(self, e):
        s = D["status"]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        text(p, (10, 4, w - 110, 18), s["map"]["value"][1], "ink", 12, True)
        p.setPen(Qt.NoPen)
        p.setBrush(C("green"))
        p.drawEllipse(QRectF(w - 70, 9, 9, 9))
        text(p, (w - 57, 4, 52, 18), "bot ok", "ink", 11)
        x = 10
        text(p, (x, 22, 110, 18), s["character"]["value"], "ink", 12, True)
        x += QFontMetrics(F(12, True)).horizontalAdvance(s["character"]["value"]) + 10
        x += chip(p, x, 24, "HUNTING", "blue", "white") + 8
        text(p, (x, 22, 200, 18), "mode  local", "ink", 11)
        line = (f"run {s['run_time_s']['value']:.1f} s    tick {s['tick_ms']['value']} ms    "
                f"brain {s['brain_ms']['value']:.2f} ms    mobs tracked {s['mobs_tracked']['value']}")
        text(p, (10, 40, w - 20, 16), line, "ink", 11, mono=True)
        # the status row: gloss over slate, as the game's
        band = QRectF(0, self.height() - 40, w, 40)
        g = QLinearGradient(0, band.top(), 0, band.bottom())
        g.setColorAt(0, C("strip_top"))
        g.setColorAt(0.25, C("strip_mid"))
        g.setColorAt(1, C("strip"))
        p.fillRect(band, QBrush(g))
        y0 = band.top() + 4
        hp, mp = s["hp"]["value"], s["mp"]["value"]
        cw = (w - 30) / 3
        for i, (lab, (now, mx), kind) in enumerate([("HP", hp, "hp"), ("MP", mp, "mp")]):
            x = 10 + i * (cw + 5)
            text(p, (x, y0, 30, 16), lab, "white", 13, True)
            lw = QFontMetrics(F(13, True)).horizontalAdvance(lab)
            bracket(p, x + lw + 3, y0, f"{now}/{mx}")
            gauge(p, QRectF(x, y0 + 18, cw, 13), now / mx, kind)
        x = 10 + 2 * (cw + 5)
        text(p, (x, y0, 40, 16), "EXP.", "white", 13, True)
        text(p, (x + 38, y0, cw, 16), f"{s['exp_points']['value']:,}", "white", 11)
        xx = x + 40 + QFontMetrics(F(11)).horizontalAdvance(f"{s['exp_points']['value']:,}") + 3
        bracket(p, xx, y0, f"{EXP_PCT:.2f}%")
        gauge(p, QRectF(x, y0 + 18, cw, 13), EXP_PCT / 100, "exp")
        p.end()

    def feed(self, k):
        pass


# ------------------------------------------------------------------------------------------------ goals
class Goals(QWidget):
    def __init__(self, theme):
        super().__init__()
        self.setMinimumSize(200, 80)

    def paintEvent(self, e):
        u, series = D["u"], D["series"]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        cols = {"goal": (10, 92), "G": (104, 112), "V": (216, 40), "urge": (258, 40), "urgent": (312, 46),
                "spark": (362, w - 372)}
        p.fillRect(QRectF(0, 0, w, 20), C("panel"))
        for k, (x, cw) in cols.items():
            lab = {"spark": "G over the last 300 ticks", "urgent": "urgent"}.get(k, k)
            al = Qt.AlignRight | Qt.AlignVCenter if k in ("V", "urge") else Qt.AlignLeft | Qt.AlignVCenter
            text(p, (x, 0, cw, 20), lab, "ink", 11, True, align=al)
        gmax = max(r["G"]["combat"] for r in series if r["G"]["combat"] is not None)
        rows = list(u["goals"].items())
        rh = (self.height() - 22) / len(rows)
        for n, (name, g) in enumerate(rows):
            y = 21 + n * rh
            if n:
                p.fillRect(QRectF(6, y - 1, w - 12, 1), C("panel"))
            if name == u["fg"]:
                p.fillRect(QRectF(0, y + 2, 4, rh - 4), C("yellow"))
            text(p, (cols["goal"][0], y + 3, 92, 18), name, "ink", 12, True)
            bx = cols["G"][0]
            gauge(p, QRectF(bx, y + 7, 66, 11), None if g["G"] is None else g["G"] / gmax, "mp")
            text(p, (bx + 68, y + 3, 42, 18), fmt(g["G"]), "ink", 12, mono=True,
                 align=Qt.AlignRight | Qt.AlignVCenter)
            text(p, (cols["V"][0], y + 3, 40, 18), fmt(g["V"]), "ink", 12, mono=True,
                 align=Qt.AlignRight | Qt.AlignVCenter)
            text(p, (cols["urge"][0], y + 3, 40, 18), fmt(g["urge"]), "ink", 12, mono=True,
                 align=Qt.AlignRight | Qt.AlignVCenter)
            text(p, (cols["urgent"][0], y + 3, 46, 18), "yes" if g["urgent"] else "no",
                 "red" if g["urgent"] else "grey", 11, True)
            t = g["terms"]
            if name.startswith("potion"):
                second = (f"state {t['state']}  ·  share {t['share']:.2f} against line {t['line']:.2f}  ·  "
                          f"{t['left']} left  ·  best -")
            else:
                face = {1: "right", -1: "left"}.get(t["facing"], str(t["facing"]))
                second = (f"best: {g['best']}  ·  facing {face}  ·  box {t['box']}  ·  walk {t['walk']}  ·  "
                          f"dry {t['dry']}")
            text(p, (cols["goal"][0] + 2, y + 22, w - 20, 16), second, "slate", 11)
            # the sparkline
            sx, sw = cols["spark"]
            vals = [r["G"][name] for r in series]
            sr = QRectF(sx, y + 4, sw, 16)
            p.fillRect(sr, C("panel"))
            if all(v is None for v in vals):
                text(p, sr, "G is null on all 300 ticks", "grey", 10,
                     align=Qt.AlignCenter)
            else:
                pts = [QPointF(sx + i * sw / (len(vals) - 1), sr.bottom() - 1 - (v / gmax) * (sr.height() - 2))
                       for i, v in enumerate(vals) if v is not None]
                p.setPen(QPen(C("blue"), 1.3))
                p.drawPolyline(QPolygonF(pts))
                p.setPen(Qt.NoPen)
                p.setBrush(C("accent"))
                p.drawEllipse(pts[-1], 2.5, 2.5)
        p.end()

    def feed(self, k):
        pass


# ------------------------------------------------------------------------------------------------ combat
class Combat(QWidget):
    def __init__(self, theme):
        super().__init__()
        self.setMinimumSize(300, 120)

    def paintEvent(self, e):
        u = D["u"]
        ch = u["choices"][0]
        opts = ch["options"]
        best_v = max(opts, key=lambda o: o["V"])["name"]
        top_u = max(opts, key=lambda o: o["u"])["name"]
        drawn = ch["chosen"]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        pw = 300                                       # the "Combat now" panel
        tw = w - pw - 16
        played = " and ".join(("turn " + {1: "right", -1: "left"}[a["side"]] if a["act"] == "turn"
                               else f"{a['act']} {a['side']}") for a in u["acts"])
        head = (f"decision tick  ·  context {ch['context']}  ·  rho {u['rho']:.3f}  ·  played: turn right "
                f"(facing doubt)  ·  the drawn shot was not played")
        text(p, (10, 3, tw, 18), head, "ink", 12, True)
        cols = [("", 10, 6), ("option", 18, 190), ("target", 210, 56), ("gain", 270, 60), ("secs", 334, 60),
                ("V", 398, 60), ("habit", 462, 60), ("u", 526, 60), ("p", 594, 170), ("", 770, tw - 770)]
        y0 = 24
        p.fillRect(QRectF(6, y0, tw, 20), C("panel"))
        for lab, x, cw in cols:
            num = lab in ("gain", "secs", "V", "habit", "u")
            text(p, (x, y0, cw, 20), lab, "ink", 11, True,
                 align=(Qt.AlignRight if num else Qt.AlignLeft) | Qt.AlignVCenter)
        rh = min(26.0, (h - y0 - 22) / len(opts))
        pmax = max(o["p"] for o in opts)
        for n, o in enumerate(opts):
            y = y0 + 21 + n * rh
            if o["name"] == drawn:
                p.fillRect(QRectF(6, y, tw, rh - 1), C("panel"))
                p.fillRect(QRectF(6, y + 1, 4, rh - 3), C("yellow"))
            elif n:
                p.fillRect(QRectF(14, y - 1, tw - 8, 1), C("panel"))
            text(p, (18, y, 190, rh), o["name"], "ink", 12, o["name"] == drawn)
            text(p, (210, y, 56, rh), str(ch["target"]) if o["name"] == drawn else "-", "ink", 12, mono=True)
            for (lab, x, cw), key, nd in zip(cols[3:8], ("gain", "secs", "V", "habit", "u"), (2, 2, 2, 3, 2)):
                v = o[key]
                text(p, (x, y, cw, rh), f"{v:.{nd}f}", "red" if key == "u" and v < 0 else "ink", 12,
                     mono=True, align=Qt.AlignRight | Qt.AlignVCenter)
            gauge(p, QRectF(596, y + rh / 2 - 5, 110, 10), o["p"] / pmax, "exp")
            text(p, (708, y, 56, rh), f"{o['p']:.3f}", "ink", 12, mono=True, align=Qt.AlignRight | Qt.AlignVCenter)
            x = 774
            cy = y + (rh - 15) / 2
            if o["name"] == best_v:
                x += chip(p, x, cy, "best V", "blue", "white") + 5
            if o["name"] == top_u:
                x += chip(p, x, cy, "top u", "accent", "ink") + 5
            if o["name"] == drawn:
                x += chip(p, x, cy, "drawn", "yellow", "ink") + 5
        # the "Combat now" panel
        t = u["goals"]["combat"]["terms"]
        r = QRectF(w - pw - 4, 4, pw, h - 8)
        p.setPen(QPen(C("grey"), 1))
        p.setBrush(C("panel"))
        p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 3, 3)
        text(p, (r.x() + 10, r.y() + 4, pw - 20, 18), "Combat now", "ink", 12, True)
        rows = [("state", "deciding"), ("facing", {1: "right", -1: "left"}.get(t["facing"], "-")),
                ("turn mark", "none"), ("box [left, right]", str(t["box"])), ("free at", f"{t['free_at']:.3f} s"),
                ("walk / hold", f"{t['walk']} / {t['hold']}"), ("approach", "-" if t["approach"] is None
                                                                else str(t["approach"])),
                ("dry / no MP", f"{t['dry']} / {t['no_mp']}"), ("acts sent", played)]
        lh = min(19.0, (r.height() - 28) / len(rows))
        for i, (k, v) in enumerate(rows):
            yy = r.y() + 26 + i * lh
            text(p, (r.x() + 10, yy, 120, lh), k, "slate", 11)
            text(p, (r.x() + 130, yy, pw - 140, lh), v, "ink", 12, k == "state", mono=k not in ("state",))
        p.end()

    def feed(self, k):
        pass


# ------------------------------------------------------------------------------------------------ log, title
class Log(QWidget):
    def __init__(self, theme):
        super().__init__()
        self.setMinimumSize(200, 60)

    def paintEvent(self, e):
        p = QPainter(self)
        f = F(11)
        fm = QFontMetrics(f)
        tw = 58
        wrap = self.width() - tw - 16
        blocks = []
        for ln in D["log"]:
            m = re.match(r"\s*([\d.]+s)\s(.*)", ln)
            t, s = (m.group(1), m.group(2)) if m else ("", ln.strip())
            r = fm.boundingRect(QRect(0, 0, wrap, 10000), Qt.TextWordWrap, s)
            blocks.append((t, s, r.height()))
        y = self.height() - 6
        for t, s, bh in reversed(blocks):               # newest at the bottom
            y -= bh + 3
            if y < -bh:
                break
            text(p, (8, y, tw, fm.height()), t, "grey", 11, mono=True, align=Qt.AlignLeft | Qt.AlignTop)
            p.setFont(f)
            p.setPen(C("ink"))
            p.drawText(QRect(8 + tw, y, wrap, bh), Qt.TextWordWrap | Qt.AlignTop, s)
        p.end()

    def feed(self, k):
        pass


class Title(QWidget):
    def __init__(self, theme):
        super().__init__()
        self.pm = None
        self.setMinimumSize(200, 80)

    def paintEvent(self, e):
        if self.pm is None or self.pm.size() != self.size():
            self.pm = QPixmap.fromImage(pil_to_qimage(title_picture(self.width(), self.height())))
        p = QPainter(self)
        p.drawPixmap(0, 0, self.pm)
        p.end()

    def feed(self, k):
        pass


def pil_to_qimage(im):
    im = im.convert("RGBA")
    q = QImage(im.tobytes(), im.width, im.height, im.width * 4, QImage.Format_RGBA8888)
    return q.copy()


def title_picture(w, h):
    import title_art
    import title_fonts
    entry = next(e for e in title_fonts.FONTS if e[0] == D["font"])
    cols = {"ink": T["dark"], "blue": T["blue"], "orange": T["accent"], "base": T["base"], "light": T["panel"]}
    word, _ = title_fonts.title_image(entry, TITLE / "fonts", w - 30, cols, True, ("blue", "orange"))
    art_h = h - word.height - 18
    art = title_art.render_width(D["art"].read_text(encoding="utf-8"), w - 20, {"base": T["base"], "ink": T["slate"]},
                                 max_h=art_h, plat="ink", move="ink", shadow=None, bg="base")
    out = Image.new("RGBA", (w, h), T["base"])
    out.paste(word, ((w - word.width) // 2, 8), word)
    out.paste(art, ((w - art.width) // 2, 8 + word.height + 6 + max(0, (art_h - art.height) // 2)), art)
    return out


# ------------------------------------------------------------------------------------------------ the boxes
def overlay(img):
    """Draw the bot's boxes on the game picture (a QImage), from tick.json / u.json and client data only."""
    tick, u = D["tick"], D["u"]
    cx, cy = tick["facts"]["scene_cam"]
    fits = tick["facts"]["fit"]
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)

    def stroke(path_or_rect, color, width=1.5):
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(C("black", 210), width + 2, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
        p.drawRect(path_or_rect) if isinstance(path_or_rect, QRectF) else p.drawPolyline(path_or_rect)
        p.setPen(QPen(C(color), width, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
        p.drawRect(path_or_rect) if isinstance(path_or_rect, QRectF) else p.drawPolyline(path_or_rect)

    # the floor under us: the foothold chain under our feet (client data), clipped to the picture
    us = tick["timings"]["track"]["us"]
    ux, uy, facing = us[0], us[1], us[3]
    fhs = json.loads((MCW / "maps" / "10004040" / "map.json").read_text(encoding="utf-8"))["footholds"]
    fhs = {int(k): v for k, v in fhs.items()}

    def y_at(f, x):
        return f["y1"] + (f["y2"] - f["y1"]) * (x - f["x1"]) / (f["x2"] - f["x1"])

    under = [f for f in fhs.values() if f["x1"] != f["x2"] and min(f["x1"], f["x2"]) <= ux <= max(f["x1"], f["x2"])
             and abs(y_at(f, ux) - uy) <= 3]
    D["floor"] = None
    if under:
        chain = [under[0]]
        for key in ("prev", "next"):
            f = under[0]
            while f[key] and f[key] in fhs and fhs[f[key]]["x1"] != fhs[f[key]]["x2"] and len(chain) < 400:
                f = fhs[f[key]]
                chain.insert(0, f) if key == "prev" else chain.append(f)
        pts = [QPointF(chain[0]["x1"] - cx, chain[0]["y1"] - cy)] + [QPointF(f["x2"] - cx, f["y2"] - cy)
                                                                     for f in chain]
        D["floor"] = {"ids": [f["id"] for f in chain], "from_x": chain[0]["x1"], "to_x": chain[-1]["x2"]}
        stroke(QPolygonF(pts), "green", 2)
    # the throw band ahead of our feet (meowdb's shape)
    fx, fy = ux - cx, uy - cy
    s = 1 if facing >= 0 else -1

    def half(d):
        return 12.25 + d / 4

    band = QPolygonF([QPointF(fx + s * 65, fy - 28 - half(65)), QPointF(fx + s * 430, fy - 28 - half(430)),
                      QPointF(fx + s * 430, fy - 28 + half(430)), QPointF(fx + s * 65, fy - 28 + half(65))])
    p.setPen(Qt.NoPen)
    p.setBrush(C("blue", 60))
    p.drawPolygon(band)
    stroke(QPolygonF(list(band) + [band[0]]), "blue_top", 1)
    # the mobs
    tgt = u["choices"][0]["target"]
    for mid, kind, x, y, hw, state, _ in tick["timings"]["track"]["mobs"]:
        sx, sy = x - cx, y - cy
        fit = min(fits, key=lambda f: abs(f["feet"][0] - sx) + abs(f["feet"][1] - sy))
        book, n = fit["pose"].rsplit("_", 1)
        fr = json.loads((MCW / "mobs" / str(kind) / "mob.json").read_text(encoding="utf-8"))["frames"][book][int(n)]
        (l, t), (r, b) = fr["lt"], fr["rb"]
        if fit["facing"] == "right":
            l, r = -r, -l
        box = QRectF(sx + l, sy + t, r - l, b - t)
        stroke(box, "yellow" if mid == tgt else "white", 2 if mid == tgt else 1.5)
        lab = f"target {mid}" if mid == tgt else str(mid)
        outlined_text(p, box.x(), max(11, box.y() - 4), lab, "yellow" if mid == tgt else "white", 11)
    # us: a ring at the feet and an arrow for the facing
    p.setBrush(Qt.NoBrush)
    for col, wd in (("black", 4), ("cyan", 2)):
        p.setPen(QPen(C(col, 220 if col == "black" else 255), wd))
        p.drawEllipse(QPointF(fx, fy), 6, 3)
        p.drawLine(QPointF(fx, fy - 4), QPointF(fx, fy - 40))
        p.drawPolyline(QPolygonF([QPointF(fx, fy - 40), QPointF(fx + s * 14, fy - 40)]))
        p.drawPolyline(QPolygonF([QPointF(fx + s * 9, fy - 45), QPointF(fx + s * 14, fy - 40),
                                  QPointF(fx + s * 9, fy - 35)]))
    outlined_text(p, fx - 8, fy - 46, "us", "cyan", 11)
    p.end()
    return img


# ------------------------------------------------------------------------------------------------ the board
SPECS = {
    "title": ("Title", Title, (548, 240), True),
    "buttons": ("Controls", Controls, (548, 92), True),
    "status": ("Status", Status, (548, 118), True),
    "goals": ("Goals  (tier 1)", Goals, (548, 200), True),
    "log": ("Log", Log, (548, 412), True),
    "combat": ("Combat  (tier 2)  -  choices[0]", Combat, (1360, 306), True),
}


def mock_qss(t):
    return f"""
    * {{ font-family: "{t['font']}"; font-size: {t['font_px']}px; color: {t['ink']}; }}
    #board {{ background: {t['dark']}; }}
    #tile {{ background: {t['base']}; border: 1px solid {t['grey']}; border-radius: 4px; }}
    #tilestrip {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {t['strip_top']},
                  stop:0.35 {t['strip_mid']}, stop:1 {t['strip']});
                  border-top-left-radius: 3px; border-top-right-radius: 3px; }}
    #tilestrip QLabel {{ color: {t['white']}; font-weight: bold; font-size: 12px; background: transparent; }}
    #tilestrip QPushButton {{ background: transparent; color: {t['chat_light']}; border: none; font-size: 11px; }}
    #menu {{ background: {t['panel']}; border: 2px solid {t['accent']}; }}
    """


def arrange(b, L):
    g = 3
    gx = L.game.left()
    col = [("title", 240), ("buttons", 92), ("status", 118), ("goals", 200)]
    y = g
    for i, hh in col:
        b.tiles[i].setGeometry(g, y, gx - 2 * g, hh)
        y += hh + g
    b.tiles["log"].setGeometry(g, y, gx - 2 * g, L.h - g - y)
    b.tiles["combat"].setGeometry(gx + g, L.game.bottom() + 1 + g, L.game.width() - 2 * g,
                                  L.h - L.game.bottom() - 1 - 2 * g)
    for t in b.tiles.values():
        t.show()


def check_palette():
    pal = PALETTE.read_text(encoding="utf-8").lower()
    used = {k: v for k, v in T.items() if isinstance(v, str) and v.startswith("#")}
    missing = {k: v for k, v in used.items() if f'"{v.lower()}"' not in pal}
    if missing:
        raise SystemExit(f"theme colours not in palette.json: {missing}")
    return len(set(used.values()))


def render(size, taskbar, boxes, out, screen=None):
    import proto_grid as G
    G.STRIP_H = 21
    W.SPECS = SPECS
    W.qss = mock_qss
    w, h = size
    L = W.LGeom(w, h, taskbar)
    b = G.Board(L, "card", T, list(SPECS))
    arrange(b, L)
    frame = QImage(str(MOCK / "frame.png")).convertToFormat(QImage.Format_RGB32)
    b.pic.img = overlay(frame) if boxes else frame
    if screen is not None:
        b.move(QApplication.screens()[screen].geometry().topLeft())
        b.show()
        return b
    b.show()
    for _ in range(4):
        QApplication.processEvents()
    bad = [i for i, t in b.tiles.items() if not L.fits(t.geometry())]
    ov = [(a, c) for a in b.tiles for c in b.tiles if a < c and b.tiles[a].geometry().intersects(b.tiles[c].geometry())]
    b.grab().save(str(out))
    print(out, "tiles outside the L:", bad, "overlaps:", ov,
          {i: W.rect_list(t.geometry()) for i, t in b.tiles.items()})
    b.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size")
    ap.add_argument("--taskbar", type=int, default=0)
    ap.add_argument("--no-boxes", action="store_true")
    ap.add_argument("--font", default="PressStart2P")
    ap.add_argument("--map-art", type=Path, default=TITLE / "maps" / "hg1_footholds.txt")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--screen", type=int)
    a = ap.parse_args()
    app = QApplication(sys.argv)
    T.update(W.load_theme())
    for f in ("tahoma.ttf", "tahomabd.ttf", "consola.ttf", "consolab.ttf"):
        QFontDatabase.addApplicationFont(str(Path(r"C:\Windows\Fonts") / f))
    print("theme colours, all found in palette.json:", check_palette())
    D.update(u=json.loads((MOCK / "u.json").read_text(encoding="utf-8")),
             tick=json.loads((MOCK / "tick.json").read_text(encoding="utf-8")),
             status=json.loads((MOCK / "status.json").read_text(encoding="utf-8")),
             series=json.loads((MOCK / "u_series.json").read_text(encoding="utf-8")),
             log=[ln for ln in (MOCK / "log_tail.txt").read_text(encoding="utf-8").splitlines() if ln.strip()],
             font=a.font, art=a.map_art)
    if a.size or a.screen is not None:
        w, h = map(int, (a.size or "1920x1080").lower().split("x"))
        out = a.out or MOCK / f"mockup_{w}x{h - a.taskbar}{'_noboxes' if a.no_boxes else ''}.png"
        keep = render((w, h), a.taskbar, not a.no_boxes, out, a.screen)
        if a.screen is not None:
            app.exec()
            del keep
    else:
        render((1920, 1080), 0, True, MOCK / "mockup_1920x1080.png")
        render((1920, 1080), 0, False, MOCK / "mockup_1920x1080_noboxes.png")
        render((1920, 1080), 48, True, MOCK / "mockup_1920x1032.png")
    print("floor:", D.get("floor"))


if __name__ == "__main__":
    main()
