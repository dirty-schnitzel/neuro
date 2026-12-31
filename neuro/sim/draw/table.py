"""A table of text as a picture (an experiment's: experiment.py). Pillow alone: nothing of the game's pictures is needed."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONTS = Path(r"C:\Windows\Fonts")
INK, SOFT, LINE, BACK, MARK = (30, 30, 34), (110, 112, 120), (222, 224, 228), (255, 255, 255), (176, 58, 20)
PX, ROW, PAD = 15, 23, 22


def _font(name: str, px: int):
    try:
        return ImageFont.truetype(str(FONTS / name), px)
    except OSError:
        return ImageFont.load_default(px)


def save(path, title: str, notes: list, head: list, rows: list) -> None:
    """`notes`: [(text, is it a warning)] under the title. `rows`: lists as long as `head`; one of a single text is a heading. A last cell that is not empty makes its row bold."""
    plain, bold, big = _font("segoeui.ttf", PX), _font("segoeuib.ttf", PX), _font("segoeuib.ttf", PX + 5)
    full = [r for r in rows if len(r) > 1]
    wide = [max(bold.getlength(str(r[i])) for r in [head, *full]) + 26 for i in range(len(head))]
    w = int(max(sum(wide), *(plain.getlength(t) for t, _ in notes), big.getlength(title)) + 2 * PAD)
    h = 2 * PAD + 34 + ROW * (len(notes) + len(rows) + 1) + 14
    im = Image.new("RGB", (w, h), BACK)
    d = ImageDraw.Draw(im)
    d.text((PAD, PAD), title, INK, big)
    y = PAD + 34
    for text, warns in notes:
        d.text((PAD, y), text, MARK if warns else SOFT, bold if warns else plain)
        y += ROW
    y += 14

    def line(cells, font, ink):
        x = PAD
        for i, c in enumerate(cells):
            d.text((x, y) if i == 0 else (x + wide[i] - 26, y), str(c), ink, font, anchor=None if i == 0 else "ra")
            x += wide[i]
    line(head, bold, INK)
    for r in rows:
        y += ROW
        d.line((PAD, y - 2, w - PAD, y - 2), LINE)
        if len(r) == 1:
            d.text((PAD, y), r[0], SOFT, bold)
        else:
            line(r, bold if r[-1] else plain, INK)
    im.save(path)
