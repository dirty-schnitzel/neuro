"""The title widget's font candidates: "NEUROMAPLE" in each, the widget drawn whole, and fonts.json.

The fonts are downloaded files (google/fonts, SIL OFL), each in its own folder FONTS/<name>/ with its OFL.txt and
METADATA.pb: untrusted data, so run this with `python -I` (it only reads them through FreeType). Colours are the
placeholder palette of title_art.py (--colors base=#..,ink=#..,red=#..,blue=#..,yellow=#..).

A pixel font is rebuilt as its own pixels (native_bitmap: drawn big without anti-aliasing and sampled on the
smallest em grid that redraws it) and scaled up by a whole factor, so every font pixel is a square block and the
outline is exactly one font pixel; a vector font is drawn at the largest size that fits. Treatments:
  plain  ink on the base colour
  game   an ink outline and a 1-unit ink drop shadow, NEURO filled with --split's first colour, MAPLE its second
Every letter of the word is checked against the font's missing-glyph box.

  python -I tools/dash/title/title_fonts.py [--fonts DIR] [--width 520] [--split blue,red] [--colors ...]
         [--combo "Name1,Name2,Name3"] [--map ART.txt] [--bg-map ART.txt]

Writes DIR/../fonts_sheet.png (every candidate, both treatments), DIR/../combo_sheet.png (the --combo fonts as the
whole 540 px widget: the title over --map's art, and the title in front of --bg-map's art in a light grey) and
DIR/../fonts.json. Run from the worktree's root with the main folder's .venv python.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import title_art  # noqa: E402

TITLE = Path(r"F:\dev\maple-corpus\work\dashboard-plan\title")
WORD, SPLIT = "NEUROMAPLE", "NEURO"
RAW = "https://raw.githubusercontent.com/google/fonts/main/ofl"
# folder, file, google/fonts folder, kind, variation (axis values) or None
FONTS = [
    ("PressStart2P", "PressStart2P-Regular.ttf", "pressstart2p", "pixel", None),
    ("Silkscreen", "Silkscreen-Bold.ttf", "silkscreen", "pixel", None),
    ("PixelifySans", "PixelifySans-wght.ttf", "pixelifysans", "pixel", [700]),
    ("Jersey10", "Jersey10-Regular.ttf", "jersey10", "pixel", None),
    ("Bungee", "Bungee-Regular.ttf", "bungee", "vector", None),
    ("TitanOne", "TitanOne-Regular.ttf", "titanone", "vector", None),
    ("LilitaOne", "LilitaOne-Regular.ttf", "lilitaone", "vector", None),
    ("RubikMonoOne", "RubikMonoOne-Regular.ttf", "rubikmonoone", "vector", None),
]


def font(path: Path, size: int, var):
    f = ImageFont.truetype(str(path), size)
    if var:
        f.set_variation_by_axes(var)
    return f


def mask(f, text: str, stroke: int = 0, aa: bool = True) -> Image.Image:
    """The text's coverage (L), cropped to its ink, `stroke` px of outline included."""
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    img = Image.new("L", (r - l + 2, b - t + 2), 0)
    d = ImageDraw.Draw(img)
    if not aa:
        d.fontmode = "1"
    d.text((1 - l, 1 - t), text, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
    return img


def missing(path: Path, var) -> list:
    """Letters of WORD drawn as the font's missing-glyph box (or as nothing)."""
    f = font(path, 64, var)
    nd = mask(f, "\U0010FFFD", aa=False)
    out = []
    for ch in sorted(set(WORD)):
        m = mask(f, ch, aa=False)
        if m.getbbox() is None or (m.size == nd.size and ImageChops.difference(m, nd).getbbox() is None):
            out.append(ch)
    return out


BIG = 600


def native_bitmap(path: Path, var) -> tuple:
    """(the word as the font's own pixels, 1-bit, the em in font pixels, the NEURO / MAPLE column).

    The word is drawn without anti-aliasing at BIG px and sampled at the cell centres of an n-to-the-em grid,
    from its ink's top-left corner (a grid line); n = the smallest em (4-48) whose blocks redraw the big picture
    with under 3 % of its ink wrong. None when no n fits (not a pixel font)."""
    f = font(path, BIG, var)
    big = mask(f, WORD, aa=False)
    box = big.getbbox()
    big = big.crop(box).point(lambda v: 255 if v > 127 else 0)
    ink = sum(1 for v in big.tobytes() if v)
    l = f.getbbox(WORD)[0]
    for n in range(4, 49):
        cell = BIG / n
        w, h = round(big.width / cell), round(big.height / cell)
        px = big.load()
        small = Image.new("L", (w, h), 0)
        sp = small.load()
        for y in range(h):
            for x in range(w):
                X, Y = min(big.width - 1, int((x + 0.5) * cell)), min(big.height - 1, int((y + 0.5) * cell))
                sp[x, y] = px[X, Y]
        back = small.resize(big.size, Image.NEAREST)
        bad = sum(1 for v in ImageChops.difference(back, big).tobytes() if v)
        if bad < 0.03 * ink:
            cut = round((1 - l + f.getlength(SPLIT) - (box[0])) / cell)
            return small, n, cut
    return None, None, None


def compose_pixel(small: Image.Image, colors: dict, game: bool, split: tuple, cut: int) -> Image.Image:
    """The native bitmap as RGBA: plain ink, or a 1-pixel ink outline (8 neighbours) + a 1-pixel shadow."""
    if not game:
        img = Image.new("RGBA", small.size, colors["ink"])
        img.putalpha(small)
        return img
    m = Image.new("L", (small.width + 3, small.height + 3), 0)
    m.paste(small, (1, 1))
    outer = m.filter(ImageFilter.MaxFilter(3))
    img = Image.new("RGBA", m.size, (0, 0, 0, 0))
    ink = Image.new("RGBA", m.size, colors["ink"])
    img.paste(ink, (1, 1), outer)
    img.paste(ink, (0, 0), outer)
    lm, rm = m.copy(), m.copy()
    lm.paste(0, (cut + 1, 0, m.width, m.height))
    rm.paste(0, (0, 0, cut + 1, m.height))
    img.paste(Image.new("RGBA", m.size, colors[split[0]]), (0, 0), lm)
    img.paste(Image.new("RGBA", m.size, colors[split[1]]), (0, 0), rm)
    return img


def compose(f, colors: dict, game: bool, split: tuple, unit: int, aa: bool) -> Image.Image:
    """The word as RGBA: plain ink, or the game treatment (outline `unit` px, shadow `unit` px down-right)."""
    if not game:
        m = mask(f, WORD, aa=aa)
        img = Image.new("RGBA", m.size, colors["ink"])
        img.putalpha(m)
        return img
    l, t, _, _ = f.getbbox(WORD, stroke_width=unit)
    outer = mask(f, WORD, stroke=unit, aa=aa)
    inner = Image.new("L", outer.size, 0)
    d = ImageDraw.Draw(inner)
    if not aa:
        d.fontmode = "1"
    d.text((1 - l, 1 - t), WORD, font=f, fill=255)
    W, H = outer.width + unit, outer.height + unit
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ink = Image.new("RGBA", outer.size, colors["ink"])
    img.paste(ink, (unit, unit), outer)                      # the shadow
    img.paste(ink, (0, 0), outer)                            # the outline
    cut = 1 - l + round(f.getlength(SPLIT))                  # the end of the O's advance
    left = Image.new("RGBA", outer.size, colors[split[0]])
    right = Image.new("RGBA", outer.size, colors[split[1]])
    lm = inner.copy()
    lm.paste(0, (cut, 0, inner.width, inner.height))
    rm = inner.copy()
    rm.paste(0, (0, 0, cut, inner.height))
    img.paste(left, (0, 0), lm)
    img.paste(right, (0, 0), rm)
    return img


def title_image(entry, fonts_dir: Path, width: int, colors: dict, game: bool, split: tuple) -> tuple:
    """(RGBA picture of the word at most `width` px wide, size note)."""
    name, fname, _, kind, var = entry
    path = fonts_dir / name / fname
    if kind == "pixel":
        bm, n, cut = native_bitmap(path, var)
        if bm is not None:
            small = compose_pixel(bm, colors, game, split, cut)
            k = max(1, width // small.width)
            return small.resize((small.width * k, small.height * k), Image.NEAREST), f"em {n} font px, x{k}"
    lo, hi = 8, 400
    while lo < hi:                                           # the largest size whose picture fits `width`
        mid = (lo + hi + 1) // 2
        unit = max(2, mid // 18)
        if compose(font(path, mid, var), colors, game, split, unit, True).width <= width:
            lo = mid
        else:
            hi = mid - 1
    return compose(font(path, lo, var), colors, game, split, max(2, lo // 18), True), f"size {lo}"


def _label_font(size):
    for n in ("arialbd.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


def tile(img: Image.Image, colors: dict, w: int = 540, pad: int = 16) -> Image.Image:
    t = Image.new("RGB", (w, img.height + 2 * pad), colors["base"])
    t.paste(img, ((w - img.width) // 2, pad), img)
    return t


def meta(entry, fonts_dir: Path) -> dict:
    name, fname, gdir, kind, var = entry
    folder = fonts_dir / name
    lic = (folder / "OFL.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    md = (folder / "METADATA.pb").read_text(encoding="utf-8", errors="replace")
    get = lambda k: (re.search(rf'^{k}: "(.*)"', md, re.M) or [None, None])[1]
    src = fname if not fname.startswith("PixelifySans") else "PixelifySans[wght].ttf"
    return {"name": get("name"), "folder": name, "file": fname, "kind": kind, "variation": var,
            "designer": get("designer"), "copyright": lic[0].strip(),
            "licence": " / ".join(x.strip() for x in lic[:4] if x.strip()),
            "licence_file": "OFL.txt", "ttf_bytes": (folder / fname).stat().st_size,
            "source": f"{RAW}/{gdir}/{src}", "licence_source": f"{RAW}/{gdir}/OFL.txt"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fonts", type=Path, default=TITLE / "fonts")
    ap.add_argument("--width", type=int, default=520)
    ap.add_argument("--split", default="blue,red")
    ap.add_argument("--colors")
    ap.add_argument("--combo", default="Silkscreen,Bungee,Jersey10")
    ap.add_argument("--map", type=Path, default=TITLE / "maps" / "hg1_all.txt")
    ap.add_argument("--bg-map", type=Path, default=TITLE / "maps" / "hg1_footholds.txt")
    a = ap.parse_args(argv)
    colors = title_art.parse_colors(a.colors)
    split = tuple(a.split.split(","))
    out_dir = a.fonts.parent
    lf, sf = _label_font(20), _label_font(15)

    rows, info = [], []
    for k, e in enumerate(FONTS, 1):
        m = meta(e, a.fonts)
        m["missing_glyphs"] = missing(a.fonts / e[0] / e[1], e[4])
        plain, note = title_image(e, a.fonts, a.width, colors, False, split)
        game, note_g = title_image(e, a.fonts, a.width, colors, True, split)
        m["drawn"] = {"plain": note, "game": note_g}
        info.append(m)
        rows.append((f"{k}. {m['name']}  ({m['kind']}; {m['designer']}; SIL OFL 1.1)  plain: {note}, game: {note_g}"
                     + (f"  MISSING {m['missing_glyphs']}" if m["missing_glyphs"] else ""),
                     tile(plain, colors), tile(game, colors)))
    W = 2 * 540 + 60
    H = sum(max(p.height, g.height) + 46 for _, p, g in rows) + 30
    sheet = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(sheet)
    y = 15
    for label, p, g in rows:
        d.text((20, y), label, fill="black", font=lf)
        sheet.paste(p, (20, y + 30))
        sheet.paste(g, (40 + 540, y + 30))
        y += max(p.height, g.height) + 46
    sheet.save(out_dir / "fonts_sheet.png")
    (out_dir / "fonts.json").write_text(json.dumps(info, indent=1), encoding="utf-8")

    # the whole widget, 540 wide: (a) the title over the map art; (b) the title in front of a light map
    picks = [e for e in FONTS if e[0] in a.combo.split(",")]
    art = a.map.read_text(encoding="utf-8")
    bg_art = a.bg_map.read_text(encoding="utf-8")
    widgets = []
    for e in picks:
        t, _ = title_image(e, a.fonts, 520, colors, True, split)
        h_a = 300
        wa = Image.new("RGB", (540, h_a), colors["base"])
        wa.paste(t, ((540 - t.width) // 2, 12), t)
        room = h_a - t.height - 24 - 8
        m_img = title_art.render_width(art, 520, colors, max_h=room, plat="ink", move="grey", bg=None)
        wa.paste(m_img, ((540 - m_img.width) // 2, 12 + t.height + 8 + (room - m_img.height) // 2), m_img)
        wb = Image.new("RGB", (540, h_a), colors["base"])
        b_img = title_art.render_width(bg_art, 540, colors, max_h=h_a, plat="light", move="light", shadow=None,
                                       bg=None, pad=0)
        wb.paste(b_img, ((540 - b_img.width) // 2, h_a - b_img.height), b_img)
        wb.paste(t, ((540 - t.width) // 2, (h_a - t.height) // 2), t)
        widgets.append((e[0], wa, wb))
    W = 2 * 540 + 60
    H = len(widgets) * (300 + 50) + 20
    cs = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(cs)
    for k, (name, wa, wb) in enumerate(widgets):
        y = 15 + k * 350
        d.text((20, y), f"{name}: (a) title over {a.map.stem}   |   (b) title in front of {a.bg_map.stem}",
               fill="black", font=sf)
        cs.paste(wa, (20, y + 26))
        cs.paste(wb, (40 + 540, y + 26))
        d.rectangle([19, y + 25, 20 + 540, y + 26 + 300], outline="#888888")
        d.rectangle([39 + 540, y + 25, 40 + 1080, y + 26 + 300], outline="#888888")
    cs.save(out_dir / "combo_sheet.png")
    for m in info:
        print(m["name"], m["drawn"], "missing:", m["missing_glyphs"], m["ttf_bytes"])
    print(out_dir / "fonts_sheet.png", out_dir / "combo_sheet.png", out_dir / "fonts.json", sep="\n")


if __name__ == "__main__":
    main()
