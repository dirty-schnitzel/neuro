"""Layout prototype A: Qt's own docking. QMainWindow, frameless, the size of the screen; the game rect (the picture in
card mode, a masked hole in local mode) is the fixed 1366x768 central widget; the Left dock area owns both left
corners so it is the full-height column, the Bottom area is the strip under the game; Top / Right areas are refused.
Docks are movable and closable, never floatable; nested docks and tabs are allowed. No context menu (QMainWindow's
createPopupMenu would open a QMenu, a top-level popup). The widget menu is an in-window panel (widgets.MenuPanel).
Save / load: QMainWindow.saveState() (base64 in a JSON file, keyed by screen size).

Variant A2 (`--own-drag`): the same docks, but each dock's title bar is our own widget that runs the drag itself: an
in-window ghost frame shows where the dock goes (a side of the dock under the cursor = split, its middle = tab, an
empty area = add), and the drop calls QMainWindow's split / tabify. Qt's own dock drag (which unplugs the dock into
a top-level window for the whole drag, even with DockWidgetFloatable off - see the self test) never starts.

Commands (the throwaway venv: F:\\dev\\maple-corpus\\work\\dashboard-plan\\uivenv\\Scripts\\python.exe):
    proto_docks.py --screen 1 --size 1920x1080 --mode card|local [--taskbar 48] [--layout FILE] [--own-drag]
    proto_docks.py --shot OUT.png --size 1920x1080 [--mode card] [--taskbar 48]    # offscreen render
    proto_docks.py --selftest [--own-drag]   # offscreen QTest run -> ...\\layout\\docks[_own]_selftest.json
    proto_docks.py --cost 30 [--mode card]   # offscreen cost run (point 8) -> ...\\layout\\docks_cost_<mode>.json
--selftest, --shot and --cost set QT_QPA_PLATFORM=offscreen themselves; interactive never does. Interactive: the
Layout button opens the widget menu (Preset, Save, Load -> ...\\layout\\docks_layout_user.json).
"""
import base64
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if any(a in sys.argv for a in ("--selftest", "--shot", "--cost")):
    os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QByteArray, QPoint, QRect, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import (QApplication, QDockWidget, QFrame, QHBoxLayout, QLabel, QMainWindow,  # noqa: E402
                               QTabBar, QWidget)

import widgets as W  # noqa: E402

# ======================================================================== the layout system (counted in point 10)
STATE_VERSION = 1
USER_FILE = W.OUT / "docks_layout_user.json"


class OwnTitle(QWidget):
    """A2: the dock's title strip runs its own drag (no Qt dock drag, no top-level window)."""

    def __init__(self, dash, dock):
        super().__init__()
        self.dash, self.dock, self.p0, self.on = dash, dock, None, False
        self.setObjectName("tilestrip")
        self.setAttribute(Qt.WA_StyledBackground)
        h = QHBoxLayout(self)
        h.setContentsMargins(6, 1, 2, 1)
        h.addWidget(QLabel(dock.windowTitle()))
        h.addStretch()
        self.setFixedHeight(18)

    def mousePressEvent(self, e):
        self.p0, self.on = e.globalPosition().toPoint(), False

    def mouseMoveEvent(self, e):
        if self.p0 is None:
            return
        g = e.globalPosition().toPoint()
        if not self.on and (g - self.p0).manhattanLength() >= QApplication.startDragDistance():
            self.on = True
        if self.on:
            self.dash.drag_hover(self.dock, g)

    def mouseReleaseEvent(self, e):
        if self.on:
            self.dash.drag_drop(self.dock, e.globalPosition().toPoint())
        self.p0, self.on = None, False


class DockDash(QMainWindow):
    def __init__(self, L, mode, theme, ids, floatable=False, own_drag=False):
        super().__init__()
        self.L, self.mode, self.ids, self.own = L, mode, list(ids), own_drag
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setStyleSheet(W.qss(theme))
        self.setContextMenuPolicy(Qt.NoContextMenu)
        self.setDockOptions(QMainWindow.AllowNestedDocks | QMainWindow.AllowTabbedDocks)
        self.setCorner(Qt.TopLeftCorner, Qt.LeftDockWidgetArea)
        self.setCorner(Qt.BottomLeftCorner, Qt.LeftDockWidgetArea)
        self.pic = W.GamePic() if mode == "card" else None
        self.setCentralWidget(self.pic or W.Hole())
        self.docks, self.content = {}, {}
        feats = QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetClosable
        if floatable:
            feats |= QDockWidget.DockWidgetFloatable
        for i in self.ids:
            d = QDockWidget(W.SPECS[i][0])
            d.setObjectName(i)
            d.setFeatures(feats)
            d.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.BottomDockWidgetArea)
            w = W.SPECS[i][1](theme)
            if i == "buttons":
                w.btn["Layout"].clicked.connect(self.toggle_menu)
            d.setWidget(w)
            if own_drag:
                d.setTitleBarWidget(OwnTitle(self, d))
            d.visibilityChanged.connect(self._sync_menu)
            self.docks[i], self.content[i] = d, w
        self.ghost = QFrame(self)
        self.ghost.setStyleSheet(f"background: transparent; border: 3px solid {theme['accent']};")
        self.ghost.hide()
        self.menu = W.MenuPanel(self, self.ids, self.is_visible, self.set_visible,
                                [("Preset", self.preset), ("Save", lambda: self.save(USER_FILE)),
                                 ("Load", lambda: self.load(USER_FILE)), ("Close", lambda: self.menu.hide())])
        self.setGeometry(L.screen)
        if mode == "local":
            self.setMask(L.region())
        self.preset()

    # -- the menu
    def _sync_menu(self, *_):
        try:
            if hasattr(self, "menu"):
                self.menu.sync(self.is_visible)
        except RuntimeError:          # docks already deleted at shutdown
            pass

    def is_visible(self, i):
        return not self.docks[i].isHidden()

    def set_visible(self, i, on):
        self.docks[i].setVisible(on)

    def toggle_menu(self):
        self.menu.move(8, 8)
        self.menu.setVisible(not self.menu.isVisible())
        self.menu.raise_()

    # -- the default arrangement, by rule from the L's size
    def preset(self):
        L = self.L
        for d in self.docks.values():
            self.removeDockWidget(d)
        col = [i for i in ["title", "status", "buttons", "goals", "combat", "heatmap"] if i in self.docks]
        wide = L.column.width() >= 2 * 540
        stacks = [col[:3], col[3:]] if wide else [col]
        first = self.docks[stacks[0][0]]
        self.addDockWidget(Qt.LeftDockWidgetArea, first, Qt.Vertical)
        if wide:
            self.splitDockWidget(first, self.docks[stacks[1][0]], Qt.Horizontal)
        for st in stacks:
            for a, b in zip(st, st[1:]):
                self.splitDockWidget(self.docks[a], self.docks[b], Qt.Vertical)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.docks["log"])
        for d in self.docks.values():
            d.show()
        scale = L.h / 1080
        for st in stacks:
            self.resizeDocks([self.docks[i] for i in st], [int(W.SPECS[i][2][1] * scale) for i in st], Qt.Vertical)
        if wide:
            half = L.column.width() // 2
            self.resizeDocks([self.docks[stacks[0][0]], self.docks[stacks[1][0]]], [half, half], Qt.Horizontal)

    # -- A2: our own drag
    def _target(self, dragged, g):
        """(kind, dock or area, ghost rect in window coords) for the global point g."""
        p = self.mapFromGlobal(g)
        if self.L.game.contains(p) or not self.L.screen.contains(p):
            return None, None, None
        w = self.childAt(p)
        while w is not None and not isinstance(w, QDockWidget):
            w = w.parentWidget()
        if w is None or w is dragged:
            area = Qt.LeftDockWidgetArea if self.L.column.contains(p) else Qt.BottomDockWidgetArea
            return ("area", area, self.L.column if area == Qt.LeftDockWidgetArea else self.L.strip)
        r = w.geometry()
        fx, fy = (p.x() - r.x()) / r.width(), (p.y() - r.y()) / r.height()
        side = min((fx, "left"), (1 - fx, "right"), (fy, "top"), (1 - fy, "bottom"))
        if side[0] > 0.25:
            return "tab", w, r
        hw, hh = r.width() // 2, r.height() // 2
        ghost = {"left": QRect(r.x(), r.y(), hw, r.height()), "right": QRect(r.x() + hw, r.y(), hw, r.height()),
                 "top": QRect(r.x(), r.y(), r.width(), hh), "bottom": QRect(r.x(), r.y() + hh, r.width(), hh)}
        return side[1], w, ghost[side[1]]

    def drag_hover(self, dragged, g):
        kind, _, r = self._target(dragged, g)
        if kind is None:
            self.ghost.hide()
            return
        self.ghost.setGeometry(r)
        self.ghost.show()
        self.ghost.raise_()

    def drag_drop(self, dragged, g):
        self.ghost.hide()
        kind, t, _ = self._target(dragged, g)
        if kind is None or t is dragged:
            return
        if kind == "area":
            self.addDockWidget(t, dragged)
        elif kind == "tab":
            self.tabifyDockWidget(t, dragged)
        else:
            o = Qt.Horizontal if kind in ("left", "right") else Qt.Vertical
            self.splitDockWidget(t, dragged, o)          # dragged after t
            if kind in ("left", "top"):
                self.splitDockWidget(dragged, t, o)      # then t after dragged
        dragged.show()
        dragged.raise_()

    # -- save / load
    def save(self, path):
        key = f"{self.L.w}x{self.L.h}"
        p = Path(path)
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        data[key] = {"state": base64.b64encode(bytes(self.saveState(STATE_VERSION))).decode(), "ids": self.ids}
        p.write_text(json.dumps(data, indent=1), encoding="utf-8")

    def load(self, path, key=None):
        p = Path(path)
        if not p.exists():
            return False
        data = json.loads(p.read_text(encoding="utf-8"))
        key = key or f"{self.L.w}x{self.L.h}"
        if key not in data:
            return False
        for i, d in self.docks.items():          # a widget the file does not know starts hidden (the menu shows it)
            if i not in data[key]["ids"]:
                d.hide()
        return self.restoreState(QByteArray(base64.b64decode(data[key]["state"])), STATE_VERSION)


# ======================================================================== end of the layout system


def make(L, mode, ids=None, floatable=False, own=False):
    app = QApplication.instance()
    theme = W.load_theme()
    win = DockDash(L, mode, theme, ids or W.FIRST, floatable, own)
    if win.pic is not None:
        W.still(win.pic)
    win.show()
    app.processEvents()
    return win


def rects(win):
    out = {}
    for i, d in win.docks.items():
        if d.isHidden():
            out[i] = None
        elif d.visibleRegion().isEmpty() or d.isFloating():
            out[i] = "behind a tab" if not d.isFloating() else "floating"
        else:
            out[i] = W.rect_list(d.geometry())
    out["_central"] = W.rect_list(win.centralWidget().geometry())
    return out


def settle(n=5):
    for _ in range(n):
        QApplication.processEvents()
        QTest.qWait(20)


def drag(win, w, p_from, g_to, steps=16, watch=None):
    """Press on w at p_from (w's coords), move in `steps` to the global point g_to, release; the visible top-level
    windows other than the main one are noted at every step (and returned)."""
    g0 = w.mapToGlobal(p_from)
    c = w.childAt(p_from)              # QTest delivers to the widget given: give it the one a real click would hit
    if c is not None:
        p_from, w = c.mapFrom(w, p_from), c
    QTest.mouseMove(w, p_from)
    QTest.mousePress(w, Qt.LeftButton, Qt.NoModifier, p_from)
    seen = []
    for s in range(1, steps + 1):
        g = QPoint(g0.x() + (g_to.x() - g0.x()) * s // steps, g0.y() + (g_to.y() - g0.y()) * s // steps)
        grab = QWidget.mouseGrabber() or w
        QTest.mouseMove(grab, grab.mapFromGlobal(g), 5)
        QApplication.processEvents()
        seen += W.visible_toplevels(win)
    grab = QWidget.mouseGrabber() or w
    QTest.mouseRelease(grab, Qt.LeftButton, Qt.NoModifier, grab.mapFromGlobal(g_to))
    settle()
    seen += W.visible_toplevels(win)
    if watch is not None:
        watch.extend(seen)
    return seen


def over_hole(seen, L):
    """How many of the noted top-level windows overlapped the game rect."""
    n = 0
    for s in seen:
        if "@" in s:
            x, y, wh = s.split("@")[1].split(",")
            w, h = map(int, wh.split("x"))
            n += QRect(int(x), int(y), w, h).intersects(L.game)
    return n


def area_of(win, i):
    a = win.dockWidgetArea(win.docks[i])
    return {Qt.LeftDockWidgetArea: "column", Qt.BottomDockWidgetArea: "strip"}.get(a, "none")


def tl_summary(seen, L):
    return {"steps_with_a_toplevel": len(seen), "distinct": sorted(set(s.split("@")[0] for s in seen)),
            "overlapping_game_rect": over_hole(seen, L), "first": seen[:2]}


def sep_drag(win, p, dx, dy):
    QTest.mouseMove(win, p)
    settle(1)
    QTest.mousePress(win, Qt.LeftButton, Qt.NoModifier, p)
    for s in range(1, 7):
        QTest.mouseMove(win, QPoint(p.x() + dx * s // 6, p.y() + dy * s // 6), 10)
        QApplication.processEvents()
    QTest.mouseRelease(win, Qt.LeftButton, Qt.NoModifier, QPoint(p.x() + dx, p.y() + dy))
    settle()


def selftest(own=False):
    app = QApplication.instance() or QApplication(sys.argv)
    nopop = W.NoPopups()
    app.installEventFilter(nopop)
    tag = "docks_own" if own else "docks"
    res = {"variant": "A2 own drag" if own else "A Qt dock drag"}
    L = W.LGeom(1920, 1080)
    allseen = []
    tp = QPoint(40, 8)

    # 1. the default arrangement
    win = make(L, "card", own=own)
    settle()
    res["1_default_rects"] = rects(win)
    res["1_central_is_game_rect"] = win.centralWidget().geometry() == L.game
    W.save_png(win, W.OUT / f"{tag}_default_1920x1080.png")

    # 2. the menu: opened by the Layout button, every widget toggled off and on by its check box
    QTest.mouseClick(win.content["buttons"].btn["Layout"], Qt.LeftButton)
    settle()
    r2 = {"menu_geometry": W.rect_list(win.menu.geometry()), "menu_is_child": not win.menu.isWindow(),
          "menu_inside_L": L.fits(win.menu.geometry())}
    ok, clicks = True, 0
    for i, cb in win.menu.boxes.items():
        if not cb.isEnabled():
            continue
        QTest.mouseClick(cb, Qt.LeftButton, Qt.NoModifier, QPoint(8, cb.height() // 2))
        settle(2)
        off = win.docks[i].isHidden()
        QTest.mouseClick(cb, Qt.LeftButton, Qt.NoModifier, QPoint(8, cb.height() // 2))
        settle(2)
        clicks += 2
        ok &= off and not win.docks[i].isHidden()
    r2["toggle_all_ok"], r2["clicks"] = ok, clicks
    r2["toplevels_while_menu_open"] = W.visible_toplevels(win)
    W.save_png(win, W.OUT / f"{tag}_menu_open.png")
    QTest.mouseClick(win.content["buttons"].btn["Layout"], Qt.LeftButton)
    settle()
    after = rects(win)
    r2["rects_after_toggles_equal_default"] = after == res["1_default_rects"]
    r2["changed_after_toggles"] = {k: [res["1_default_rects"][k], after[k]] for k in after
                                   if after[k] != res["1_default_rects"][k]}
    res["2_menu"] = r2

    # 3. drags. column -> strip: dropped on the right quarter of the log (a split, not a tab)
    r3 = {}
    win.preset()
    settle()
    d = win.docks["goals"]
    to_strip = win.mapToGlobal(QPoint(L.strip.right() - 60, L.strip.center().y()))
    seen = drag(win, d, tp, to_strip, watch=allseen)
    r3["goals_column_to_strip"] = {"area_after": area_of(win, "goals"), "rects": rects(win),
                                   "toplevels": tl_summary(seen, L)}
    W.save_png(win, W.OUT / f"{tag}_goals_in_strip.png")
    t = win.docks["combat"].geometry()
    seen = drag(win, d, tp, win.mapToGlobal(QPoint(t.center().x(), t.top() + 12)), watch=allseen)
    r3["goals_strip_to_column_above_combat"] = {"area_after": area_of(win, "goals"), "rects": rects(win),
                                                "toplevels": tl_summary(seen, L)}
    # reorder: combat dropped on the top edge of goals
    win.preset()
    settle()
    g = win.docks["goals"].geometry()
    seen = drag(win, win.docks["combat"], tp, win.mapToGlobal(QPoint(g.center().x(), g.top() + 12)), watch=allseen)
    rr = rects(win)
    r3["reorder_combat_above_goals"] = {"rects": rr, "combat_directly_above_goals":
                                        isinstance(rr["combat"], list) and isinstance(rr["goals"], list)
                                        and 0 <= rr["goals"][1] - (rr["combat"][1] + rr["combat"][3]) <= 6,
                                        "toplevels": tl_summary(seen, L)}
    # tabs: combat dropped on the middle of goals
    win.preset()
    settle()
    g = win.docks["goals"].geometry()
    drag(win, win.docks["combat"], tp, win.mapToGlobal(g.center()), watch=allseen)
    r3["drop_on_middle"] = {"tabified_with_goals": [x.objectName() for x in win.tabifiedDockWidgets(win.docks["goals"])],
                            "visible_tabbars": len([x for x in win.findChildren(QTabBar) if x.isVisible()])}
    W.save_png(win, W.OUT / f"{tag}_tabbed.png")
    # resize: the separator between goals and combat, 60 px down; the column / game boundary 100 px right
    win.preset()
    settle()
    g, c = win.docks["goals"].geometry(), win.docks["combat"].geometry()
    hb = g.height()
    sep_drag(win, QPoint(200, (g.bottom() + c.top()) // 2 + 1), 0, 60)
    r3["resize_separator_60px_down"] = {"goals_h_before": hb, "goals_h_after": win.docks["goals"].height()}
    w0 = win.docks["title"].width()
    sep_drag(win, QPoint(L.column.width() - 2, 500), 100, 0)
    r3["column_game_separator_100px_right"] = {"title_w_before": w0, "title_w_after": win.docks["title"].width(),
                                               "central_after": W.rect_list(win.centralWidget().geometry())}
    lg = win.docks["log"].geometry()
    sep_drag(win, QPoint(1200, lg.top() - 2), 0, -80)
    r3["strip_top_separator_80px_up"] = {"log_before": W.rect_list(lg),
                                         "log_after": W.rect_list(win.docks["log"].geometry()),
                                         "central_after": W.rect_list(win.centralWidget().geometry())}
    # dropped over the game rect
    win.preset()
    settle()
    seen = drag(win, win.docks["goals"], tp, win.mapToGlobal(QPoint(1300, 300)), watch=allseen)
    r3["drop_over_game_rect"] = {"floating_after": win.docks["goals"].isFloating(),
                                 "area_after": area_of(win, "goals"), "rect_after": rects(win)["goals"],
                                 "toplevels": tl_summary(seen, L)}
    QTest.mouseDClick(win.docks["goals"], Qt.LeftButton, Qt.NoModifier, tp)
    settle()
    r3["double_click_title_floats"] = win.docks["goals"].isFloating()
    QTest.mouseClick(win.docks["goals"], Qt.RightButton, Qt.NoModifier, tp)
    settle()
    r3["right_click_title_toplevels"] = W.visible_toplevels(win)
    res["3_drag"] = r3

    if not own:   # 3b. floatable ON: what Qt's drag does then
        win.preset()
        settle()
        winf = make(L, "card", floatable=True)
        settle()
        seen = drag(winf, winf.docks["goals"], tp, winf.mapToGlobal(QPoint(1300, 300)))
        seen = [s for s in seen if not s.startswith("DockDash")]
        res["3b_floatable_on_drop_over_game"] = {"floating_after": winf.docks["goals"].isFloating(),
                                                 "geometry_after": W.rect_list(winf.docks["goals"].geometry()),
                                                 "toplevels": tl_summary(seen, L)}
        winf.close()
        settle()

    # 4. save -> restart -> load; a hidden widget; a widget the file does not know
    path = W.OUT / f"{tag}_layout.json"
    if path.exists():
        path.unlink()
    win.preset()
    settle()
    drag(win, win.docks["goals"], tp, to_strip)
    win.docks["status"].hide()
    settle()
    want = rects(win)
    win.save(path)
    win.close()
    settle()
    win2 = make(L, "card", own=own)
    ok = win2.load(path)
    settle()
    got = rects(win2)
    res["4_restore"] = {"restoreState": ok, "identical": got == want, "saved": want,
                        "diff": {k: [want[k], got[k]] for k in want if want[k] != got[k]}}
    win2.close()
    win3 = make(L, "card", ids=W.FIRST + ["heatmap"], own=own)
    ok = win3.load(path)
    settle()
    got3 = rects(win3)
    res["4_restore_with_new_widget"] = {"restoreState": ok, "known_identical": all(got3[k] == want[k] for k in want),
                                        "heatmap_after_load": got3["heatmap"]}
    win3.docks["heatmap"].show()      # the user ticks it in the menu
    settle()
    got4 = rects(win3)
    res["4_new_widget_shown_by_menu"] = {"heatmap": got4["heatmap"], "area": area_of(win3, "heatmap"),
                                         "others_moved": {k: [want[k], got4[k]] for k in want if want[k] != got4[k]}}
    W.save_png(win3, W.OUT / f"{tag}_restored_new_widget_shown.png")
    win3.close()

    # 5. sizes: the preset at each size; the FHD layout opened at each other size
    r5 = {}
    for (w, h) in W.SIZES:
        Lx = W.LGeom(w, h)
        wx = make(Lx, "card", own=own)
        settle()
        r5[f"{w}x{h}"] = {"L": Lx.as_dict(), "preset_rects": rects(wx),
                          "central_is_game": wx.centralWidget().geometry() == Lx.game}
        if (w, h) != (1920, 1080):
            data = json.loads(path.read_text(encoding="utf-8"))
            ok = wx.restoreState(QByteArray(base64.b64decode(data["1920x1080"]["state"])), STATE_VERSION)
            settle()
            r5[f"{w}x{h}"]["fhd_layout_opened_here"] = {"restoreState": ok, "rects": rects(wx),
                                                       "central_is_game": wx.centralWidget().geometry() == Lx.game}
            W.save_png(wx, W.OUT / f"{tag}_fhd_layout_at_{w}x{h}.png")
            wx.preset()
            settle()
            W.save_png(wx, W.OUT / f"{tag}_default_{w}x{h}.png")
        wx.close()
    Lt = W.LGeom(1920, 1080, 48)
    wt = make(Lt, "card", own=own)
    settle()
    r5["1920x1032_taskbar"] = {"preset_rects": rects(wt), "central_is_game": wt.centralWidget().geometry() == Lt.game}
    W.save_png(wt, W.OUT / f"{tag}_default_1920x1032.png")
    wt.close()
    res["5_sizes"] = r5

    # 6. local mode: the mask, and a drag that ends over the hole
    wl = make(L, "local", own=own)
    settle()
    m = wl.mask()
    seen = drag(wl, wl.docks["goals"], tp, wl.mapToGlobal(QPoint(1300, 300)), watch=allseen)
    res["6_local"] = {"mask_set": not m.isEmpty(), "mask_contains_game_center": m.contains(L.game.center()),
                      "mask_contains_column": m.contains(QPoint(10, 10)), "drag_to_hole": tl_summary(seen, L)}
    W.save_png(wl, W.OUT / f"{tag}_local_1920x1080.png")
    res["6_all_toplevels_in_this_test"] = tl_summary(allseen, L)

    # 7. WindowDoesNotAcceptFocus
    wl.preset()
    wl.setWindowFlag(Qt.WindowDoesNotAcceptFocus, True)
    wl.show()
    settle()
    seen = drag(wl, wl.docks["goals"], tp, wl.mapToGlobal(QPoint(L.strip.right() - 60, L.strip.center().y())))
    QTest.mouseClick(wl.content["buttons"].btn["Layout"], Qt.LeftButton)
    settle()
    res["7_no_focus"] = {"active_window": wl.isActiveWindow(), "focus_widget": str(QApplication.focusWidget()),
                         "goals_area_after_drag": area_of(wl, "goals"), "menu_opened": wl.menu.isVisible(),
                         "toplevels": tl_summary(seen, L), "mask_kept_after_flag_change": not wl.mask().isEmpty()}
    wl.close()

    # 9. theme probes: pixel colours of the parts against theme.json (a fresh preset; tabs from a tab drop)
    t = W.load_theme()
    win = make(L, "card", own=own)
    settle()
    img = win.grab().toImage()

    def px(p):
        return img.pixelColor(p).name()

    dg = win.docks["title"].geometry()
    hb = win.content["goals"].horizontalHeader()
    b = win.content["buttons"].btn["Abort"]
    probes = {"dock_title": (px(QPoint(dg.x() + 3, dg.y() + 3)), t["strip"]),
              "separator": (px(QPoint(100, win.docks["status"].geometry().bottom() + 2)), t["grey"]),
              "table_header": (px(hb.mapTo(win, QPoint(3, hb.height() // 2))), t["panel"]),
              "button_red": (px(b.mapTo(win, QPoint(8, b.height() // 2))), t["red"]),
              "status": (px(win.content["status"].mapTo(win, QPoint(2, 2))), t["dark"]),
              "log_bg": (px(win.content["log"].mapTo(win, QPoint(600, win.content["log"].height() - 4))), t["base"])}
    g = win.docks["goals"].geometry()
    drag(win, win.docks["combat"], tp, win.mapToGlobal(g.center()))
    settle()
    tabs = [x for x in win.findChildren(QTabBar) if x.isVisible()]
    if tabs:
        img = win.grab().toImage()
        tb = tabs[0]
        probes["tab"] = (px(tb.mapTo(win, QPoint(3, 3))), f"{t['base']} or {t['panel']}")
    res["9_theme_probes"] = {k: {"pixel": v[0], "theme": v[1], "match": v[0] in v[1]} for k, v in probes.items()}
    win.close()
    (W.OUT / f"{tag}_selftest.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))


def main():
    a = W.common_args([x for x in sys.argv[1:] if x != "--own-drag"])
    own = "--own-drag" in sys.argv
    if a.selftest:
        return selftest(own)
    app = QApplication(sys.argv)
    nopop = W.NoPopups()
    app.installEventFilter(nopop)
    L = W.LGeom(a.w, a.h, a.taskbar)
    win = DockDash(L, a.mode, W.load_theme(), W.FIRST, own_drag=own)
    if a.layout:
        win.load(a.layout)
    if a.shot:
        if win.pic is not None:
            W.still(win.pic)
        win.show()
        settle()
        W.save_png(win, a.shot)
        return
    if a.screen is not None:
        win.move(QApplication.screens()[a.screen].geometry().topLeft())
    win.show()
    frames = W.load_frames() if a.mode == "card" else None
    feed = W.SynthFeed(win.content, win.pic, frames)
    if a.cost:
        res = W.run_cost(app, win, feed, win.pic, a.cost)
        res["mode"], res["variant"] = a.mode, "A2" if own else "A"
        (W.OUT / f"docks_cost_{a.mode}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        print(json.dumps(res, indent=1))
        return
    feed.start()
    app.exec()


if __name__ == "__main__":
    main()
