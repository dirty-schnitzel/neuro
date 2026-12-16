"""8-bit text art (map_graph.py --8bit, half blocks) -> PNG, and the title widget's map sheet.

The art is the draw-map skill's: two pixel rows per text line in half blocks (full block, upper half, lower half).
render() turns it into blocks of `cell` screen pixels; the 3 x 3 rings of the graph art (= platforms) are found
again in the pixels and can take their own colour (`plat`), lines (= moves) take `move`; an optional 1-cell
drop shadow (`shadow`) sits down-right of every lit pixel. Colours are a dict (#rrggbb), the placeholders below
until the dashboard's palette is measured.

footholds_art() is an extra kind, not map_graph's: the map's real platforms as bars (navmap's platforms, their
real extent, level at their middle's height) and its ropes / ladders (map.json ladderRopes) as dotted columns,
one scale for both axes, in the same half-block text format.

  python tools/dash/title/title_art.py sheet [--maps DIR] [--width 540] [--max-h 320] [--colors base=#F4F4F4,ink=#222222,...]
  python tools/dash/title/title_art.py png ART.txt OUT.png [--width 540] [--max-h 320] [--colors ...] [--no-shadow]
  python tools/dash/title/title_art.py footholds MAP_ID OUT.txt [--height 30]

`sheet` writes footholds art for the three Henesys Hunting Grounds into DIR (default the corpus's
work/dashboard-plan/title/maps), renders every DIR/*.txt to DIR/png/<name>.png with the largest whole cell that
fits --width x --max-h (the widget's box) and puts them, labelled, on DIR/maps_sheet.png. Run with the main
folder's .venv python from the worktree's root.
"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\title\maps")
PALETTE = {"base": "#F4F4F4", "ink": "#222222", "grey": "#9A9A9A", "light": "#D8D8D8",
           "red": "#E03030", "blue": "#2878E0", "yellow": "#F0C020"}
HG = {1: 10001010, 2: 10001011, 3: 10001012}
UP, DOWN, FULL = "\u2580", "\u2584", "\u2588"


def parse_colors(s: str | None) -> dict:
    pal = dict(PALETTE)
    for part in (s or "").split(","):
        if "=" in part:
            k, v = part.split("=", 1)
            pal[k.strip()] = v.strip()
    return pal


def parse_art(text: str) -> list:
    """Half-block text -> rows of bools (two pixel rows per text line), all rows the same width."""
    lines = [ln.rstrip("\r") for ln in text.split("\n")]
    while lines and not lines[-1].strip():
        lines.pop()
    w = max((len(ln) for ln in lines), default=0)
    g = []
    for ln in lines:
        ln = ln.ljust(w)
        g.append([c in (FULL, UP) for c in ln])
        g.append([c in (FULL, DOWN) for c in ln])
    return g


def to_text(g: list) -> str:
    half = {(True, True): FULL, (True, False): UP, (False, True): DOWN, (False, False): " "}
    if len(g) % 2:
        g = g + [[False] * len(g[0])]
    return "\n".join("".join(half[g[y][x], g[y + 1][x]] for x in range(len(g[0]))).rstrip()
                     for y in range(0, len(g), 2)) + "\n"


def rings(g: list) -> set:
    """Pixels of the graph art's 3 x 3 hollow rings (a platform): 8 lit neighbours around an unlit centre."""
    h, w = len(g), len(g[0])
    out = set()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not g[y][x] and all(g[y + dy][x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy):
                out |= {(x + dx, y + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy}
    return out


def render(g: list, cell: int, colors: dict, plat: str = "ink", move: str = "ink", shadow: str | None = "light",
           bg: str | None = "base", pad: int = 1) -> Image.Image:
    """The pixel grid as blocks of `cell` px; `pad` empty cells round it; bg None = transparent."""
    h, w = len(g), len(g[0])
    ring = rings(g)
    W, H = (w + 2 * pad + 1) * cell, (h + 2 * pad + 1) * cell
    img = Image.new("RGBA", (W, H), colors[bg] if bg else (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lit = [(x, y) for y in range(h) for x in range(w) if g[y][x]]
    if shadow:
        for x, y in lit:
            X, Y = (x + pad + 1) * cell, (y + pad + 1) * cell
            d.rectangle([X, Y, X + cell - 1, Y + cell - 1], fill=colors[shadow])
    for x, y in lit:
        X, Y = (x + pad) * cell, (y + pad) * cell
        d.rectangle([X, Y, X + cell - 1, Y + cell - 1], fill=colors[plat if (x, y) in ring else move])
    return img


def render_width(text: str, width: int, colors: dict, max_h: int | None = None, **kw) -> Image.Image:
    """render() with the largest whole cell that keeps the picture within `width` (and `max_h`) px."""
    g = parse_art(text)
    pad = kw.get("pad", 1)
    cell = max(1, width // (len(g[0]) + 2 * pad + 1))
    if max_h:
        cell = max(1, min(cell, max_h // (len(g) + 2 * pad + 1)))
    return render(g, cell, colors, **kw)


def footholds_art(map_id: int, height: int = 30) -> str:
    """The map's platforms (navmap, real extent, level at their middle's height) and ropes, `height` px tall."""
    from neuro.nav.navmap import NavMap
    assets = ROOT / "assets" / "mcw"
    nm = NavMap.for_map(map_id, assets)
    ropes = json.loads((assets / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))["ladderRopes"]
    plats = [(p.left, p.right, p.y_at((p.left + p.right) / 2)) for p in nm.platforms.values()]
    x0, x1 = min(p[0] for p in plats), max(p[1] for p in plats)
    ys = [p[2] for p in plats] + [r["y1"] for r in ropes] + [r["y2"] for r in ropes]
    y0, y1 = min(ys), max(ys)
    s = (height - 3) / (y1 - y0)
    w = round((x1 - x0) * s) + 3
    g = [[False] * w for _ in range(height)]
    for r in ropes:                                       # dotted column: every other pixel
        x = 1 + round((r["x"] - x0) * s)
        for y in range(1 + round((r["y1"] - y0) * s), 1 + round((r["y2"] - y0) * s) + 1):
            if y % 2 == 0:
                g[y][x] = True
    for l, r_, y in plats:                                # the bar, its real width
        yy = 1 + round((y - y0) * s)
        for x in range(1 + round((l - x0) * s), 1 + round((r_ - x0) * s) + 1):
            g[yy][x] = True
    return to_text(g)


def _font(size: int):
    for name in ("arialbd.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def sheet(maps: Path, width: int, colors: dict, cols: int = 3, max_h: int = 320) -> Path:
    for i, mid in HG.items():
        (maps / f"hg{i}_footholds.txt").write_text(footholds_art(mid), encoding="utf-8", newline="\n")
    png = maps / "png"
    png.mkdir(exist_ok=True)
    tiles = []
    for f in sorted(maps.glob("*.txt")):
        text = f.read_text(encoding="utf-8")
        g = parse_art(text)
        ring_px = len(rings(g))
        img = render_width(text, width, colors, max_h=max_h, plat="ink", move="grey" if ring_px else "ink")
        img.convert("RGB").save(png / f"{f.stem}.png")
        tiles.append((f"{f.stem}  ({len(g[0])} x {len(g)} px art, {img.width} x {img.height})", img))
    cw = width + 20
    rows = [tiles[k:k + cols] for k in range(0, len(tiles), cols)]
    hs = [max(t.height for _, t in r) + 50 for r in rows]
    out = Image.new("RGB", (cols * cw + 20, sum(hs) + 20), "white")
    d = ImageDraw.Draw(out)
    for k, (label, t) in enumerate(tiles):
        X, Y = 20 + (k % cols) * cw, 20 + sum(hs[:k // cols])
        d.text((X, Y), label, fill="black", font=_font(18))
        out.paste(t, (X, Y + 28), t)
        d.rectangle([X - 1, Y + 27, X + t.width, Y + 28 + t.height], outline="#888888")
    path = maps / "maps_sheet.png"
    out.save(path)
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("sheet")
    a.add_argument("--maps", type=Path, default=OUT)
    a.add_argument("--width", type=int, default=540)
    a.add_argument("--max-h", type=int, default=320)
    a.add_argument("--colors")
    b = sub.add_parser("png")
    b.add_argument("art", type=Path)
    b.add_argument("out", type=Path)
    b.add_argument("--width", type=int, default=540)
    b.add_argument("--max-h", type=int, default=320)
    b.add_argument("--colors")
    b.add_argument("--no-shadow", action="store_true")
    c = sub.add_parser("footholds")
    c.add_argument("map_id", type=int)
    c.add_argument("out", type=Path)
    c.add_argument("--height", type=int, default=30)
    a_ = ap.parse_args(argv)
    if a_.cmd == "sheet":
        print(sheet(a_.maps, a_.width, parse_colors(a_.colors), max_h=a_.max_h))
    elif a_.cmd == "png":
        img = render_width(a_.art.read_text(encoding="utf-8"), a_.width, parse_colors(a_.colors), max_h=a_.max_h,
                           shadow=None if a_.no_shadow else "light")
        img.convert("RGB").save(a_.out)
        print(a_.out)
    else:
        a_.out.write_text(footholds_art(a_.map_id, a_.height), encoding="utf-8", newline="\n")
        print(a_.out)


if __name__ == "__main__":
    main()
