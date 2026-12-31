"""Makes the dashboard's assets once (PLAN-dashboard.md step 2): `assets/dash/` gets
  palette.json        every colour measured on the game's status bar and quickslot panel, with its source (rect,
                      frames, spread, the client picture it equals) - a copy of the plan's look\\palette.json
  theme.json          the dashboard's colours by use, each [hex, the palette entry it is] (tools/dash/layout/theme.json)
  fonts/PressStart2P/ the title's font, unchanged, with its licence (SIL OFL 1.1; "Press Start 2P" is a Reserved
                      Font Name: the .ttf ships as it is) and its METADATA.pb
  title.png           the Title widget's picture at its tile size: NEUROMAPLE in Press Start 2P, the EXP yellow with
                      black borders, over the banner's 8-bit map (9 platforms of Henesys Hunting Ground I)

    .venv\\Scripts\\python -I tools\\dash\\make_assets.py [--title-size 522x244]

`-I`: the font is a downloaded file (read through FreeType only). Every theme colour is checked against the palette
first (the script stops otherwise).
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "dash" / "title"))
WORK = Path(r"F:\dev\maple-corpus\work\dashboard-plan")
OUT = ROOT / "assets" / "dash"
ART = WORK / "title" / "maps" / "hg1_banner_rows_9p_s2586_nodrophide.txt"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--title-size", default="522x244")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(WORK / "look" / "palette.json", OUT / "palette.json")
    shutil.copyfile(ROOT / "tools" / "dash" / "layout" / "theme.json", OUT / "theme.json")
    pal = (OUT / "palette.json").read_text(encoding="utf-8").lower()
    theme = json.loads((OUT / "theme.json").read_text(encoding="utf-8"))
    bad = {k: v[0] for k, v in theme.items() if isinstance(v, list) and f'"{v[0].lower()}"' not in pal}
    if bad:
        sys.exit(f"theme colours not in the palette: {bad}")
    fdir = OUT / "fonts" / "PressStart2P"
    fdir.mkdir(parents=True, exist_ok=True)
    for f in ("PressStart2P-Regular.ttf", "OFL.txt", "METADATA.pb"):
        shutil.copyfile(WORK / "title" / "fonts" / "PressStart2P" / f, fdir / f)

    import title_art
    import title_fonts
    from PIL import Image
    T = {k: v[0] for k, v in theme.items() if isinstance(v, list)}
    w, h = map(int, a.title_size.split("x"))
    entry = next(e for e in title_fonts.FONTS if e[0] == "PressStart2P")
    cols = {"ink": T["black"], "exp": T["exp_l"], "base": T["base"], "light": T["panel"]}
    word, _ = title_fonts.title_image(entry, OUT / "fonts", w - 30, cols, True, ("exp", "exp"))
    art_h = h - word.height - 18
    art = title_art.render_width(ART.read_text(encoding="utf-8"), w - 20, {"base": T["base"], "ink": T["slate"]},
                                 max_h=art_h, plat="ink", move="ink", shadow=None, bg="base")
    out = Image.new("RGBA", (w, h), T["base"])
    out.paste(word, ((w - word.width) // 2, 8), word)
    out.paste(art, ((w - art.width) // 2, 8 + word.height + 6 + max(0, (art_h - art.height) // 2)), art)
    out.convert("RGB").save(OUT / "title.png")
    print(f"{OUT}: palette ({len(json.loads(pal)) - 1} entries), theme ({len(T)} colours, all in the palette), "
          f"the font + OFL.txt, title.png {w}x{h}")


if __name__ == "__main__":
    main()
