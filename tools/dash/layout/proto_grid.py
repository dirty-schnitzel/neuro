"""Layout prototype B: a snapping board of our own. One frameless top-level window the size of the screen; every
widget is a child "tile" (a title strip + the content + a resize grip at its bottom-right corner); nothing of the
layout system is ever a top-level window. In local mode the window is masked: the game rect is not ours at all.

Rules (proposed):
- A tile lies inside the screen and never touches the game rect; tiles never overlap; empty space is allowed.
- Snapping: an edge within 10 px of a line snaps to it - the screen's edges, the game rect's edges, the other
  tiles' edges (flush, or with a 4 px gap); otherwise the position rounds to an 8 px grid. Tiles may touch.
- Move: drag the title strip; the tile follows the cursor (kept out of the game rect), a ghost frame shows where it
  will land. On release: over another tile's title strip -> the two SWAP places (each takes the other's rect, if both
  minimum sizes fit), ghost blue; a free spot -> placed there, ghost accent; overlapping -> moved to the nearest free
  spot of the same size (candidates from the edges of the L and of the tiles), ghost accent; nowhere -> back where
  it was, ghost red.
- Resize: drag the grip; the size snaps like a move, stops at the minimum size and at the first obstacle.
- Hide / show: the in-window menu; a tile shown again goes to its last rect, or the nearest free spot, or (no room)
  stays hidden with "no room" in the menu.
- Save / load: one JSON with a layout per screen size. A size with no saved layout takes the nearest saved one
  translated (tiles under the game keep their offset from the game's left edge), clamped, moved to free spots or
  hidden; a widget the file does not know starts hidden; entries of unknown widgets are kept on save.

Commands (the throwaway venv: F:\\dev\\maple-corpus\\work\\dashboard-plan\\uivenv\\Scripts\\python.exe):
    proto_grid.py --screen 1 --size 1920x1080 --mode card|local [--taskbar 48] [--layout FILE]   # interactive
    proto_grid.py --shot OUT.png --size 1920x1080 [--mode card] [--taskbar 48]                  # offscreen render
    proto_grid.py --selftest              # offscreen QTest run -> ...\\layout\\grid_selftest.json
    proto_grid.py --cost 30 [--mode card] # offscreen cost run (point 8) -> ...\\layout\\grid_cost_<mode>.json
--selftest, --shot and --cost set QT_QPA_PLATFORM=offscreen themselves; interactive never does. Interactive: the
Layout button opens the widget menu (Preset, Save, Load -> ...\\layout\\grid_layout_user.json).
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if any(a in sys.argv for a in ("--selftest", "--shot", "--cost")):
    os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QPoint, QRect, Qt  # noqa: E402
from PySide6.QtGui import QColor, QPainter, QPolygon  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget  # noqa: E402

import widgets as W  # noqa: E402

# ======================================================================== the layout system (counted in point 10)
GRID, GAP, TOL, STRIP_H = 8, 4, 10, 18
USER_FILE = W.OUT / "grid_layout_user.json"


class Strip(QWidget):
    def __init__(self, tile, title):
        super().__init__(tile)
        self.tile = tile
        self.setObjectName("tilestrip")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setFixedHeight(STRIP_H)
        h = QHBoxLayout(self)
        h.setContentsMargins(6, 0, 0, 0)
        h.addWidget(QLabel(title))
        h.addStretch()
        x = QPushButton("x")
        x.setFocusPolicy(Qt.NoFocus)
        x.setFixedSize(STRIP_H, STRIP_H)
        x.clicked.connect(lambda: tile.board.set_visible(tile.id, False))
        h.addWidget(x)

    def mousePressEvent(self, e):
        self.tile.board.begin(self.tile, "move", e.globalPosition().toPoint())

    def mouseMoveEvent(self, e):
        self.tile.board.update_drag(e.globalPosition().toPoint())

    def mouseReleaseEvent(self, e):
        self.tile.board.end_drag(e.globalPosition().toPoint())


class Grip(QWidget):
    def __init__(self, tile):
        super().__init__(tile)
        self.tile = tile
        self.setFixedSize(12, 12)
        self.setCursor(Qt.SizeFDiagCursor)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setBrush(QColor(self.tile.board.theme["grey"]))
        p.setPen(Qt.NoPen)
        p.drawPolygon(QPolygon([QPoint(12, 0), QPoint(12, 12), QPoint(0, 12)]))
        p.end()

    def mousePressEvent(self, e):
        self.tile.board.begin(self.tile, "resize", e.globalPosition().toPoint())

    def mouseMoveEvent(self, e):
        self.tile.board.update_drag(e.globalPosition().toPoint())

    def mouseReleaseEvent(self, e):
        self.tile.board.end_drag(e.globalPosition().toPoint())


class Tile(QFrame):
    def __init__(self, board, i, content):
        super().__init__(board)
        self.board, self.id, self.content = board, i, content
        self.setObjectName("tile")
        v = QVBoxLayout(self)
        v.setContentsMargins(1, 1, 1, 1)
        v.setSpacing(0)
        self.strip = Strip(self, W.SPECS[i][0])
        v.addWidget(self.strip)
        v.addWidget(content, 1)
        self.grip = Grip(self)
        mw, mh = content.minimumWidth(), content.minimumHeight()
        self.min = (max(mw, 120), mh + STRIP_H + 2)

    def resizeEvent(self, e):
        self.grip.move(self.width() - 12, self.height() - 12)
        self.grip.raise_()


class Board(QWidget):
    def __init__(self, L, mode, theme, ids):
        super().__init__()
        self.L, self.mode, self.theme, self.ids = L, mode, theme, list(ids)
        self.setObjectName("board")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setStyleSheet(W.qss(theme))
        self.setGeometry(L.screen)
        self.pic = None
        if mode == "card":
            self.pic = W.GamePic(self)
            self.pic.move(L.game.topLeft())
        else:
            self.setMask(L.region())
        self.tiles, self.content, self.no_room = {}, {}, set()
        for i in self.ids:
            w = W.SPECS[i][1](theme)
            if i == "buttons":
                w.btn["Layout"].clicked.connect(self.toggle_menu)
            self.tiles[i], self.content[i] = Tile(self, i, w), w
        self.ghost = QFrame(self)
        self.ghost.hide()
        self.drag = None
        self.menu = W.MenuPanel(self, self.ids, self.is_visible, self.set_visible,
                                [("Preset", self.preset), ("Save", lambda: self.save(USER_FILE)),
                                 ("Load", lambda: self.load(USER_FILE)), ("Close", lambda: self.menu.hide())])
        self.preset()

    # ---- geometry helpers
    def obstacles(self, skip=()):
        return [t.geometry() for t in self.tiles.values() if t.isVisible() and t not in skip]

    def free(self, r, skip=()):
        return self.L.fits(r) and not any(o.intersects(r) for o in self.obstacles(skip))

    def lines(self, skip):
        L = self.L
        xs, ys = {0, L.game.left(), L.w}, {0, L.game.bottom() + 1, L.h}
        for o in self.obstacles(skip):
            xs |= {o.left() - GAP, o.right() + 1 + GAP, o.left(), o.right() + 1}
            ys |= {o.top() - GAP, o.bottom() + 1 + GAP, o.top(), o.bottom() + 1}
        return sorted(xs), sorted(ys)

    @staticmethod
    def _snap(v, lines):
        best = min(lines, key=lambda c: abs(c - v))
        return best if abs(best - v) <= TOL else round(v / GRID) * GRID

    def snap_move(self, r, skip):
        xs, ys = self.lines(skip)
        x1, x2 = self._snap(r.left(), xs), self._snap(r.right() + 1, xs) - r.width()
        y1, y2 = self._snap(r.top(), ys), self._snap(r.bottom() + 1, ys) - r.height()
        x = x1 if abs(x1 - r.left()) <= abs(x2 - r.left()) else x2
        y = y1 if abs(y1 - r.top()) <= abs(y2 - r.top()) else y2
        return QRect(x, y, r.width(), r.height())

    def keep_out(self, r):
        """Push r inside the screen and out of the game rect by the smaller move (left of it or under it)."""
        L = self.L
        r = QRect(min(max(r.x(), 0), L.w - r.width()), min(max(r.y(), 0), L.h - r.height()), r.width(), r.height())
        if r.intersects(L.game):
            left = QRect(L.game.left() - r.width(), r.y(), r.width(), r.height())
            down = QRect(r.x(), L.game.bottom() + 1, r.width(), r.height())
            cands = [c for c in (left, down) if L.screen.contains(c)]
            if cands:
                r = min(cands, key=lambda c: (c.topLeft() - r.topLeft()).manhattanLength())
        return r

    def nearest_free(self, r, skip):
        L = self.L
        w, h = r.width(), r.height()
        xs, ys = {0, L.game.left() - w, L.w - w, r.x()}, {0, L.game.bottom() + 1, L.h - h, r.y()}
        for o in self.obstacles(skip):
            xs |= {o.right() + 1 + GAP, o.left() - GAP - w}
            ys |= {o.bottom() + 1 + GAP, o.top() - GAP - h}
        cands = [QRect(x, y, w, h) for x in xs for y in ys]
        cands = [c for c in cands if self.free(c, skip)]
        return min(cands, key=lambda c: (c.topLeft() - r.topLeft()).manhattanLength()) if cands else None

    def tile_at(self, g, skip):
        for t in self.tiles.values():
            if t.isVisible() and t is not skip and t.geometry().contains(self.mapFromGlobal(g)):
                return t
        return None

    # ---- drag (move or resize)
    def begin(self, tile, kind, g):
        self.drag = {"tile": tile, "kind": kind, "g0": g, "r0": tile.geometry(), "plan": None}
        tile.raise_()

    def plan(self, g):
        d = self.drag
        t, r0, dp = d["tile"], d["r0"], g - d["g0"]
        if d["kind"] == "resize":
            xs, ys = self.lines((t,))
            w = max(t.min[0], self._snap(r0.right() + 1 + dp.x(), xs) - r0.x())
            h = max(t.min[1], self._snap(r0.bottom() + 1 + dp.y(), ys) - r0.y())
            for o in self.obstacles((t,)) + [self.L.game]:
                if o.intersects(QRect(r0.x(), r0.y(), w, h)) and o.left() >= r0.x() + t.min[0] and \
                        o.top() < r0.y() + r0.height() and o.bottom() >= r0.y():
                    w = min(w, o.left() - GAP - r0.x())
            for o in self.obstacles((t,)) + [self.L.game]:
                if o.intersects(QRect(r0.x(), r0.y(), w, h)) and o.top() >= r0.y() + t.min[1]:
                    h = min(h, o.top() - GAP - r0.y())
            w, h = min(w, self.L.w - r0.x()), min(h, self.L.h - r0.y())
            r = QRect(r0.x(), r0.y(), w, h)
            return ("place", r, r) if self.free(r, (t,)) and w >= t.min[0] and h >= t.min[1] else ("revert", r0, r0)
        live = self.keep_out(r0.translated(dp))
        o = self.tile_at(g, t)
        if o is not None and o.strip.geometry().translated(o.pos()).adjusted(0, -4, 0, 4).contains(self.mapFromGlobal(g)):
            ro = o.geometry()
            ok = ro.width() >= t.min[0] and ro.height() >= t.min[1] and r0.width() >= o.min[0] \
                and r0.height() >= o.min[1]
            return ("swap", live, ro, o) if ok else ("revert", live, r0)
        r = self.keep_out(self.snap_move(live, (t,)))
        if self.free(r, (t,)):
            return ("place", live, r)
        n = self.nearest_free(r, (t,))
        return ("place", live, n) if n is not None else ("revert", live, r0)

    def update_drag(self, g):
        if not self.drag:
            return
        p = self.plan(g)
        self.drag["plan"] = p
        t = self.drag["tile"]
        t.setGeometry(p[1])
        col = {"place": self.theme["accent"], "swap": self.theme["blue"], "revert": self.theme["red"]}[p[0]]
        self.ghost.setStyleSheet(f"background: transparent; border: 3px dashed {col};")
        self.ghost.setGeometry(p[2])
        self.ghost.show()
        self.ghost.raise_()

    def end_drag(self, g):
        if not self.drag:
            return
        p = self.plan(g)
        t, r0 = self.drag["tile"], self.drag["r0"]
        self.ghost.hide()
        if p[0] == "swap":
            p[3].setGeometry(r0)
        t.setGeometry(p[2])
        self.drag = None
        self.last = p[0]

    # ---- the menu
    def is_visible(self, i):
        return not self.tiles[i].isHidden()

    def set_visible(self, i, on):
        t = self.tiles[i]
        if not on:
            t.hide()
        elif t.isHidden():
            if not t.property("placed"):          # never placed: its preferred size, from the top-left
                pw, ph = W.SPECS[i][2]
                t.setGeometry(0, 0, min(pw, self.L.column.width() or pw), ph)
            r = t.geometry() if self.free(t.geometry(), (t,)) else self.nearest_free(t.geometry(), (t,))
            if r is None:
                r = self.nearest_free(QRect(t.x(), t.y(), *t.min), (t,))
            if r is None:
                self.no_room.add(i)
            else:
                self.no_room.discard(i)
                t.setGeometry(r)
                t.show()
        self.menu.sync(self.is_visible)

    def toggle_menu(self):
        self.menu.move(8, 8)
        self.menu.setVisible(not self.menu.isVisible())
        self.menu.raise_()

    # ---- the preset: by rule from the L
    def preset(self):
        L = self.L
        cw, sh = L.column.width(), L.strip.height()
        col = [i for i in ["title", "status", "buttons", "goals", "combat"] if i in self.tiles]
        n = max(1, cw // 540)
        sw = (cw - (n - 1) * GAP) // n
        hgt = {i: W.SPECS[i][2][1] for i in col}
        hgt["title"] = min(int(sw * 280 / 554), int(L.h * 0.4))
        total = sum(hgt.values())
        chunks, cur, acc = [], [], 0
        for i in col:                         # split the column's list into n runs of similar height
            if cur and acc + hgt[i] / 2 > total * (len(chunks) + 1) / n and len(chunks) < n - 1:
                chunks.append(cur)
                cur = []
            cur.append(i)
            acc += hgt[i]
        chunks.append(cur)
        for k, ch in enumerate(chunks):
            y = 0
            for i in ch:
                h = min(hgt[i], L.h - y)
                self.tiles[i].setGeometry(k * (sw + GAP), y, sw, h)
                y += h + GAP
        if "log" in self.tiles:
            self.tiles["log"].setGeometry(L.game.left(), L.game.bottom() + 1 + GAP, L.game.width(), sh - GAP)
        for i, t in self.tiles.items():
            t.setVisible(W.SPECS[i][3])
            t.setProperty("placed", W.SPECS[i][3])
        self.menu.sync(self.is_visible)

    # ---- save / load
    def snapshot(self):
        return {i: {"rect": W.rect_list(t.geometry()), "visible": not t.isHidden()} for i, t in self.tiles.items()}

    def save(self, path):
        p = Path(path)
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"version": 1, "layouts": {}}
        key = f"{self.L.w}x{self.L.h}"
        old = data["layouts"].get(key, {"tiles": {}})["tiles"]
        old.update(self.snapshot())                       # keep entries of widgets this version does not know
        data["layouts"][key] = {"tiles": old, "game_left": self.L.game.left()}
        p.write_text(json.dumps(data, indent=1), encoding="utf-8")

    def load(self, path, policy="auto"):
        """policy auto: a saved layout of this size as it is; else the largest saved size that fits this screen,
        translated; else (only larger sizes saved) this size's preset with the saved show / hide flags.
        policy translate: always translate the nearest saved size (for the test of what translation does)."""
        p = Path(path)
        if not p.exists():
            return {"loaded": False}
        lays = json.loads(p.read_text(encoding="utf-8"))["layouts"]
        key = f"{self.L.w}x{self.L.h}"
        report = {"loaded": True, "from": key, "how": "as saved", "moved": [], "resized": [], "hidden_no_room": [],
                  "new_hidden": []}
        if key not in lays:
            dims = {k: tuple(map(int, k.split("x"))) for k in lays}
            fit = [k for k, (w, h) in dims.items() if w <= self.L.w and h <= self.L.h]
            if policy == "auto" and not fit:
                self.preset()
                for i, e in next(iter(lays.values()))["tiles"].items():
                    if i in self.tiles and not e["visible"]:
                        self.tiles[i].hide()
                self.menu.sync(self.is_visible)
                report.update({"from": next(iter(lays)), "how": "preset + saved flags"})
                return report
            pool = fit if (policy == "auto" and fit) else list(lays)
            key = min(pool, key=lambda k: abs(dims[k][0] * dims[k][1] - self.L.w * self.L.h))
            report.update({"from": key, "how": "translated"})
        lay = lays[key]
        dx = self.L.game.left() - lay["game_left"]
        for t in self.tiles.values():
            t.hide()
        order = sorted(lay["tiles"].items(), key=lambda kv: -kv[1]["rect"][2] * kv[1]["rect"][3])
        for i, e in order:
            if i not in self.tiles:
                continue
            t = self.tiles[i]
            x, y, w, h = e["rect"]
            if x >= lay["game_left"]:
                x += dx
            r = QRect(x, y, w, h)
            t.setGeometry(r)
            t.setProperty("placed", True)
            if not e["visible"]:
                continue
            if not self.free(r, (t,)):                # first try: cut to the screen, if the minimum size still fits
                c = r.intersected(self.L.screen)
                if c.width() >= t.min[0] and c.height() >= t.min[1] and self.free(c, (t,)):
                    t.setGeometry(c)
                    t.show()
                    report["resized"].append(i)
                    continue
                r2 = self.keep_out(r)
                r2 = r2 if self.free(r2, (t,)) else self.nearest_free(r2, (t,))
                if r2 is None:
                    r2 = self.nearest_free(QRect(r.x(), r.y(), *t.min), (t,))
                if r2 is None:
                    report["hidden_no_room"].append(i)
                    continue
                report["moved"].append(i)
                t.setGeometry(r2)
            t.show()
        report["new_hidden"] = [i for i in self.tiles if i not in lay["tiles"]]
        self.menu.sync(self.is_visible)
        return report


# ======================================================================== end of the layout system


def make(L, mode, ids=None):
    W.load_theme()
    b = Board(L, mode, W.load_theme(), ids or W.FIRST)
    if b.pic is not None:
        W.still(b.pic)
    b.show()
    QApplication.processEvents()
    return b


def settle(n=4):
    for _ in range(n):
        QApplication.processEvents()
        QTest.qWait(15)


def rects(b):
    return {i: (W.rect_list(t.geometry()) if t.isVisible() else None) for i, t in b.tiles.items()}


def invariants(b):
    """Every visible tile inside the screen, out of the game rect, no two overlapping."""
    vis = [t for t in b.tiles.values() if t.isVisible()]
    bad = [t.id for t in vis if not b.L.fits(t.geometry())]
    ov = [(a.id, c.id) for k, a in enumerate(vis) for c in vis[k + 1:] if a.geometry().intersects(c.geometry())]
    return {"outside_L": bad, "overlaps": ov}


def drag(b, w, p_from, g_to, steps=16):
    """Press on w (a strip or a grip) at p_from, move in steps to the global point g_to, release. Returns the visible
    top-level windows other than the board seen at any step, and whether any tile crossed the game rect while moving."""
    g0 = w.mapToGlobal(p_from)
    c = w.childAt(p_from)
    if c is not None and not isinstance(c, QPushButton):
        p_from, w = c.mapFrom(w, p_from), c
    QTest.mousePress(w, Qt.LeftButton, Qt.NoModifier, p_from)
    seen, crossed = [], 0
    for s in range(1, steps + 1):
        g = QPoint(g0.x() + (g_to.x() - g0.x()) * s // steps, g0.y() + (g_to.y() - g0.y()) * s // steps)
        QTest.mouseMove(w, w.mapFromGlobal(g), 3)
        QApplication.processEvents()
        seen += W.visible_toplevels(b)
        crossed += any(t.isVisible() and t.geometry().intersects(b.L.game) for t in b.tiles.values())
    QTest.mouseRelease(w, Qt.LeftButton, Qt.NoModifier, w.mapFromGlobal(g_to))
    settle()
    seen += W.visible_toplevels(b)
    return {"toplevels": seen, "tile_over_game_steps": crossed, "outcome": getattr(b, "last", None)}


def selftest():
    app = QApplication.instance() or QApplication(sys.argv)
    nopop = W.NoPopups()
    app.installEventFilter(nopop)
    res = {}
    L = W.LGeom(1920, 1080)
    b = make(L, "card")
    settle()
    res["1_default_rects"] = rects(b)
    res["1_invariants"] = invariants(b)
    W.save_png(b, W.OUT / "grid_default_1920x1080.png")

    # 2. the menu
    QTest.mouseClick(b.content["buttons"].btn["Layout"], Qt.LeftButton)
    settle()
    r2 = {"menu_geometry": W.rect_list(b.menu.geometry()), "menu_is_child": not b.menu.isWindow(),
          "menu_inside_L": L.fits(b.menu.geometry())}
    ok, clicks = True, 0
    for i, cb in b.menu.boxes.items():
        if not cb.isEnabled():
            continue
        QTest.mouseClick(cb, Qt.LeftButton, Qt.NoModifier, QPoint(8, cb.height() // 2))
        settle(2)
        off = b.tiles[i].isHidden()
        QTest.mouseClick(cb, Qt.LeftButton, Qt.NoModifier, QPoint(8, cb.height() // 2))
        settle(2)
        clicks += 2
        ok &= off and not b.tiles[i].isHidden()
    r2["toggle_all_ok"], r2["clicks"] = ok, clicks
    r2["toplevels_while_menu_open"] = W.visible_toplevels(b)
    W.save_png(b, W.OUT / "grid_menu_open.png")
    QTest.mouseClick(b.content["buttons"].btn["Layout"], Qt.LeftButton)
    settle()
    r2["rects_after_toggles_equal_default"] = rects(b) == res["1_default_rects"]
    # the strip's x button hides a tile in one click
    QTest.mouseClick(b.tiles["goals"].strip.findChild(QPushButton), Qt.LeftButton)
    settle()
    r2["strip_x_hides"] = b.tiles["goals"].isHidden()
    b.set_visible("goals", True)
    res["2_menu"] = r2

    # 3. drags
    r3 = {}
    allseen = []
    b.preset()
    settle()
    t = b.tiles["goals"]
    # column -> the free part of the strip? at FHD the log fills the strip: shrink the log first (one resize)
    lg = b.tiles["log"]
    d0 = drag(b, lg.grip, QPoint(6, 6), lg.grip.mapToGlobal(QPoint(6, 6)) + QPoint(-600, 0))
    r3["resize_log_600px_narrower"] = {"log_after": W.rect_list(lg.geometry()), **{k: v for k, v in d0.items()
                                                                                     if k != "toplevels"}}
    allseen += d0["toplevels"]
    tgt = b.mapToGlobal(QPoint(lg.geometry().right() + 40, lg.geometry().top() + 20))
    d1 = drag(b, t.strip, QPoint(60, 8), tgt)
    allseen += d1["toplevels"]
    r3["goals_column_to_strip"] = {"rect_after": W.rect_list(t.geometry()), "in_strip": L.strip.contains(t.geometry()),
                                   "outcome": d1["outcome"], "tile_over_game_steps": d1["tile_over_game_steps"]}
    W.save_png(b, W.OUT / "grid_goals_in_strip.png")
    back = b.mapToGlobal(QPoint(60, b.tiles["combat"].geometry().bottom() + 40))
    d2 = drag(b, t.strip, QPoint(60, 8), back)
    allseen += d2["toplevels"]
    r3["goals_strip_to_column"] = {"rect_after": W.rect_list(t.geometry()), "in_column": L.column.contains(t.geometry()),
                                   "outcome": d2["outcome"], "tile_over_game_steps": d2["tile_over_game_steps"]}
    # swap: combat's strip dropped on buttons' strip
    b.preset()
    settle()
    ra, rb = b.tiles["combat"].geometry(), b.tiles["buttons"].geometry()
    d3 = drag(b, b.tiles["combat"].strip, QPoint(60, 8), b.mapToGlobal(QPoint(rb.x() + 100, rb.y() + 8)))
    allseen += d3["toplevels"]
    r3["swap_combat_buttons"] = {"outcome": d3["outcome"], "combat_took_buttons_rect": b.tiles["combat"].geometry() == rb,
                                 "buttons_took_combat_rect": b.tiles["buttons"].geometry() == ra}
    # drop onto the middle of the game rect
    b.preset()
    settle()
    d4 = drag(b, b.tiles["goals"].strip, QPoint(60, 8), b.mapToGlobal(QPoint(1200, 300)))
    allseen += d4["toplevels"]
    r3["drop_over_game_rect"] = {"outcome": d4["outcome"], "rect_after": W.rect_list(b.tiles["goals"].geometry()),
                                 "tile_over_game_steps": d4["tile_over_game_steps"], "invariants": invariants(b)}
    # drop overlapping another tile (not on its strip): goals onto the middle of combat
    b.preset()
    settle()
    c = b.tiles["combat"].geometry()
    d5 = drag(b, b.tiles["goals"].strip, QPoint(60, 8), b.mapToGlobal(QPoint(60, c.center().y())))
    allseen += d5["toplevels"]
    r3["drop_overlapping_combat"] = {"outcome": d5["outcome"], "rect_after": W.rect_list(b.tiles["goals"].geometry()),
                                     "invariants": invariants(b)}
    # resize: goals' grip 60 px down (combat below it: stops at combat), then 60 px down after a 120 px gap
    b.preset()
    settle()
    g0 = b.tiles["goals"].geometry()
    gr = b.tiles["goals"].grip
    drag(b, gr, QPoint(6, 6), gr.mapToGlobal(QPoint(6, 6)) + QPoint(0, 60))
    r3["resize_goals_into_combat"] = {"before": W.rect_list(g0), "after": W.rect_list(b.tiles["goals"].geometry())}
    cg = b.tiles["combat"].strip
    drag(b, cg, QPoint(60, 8), cg.mapToGlobal(QPoint(60, 8)) + QPoint(0, 120))
    drag(b, gr, QPoint(6, 6), gr.mapToGlobal(QPoint(6, 6)) + QPoint(0, 60))
    r3["resize_goals_60_down_free"] = {"after": W.rect_list(b.tiles["goals"].geometry()),
                                       "combat": W.rect_list(b.tiles["combat"].geometry()), "invariants": invariants(b)}
    r3["all_toplevels_seen"] = sorted(set(allseen))
    res["3_drag"] = r3

    # 4. save -> restart -> load; hidden; a new widget
    path = W.OUT / "grid_layout.json"
    if path.exists():
        path.unlink()
    b.preset()
    settle()
    drag(b, lg.grip, QPoint(6, 6), lg.grip.mapToGlobal(QPoint(6, 6)) + QPoint(-600, 0))
    drag(b, b.tiles["goals"].strip, QPoint(60, 8), b.mapToGlobal(QPoint(lg.geometry().right() + 40, 790)))
    b.set_visible("status", False)
    settle()
    want = rects(b)
    b.save(path)
    b.close()
    b2 = make(L, "card")
    rep = b2.load(path)
    settle()
    got = rects(b2)
    res["4_restore"] = {"report": rep, "identical": got == want, "saved": want,
                        "diff": {k: [want[k], got[k]] for k in want if want[k] != got[k]}}
    b2.close()
    b3 = make(L, "card", ids=W.FIRST + ["heatmap"])
    rep = b3.load(path)
    settle()
    got3 = rects(b3)
    b3.set_visible("heatmap", True)
    settle()
    res["4_restore_with_new_widget"] = {"report": rep, "known_identical": all(got3[k] == want[k] for k in want),
                                        "heatmap_shown_at": rects(b3)["heatmap"],
                                        "others_moved": [k for k in want if rects(b3)[k] != want[k]],
                                        "invariants": invariants(b3)}
    b3.save(path)
    W.save_png(b3, W.OUT / "grid_restored_new_widget_shown.png")
    b3.close()
    # an older version (no heatmap) saves over the file: is the heatmap entry kept?
    b4 = make(L, "card")
    b4.load(path)
    b4.save(path)
    b4.close()
    res["4_unknown_entry_kept_by_old_version"] = "heatmap" in json.loads(path.read_text(encoding="utf-8"))[
        "layouts"]["1920x1080"]["tiles"]

    # 5. sizes
    r5 = {}
    for (w, h) in W.SIZES + [(1920, 1032)]:
        Lx = W.LGeom(w, h)
        bx = make(Lx, "card")
        settle()
        r5[f"{w}x{h}"] = {"L": Lx.as_dict(), "preset_rects": rects(bx), "preset_invariants": invariants(bx)}
        if (w, h) != (1920, 1080):
            W.save_png(bx, W.OUT / f"grid_default_{w}x{h}.png")
            rep = bx.load(path)
            settle()
            r5[f"{w}x{h}"]["fhd_layout_opened_here"] = {"report": rep, "rects": rects(bx), "invariants": invariants(bx)}
            W.save_png(bx, W.OUT / f"grid_fhd_layout_at_{w}x{h}.png")
        bx.close()
    # a 4K layout opened at FHD: build a 4K preset, save under its key, open at FHD
    p4 = W.OUT / "grid_layout_4k.json"
    if p4.exists():
        p4.unlink()
    b4k = make(W.LGeom(3840, 2160), "card")
    b4k.save(p4)
    b4k.close()
    bf = make(L, "card")
    rep = bf.load(p4, policy="translate")
    settle()
    r5["4k_layout_opened_at_1920x1080_translated"] = {"report": rep, "rects": rects(bf), "invariants": invariants(bf)}
    W.save_png(bf, W.OUT / "grid_4k_layout_at_1920x1080_translated.png")
    rep = bf.load(p4)
    settle()
    r5["4k_layout_opened_at_1920x1080_auto"] = {"report": rep, "rects": rects(bf), "invariants": invariants(bf)}
    bf.close()
    res["5_sizes"] = r5

    # 6. local mode
    bl = make(L, "local")
    settle()
    m = bl.mask()
    d6 = drag(bl, bl.tiles["goals"].strip, QPoint(60, 8), bl.mapToGlobal(QPoint(1200, 300)))
    res["6_local"] = {"mask_set": not m.isEmpty(), "mask_contains_game_center": m.contains(L.game.center()),
                      "toplevels_during_drag_to_hole": d6["toplevels"],
                      "tile_over_game_steps": d6["tile_over_game_steps"], "invariants": invariants(bl)}
    W.save_png(bl, W.OUT / "grid_local_1920x1080.png")

    # 7. WindowDoesNotAcceptFocus
    bl.preset()
    bl.setWindowFlag(Qt.WindowDoesNotAcceptFocus, True)
    bl.show()
    settle()
    lgl = bl.tiles["log"]
    drag(bl, lgl.grip, QPoint(6, 6), lgl.grip.mapToGlobal(QPoint(6, 6)) + QPoint(-600, 0))
    d7 = drag(bl, bl.tiles["goals"].strip, QPoint(60, 8), bl.mapToGlobal(QPoint(lgl.geometry().right() + 40, 790)))
    QTest.mouseClick(bl.content["buttons"].btn["Layout"], Qt.LeftButton)
    settle()
    res["7_no_focus"] = {"active_window": bl.isActiveWindow(), "goals_in_strip": L.strip.contains(bl.tiles["goals"].geometry()),
                         "outcome": d7["outcome"], "menu_opened": bl.menu.isVisible(), "toplevels": d7["toplevels"],
                         "mask_kept": not bl.mask().isEmpty()}
    bl.close()

    # 9. theme probes
    t = W.load_theme()
    b = make(L, "card")
    settle()
    img = b.grab().toImage()

    def px(p):
        return img.pixelColor(p).name()

    tg = b.tiles["title"]
    hb = b.content["goals"].horizontalHeader()
    btn = b.content["buttons"].btn["Abort"]
    probes = {"tile_strip": (px(tg.strip.mapTo(b, QPoint(2, 3))), t["strip"]),
              "board_gap": (px(QPoint(100, tg.geometry().bottom() + 2)), t["dark"]),
              "table_header": (px(hb.mapTo(b, QPoint(3, hb.height() // 2))), t["panel"]),
              "button_red": (px(btn.mapTo(b, QPoint(8, btn.height() // 2))), t["red"]),
              "status": (px(b.content["status"].mapTo(b, QPoint(2, 2))), t["dark"]),
              "log_bg": (px(b.content["log"].mapTo(b, QPoint(600, b.content["log"].height() - 4))), t["base"]),
              "grip": (px(b.tiles["log"].grip.mapTo(b, QPoint(10, 10))), t["grey"])}
    res["9_theme_probes"] = {k: {"pixel": v[0], "theme": v[1], "match": v[0] == v[1]} for k, v in probes.items()}
    b.close()
    (W.OUT / "grid_selftest.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))


def main():
    a = W.common_args(sys.argv[1:])
    if a.selftest:
        return selftest()
    app = QApplication(sys.argv)
    nopop = W.NoPopups()
    app.installEventFilter(nopop)
    L = W.LGeom(a.w, a.h, a.taskbar)
    b = Board(L, a.mode, W.load_theme(), W.FIRST)
    if a.layout:
        b.load(a.layout)
    if a.shot:
        if b.pic is not None:
            W.still(b.pic)
        b.show()
        settle()
        W.save_png(b, a.shot)
        return
    if a.screen is not None:
        b.move(QApplication.screens()[a.screen].geometry().topLeft())
    b.show()
    frames = W.load_frames() if a.mode == "card" else None
    feed = W.SynthFeed(b.content, b.pic, frames)
    if a.cost:
        res = W.run_cost(app, b, feed, b.pic, a.cost)
        res["mode"] = a.mode
        (W.OUT / f"grid_cost_{a.mode}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        print(json.dumps(res, indent=1))
        return
    feed.start()
    app.exec()


if __name__ == "__main__":
    main()
