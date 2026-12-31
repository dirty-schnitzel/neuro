"""THE MENU DRAWN (menu.py has what it says): a plate over the picture, in the dashboard's colours and buttons (assets/dash/theme.json; its look was approved with PLAN-dashboard's mock-up).

    b = Board()
    b.image(menu) -> QImage         W x H, to be put at (X, Y) of the picture; drawn anew only when something of it changed
    b.hit(menu, x, y)               what lies there, for menu.do, or None

It leaves the picture's left column free: the word SIMULATION, who plays, and every change that is not the game's stay readable beside it, and the status line under it."""
import functools
import json
from pathlib import Path

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QFontDatabase, QFontMetrics, QImage, QLinearGradient, QPainter, QPainterPath, QPen

from .. import maps as M
from ..settings import ASSETS
from ..world import map_of
from .menu import PAGES, ROOM, Menu, Row
from .setup import Choice, Number, Switch

DASH = ASSETS.parent / "dash"
X, Y, W, H = 346, 8, 1012, 684
TOP, ROW = 44, 26                       # the first row's place, a row's height
NAV = QRect(10, TOP, 140, 0)
ROWS = QRect(162, TOP, 540, ROW * ROOM)
SIDE = QRect(714, TOP, 288, ROW * ROOM)
VALUE, CHIP = 366, 572                  # where a value begins, and where what it really is
FOOT = TOP + ROW * ROOM + 8
STYLES = {"blue": ("blue", "blue_top", "blue_b1", "blue_b2", "white"), "on": ("exp_l", "exp_light", "exp_r", "exp_r", "ink"), "red": ("red", "red_top", "red_b1", "red_b2", "white"),
          "grey": ("chat", "chat_light", "chat_frame", "chat_frame", "white")}
L, R, C = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, Qt.AlignmentFlag.AlignCenter


@functools.lru_cache(1)
def theme() -> dict:
    d = json.loads((DASH / "theme.json").read_text(encoding="utf-8"))
    for f in ("tahoma.ttf", "tahomabd.ttf"):                                    # (Qt's off-screen platform knows no font)
        QFontDatabase.addApplicationFont(str(Path(r"C:\Windows\Fonts") / f))
    QFontDatabase.addApplicationFont(str(DASH / "fonts" / "PressStart2P" / "PressStart2P-Regular.ttf"))
    return {k: v[0] if isinstance(v, list) else v for k, v in d.items() if not k.startswith("_")}


@functools.lru_cache(None)
def colour(name: str, alpha: int = 255) -> QColor:
    c = QColor(theme()[name])
    c.setAlpha(alpha)
    return c


@functools.lru_cache(None)
def font(px: int = 12, bold: bool = False, family: str = "") -> QFont:
    f = QFont(family or theme()["font"])
    f.setPixelSize(px)
    f.setBold(bold)
    return f


@functools.lru_cache(None)
def metrics(px: int, bold: bool) -> QFontMetrics:
    return QFontMetrics(font(px, bold))


@functools.lru_cache(256)
def _pic(file: str) -> QImage:
    return QImage(file)


@functools.lru_cache(16)
def _figure(ids: tuple) -> QImage | None:
    """The character standing, twice his size."""
    from ..draw.figure import Figure
    from ..draw.paint import _image
    f = Figure(list(ids)).frame("stand1", "0").px
    from ..draw.art import pre
    q = _image(pre(f)).copy()
    return q.scaled(q.width() * 2, q.height() * 2)


class Board:
    def __init__(self):
        self.img = QImage(W, H, QImage.Format.Format_ARGB32_Premultiplied)
        self.hits: list = []                                    # [(QRect, what, i)], the last laid on top
        self.hover = None
        self._of = None
        self._chart: tuple = (None, None)

    def image(self, m: Menu) -> QImage:
        key = id(m), m.n, self.hover
        if key != self._of:
            self._of = key
            self._draw(m)
        return self.img

    def hit(self, m: Menu, x: int, y: int):
        self.image(m)
        return next(((what, i) for r, what, i in reversed(self.hits) if r.contains(x, y)), None)

    def move(self, m: Menu, x: int, y: int) -> None:
        self.hover = self.hit(m, x, y)

    # ---- the pieces -----------------------------------------------------------------------------------------------------
    def text(self, r: QRect, s: str, ink: str = "ink", px: int = 12, bold: bool = False, at=L, alpha: int = 255) -> None:
        p = self.p
        p.setFont(font(px, bold))
        p.setPen(colour(ink, alpha))
        fm = metrics(px, bold)
        p.drawText(r, at, s if fm.horizontalAdvance(s) <= r.width() else fm.elidedText(s, Qt.TextElideMode.ElideRight, r.width()))

    def lines(self, x: int, y: int, w: int, s: str, ink: str = "ink", px: int = 12, bold: bool = False, last: int = 10 ** 6) -> int:
        """Wrapped; -> where the next one goes."""
        fm, line, h = metrics(px, bold), "", px + 4
        out = []
        for word in s.split(" "):
            t = f"{line} {word}" if line else word
            while fm.horizontalAdvance(t) > w and not line:     # (one long word)
                k = next(k for k in range(len(t), 0, -1) if fm.horizontalAdvance(t[:k]) <= w)
                out.append(t[:k])
                t = t[k:]
            if fm.horizontalAdvance(t) > w:
                out.append(line)
                t = word
            line = t
        for t in [*out, line]:
            if y + h > last:
                break
            self.text(QRect(x, y, w + 4, h), t, ink, px, bold)
            y += h
        return y

    def button(self, r: QRect, label: str, style: str = "blue", what=None, i=None, key: str = "", marked: bool = False, off: bool = False) -> None:
        """As the game's status bar has them."""
        face, top, b1, b2, ink = STYLES[style]
        p = self.p
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(r).adjusted(0.5, 0.5, -0.5, -0.5), 3, 3)
        p.setOpacity(0.4 if off else 1.0)
        p.fillPath(path, colour(b1 if what is not None and self.hover == (what, i) else face))
        p.fillRect(r.x() + 2, r.y() + 1, r.width() - 4, 1, colour(top))
        p.fillRect(r.x() + 2, r.bottom() - 1, r.width() - 4, 1, colour(b2))
        p.setPen(QPen(colour("yellow") if marked else colour(b2), 2 if marked else 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        wide = metrics(12, True).horizontalAdvance(label) + (metrics(10, False).horizontalAdvance(key) + 6 if key else 0)
        x = r.x() + max(4, (r.width() - wide) // 2)
        self.text(QRect(x, r.y(), r.right() - x - 2, r.height()), label, ink, 12, True)
        if key:
            k = metrics(10, False).horizontalAdvance(key) + 4
            self.text(QRect(x + wide - k + 2, r.y() + 1, k, r.height()), key, ink, 10, alpha=190)
        p.setOpacity(1.0)
        if what is not None and not off:
            self.hits.append((QRect(r), what, i))

    def gauge(self, r: QRect, share: float) -> None:
        p = self.p
        p.fillRect(r, colour("trough"))
        g = QLinearGradient(r.left(), 0, r.right(), 0)
        g.setColorAt(0, colour("exp_l")), g.setColorAt(1, colour("exp_r"))
        p.fillRect(QRectF(r.x(), r.y(), r.width() * min(1.0, share), r.height()), QBrush(g))
        s = QLinearGradient(0, r.y() + r.height() * 0.45, 0, r.bottom())
        s.setColorAt(0, colour("black", 0)), s.setColorAt(1, colour("black", 110))
        p.fillRect(QRectF(r.x(), r.y() + r.height() * 0.45, r.width(), r.height() * 0.55), QBrush(s))
        p.setPen(colour("white")), p.setBrush(Qt.BrushStyle.NoBrush), p.drawRect(r.adjusted(0, 0, -1, -1))

    # ---- the plate ------------------------------------------------------------------------------------------------------
    def _draw(self, m: Menu) -> None:
        theme()
        self.hits = []
        self.img.fill(0)
        p = self.p = QPainter(self.img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(1, 1, W - 2, H - 2), 7, 7)
        p.fillPath(path, colour("base"))
        p.setClipPath(path)
        g = QLinearGradient(0, 0, 0, 34)
        g.setColorAt(0, colour("strip_top")), g.setColorAt(0.5, colour("strip_mid")), g.setColorAt(1, colour("strip"))
        p.fillRect(0, 0, W, 34, QBrush(g))
        p.setClipping(False)
        p.setPen(QPen(colour("slate"), 2)), p.drawPath(path)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        p.setFont(font(11, False, "Press Start 2P")), p.setPen(colour("exp_l")), p.drawText(QRect(14, 0, 200, 36), L, "SIMULATION")
        self.text(QRect(166, 0, 700, 34), m.title(), "white", 15, True)
        self.button(QRect(W - 86, 6, 76, 22), "Close", "blue", "key", "esc", "Esc") if m.list is None or m.list.page else None
        result = m.sub and m.sub[-1][0] == "result" and m.list is None                      # (a list over it: which side is meant)
        if m.waits:
            self.text(QRect(20, 250, W - 40, 40), m.waits, "slate", 16, True, C)
        elif result:
            self._result(m)
        else:
            self._pages(m)
            if m.list is not None:
                self._list(m)
            else:
                self._rows(m)
            self._side(m)
        self._foot(m)
        p.end()

    def _pages(self, m: Menu) -> None:
        for k, (page, label) in enumerate(PAGES):
            self.button(QRect(NAV.x(), NAV.y() + 35 * k, NAV.width(), 29), label, "on" if page == m.page else "blue", "page", page)
        self.text(QRect(NAV.x(), FOOT - 24, NAV.width(), 18), "Tab: the next page", "grey", 11)

    def _foot(self, m: Menu) -> None:
        p = self.p
        p.fillRect(10, FOOT, W - 20, 1, colour("trough"))
        if m.said:
            if m.warns:
                p.fillRect(10, FOOT + 6, 4, 20, colour("red"))
            y = FOOT + 6
            self.lines(20, y, W - 40, m.said, "red" if m.warns else "slate", 13, True, y + 36)
        self.text(QRect(12, H - 24, W - 24, 18), m.hint(), "grey", 11)

    # ---- rows -----------------------------------------------------------------------------------------------------------
    def _rows(self, m: Menu) -> None:
        rows, top, at = m.rows(), m.top.get(m.where, 0), m.at.get(m.where, 0)
        for k, r in enumerate(rows[top:top + ROOM]):
            i, y = top + k, ROWS.y() + ROW * k
            self._row(m, r, i, y, i == at and r.lives)
        self._bar(top, len(rows), ROOM, ROWS.right() + 3, ROWS.y(), ROWS.height())

    def _bar(self, top: int, n: int, room: int, x: int, y: int, h: int) -> None:
        """How far down the list is."""
        if n > room:
            self.p.fillRect(x, y, 4, h, colour("panel"))
            self.p.fillRect(x, y + h * top // n, 4, max(12, h * room // n), colour("grey"))

    def _row(self, m: Menu, r: Row, i: int, y: int, marked: bool) -> None:
        p, box = self.p, QRect(ROWS.x(), y, ROWS.width(), ROW - 2)
        if r.kind == "head":
            self.text(box.adjusted(4, 3, 0, 0), r.text, "slate", 12, True)
            p.fillRect(ROWS.x(), y + ROW - 3, ROWS.width(), 1, colour("trough"))
            return
        if r.kind == "note":
            self.text(box.adjusted(12, 0, 0, 0), r.text, "red" if r.warn else "grey", 12)
            return
        if r.kind == "gauge":
            self.gauge(QRect(box.x() + 12, y + 5, 180, 14), r.share or 0.0)
            self.text(QRect(box.x() + 204, y, 330, ROW - 2), r.text)
            return
        hot = self.hover is not None and self.hover[1] == i and self.hover[0] in ("row", "less", "more", "undo")
        if marked or hot:
            p.fillRect(box, colour("panel"))
        if marked:
            p.fillRect(box.x(), y, 4, ROW - 2, colour("yellow"))
        self.hits.append((box, "row", i))
        if r.kind == "button":
            w = min(300, metrics(12, True).horizontalAdvance(r.text) + (metrics(10, False).horizontalAdvance(r.more) + 6 if r.more == "Esc" else 0) + 26)
            self.button(QRect(box.x() + 10, y + 1, w, ROW - 4), r.text, {"Quit": "red", "Stop it": "red", "Start": "on", "Film it": "on", "New run with these settings": "on"}.get(r.text, "blue"), "row", i,
                        r.more if r.more == "Esc" else "", marked)
            if r.more and r.more != "Esc":
                self.text(QRect(box.x() + w + 20, y, ROWS.width() - w - 24, ROW - 2), r.more, "red" if r.warn else "grey", 12)
            return
        changed = r.changed()
        self.text(QRect(box.x() + 12, y, VALUE - box.x() - 16 if r.kind == "value" else 180, ROW - 2), r.text, "ink", 12, changed)
        end = CHIP - 4 if changed else ROWS.right() - 4
        if r.kind == "open":
            x = box.x() + 116 if m.page == "character" else VALUE + 4
            self.text(QRect(x, y, end - x - 18, ROW - 2), r.more, "red" if r.warn else "ink", 12, changed)
            self.text(QRect(end - 14, y, 14, ROW - 2), "›", "grey", 15, True, R)
        else:
            self._value(m, r, i, y, marked, changed, end)
        if changed:
            chip = QRect(CHIP, y + 2, ROWS.right() - CHIP - 2, ROW - 6)
            p.fillRect(chip, colour("accent", 255 if self.hover == ("undo", i) else 70))
            self.text(chip.adjusted(5, 0, -4, 0), f"←  {r.real or r.field.real()}", "ink", 11)
            self.hits.append((chip, "undo", i))

    def _value(self, m: Menu, r: Row, i: int, y: int, marked: bool, changed: bool, end: int) -> None:
        f, p = r.field, self.p
        steps = isinstance(f, (Number, Choice, Switch))
        box = QRect(VALUE, y + 2, end - VALUE, ROW - 6)
        typed = marked and m.typing is not None
        waits = m.binding is not None and f.id == f"key.{m.binding}"
        if typed or waits:
            p.fillRect(box, colour("white")), p.setPen(QPen(colour("blue"), 1)), p.drawRect(box.adjusted(0, 0, -1, -1))
            self.text(box.adjusted(8, 0, -4, 0), "press a key" if waits else f"{m.typing}|", "blue", 12, True)
            return
        if steps:
            for what, t, x in (("less", "‹", box.x()), ("more", "›", box.right() - 17)):
                q = QRect(x, box.y(), 18, box.height())
                p.fillRect(q, colour("blue_b1" if self.hover == (what, i) else "blue" if marked else "chat_light"))
                self.text(q.adjusted(0, -2, 0, 0), t, "white", 14, True, C)
                self.hits.append((q, what, i))
            self.text(box.adjusted(20, 0, -20, 0), f.shown(), "ink", 12, changed or marked, C)
        else:
            self.text(box.adjusted(4, 0, -16, 0), f.shown(), "ink", 12, changed or marked)
            self.text(box.adjusted(0, 0, -2, 0), "›" if f.how == "pick" else "", "grey", 15, True, R)

    # ---- a list ---------------------------------------------------------------------------------------------------------
    def _list(self, m: Menu) -> None:
        v, p = m.list, self.p
        box = QRect(ROWS.x(), ROWS.y(), ROWS.width(), ROW - 2)
        p.fillRect(box, colour("white")), p.setPen(QPen(colour("blue"), 1)), p.drawRect(box.adjusted(0, 0, -1, -1))
        self.text(box.adjusted(10, 0, -110, 0), f"{v.query}|" if v.query else "|  type to search" + (": a map, a street or a mob" if v.page else ""), "ink" if v.query else "grey", 12, bool(v.query))
        self.text(box.adjusted(0, 0, -10, 0), f"{len(v.items)}", "grey", 12, at=R)
        for k, q in enumerate(v.items[v.top:v.top + ROOM - 2]):
            i, y = v.top + k, ROWS.y() + ROW * (k + 1) + 6
            r = QRect(ROWS.x(), y, ROWS.width(), ROW - 2)
            if i == v.at or self.hover == ("item", i):
                p.fillRect(r, colour("panel"))
            if i == v.at:
                p.fillRect(r.x(), y, 4, r.height(), colour("yellow"))
            if q.on:
                p.fillRect(r.x() + 8, y + 8, 7, 7, colour("green"))
            half = 230 if v.page or q.more or q.warn else ROWS.width() - 30
            self.text(QRect(r.x() + 22, y, half - 6, r.height()), q.text, "ink", 12, i == v.at)
            if v.page:
                self.text(QRect(r.x() + 22 + half, y, 120, r.height()), q.more, "grey", 11)
                self.text(QRect(r.x() + 146 + half, y, ROWS.width() - half - 150, r.height()), ", ".join(g.word for g in M.about(q.value).gaps), "red_b1", 11)
            else:
                w = 110 if q.warn and q.more else 0
                self.text(QRect(r.x() + 22 + half, y, ROWS.width() - half - 26 - w, r.height()), q.more or q.warn, "grey" if q.more else "red", 11)
                if w:
                    self.text(QRect(r.right() - w, y, w - 4, r.height()), q.warn, "red", 11, at=R)
            self.hits.append((r, "item", i))
        self._bar(v.top, len(v.items), ROOM - 2, ROWS.right() + 3, ROWS.y() + ROW + 6, ROW * (ROOM - 2))

    # ---- beside them ----------------------------------------------------------------------------------------------------
    def _side(self, m: Menu) -> None:
        p, x, y, w, last = self.p, SIDE.x() + 10, SIDE.y() + 8, SIDE.width() - 20, SIDE.bottom() - 4
        p.fillRect(SIDE, colour("panel"))
        for what, *a in m.side():
            if y > last - 14:
                break
            if what == "title":
                y = self.lines(x, y + 2, w, a[0], "ink", 13, True, last) + 2
            elif what == "text":
                y = self.lines(x, y, w, a[0], "red" if a[1] else "slate", 12, False, last) + 5
            elif what == "pair":
                same = a[1] == a[2]
                self.text(QRect(x, y, 116, 18), a[0], "slate", 12)
                self.text(QRect(x + 112, y, w - 112, 18), a[1] if same else f"{a[2]}  →  {a[1]}", "ink", 12, not same, R)
                y += 18
            elif what == "figure":
                y = self._stands(m, x, y, w) + 4
            elif what == "map":
                y = self._minimap(a[0], x, y, w) + 6
            elif what == "mobs":
                y = self._mobs(a[0], x, y, w, last) + 4
            elif what == "floors":
                y = self._floors(m, a[0], x, y, w) + 6

    def _stands(self, m: Menu, x: int, y: int, w: int) -> int:
        from ..draw.figure import look_of
        s = m.q.sheet
        if M.no_picture(s.name):
            return y
        q = _figure(tuple(look_of(s)["ids"]))
        self.p.fillRect(x, y, w, 144, colour("white"))
        self.p.drawImage(x + (w - q.width()) // 2, y + 138 - min(q.height(), 136), q)
        return y + 148

    def _minimap(self, map_id: int, x: int, y: int, w: int) -> int:
        q = _pic(str(ASSETS / "maps" / str(map_id) / "minimap.png"))
        if q.isNull():
            return self._floors(None, (), x, y, w, map_id)
        k = min(w / q.width(), 120 / q.height(), 2.0)
        r = QRect(x, y, round(q.width() * k), round(q.height() * k))
        self.p.fillRect(x, y, w, r.height() + 6, colour("strip"))
        self.p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.p.drawImage(r.translated((w - r.width()) // 2, 3), q)
        return y + r.height() + 6

    def _mobs(self, mobs: tuple, x: int, y: int, w: int, last: int) -> int:
        for k in mobs:
            if y + 34 > last:
                self.text(QRect(x, y, w, 16), "...", "grey")
                return y + 16
            q = _mob_picture(k.id)
            if q is not None:
                f = min(1.0, 34 / q.width(), 30 / q.height())
                r = QRect(0, 0, max(1, round(q.width() * f)), max(1, round(q.height() * f)))
                self.p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                self.p.drawImage(r.translated(x + (36 - r.width()) // 2, y + 31 - r.height()), q)
            self.text(QRect(x + 44, y, w - 44, 16), f"{k.name}, level {k.level}", "ink", 12, True)
            self.text(QRect(x + 44, y + 15, w - 44, 16), f"HP {k.hp:,}   EXP {k.exp:,}   {k.points} point{'s' if k.points != 1 else ''}", "slate", 11)
            y += 34
        return y

    def _floors(self, m: Menu | None, on, x: int, y: int, w: int, map_id: int | None = None) -> int:
        """The map's floors and ropes as lines, some of them marked."""
        t = map_of(m.q.s.map if map_id is None else map_id)
        fs, on = t.terrain.floors, {on} if isinstance(on, int) else set(on or ())
        x0, x1 = min(f.left for f in fs.values()), max(f.right for f in fs.values())
        ys = [v for f in fs.values() for v in f.ys] + [r.top for r in t.terrain.ropes]
        y0, y1 = min(ys), max(ys)
        k = min((w - 12) / max(1.0, x1 - x0), 150 / max(1.0, y1 - y0))
        h = round((y1 - y0) * k) + 14
        self.p.fillRect(x, y, w, h, colour("white"))
        self.p.setRenderHint(QPainter.RenderHint.Antialiasing)
        at = lambda a, b: (x + (w - (x1 - x0) * k) / 2 + (a - x0) * k, y + 7 + (b - y0) * k)                                # noqa: E731
        self.p.setPen(QPen(colour("trough"), 1))
        for r in t.terrain.ropes:
            self.p.drawLine(*map(round, (*at(r.x, r.top), *at(r.x, r.bottom))))
        for i, f in fs.items():
            self.p.setPen(QPen(colour("accent" if i in on else "slate"), 3 if i in on else 1.2))
            v = [at(a, b) for a, b in zip(f.xs, f.ys)]
            for a, b in zip(v, v[1:]):
                self.p.drawLine(round(a[0]), round(a[1]), round(b[0]), round(b[1]))
        self.p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        return y + h

    # ---- a result -------------------------------------------------------------------------------------------------------
    def _result(self, m: Menu) -> None:
        r, x = m.result, 10
        two = len(r.result["settings"]) == 2
        for key, label, style in (("t", "Chart" if m.table else "Table", "on"), ("e", "Export", "blue"), ("a", "A into the menu" if two else "Its settings into the menu", "blue"),
                                  *((("b", "B into the menu", "blue"),) if two else ()), ("w", "Watch A or B ..." if two else "Watch its first run", "blue"), ("v", "Film A or B ..." if two else "Film it", "blue"), *(() if r.whole else (("g", "Go on with it", "blue"),)), ("esc", "Back", "grey")):
            w = metrics(12, True).horizontalAdvance(label) + 40
            self.button(QRect(x, TOP - 2, w, 24), label, style, "key", key, key.upper() if len(key) == 1 else "Esc")
            x += w + 8
        y = TOP + 30
        if m.table:
            for text, warns in r.notes:
                y = self.lines(14, y, W - 28, text, "red" if warns else "slate", 11, warns)
            y += 6
            self._table(m, r, y)
        else:
            q = self._chart_of(m, r)
            view = QRect(10, y, min(q.width(), W - 26), FOOT - 6 - y)
            most = max(0, -(-(q.height() - view.height()) // 24))
            m.scroll = min(m.scroll, most)
            self.p.setClipRect(view)
            self.p.drawImage(view.x(), view.y() - 24 * m.scroll, q)
            self.p.setClipping(False)
            self._bar(m.scroll, most + view.height() // 24, view.height() // 24, W - 14, view.y(), view.height())

    def _chart_of(self, m: Menu, r) -> QImage:
        key = r.name, len(r.rows)
        if self._chart[0] != key:
            self._chart = key, QImage(str(m.lab.chart(r)))
        return self._chart[1]

    def _table(self, m: Menu, r, y: int) -> None:
        p, head, body = self.p, r.head, r.body
        if len(r.result["settings"]) == 2:                      # (its last word, DIFFERENT, is the colour here)
            head = head[:-1]
            p.fillRect(14, y + 3, 10, 10, colour("exp_light", 200))
            self.text(QRect(30, y, W - 60, 16), "DIFFERENT with all the figures asked at once. The others may be luck.", "slate", 11)
            y += 20
        wide = [max(metrics(11, True).horizontalAdvance(q[i]) for q in [head, *body] if len(q) > 1) for i in range(len(head))]
        gap = max(4, min(22, (W - 34 - sum(wide)) // max(1, len(head) - 1)))
        room = (FOOT - 6 - y) // 17 - 1
        m.scroll = min(m.scroll, max(0, len(body) - room))

        def line(cells, y, bold, ink):
            x = 14
            for i, c in enumerate(cells[:len(head)]):
                self.text(QRect(x, y, wide[i] + 2, 16), c, ink, 11, bold, L if i == 0 else R)
                x += wide[i] + gap
        line(head, y, True, "ink")
        for k, q in enumerate(body[m.scroll:m.scroll + room]):
            yy = y + 17 * (k + 1)
            p.fillRect(12, yy - 1, W - 30, 1, colour("trough", 120))
            if len(q) == 1:
                self.text(QRect(14, yy, W - 40, 16), q[0], "grey", 11, True)
            else:
                if len(r.result["settings"]) == 2 and q[-1]:
                    p.fillRect(12, yy, W - 30, 16, colour("exp_light", 130))
                line(q, yy, bool(q[-1]) and len(r.result["settings"]) == 2, "ink")
        self._bar(m.scroll, len(body), room, W - 14, y + 17, 17 * room)


@functools.lru_cache(None)
def _mob_picture(kind: int) -> QImage | None:
    d = json.loads((ASSETS / "mobs" / str(kind) / "mob.json").read_text(encoding="utf-8"))
    for a in ("stand", "move", "fly"):
        for f in (d["frames"].get(a) or ())[:1]:
            for who in (kind, d.get("link")):
                q = QImage(str(ASSETS / "mobs" / str(who) / f["file"])) if who else QImage()
                if min(q.width(), q.height()) > 1:
                    return q
    return None
