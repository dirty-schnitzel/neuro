"""THE DRAWING: QPainter on a picture in memory, the CPU alone, no graphics card (PLAN-simulator, evidence D: 1.5 to 1.8 ms a picture).

    p = Painter(art)
    p.picture(commands, panel=None, over=None) -> QImage, 1366 x 768, the painter's own: drawn over by the next one. `over(QPainter)` draws on top (a menu)
        (a QGuiApplication has to be there, Qt's "offscreen" platform is enough)
    Panel().get(show)            the status line and what is played, [(QImage, x, y)], drawn anew ten times a second

EVERY PICTURE CARRIES THE WORD SIMULATION: `picture` puts it on last, over everything, and there is no way to draw without it. The planes are cut into pieces of 256 px: empty ones
are left out, full ones copied."""
import json

import numpy as np
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetrics, QGuiApplication, QImage, QPainter

from ..rules import exp_to_next
from ..world import ASSETS
from .art import H, W, Art
from .show import Show

WORD = "SIMULATION"
MARK = (8, 8, 330, 26)                  # x, y, w, h: where the game has its minimap
PLAYED = (8, 34, 330, 22)               # under it: who, where, the seed ...
CHANGED = (8, 56, 330, 20)              # ... and what is not the real game's, a line each
PANEL = (284, 700, 796, 68)             # where the game has its status bar
PIECE = 256
PLATE, WHITE, YELLOW, GREY, GREEN = (28, 30, 38), (255, 255, 255), (255, 200, 60), (190, 192, 200), (150, 220, 160)
FONT = "Segoe UI"


def _image(px: np.ndarray, opaque: bool = False) -> QImage:
    q = QImage(px.data, px.shape[1], px.shape[0], px.strides[0], QImage.Format.Format_RGB32 if opaque else QImage.Format.Format_ARGB32_Premultiplied)
    q.keeps = px                        # (Qt reads the array's own memory)
    return q


def bgr(q: QImage) -> np.ndarray:
    """A picture as an array, a copy."""
    return np.frombuffer(q.constBits(), np.uint8).reshape(q.height(), q.bytesPerLine() // 4, 4)[:, :q.width(), :3].copy()


def font(px: int) -> QFont:
    if QGuiApplication.instance() is None:                                      # (without it Qt ends the process, not a word said)
        raise RuntimeError("no QGuiApplication: make one first")
    if FONT not in QFontDatabase.families():                                    # (Qt's off-screen platform knows no font)
        QFontDatabase.addApplicationFont(r"C:\Windows\Fonts\segoeui.ttf")
    f = QFont(FONT)
    f.setPixelSize(px)
    return f


def plate(size: tuple, texts: list, px: int) -> QImage:
    """A plate with texts on it: [(x, y, text, colour)]."""
    q = QImage(*size, QImage.Format.Format_RGB32)
    q.fill(QColor(*PLATE))
    p = QPainter(q)
    p.setFont(font(px))
    for x, y, text, colour in texts:
        p.setPen(QColor(*colour))
        p.drawText(x, y, text)
    p.end()
    return q


class Painter:
    def __init__(self, art: Art):
        self.img = QImage(W, H, QImage.Format.Format_RGB32)
        self.sprites, self.planes = [_image(p) for p in art.sprites], []
        for px in art.planes:
            grid = {}
            for j in range(0, px.shape[0], PIECE):
                for i in range(0, px.shape[1], PIECE):
                    c = px[j:j + PIECE, i:i + PIECE]
                    if c[..., 3].any():
                        grid[i // PIECE, j // PIECE] = _image(np.ascontiguousarray(c), bool(c[..., 3].min() == 255))
            self.planes.append(grid)
        self.mark = plate(MARK[2:], [(8, 19, f"{WORD} - this is not the game", YELLOW)], 15)

    def picture(self, cmds: list, panel=None, over=None) -> QImage:
        p, opacity = QPainter(self.img), 1.0
        p.fillRect(0, 0, W, H, 0xff000000)
        for c in cmds:
            if c[0] == "s":
                if c[4] != opacity:
                    opacity = c[4]
                    p.setOpacity(opacity)
                p.drawImage(c[2], c[3], self.sprites[c[1]])
                continue
            _, k, x, y = c
            if opacity != 1.0:
                opacity = 1.0
                p.setOpacity(1.0)
            grid = self.planes[k]
            for j in range(max(0, -y // PIECE), (H - 1 - y) // PIECE + 1):
                for i in range(max(0, -x // PIECE), (W - 1 - x) // PIECE + 1):
                    q = grid.get((i, j))
                    if q is not None:
                        p.drawImage(x + i * PIECE, y + j * PIECE, q)
        p.setOpacity(1.0)
        for q, x, y in panel or ():
            p.drawImage(x, y, q)
        if over is not None:
            p.save()
            over(p)
            p.restore()
        p.drawImage(MARK[0], MARK[1], self.mark)
        p.end()
        return self.img


def map_name(map_id: int) -> str:
    return json.loads((ASSETS / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8")).get("name") or str(map_id)


def played(s, seed: int) -> str:
    """Who plays whom, where: the plate under the mark."""
    return f"{s.character.profile}{', the bot' if s.player.name == 'brain' else ''}, {map_name(s.map)}, seed {seed}{'' if s.start is None else f', from floor {s.start}'}"


def changes(s, rest: str = "Esc, the page Play", first_of_all: str = "", taken: int = 0) -> list:
    """What is not the real game's, as lines that fit the plate: [(text, does a change begin with it)]. More than the picture has room for: the last line says how many, and where they
    are told (`rest`). `first_of_all`: a line before them. `taken`: lines of the room that are something else's."""
    fm, out = QFontMetrics(font(13)), []
    for text in ([first_of_all] if first_of_all else []) + s.changed():
        line, first = "", True
        for word in text.split(" "):
            t = f"{line} {word}" if line else word
            if line and fm.horizontalAdvance(t) > CHANGED[2] - 28:
                out.append((line, first))
                line, first = word, False
            else:
                line = t
        out.append((line, first))
    most = (PANEL[1] - CHANGED[1]) // CHANGED[3] - taken
    return out if len(out) <= most else [*out[:most - 1], (f"... and {len(out) - most + 1} lines more: {rest}", True)]


def lines(show: Show) -> list:
    """The status line's texts: HP, MP, the hunt so far, the buffs (how long they run, or are not ready)."""
    u, t = show.w.us(), max(show.t, 1e-6)
    buffs = [f"{n} {v - show.t:.0f} s" if v < 1e9 else n for n, v in u.buffs.items()] + [f"({n} in {v - show.t:.0f} s)" for n, v in u.ready.items() if n not in u.buffs]
    return [f"HP  {u.hp} / {u.hp_max}", f"MP  {u.mp} / {u.mp_max}", f"level {u.level} {100 * u.into / exp_to_next(u.level):.1f} %    EXP {u.exp:,}    kills {show.kills}    {u.exp / t * 3600:,.0f} EXP an hour    {int(t // 60)}:{int(t % 60):02d}",
            "    ".join(buffs) or "no buffs", "    ".join(f"{show.w.sheet.potions[k].name} {n}" for k, n in u.potions.items())]


class Panel:
    EVERY_S = 0.1

    def __init__(self, note: str = "", **changed):
        """`note`: a line under who plays; `changed`: for `changes`."""
        self.note = note
        self.said, self.at, self.of, self.images, self.changed = ("", -9.0), -9.0, None, [], changed

    def say(self, text: str, t: float) -> None:
        """A line of the program's own, for three seconds."""
        self.said, self.at = (text, t), -9.0

    def pressed(self, w, role: str, t: float) -> None:
        """He is about to press that key at t: why nothing will come of it."""
        u, name = w.us(), role.split(":")[-1]
        if role == "attack" and u.stars is not None and u.stars < w.sheet.throws:
            self.say("no throwing stars left", w.t)
        elif role == "attack" and u.mp < w.sheet.cost:
            self.say("not enough MP", w.t)
        if role.startswith("buff:") and name in u.ready:
            self.say(f"{name}: {u.ready[name] - t:.0f} s of its cooldown left", w.t)

    def news(self, events) -> None:
        for e in events:
            if e.what == "level":
                self.say(f"level {e.level}", e.t)

    def get(self, show: Show, more: str = "") -> list:
        t, w = show.t, show.w
        if self.of is not show:
            s = w.settings
            self.fixed = [(plate(CHANGED[2:], [(8 if first else 20, 15, line, YELLOW)], 13), CHANGED[0], CHANGED[1] + i * CHANGED[3])
                          for i, (line, first) in enumerate(changes(s, taken=bool(self.note), **self.changed), bool(self.note))]
            self.fixed.append((plate(PLAYED[2:], [(8, 15, played(s, w.seed), GREY)], 13), *PLAYED[:2]))
            if self.note:
                self.fixed.append((plate(CHANGED[2:], [(8, 15, self.note, GREY)], 13), *CHANGED[:2]))
            self.of, self.at = show, -9.0
        if not 0 <= t - self.at < self.EVERY_S:
            self.at = t
            u, (hp, mp, hunt, buffs, potions) = w.us(), lines(show)
            q = QImage(*PANEL[2:], QImage.Format.Format_RGB32)
            q.fill(QColor(*PLATE))
            p = QPainter(q)
            p.setFont(font(14))
            for i, (text, have, most, colour) in enumerate(((hp, u.hp, u.hp_max, (200, 50, 60)), (mp, u.mp, u.mp_max, (50, 100, 220)))):
                p.fillRect(8 + i * 190, 8, 182, 20, QColor(60, 62, 72))
                p.fillRect(8 + i * 190, 8, round(182 * have / most), 20, QColor(*colour))
                p.setPen(QColor(*WHITE))
                p.drawText(14 + i * 190, 23, text)
            p.drawText(396, 23, hunt)
            p.setPen(QColor(*GREEN))
            p.drawText(8, 53, buffs)
            text, since = self.said
            p.setPen(QColor(*(YELLOW if t - since < 3.0 else GREY)))
            p.drawText(396, 53, text if t - since < 3.0 else f"{potions}    {more}")
            p.end()
            self.images = [(q, PANEL[0], PANEL[1]), *self.fixed]
        return self.images
