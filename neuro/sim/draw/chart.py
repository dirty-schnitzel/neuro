"""AN EXPERIMENT AS A PICTURE beside its table (experiment.py `tell`; the app shows it): every run a dot, where the time goes, and, of two settings, every figure's difference with its
95 % interval. Pillow alone, WIDE px wide, so that the app shows it 1:1."""
import math

from PIL import Image, ImageDraw

from .table import BACK, INK, LINE, MARK, SOFT, _font

WIDE, PAD = 980, 20
SIDES = ((0, 113, 194), (217, 95, 2))   # A blue, B orange: each also has its name beside it
GREY, SAME = (150, 154, 162), (120, 124, 132)
PLOTS = ("kills an hour", "EXP an hour", "casts a kill", "touches a kill", "hits a minute", "mobs in view")
TIME = ("shooting, % of the time", "travelling, %", "walking up, %", "waiting, %", "on ropes, %", "else, %")
MOST = 60.0                             # %: a difference further off is drawn at the edge, with an arrow


def ticks(lo: float, hi: float, n: int = 4) -> list:
    """Round numbers over a span."""
    if hi <= lo:
        return [lo]
    raw = (hi - lo) / n
    step = 10 ** math.floor(math.log10(raw))
    step = next(step * k for k in (1, 2, 5, 10) if step * k >= raw)
    v, out = math.ceil(lo / step - 1e-9) * step, []
    while v <= hi + 1e-9 * step:
        out.append(0.0 if abs(v) < step * 1e-9 else v)
        v += step
    return out


class Sheet:
    def __init__(self, h: int):
        self.im = Image.new("RGB", (WIDE, h), BACK)
        self.d = ImageDraw.Draw(self.im)
        self.f = {(b, px): _font("segoeuib.ttf" if b else "segoeui.ttf", px) for b in (False, True) for px in (12, 13, 15, 20)}

    def text(self, x, y, t, ink=INK, px=13, bold=False, at="la") -> None:
        self.d.text((x, y), t, ink, self.f[bold, px], anchor=at)


def _span(v: list) -> tuple:
    lo, hi = min(v), max(v)
    room = (hi - lo) * 0.06 or abs(hi) * 0.1 or 1.0
    return lo - room, hi + room


def _dots(s: Sheet, box: tuple, name: str, sides: list, places: int) -> None:
    """One figure: a row a setting, each run a dot, its mean a stroke."""
    x0, y0, x1 = box
    s.text(x0, y0, name, px=13, bold=True)
    every = [v for _, q in sides for v in q]
    if not every:
        s.text(x0, y0 + 24, "no run has it", SOFT)
        return
    lo, hi = _span(every)
    left = x0 + (26 if len(sides) > 1 else 0)
    at = lambda v: left + 6 + (v - lo) / (hi - lo) * (x1 - 66 - left)                                                       # noqa: E731
    bottom = y0 + 26 + 24 * len(sides)
    for t in ticks(lo, hi):
        s.d.line((at(t), y0 + 24, at(t), bottom), LINE)
        s.text(at(t), bottom + 2, f"{t:,.{max(0, min(places, 3 - math.floor(math.log10(abs(t))) if t else 0))}f}" if t else "0", SOFT, 12, at="ma")
    for i, (who, q) in enumerate(sides):
        y = y0 + 38 + 24 * i
        if len(sides) > 1:
            s.text(x0, y, who, px=13, bold=True, at="lm")
        soft = tuple((c + 2 * 255) // 3 for c in SIDES[i])
        for k, v in enumerate(q):
            dy = (k * 7) % 11 - 5                       # (so that equal ones lie beside each other)
            s.d.ellipse((at(v) - 4, y + dy - 4, at(v) + 4, y + dy + 4), soft, BACK)
        if q:
            m = sum(q) / len(q)
            s.d.rectangle((at(m) - 1, y - 11, at(m) + 1, y + 11), SIDES[i])
            s.text(x1, y, f"{m:,.{places}f}", px=13, bold=True, at="rm")


def _times(s: Sheet, y: int, sides: list, t: dict) -> int:
    s.text(PAD, y, "Where the time goes, % of the hunting time", px=15, bold=True)
    y += 26
    for name in TIME:
        s.text(PAD, y + (7 * len(sides)), name.split(",")[0], px=13, at="lm")
        for i, who in enumerate(sides):
            e = t[None, name]["each"][i]
            v, yy = 0.0 if e is None else e["mean"], y + 14 * i
            x = 150 + v / 100 * (WIDE - PAD - 230)
            s.d.rounded_rectangle((150, yy + 1, max(152, x), yy + 12), 3, SIDES[i], corners=(False, True, True, False))
            s.text(max(152, x) + 7, yy + 7, f"{v:.1f}{f'  {who}' if len(sides) > 1 else ''}", SOFT, 12, at="lm")
        y += 14 * len(sides) + 7
    return y


def _forest(s: Sheet, y: int, t: dict) -> int:
    """B less A in % of A, with the interval; a figure that is different with all of them asked at once in blue and bold."""
    s.text(PAD, y, "What B changes, in % of A, with the 95 % interval", px=15, bold=True)
    s.text(PAD, y + 20, "Blue and bold: DIFFERENT with all the figures asked at once. Grey: it may be luck.", SOFT, 12)
    y += 44
    rows = [(k, q["difference"]) for (g, k), q in t.items() if g is None and q["difference"] and q["difference"]["of"]]
    if not rows:
        s.text(PAD, y, "nothing to compare yet", SOFT)
        return y + 20
    far = min(MOST, max(5.0, max(abs(v) for _, d in rows for v in d["of"][1:] if math.isfinite(v))))
    x0, x1 = 270, WIDE - 230
    at = lambda v: x0 + (min(max(v, -far), far) + far) / (2 * far) * (x1 - x0)                                              # noqa: E731
    bottom = y + 19 * len(rows)
    for v in ticks(-far, far, 6):
        s.d.line((at(v), y - 4, at(v), bottom), GREY if v == 0 else LINE)
        s.text(at(v), bottom + 3, f"{v:+g} %" if v else "0", SOFT, 12, at="ma")
    for k, d in rows:
        m, lo, hi = d["of"]
        ink, mid = SIDES[0] if d["different"] else SAME, y + 8
        s.text(PAD, mid, k, px=13, bold=d["different"], at="lm")
        s.d.line((at(lo), mid, at(hi), mid), ink, 2)
        for v, way in ((lo, -1), (hi, 1)):
            if abs(v) > far:
                x = at(v)
                s.d.polygon(((x + 6 * way, mid), (x, mid - 4), (x, mid + 4)), ink)
        if abs(m) <= far:
            s.d.ellipse((at(m) - 4, mid - 4, at(m) + 4, mid + 4), ink, BACK)
        s.text(WIDE - PAD, mid, f"{m:+.1f} %  [{lo:+.1f}, {hi:+.1f}]", INK if d["different"] else SOFT, 13, d["different"], "rm")
        y += 19
    return y + 22


def save(path, title: str, notes: list, rows: list, t: dict, names: list, places: dict) -> None:
    """`rows`, `t`, `names`: experiment.py's; `places`: a figure's decimals. `notes`: as the table's."""
    s = Sheet(6000)
    s.text(PAD, 14, title, px=20, bold=True)
    s.text(WIDE - PAD, 18, "SIMULATION - this is not the game", MARK, 15, True, "ra")
    y = 46
    for text, warns in notes:
        for line in _wrapped(s, text, 13, warns):
            s.text(PAD, y, line, MARK if warns else SOFT, 13, warns)
            y += 18
    y += 14
    good, h = [r for r in rows if r["error"] is None], 26 + 24 * len(names) + 34
    s.text(PAD, y, "Every run a dot, the stroke their mean", px=15, bold=True)
    y += 28
    for n, k in enumerate(PLOTS):
        sides = [(name, [r["figures"][k] for r in good if r["setting"] == name and r["figures"].get(k) is not None]) for name in names]
        x = PAD + (n % 2) * (WIDE // 2)
        _dots(s, (x, y + n // 2 * h, x + WIDE // 2 - 2 * PAD), k, sides, places[k])
    y += (len(PLOTS) + 1) // 2 * h + 6
    y = _times(s, y, names, t) + 16
    if len(names) == 2:
        y = _forest(s, y, t)
    s.im.crop((0, 0, WIDE, y + 10)).save(path)


def _wrapped(s: Sheet, text: str, px: int, bold: bool) -> list:
    out, line = [], ""
    for w in text.split(" "):
        if line and s.f[bold, px].getlength(f"{line} {w}") > WIDE - 2 * PAD:
            out.append(line)
            line = w
        else:
            line = f"{line} {w}" if line else w
    return [*out, line]
