"""The bot's boxes as the dashboard draws them on the game's picture (PLAN-dashboard.md D5, step 5) - no Qt and no GPU here.

    shapes(draw, on)             the snapshot's `draw` list (draw.py: what the bot says, frame coordinates) and the layers
                                 that are on -> the shapes drawn, in the order they are drawn: tuples of whole numbers
        ("floor", x, y, x, y, ...)                 the floor under us
        ("throw", x0, top, bottom, x1, top, bottom)   the throw area, its near and its far edge
        ("mob", id, state, left, top, right, bottom)  state: draw.KEPT / SEEN / DYING
        ("goto", x, y, dx, dy)                     the place it is heading for; off the picture: the mark at its edge, on
                                                   that side (dx, dy: -1 / 0 / +1, both 0 = the place itself)
        ("target", id, left, top, right, bottom)   the target's box in place of its mob's
        ("us", x, y, facing)                       our feet and the side we believe we face
    triangles(shapes, colours)   -> float32 (n, 8): x, y in the picture's px, u, v in the digits' picture (u < 0: a plain
                                 colour), r, g, b, a: three a triangle, for overlay.Overlay

THE LOOK is the approved mock-up's (mockup14_1920x1080_boxes.png): every line has a dark edge; a remembered mob's box is
dashed, a dying one's grey; each box carries the mob's number, the one Combat's table names its target by. THE LAYERS
(`LAYERS`): what each is called and its colour, a name of the theme; at the board's opening none is on (`OPEN`; the user,
2026-12-25: "default all off")."""
import numpy as np

from .draw import DYING, KEPT, PLAY_H, PLAY_W

LAYERS = (("mobs", "Mobs", "white"), ("us", "Us", "cyan"), ("target", "Target", "yellow"), ("throw", "Throw area", "blue_top"),
          ("goto", "Heading", "accent"), ("floor", "Floor", "green"))
OPEN = {name: False for name, _, _ in LAYERS}
EDGE = 18                                       # the heading's mark at the picture's edge: its middle this far inside
DIGIT_W, DIGIT_H, DIGITS = 8, 13, "0123456789"  # the digits' picture: ten cells side by side (overlay.digits)
RING = [(6.0 * np.cos(a), 3.0 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 13)]
DASH = 6


def shapes(draw: dict | None, on: dict) -> list:
    if not draw:
        return []
    out, mobs, target = [], draw.get("mobs") or (), draw.get("target") if on["target"] else None
    if on["floor"] and draw.get("floor"):
        out.append(("floor", *draw["floor"]))
    if on["throw"] and draw.get("throw"):
        out.append(("throw", *draw["throw"]))
    if on["mobs"]:
        out += [("mob", m[0], m[5], *m[1:5]) for m in mobs if m[0] != target]
    if on["goto"] and draw.get("goto"):
        out.append(("goto", *at_edge(*draw["goto"][:2])))
    out += [("target", m[0], *m[1:5]) for m in mobs if m[0] == target]
    if on["us"] and draw.get("us"):
        out.append(("us", *draw["us"]))
    return out


def at_edge(x: int, y: int) -> tuple:
    """(x, y, 0, 0) of a place on the picture; off it the nearest point of its edge and the side it lies on."""
    dx, dy = (x >= PLAY_W) - (x < 0), (y >= PLAY_H) - (y < 0)
    if not dx and not dy:
        return x, y, 0, 0
    return min(max(x, EDGE), PLAY_W - EDGE), min(max(y, EDGE), PLAY_H - EDGE), dx, dy


class Pen:
    """Collects four-cornered pieces; `q`: 8 numbers (the corners in turn), 4 (the digits' picture: left, top, right,
    bottom; -1: none), 4 (the colour)."""

    def __init__(self, colours):
        self.q = []
        self.c = colours

    def colour(self, name, alpha=1.0):
        return (*self.c[name], alpha)

    def quad(self, *xy, col):
        self.q.append((*xy, -1.0, -1.0, -1.0, -1.0, *col))

    def rect(self, x0, y0, x1, y1, col):
        self.quad(x0, y0, x1, y0, x1, y1, x0, y1, col=col)

    def box(self, x0, y0, x1, y1, w, col, dash=0):
        """A box's lines, `w` px wide, inside its corners; `dash`: broken into pieces of so many px."""
        for a0, b0, a1, b1, flat in ((x0, y0, x1, y0 + w, True), (x0, y1 - w, x1, y1, True),
                                     (x0, y0 + w, x0 + w, y1 - w, False), (x1 - w, y0 + w, x1, y1 - w, False)):
            if not dash:
                self.rect(a0, b0, a1, b1, col)
            elif flat:
                for x in range(int(a0), int(a1), 2 * dash):
                    self.rect(x, b0, min(x + dash, a1), b1, col)
            else:
                for y in range(int(b0), int(b1), 2 * dash):
                    self.rect(a0, y, a1, min(y + dash, b1), col)

    def line(self, x0, y0, x1, y1, w, col):
        d = max(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5, 1e-6)
        nx, ny = (y0 - y1) * w / (2 * d), (x1 - x0) * w / (2 * d)
        self.quad(x0 + nx, y0 + ny, x1 + nx, y1 + ny, x1 - nx, y1 - ny, x0 - nx, y0 - ny, col=col)

    def lines(self, pts, w, col, edge):
        """A line through the points with its dark edge under it."""
        for k, c in ((w + 2, edge), (w, col)):
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                self.line(x0, y0, x1, y1, k, c)

    def arrow(self, x, y, dx, dy, r, col):
        """A filled arrow head: its tip `r` px from (x, y) to the side (dx, dy)."""
        d = (dx * dx + dy * dy) ** 0.5
        ux, uy = dx / d, dy / d
        self.quad(x + r * ux, y + r * uy, x - r * uy - r * ux * 0.6, y + r * ux - r * uy * 0.6,
                  x + r * uy - r * ux * 0.6, y - r * ux - r * uy * 0.6, x + r * ux, y + r * uy, col=col)

    def number(self, n, x, y, col):
        """A number in the digits' picture's own px, its bottom left at (x, y)."""
        y = max(y, DIGIT_H)
        for ch in str(n):
            k = DIGITS.index(ch) * DIGIT_W
            self.q.append((x, y - DIGIT_H, x + DIGIT_W, y - DIGIT_H, x + DIGIT_W, y, x, y, float(k), 0.0,
                           float(k + DIGIT_W), float(DIGIT_H), *col))
            x += DIGIT_W - 1

    def array(self) -> np.ndarray:
        if not self.q:
            return np.zeros((0, 8), np.float32)
        q = np.array(self.q, np.float32)
        n = len(q)
        v = np.empty((n, 4, 8), np.float32)
        v[:, :, :2] = q[:, :8].reshape(n, 4, 2)
        v[:, :, 2] = q[:, [8, 10, 10, 8]]
        v[:, :, 3] = q[:, [9, 9, 11, 11]]
        v[:, :, 4:] = q[:, None, 12:]
        return v[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 8)


def triangles(shapes: list, colours: dict) -> np.ndarray:
    """`colours`: a theme name -> (r, g, b), 0..1 (`rgb`)."""
    p = Pen(colours)
    edge = p.colour("black", 0.82)
    for s in shapes:
        kind, a = s[0], s[1:]
        if kind == "floor":
            p.lines(list(zip(a[::2], a[1::2])), 2, p.colour("green"), edge)
        elif kind == "throw":
            x0, t0, b0, x1, t1, b1 = a
            p.quad(x0, t0, x1, t1, x1, b1, x0, b0, col=p.colour("blue", 0.24))
            p.lines([(x0, t0), (x1, t1), (x1, b1), (x0, b0), (x0, t0)], 1, p.colour("blue_top"), edge)
        elif kind in ("mob", "target"):
            state = a[1] if kind == "mob" else None
            x0, y0, x1, y1 = a[-4:]
            col = p.colour("yellow" if kind == "target" else "chat_light" if state == DYING else "white",
                           0.75 if state in (KEPT, DYING) else 1.0)
            w, dash = 2, DASH if state == KEPT else 0
            p.box(x0 - 1, y0 - 1, x1 + 1, y1 + 1, w + 2, (*edge[:3], edge[3] * (0.5 if dash else 1.0)), 0)
            p.box(x0, y0, x1, y1, w, col, dash)
            p.number(a[0], x0, y0 - 2, col)
        elif kind == "goto":
            x, y, dx, dy = a
            if dx or dy:
                p.arrow(x, y, dx, dy, 15, edge)
                p.arrow(x, y, dx, dy, 11, p.colour("accent"))
            else:                               # a mark over the place, its tip on the floor there
                p.arrow(x, y - 15, 0, 1, 15, edge)
                p.arrow(x, y - 14, 0, 1, 11, p.colour("accent"))
        elif kind == "us":
            x, y, side = a
            pts = [(x + u, y + v) for u, v in RING]
            head = [[(x + 9 * side, y - 45), (x + 14 * side, y - 40), (x + 9 * side, y - 35)],
                    [(x, y - 40), (x + 14 * side, y - 40)]] if side else []
            for line in (pts, [(x, y - 4), (x, y - 41)], *head):
                p.lines(line, 2, p.colour("cyan"), edge)
    return p.array()


def rgb(theme: dict) -> dict:
    """The theme's colours as (r, g, b), 0..1."""
    return {k: tuple(int(v[i:i + 2], 16) / 255 for i in (1, 3, 5)) for k, v in theme.items()
            if isinstance(v, str) and v.startswith("#")}
