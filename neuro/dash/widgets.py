"""The first version's widgets (PLAN-dashboard.md D3), drawn as the approved mock-up draws them
(tools/dash/layout/mockup.py, mockup14_1920x1080.png): Title, Controls, Status, EXP, Tick, Combat, Keyboard, Keys, Log.

A widget reads only `View` (neuro/dash/view.py): its model is what it paints, nothing is formatted here. Every
colour is a theme name (assets/dash/theme.json, each an entry of the palette). `refresh(view, changed)` repaints a
widget only when what it shows changed. No popups of any kind: no QMenu, tooltip or combo box (D2).
"""
from pathlib import Path

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QWidget

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "dash"
T = {}                                   # the theme: name -> hex (board.load_theme fills it)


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


def gauge(p, r, frac, kind):
    """A gauge the way the game draws it: a flat fill over the trough, then the cover."""
    r = QRectF(r)
    p.fillRect(r, C("trough"))
    if frac is not None and frac > 0:
        fr = QRectF(r.x(), r.y(), r.width() * min(1.0, frac), r.height())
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


class Data(QWidget):
    """A data widget: paints its model, kept from the last refresh that changed it."""
    PARTS = ("snap",)

    def __init__(self, w, h):
        super().__init__()
        self.setMinimumSize(w, h)
        self.model = None
        self.paints = 0

    def make(self, view):
        raise NotImplementedError

    def refresh(self, view, changed) -> None:
        if self.model is None or changed & set(self.PARTS):
            m = self.make(view)
            if m != self.model:
                self.model = m
                self.update()

    def paintEvent(self, e):
        if self.model is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        self.draw(p, self.model)
        p.end()
        self.paints += 1


# ------------------------------------------------------------------------------------------------ the buttons
STYLES = {  # face, top line, two bottom lines, text colour (the status bar's big buttons)
    "blue": ("blue", "blue_top", ("blue_b1", "blue_b2"), "white"),
    "exp": ("exp_l", "exp_light", ("exp_r", "exp_r"), "ink"),
    "red": ("red", "red_top", ("red_b1", "red_b2"), "white"),
    "moss": ("moss", "green", ("moss_b1", "moss_b2"), "white"),        # Overlay: a darker green than Hunt's
    "orange": ("accent", "yellow", ("red_b1", "red_b2"), "ink"),    # Control; the Character button on a bad file
    "grey": ("chat", "chat_light", ("chat_frame", "chat_frame"), "white"),
}


class GameButton(QWidget):
    """A button drawn like the status bar's. `state`: "ready", "off" (not offered now), "down" (sent, waiting for
    the ack), "note" (a word in place of the label: "no answer", "starting"). Clicked on the release over it.
    `lit` (a switch that is on - Control while the user has the keys): drawn pressed in, its face as bright as when
    up, a ring of the top line's colour inside its edge. `key` "^": an arrow up in the key's place (a list opens there)."""
    clicked = Signal()

    def __init__(self, label, key, style, px=12):
        super().__init__()
        self.label, self.key, self.style, self.px = label, key, style, px
        self.state, self.note, self.lit = "ready", "", False
        self.setFocusPolicy(Qt.NoFocus)
        self._press = False

    def set(self, state=None, label=None, style=None, note=None, lit=None, key=None):
        new = (state or self.state, label or self.label, style or self.style, self.note if note is None else note,
               self.lit if lit is None else bool(lit), self.key if key is None else key)
        if new != (self.state, self.label, self.style, self.note, self.lit, self.key):
            self.state, self.label, self.style, self.note, self.lit, self.key = new
            self.update()

    def mousePressEvent(self, e):
        self._press = e.button() == Qt.LeftButton and self.state != "off"
        self.update()

    def mouseReleaseEvent(self, e):
        go = self._press and self.rect().contains(e.position().toPoint())
        self._press = False
        self.update()
        if go:
            self.clicked.emit()

    def paintEvent(self, e):
        face, top, bots, ink = STYLES[self.style]
        down = self._press or self.state == "down" or self.lit
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.state == "off":
            p.setOpacity(0.35)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, 3, 3)
        p.fillPath(path, C(face if self.lit else bots[0] if down else face))
        p.setClipPath(path)
        if self.lit:                                    # on: pressed in, ringed inside by the top line's colour
            p.setPen(QPen(C(top), 2))
            p.drawRoundedRect(r.adjusted(2, 2, -2, -2), 2, 2)
        if not down:
            p.fillRect(QRectF(1, 1, self.width() - 2, 1), C(top))
            p.fillRect(QRectF(1, self.height() - 3, self.width() - 2, 1), C(bots[0]))
        p.fillRect(QRectF(1, self.height() - 2, self.width() - 2, 1), C(bots[1]))
        p.setClipping(False)
        p.setPen(QPen(C(bots[1]), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        label, key = (self.note, "") if self.state == "note" else (self.label, self.key)
        px = self.px
        while px > 8 and QFontMetrics(F(px, True)).horizontalAdvance(label) > self.width() - 6:
            px -= 1                                     # (a note is longer than a narrow button's label)
        fb, fk = F(px, True), F(self.px - 2)
        wb = QFontMetrics(fb).horizontalAdvance(label)
        wk = 13 if key == "^" else QFontMetrics(fk).horizontalAdvance(key) + 5 if key else 0
        x, dy = (self.width() - wb - wk) / 2, 1 if down else 0
        p.setFont(fb)
        p.setPen(C(ink))
        p.drawText(QRectF(x, dy, wb + 2, self.height() - 1), Qt.AlignVCenter | Qt.AlignLeft, label)
        if key == "^":
            ax, ay = x + wb + 6, self.height() / 2 + dy
            arrow = QPainterPath(QPointF(ax, ay + 2))
            arrow.lineTo(ax + 7, ay + 2)
            arrow.lineTo(ax + 3.5, ay - 3)
            p.fillPath(arrow, C(ink, 220))
        elif key:
            p.setFont(fk)
            p.setPen(C(ink, 190))
            p.drawText(QRectF(x + wb + 5, 1 + dy, wk, self.height() - 1), Qt.AlignVCenter | Qt.AlignLeft, key)
        p.end()


class Controls(QWidget):
    """Two rows of buttons (D3). The app (neuro/dash/app.py) connects them and sets their states."""
    ROWS = [[("hunt", "Hunt", "F7", "exp", 70), ("stop", "Stop", "F8", "blue", 70), ("record", "Record", "F5", "blue", 82),
             ("rec_stop", "Rec stop", "F6", "blue", 92), ("overlay", "Overlay", "^", "moss", 88), ("mark", "Mark", "F9", "blue", 71)],
            [("flag", "Flag", "", "blue", 44), ("mode", "Mode: auto", "F10", "blue", 124),
             ("character", "Character", "", "blue", 74), ("pc_view", "PC View", "", "blue", 59),
             ("control", "Control", "", "orange", 102), ("exit", "Exit", "", "red", 70)]]
    # (Control in Abort's place, the user 2026-12-20: no Abort; row 2's widths keep it there with PC View beside it.
    #  Overlay between Rec stop and Mark, the user 2026-12-25: `Overlay`, the list it opens)

    def __init__(self):
        super().__init__()
        self.btn = {}
        for row in self.ROWS:
            for name, label, key, style, _ in row:
                b = GameButton(label, key, style, 12)
                b.setParent(self)
                self.btn[name] = b
        self.setMinimumSize(200, 60)

    def resizeEvent(self, e):
        m, gap = 6, 5
        h = (self.height() - 2 * m - gap) // 2
        for k, row in enumerate(self.ROWS):
            units = sum(r[4] for r in row)
            x = m
            avail = self.width() - 2 * m - gap * (len(row) - 1)
            for j, (name, _, _, _, u) in enumerate(row):
                w = avail * u // units if j < len(row) - 1 else self.width() - m - x
                self.btn[name].setGeometry(x, m + k * (h + gap), w, h)
                x += w + gap

    def refresh(self, view, changed):
        pass


class LayerSwitch(QWidget):
    """One layer of the bot's boxes in Overlay's list: its colour, filled while the layer is on, and its name. Clicked on
    the release over it."""
    clicked = Signal()

    def __init__(self, label, colour):
        super().__init__()
        self.label, self.colour, self.on, self._press = label, colour, False, False
        self.setFocusPolicy(Qt.NoFocus)

    def set(self, on: bool) -> None:
        if on != self.on:
            self.on = on
            self.update()

    def mousePressEvent(self, e):
        self._press = e.button() == Qt.LeftButton
        self.update()

    def mouseReleaseEvent(self, e):
        go = self._press and self.rect().contains(e.position().toPoint())
        self._press = False
        self.update()
        if go:
            self.clicked.emit()

    def paintEvent(self, e):
        w, h = self.width(), self.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.on or self._press:
            path = QPainterPath()
            path.addRoundedRect(QRectF(0, 0, w, h), 3, 3)
            p.fillPath(path, C("trough" if self._press else "panel"))
        s = QRectF(8.5, h / 2 - 5.5, 11, 11)
        if self.on:
            p.fillRect(s, C(self.colour))
        p.setPen(QPen(C("ink" if self.on else "grey"), 1))
        p.drawRect(s)
        text(p, (27, 0, w - 28, h), self.label, "ink" if self.on else "slate", 12, self.on)
        p.end()


class Overlay(QWidget):
    """The list the Overlay button opens, upwards: a switch a layer of the bot's boxes (boxes.LAYERS). A child of the board
    like every widget - no popup window (D2) -, hidden while closed; the app (app.py) opens, closes and sets it."""
    ROW, EDGE, WIDE = 24, 6, 124

    def __init__(self, layers):
        super().__init__()
        self.switch = {}
        for k, (name, label, colour) in enumerate(layers):
            s = self.switch[name] = LayerSwitch(label, colour)
            s.setParent(self)
            s.setGeometry(self.EDGE, self.EDGE + k * self.ROW, self.WIDE - 2 * self.EDGE, self.ROW - 2)
        self.setFixedSize(self.WIDE, 2 * self.EDGE + len(layers) * self.ROW - 2)

    def mousePressEvent(self, e):
        pass                                            # (taken here: a press on the list's edge is none on the board)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 4, 4)
        p.fillPath(path, C("base"))
        p.setPen(QPen(C("moss_b1"), 2))
        p.drawPath(path)
        p.end()


# ------------------------------------------------------------------------------------------------ status, EXP
class Status(Data):
    PARTS = ("snap", "bot", "about", "hole")

    def __init__(self):
        super().__init__(200, 40)

    def make(self, view):
        return view.status()

    def draw(self, p, s):
        w = self.width()
        text(p, (10, 4, w - 140, 18), s["map"], "ink", 12, True)
        p.setPen(Qt.NoPen)
        p.setBrush(C(s["pulse_colour"]))
        tw = QFontMetrics(F(11)).horizontalAdvance(s["pulse"])
        p.drawEllipse(QRectF(w - tw - 22, 9, 9, 9))
        text(p, (w - tw - 9, 4, tw + 4, 18), s["pulse"], "red" if s["pulse_colour"] == "red" else "ink", 11)
        x = 10
        text(p, (x, 22, 160, 18), s["character"], "ink", 12, True)
        x += QFontMetrics(F(12, True)).horizontalAdvance(s["character"]) + 10
        x += chip(p, x, 24, s["phase"].upper(), "blue" if s["phase"] != "no bot" else "chat", "white") + 8
        text(p, (x, 22, 200, 18), f"mode  {s['mode']}", "ink", 11)
        if s.get("hole"):                                       # card mode: the picture's own words (D6)
            text(p, (10, 40, w - 20, 16), s["hole"], "red", 11, True)
            return
        line = f"{s['run']}    {s['tick']}    {s['brain']}    {s['mobs']}"
        if s.get("late"):                                       # a card hunt's L (step 10)
            line += f"    {s['late']}"
        text(p, (10, 40, w - 20, 16), line, "ink", 11, mono=True)


class Exp(Data):
    """The session's EXP and its two rates (runtime/exp_meter.py, through the snapshot)."""

    def __init__(self):
        super().__init__(200, 40)

    def make(self, view):
        return view.exp()

    def draw(self, p, x):
        if x.get("note"):                               # no brain runs (a card program): its words, no numbers
            text(p, (10, 5, self.width() - 20, 15), "EXP", "slate", 11)
            text(p, (10, 20, self.width() - 20, 26), x["note"], "slate", 14)
            return
        cw = (self.width() - 20) / 3
        for i, (lab, v) in enumerate([("EXP an hour", x["hour"]), ("last 5 minutes", x["last5"]),
                                      ("total EXP", x["total"])]):
            text(p, (10 + i * cw, 5, cw, 15), lab, "slate", 11)
            text(p, (10 + i * cw, 20, cw, 26), v, "ink", 20, True)


# ------------------------------------------------------------------------------------------------ tick
class Tick(Data):
    """This tick's parts against the period, and the last 300 ticks' work with the late ones marked."""

    def __init__(self):
        super().__init__(200, 110)

    def make(self, view):
        return view.tick()

    def draw(self, p, m):
        w, h = self.width(), self.height()
        text(p, (10, 4, w - 20, 18), "Tick", "ink", 12, True)
        text(p, (10, 4, w - 20, 18), m["work"], "ink", 11, mono=True, align=Qt.AlignRight | Qt.AlignVCenter)
        bar = QRectF(10, 25, w - 20, 14)
        p.fillRect(bar, C("trough"))
        x = bar.x()
        for _, v, col in m["groups"]:
            p.fillRect(QRectF(x, bar.y(), v / 33.333 * bar.width(), bar.height()), C(col))
            x += v / 33.333 * bar.width()
        nc = 3 if w > 400 else 2
        cw = (w - 20) / nc
        for i, (lab, v, col) in enumerate(m["groups"]):
            lx, ly = 10 + (i % nc) * cw, 44 + (i // nc) * 16
            p.fillRect(QRectF(lx, ly + 4, 8, 8), C(col))
            text(p, (lx + 13, ly, cw, 16), lab, "ink", 11)
            text(p, (lx, ly, cw - (24 if nc == 3 else 10), 16), f"{v:.1f}", "ink", 11, mono=True,
                 align=Qt.AlignRight | Qt.AlignVCenter)
        top_y = 50 + 16 * -(-len(m["groups"]) // nc)
        sr = QRectF(10, top_y, w - 20, h - top_y - 26)
        p.fillRect(sr, C("panel"))
        top, hist = 60.0, m["history"]
        bw = sr.width() / 300
        x0 = sr.right() - len(hist) * bw
        for i, (gap, per, br) in enumerate(hist):
            late = gap is not None and gap > 40
            v = min(top, (gap or 0) if late else (per or 0) + (br or 0))
            p.fillRect(QRectF(x0 + i * bw, sr.bottom() - v / top * sr.height(), bw, v / top * sr.height()),
                       C("red" if late else "blue_top"))
        p.fillRect(QRectF(sr.x(), sr.bottom() - 33.333 / top * sr.height(), sr.width(), 1), C("slate"))
        text(p, (10, h - 23, w - 50, 18), m["line"], "ink", 11)


# ------------------------------------------------------------------------------------------------ combat
class Combat(Data):
    def __init__(self):
        super().__init__(300, 120)

    def make(self, view):
        return view.combat()

    def draw(self, p, m):
        w, h = self.width(), self.height()
        pw = 204                                        # the "Combat now" panel
        tw = w - pw - 16
        text(p, (10, 3, tw, 18), "  ·  ".join(m["head"]), "ink", 12, True)
        cols = [("option", 18, 152), ("target", 172, 40), ("gain", 204, 44), ("secs", 250, 44),
                ("V", 296, 48), ("habit", 346, 48), ("u", 396, 48), ("p", 456, 138)]
        y0 = 24
        p.fillRect(QRectF(6, y0, tw, 20), C("panel"))
        for lab, x, cw in cols:
            num = lab in ("gain", "secs", "V", "habit", "u")
            text(p, (x, y0, cw, 20), lab, "ink", 11, True,
                 align=(Qt.AlignRight if num else Qt.AlignLeft) | Qt.AlignVCenter)
        if m["if_now"]:
            text(p, (396, y0, tw - 396, 20), "u, p: if it chose now", "slate", 10, align=Qt.AlignRight | Qt.AlignVCenter)
        rows = m["rows"]
        rh = min(26.0, (h - y0 - 22 - 24) / max(1, len(rows)))
        pmax = max([r["p_value"] for r in rows] + [1e-9])
        drawn_now = m["drawn"] is not None and m["drawn"]["now"]
        for n, r in enumerate(rows):
            y = y0 + 21 + n * rh
            is_drawn = "drawn" in r["marks"]
            if is_drawn:
                p.fillRect(QRectF(6, y, tw, rh - 1), C("panel"))
                p.fillRect(QRectF(6, y + 1, 4, rh - 3), C("yellow" if drawn_now else "trough"))
            elif n:
                p.fillRect(QRectF(14, y - 1, tw - 8, 1), C("panel"))
            ink = "ink" if (drawn_now or not is_drawn) else "chat"
            text(p, (18, y, 152, rh), r["name"], ink, 12, is_drawn)
            text(p, (172, y, 34, rh), r["target"], ink, 12, mono=True)
            for (lab, x, cw), key, in zip(cols[2:7], ("gain", "secs", "V", "habit", "u")):
                mark = "blue" if key == "V" and "best V" in r["marks"] else \
                    "accent" if key == "u" and "top u" in r["marks"] else None
                if mark:
                    p.setPen(Qt.NoPen)
                    p.setBrush(C(mark))
                    p.drawRoundedRect(QRectF(x + 4, y + (rh - 18) / 2, cw, 18), 3, 3)
                neg = key == "u" and r["u_value"] is not None and r["u_value"] < 0
                text(p, (x, y, cw, rh), r[key], "white" if mark == "blue" else "ink" if mark else "red" if neg else ink,
                     12, bool(mark), mono=True, align=Qt.AlignRight | Qt.AlignVCenter)
            gauge(p, QRectF(456, y + rh / 2 - 5, 88, 10), r["p_value"] / pmax, "exp")
            text(p, (546, y, 44, rh), r["p"], ink, 12, mono=True, align=Qt.AlignRight | Qt.AlignVCenter)
        x, y = 18, h - 25                               # the colours' key, the drawn row's age, the last shot
        for col, lab in (("blue", "best V"), ("accent", "top u"), ("yellow", "drawn")):
            p.fillRect(QRectF(x, y + 5, 4 if col == "yellow" else 10, 10), C(col))
            text(p, (x + (9 if col == "yellow" else 15), y, 60, 20), lab, "slate", 11)
            x += 66
        d = m["drawn"]
        if d is not None and not d["now"] and d["age"] is not None:
            text(p, (x, y, 150, 20), f"drawn {d['age']:.1f} s ago (greyed)", "slate", 11)
        text(p, (x + 150, y, tw - x - 150, 20), m["last_shot"], "ink", 11, align=Qt.AlignRight | Qt.AlignVCenter)
        r = QRectF(w - pw - 4, 4, pw, h - 8)
        p.setPen(Qt.NoPen)
        p.setBrush(C("panel"))
        p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 3, 3)
        text(p, (r.x() + 10, r.y() + 4, pw - 20, 18), "Now", "ink", 12, True)
        lh = min(19.0, (r.height() - 28) / max(1, len(m["now"])))
        for i, (k, v) in enumerate(m["now"]):
            yy = r.y() + 26 + i * lh
            text(p, (r.x() + 10, yy, 120, lh), k, "slate", 11)
            text(p, (r.x() + 94, yy, pw - 96, lh), v, "ink", 12, k == "state", mono=k != "state")


# ------------------------------------------------------------------------------------------------ keyboard, keys
KEYBOARD = [  # rows of (cap, the Motor's key name, x, width) in key units; x None = right after the key before
    [("Esc", "esc", 0, 1)] + [(f"F{i + 1}", f"f{i + 1}", 2 + i + (i // 4) * 0.5, 1) for i in range(12)]
    + [("Prt", "prtsc", 15.25, 1), ("Scr", "scroll", None, 1), ("Pau", "pause", None, 1)],
    [(c, c, None if i else 0, 1) for i, c in enumerate("`1234567890-=")] + [("Back", "backspace", None, 2),
     ("Ins", "insert", 15.25, 1), ("Hm", "home", None, 1), ("PUp", "pageup", None, 1)],
    [("Tab", "tab", 0, 1.5)] + [(c.upper(), c, None, 1) for c in "qwertyuiop[]"] + [("\\", "\\", None, 1.5),
     ("Del", "delete", 15.25, 1), ("End", "end", None, 1), ("PDn", "pagedown", None, 1)],
    [("Caps", "capslock", 0, 1.75)] + [(c.upper(), c, None, 1) for c in "asdfghjkl;'"] + [("Enter", "enter", None, 2.25)],
    [("Shift", "shift", 0, 2.25)] + [(c.upper(), c, None, 1) for c in "zxcvbnm,./"] + [("Shift", "rshift", None, 2.75),
     ("↑", "up", 16.25, 1)],
    [("Ctrl", "ctrl", 0, 1.25), ("Win", "lwin", None, 1.25), ("Alt", "alt", None, 1.25), ("Space", "space", None, 6.25),
     ("Alt", "ralt", None, 1.25), ("Win", "rwin", None, 1.25), ("Menu", "menu", None, 1.25), ("Ctrl", "rctrl", None, 1.25),
     ("←", "left", 15.25, 1), ("↓", "down", None, 1), ("→", "right", None, 1)],
]
CAPS = {name: cap for row in KEYBOARD for cap, name, _, _ in row}


def key_cap(p, r, cap, lit, px=10):
    """A key as the game's quickslot key: the flat face, a white top line, the grey rim; lit = the accent orange."""
    path = QPainterPath()
    path.addRoundedRect(r, 3, 3)
    p.fillPath(path, C("accent" if lit else "base"))
    if not lit:
        p.fillRect(QRectF(r.x() + 2, r.y() + 1, r.width() - 4, 1), C("white"))
    p.setPen(QPen(C("ink" if lit else "grey"), 1))
    p.setBrush(Qt.NoBrush)
    p.drawPath(path)
    text(p, r, cap, "ink", px, lit, align=Qt.AlignCenter)


class Keyboard(Data):
    """Every key of a plain board (no number pad); the keys the bot holds are lit (the Motor's sends), a tap shorter
    than a repaint for one repaint."""

    def __init__(self):
        super().__init__(380, 130)

    def make(self, view):
        return view.keys()["lit"]

    def draw(self, p, lit):
        lit = set(lit)
        p.fillRect(self.rect(), C("panel"))
        u = (self.width() - 12) / 18.25
        rh = (self.height() - 12 - 5) / 6
        for n, row in enumerate(KEYBOARD):
            x, y = 0.0, 6 + n * rh + (5 if n else 0)
            for cap, name, at, w in row:
                x = x if at is None else at
                key_cap(p, QRectF(6 + x * u + 0.5, y + 0.5, w * u - 3, rh - 3), cap, name in lit,
                        12 if len(cap) == 1 else 10)
                x += w


class KeyLog(Data):
    """The presses one above the other, newest at the bottom: the key, how long it was held ("down" while it is)."""

    def __init__(self):
        super().__init__(100, 80)

    def make(self, view):
        return view.keys()["rows"]

    def draw(self, p, rows):
        w, h, rh = self.width(), self.height(), 17
        rows = rows[-((h - 8) // rh):]
        y = h - 4 - len(rows) * rh
        for name, held in rows:
            cap = CAPS.get(name, name)
            kw = max(18, QFontMetrics(F(10)).horizontalAdvance(cap) + 10)
            key_cap(p, QRectF(6.5, y + 1.5, kw, rh - 3), cap, held == "down", 10)
            text(p, (w - 66, y, 60, rh), held, "ink", 10, held == "down", mono=held != "down",
                 align=Qt.AlignRight | Qt.AlignVCenter)
            y += rh


# ------------------------------------------------------------------------------------------------ log, title
class Log(QWidget):
    """The ring's lines, the bot's own and the brain's events: time in grey, wrapped, newest at the bottom, 5,000 kept;
    the wheel scrolls back."""

    def __init__(self):
        super().__init__()
        self.setMinimumSize(200, 60)
        self.lines, self.back, self.paints = [], 0, 0
        self._wrap = {}                                  # (number, width) -> height

    def refresh(self, view, changed):
        if "lines" in changed or not self.lines and view.lines:
            self.lines = view.log()
            self.update()

    def wheelEvent(self, e):
        step = -1 if e.angleDelta().y() < 0 else 1
        self.back = max(0, min(len(self.lines) - 1, self.back + 3 * step))
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        f = F(11)
        fm = QFontMetrics(f)
        tw = 58
        wrap = self.width() - tw - 16
        y = self.height() - 6
        end = len(self.lines) - self.back
        for k, t, s in reversed(self.lines[:end]):          # newest at the bottom, whole entries only
            bh = self._wrap.get((k, wrap))
            if bh is None:
                bh = self._wrap[(k, wrap)] = fm.boundingRect(QRect(0, 0, wrap, 10000), Qt.TextWordWrap, s).height()
            y -= bh + 3
            if y < 0:
                break
            text(p, (8, y, tw, fm.height()), t, "grey", 11, mono=True, align=Qt.AlignLeft | Qt.AlignTop)
            p.setFont(f)
            p.setPen(C("ink"))
            p.drawText(QRect(8 + tw, y, wrap, bh), Qt.TextWordWrap | Qt.AlignTop, s)
        if len(self._wrap) > 20000:
            self._wrap.clear()
        p.end()
        self.paints += 1


class Title(QWidget):
    """The picture made once (tools/dash/make_assets.py -> assets/dash/title.png)."""

    def __init__(self):
        super().__init__()
        self.pm = QPixmap(str(ASSETS / "title.png"))
        self.setMinimumSize(200, 80)

    def refresh(self, view, changed):
        pass

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), C("base"))
        p.drawPixmap(0, 0, self.pm)
        p.end()

