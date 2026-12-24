"""Movement plan, question Q7: two picture sheets of the exact spots the user is asked about on Transfer Area, from K2
(20261222_173034_card#0). CPU only; needs K2's kept replay and the main folder's assets/scene.

    python tools/nav/mv_q7_sheet.py          # -> Q7/q7_1_floor161.png, Q7/q7_2_ramp279.png

A map place is put on a frame by the frame's own scene camera from the kept replay (cam = the map px of the screen's
corner): screen = map - cam. The overview is the client's own map picture (scene.png, corner x0 / y0 in scene.json).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.argv = sys.argv[:1]                                       # the imported libraries read argv
for p in (ROOT / "tools" / "perc", ROOT / "tools" / "nav", ROOT / "tools" / "brain", ROOT):
    sys.path.insert(0, str(p))
import mv_i0_card as I  # noqa: E402

I.register("K2")
import frames as fr  # noqa: E402
from mv_e_lib import load  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\Q7")
SCENE = Path(r"C:\Users\Yoav\dev\neuro\assets\scene\10003062")
W, GAP, HEAD = 1920, 14, 74
YEL, GRN, RED, CYA, WHT = (255, 225, 60), (90, 255, 110), (255, 70, 70), (90, 220, 255), (245, 245, 245)
VIEW = (-330, -240, 1140, 1270)                               # the overview's part of the map


def font(n, bold=True):
    return ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf", n)


def text(d, xy, s, size=20, col=WHT, anchor="la"):
    """text on a dark plate"""
    f = font(size)
    b = d.multiline_textbbox(xy, s, font=f, anchor=anchor, spacing=5)
    d.rectangle((b[0] - 6, b[1] - 4, b[2] + 6, b[3] + 5), fill=(15, 15, 15))
    d.multiline_text(xy, s, font=f, fill=col, anchor=anchor, spacing=5)


def arrow(d, a, b, col=RED, w=5):
    a, b = np.array(a, float), np.array(b, float)
    u = (b - a) / np.hypot(*(b - a))
    n = np.array([-u[1], u[0]])
    d.line((*a, *(b - u * 14)), fill=col, width=w)
    d.polygon([tuple(b), tuple(b - u * 20 + n * 10), tuple(b - u * 20 - n * 10)], fill=col)


class Pic:
    """a picture with map coordinates: corner (x0, y0) in map px, scale s"""

    def __init__(self, im, x0, y0, s=1.0):
        self.im, self.x0, self.y0, self.s = im, x0, y0, s
        self.d = ImageDraw.Draw(im)

    def P(self, x, y):
        return (x - self.x0) * self.s, (y - self.y0) * self.s

    def crop(self, x0, y0, x1, y1, s):
        a, b = self.P(x0, y0), self.P(x1, y1)
        im = self.im.crop((round(a[0]), round(a[1]), round(b[0]), round(b[1])))
        size = round((x1 - x0) * s), round((y1 - y0) * s)
        return Pic(im.resize(size, Image.NEAREST if s >= self.s * 2 else Image.LANCZOS), x0, y0, s)


u = load("K2")
g = u.g
run = Path(u.c.dir)
video = fr.video(run)


def frame(i):
    c = u.c.cam[i]
    f = fr.picture(run, fr.name_of(video.n[i]))
    me = u.c.me[i]
    print(f"frame {video.n[i]} t {u.T[i]:.2f} s cam ({c[0]:.0f}, {c[1]:.0f}) our feet on the map ({me[0]:.0f}, {me[1]:.0f}), "
          f"on screen ({me[0] - c[0]:.0f}, {me[1] - c[1]:.0f})")
    return Pic(Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB)), float(c[0]), float(c[1]))


def scene():
    m = json.loads((SCENE / "scene.json").read_text(encoding="utf-8"))
    im = Image.open(SCENE / "scene.png").convert("RGBA")
    bg = Image.new("RGBA", im.size, (62, 66, 74, 255))
    bg.alpha_composite(im)
    return Pic(bg.convert("RGB"), m["x0"], m["y0"])


def sheet(title, sub, big, side, note, low, path):
    """big: 1366 x 768 frame; side: the overview (540 wide); note under it; low: [(caption, picture)] in one row"""
    h = max(p.im.height for _, p in low)
    im = Image.new("RGB", (W, HEAD + 768 + GAP + 34 + h + GAP), (30, 32, 36))
    d = ImageDraw.Draw(im)
    d.text((10, 6), title, font=font(30), fill=YEL)
    d.text((10, 44), sub, font=font(19, False), fill=WHT)
    im.paste(big.im, (0, HEAD))
    im.paste(side.im, (1366 + GAP, HEAD))
    d.multiline_text((1366 + GAP, HEAD + side.im.height + 10), note, font=font(18, False), fill=WHT, spacing=6)
    x = 0
    for cap, p in low:
        d.text((x + 6, HEAD + 768 + GAP + 5), cap, font=font(19), fill=CYA)
        im.paste(p.im, (x, HEAD + 768 + GAP + 34))
        x += p.im.width + GAP
    im.save(path)
    print(path, im.size)


def overview(x, y, label, lxy):
    p = scene().crop(*VIEW, 540 / (VIEW[2] - VIEW[0]))
    a = p.P(x, y)
    p.d.ellipse((a[0] - 24, a[1] - 24, a[0] + 24, a[1] + 24), outline=RED, width=5)
    text(p.d, lxy, label, 18, RED)
    text(p.d, (6, 6), "The whole map", 18)
    return p


def spot1():
    i, X, Y = 101499, 569, 323
    big = frame(i)
    zoom = big.crop(X - 160, Y - 115, X + 160, Y + 101, 3)
    a = big.P(X, Y)
    text(big.d, (a[0] + 90, a[1] + 62), "HERE: the railway floor where the long ladder starts.\n"
         "Does DOWN + JUMP drop through this floor?", 23, YEL)
    arrow(big.d, (a[0] + 84, a[1] + 84), (a[0] + 16, a[1] + 5))
    # zoom
    l, r = zoom.P(X - 160, Y), zoom.P(X + 160, Y)
    zoom.d.line((*l, *r), fill=GRN, width=2)
    text(zoom.d, (10, l[1] + 12), "green = the line we stand on\n(floor 161)", 19, GRN)
    b = zoom.P(X, Y)
    zoom.d.line((b[0], b[1] - 8, b[0], b[1] + 8), fill=RED, width=3)
    text(zoom.d, (b[0] + 130, b[1] + 110), "the spot (x 569) =\ntop of the long ladder", 19, RED)
    arrow(zoom.d, (b[0] + 126, b[1] + 120), (b[0] + 5, b[1] + 6))
    # what lies below
    low = scene().crop(100, 285, 1125, 1005, 0.9)
    t, e = low.P(X, Y), low.P(X, 913)
    text(low.d, (t[0] - 24, t[1] + 14), "floor 161, the spot", 18, RED, "ra")
    low.d.ellipse((t[0] - 12, t[1] - 12, t[0] + 12, t[1] + 12), outline=RED, width=4)
    arrow(low.d, (t[0] + 34, t[1] + 8), (e[0] + 34, e[1] - 2), YEL, 3)
    text(low.d, (t[0] + 48, t[1] + 120), "straight below: 590 px\nto the next floor (29)", 18, YEL)
    sheet("1. Transfer Area: the railway floor at the top of the long ladder. Does DOWN + JUMP drop through it?",
          f"Your recording of 2026-12-22 17:30, {int(u.T[i] // 60)}:{u.T[i] % 60:04.1f}, frame {i}. You are standing on the spot. "
          "In our map data: floor 161, x 569.",
          big, overview(X, Y, "the spot", (384, 196)),
          "The client's files mark this WHOLE railway floor\n\"no falling down\" (forbidFallDown), wall to wall,\n"
          "not only the spot at the ladder.\n\n"
          "At the ladder itself DOWN may just grab the ladder,\nso a try a few steps beside it shows it better.",
          [("Zoom x3 of the same frame", zoom), ("What lies below it (the map's own picture)", low)], OUT / "q7_1_floor161.png")


def spot2():
    i, X, Y, F = 78870, 304, 961, 973
    big = frame(i)
    ramp = g.platforms[279].segs[0]

    def lines(p, w):
        p.d.line((*p.P(-90, F), *p.P(335, F)), fill=GRN, width=w)
        p.d.line((*p.P(ramp.x1, ramp.y1), *p.P(ramp.x2, ramp.y2)), fill=CYA, width=w)
    zoom = big.crop(X - 105, Y - 95, X + 133, Y + 67, 4)
    a = big.P(X, Y)
    text(big.d, (a[0] - 560, a[1] + 104), "HERE: the low end of the metal ramp.\n"
         "Walking RIGHT with no jump: does it carry us up the ramp?", 23, YEL)
    arrow(big.d, (a[0] - 60, a[1] + 100), (a[0] - 2, a[1] + 17))
    lines(zoom, 3)
    e, f = zoom.P(X, Y), zoom.P(X, F)
    zoom.d.line((*e, *f), fill=RED, width=5)
    text(zoom.d, (e[0] + 40, f[1] + 60), "the step: the ramp's low end is\n12 px above the floor's line", 19, RED)
    arrow(zoom.d, (e[0] + 60, f[1] + 56), (e[0] + 6, (e[1] + f[1]) / 2 + 4), RED, 3)
    text(zoom.d, (10, f[1] + 14), "green = the floor's line (floor 74)", 19, GRN)
    text(zoom.d, (zoom.im.width - 10, 12), "blue = the ramp's line (ramp 279)", 19, CYA, "ra")
    # the user's own walk past the low end: 4 frames in one picture, 2 x 2
    four = Image.new("RGB", (950, 648), (30, 32, 36))
    for k, j in enumerate((100309, 100315, 100321, 100327)):
        s = frame(j).crop(X - 97, Y - 90, X + 139, Y + 70, 2)
        lines(s, 1)
        m = s.P(*u.c.me[j])
        s.d.ellipse((m[0] - 4, m[1] - 4, m[0] + 4, m[1] + 4), fill=RED)
        text(s.d, (8, 8), f"{int(u.T[j] // 60)}:{u.T[j] % 60:05.2f}  feet {abs(u.c.me[j][0] - X):.0f} px "
             f"{'before' if u.c.me[j][0] < X else 'past'} the low end", 16)
        four.paste(s.im, ((k % 2) * 478, (k // 2) * 326))
    side = overview(X, Y, "the spot", (118, 408))
    t = side.P(579, 0)
    side.d.ellipse((t[0] - 18, t[1] - 18, t[0] + 18, t[1] + 18), outline=YEL, width=3)
    text(side.d, (t[0] + 26, t[1] - 34), "its twin", 18, YEL)
    sheet("2. Transfer Area: the low end of the metal ramp. Does plain WALKING carry us up it, or is a jump needed?",
          f"Your recording of 2026-12-22 17:30, {int(u.T[i] // 60)}:{u.T[i] % 60:04.1f}, frame {i}. You are standing just left of it. "
          "In our map data: floor 74, ramp 279, x 304.",
          big, side,
          "The lower half of the map: the ramp from the lowest\nscaffold floor (74) up to the next one on the right (29).\n"
          "The floor itself goes on 31 px under the ramp.\n\n"
          "Its twin in the upper half is mirrored: ramp 280,\nwalking LEFT along floor 66 past x 579.",
          [("Zoom x4 of the same frame, our map data's lines drawn over it", zoom),
           ("Your own walk to the right, RIGHT held (red dot = our reading of your feet)", Pic(four, 0, 0))],
          OUT / "q7_2_ramp279.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    spot1()
    spot2()
