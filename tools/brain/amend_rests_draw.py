"""Plans' amendment, measurement RESTS part 2: the pictures (PIL; reads amend_rests.py's ev_<NAME>.pkl).

    python tools/brain/amend_rests_draw.py [NAME]     # NAME = REF by default
      -> <OUT>/timeline_<NAME>.png          the whole capture, one row per 5 minutes
      -> <OUT>/closeup_<NAME>_<t>.png       each rest of 5 s or more: 30 s before to 30 s after
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_rests import OUT, DT  # noqa: E402

try:
    F = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 12)
    FS = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 10)
    FB = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 13)
    FT = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 16)
except OSError:
    F = FS = FB = FT = ImageFont.load_default()

C = dict(cast=(20, 20, 20), exp=(30, 150, 60), hp=(210, 40, 40), mp=(40, 90, 210), haste=(235, 140, 0),
         booster=(140, 60, 190), lvl=(220, 0, 160), rope=(170, 205, 240), air=(225, 225, 225), stand=(255, 255, 255),
         unk=(150, 150, 150), rest=(255, 120, 100), pause=(250, 190, 40), grid=(205, 205, 205), text=(30, 30, 30))


def load(name):
    with open(OUT / f"ev_{name}.pkl", "rb") as fh:
        d = pickle.load(fh)

    class E:
        pass
    e = E()
    e.__dict__.update(d)
    return e


def place_col(e, p):
    return C["rope"] if p == e.ROPE else C["air"] if p == e.AIR else C["stand"] if p == e.STAND else C["unk"]


def timeline(e, name, row_s=300.0):
    L, W, RH, TOP = 120, 1920, 104, 150
    pw = W - L - 10
    sc = pw / row_s
    nrow = int(np.ceil(e.dur / row_s))
    img = Image.new("RGB", (W, TOP + nrow * RH + 10), "white")
    d = ImageDraw.Draw(img, "RGBA")
    rests = json.loads((OUT / f"rests_{name}.json").read_text(encoding="utf-8"))["rests"]
    d.text((10, 8), f"{name} ({e.cap}): {e.dur / 60:.1f} minutes, one row = {row_s / 60:.0f} minutes. "
                    f"Casts {len(e.casts)}, EXP steps {len(e.exp_steps)}, HP potions {len(e.hp_pr)}, MP potions "
                    f"{len(e.mp_pr)}, buff casts {len(e.buffs)}, rests of 2 s or more {len(rests)}.", font=FT, fill=C["text"])
    # legend
    x, y = 10, 38
    items = [("cast (attack press + its MP fall)", "tick", C["cast"]), ("EXP step", "tick", C["exp"]),
             ("HP potion press", "tri", C["hp"]), ("MP potion press", "tri", C["mp"]),
             ("Haste cast (key 1)", "dia", C["haste"]), ("Claw Booster cast (key 2)", "dia", C["booster"]),
             ("level-up", "line", C["lvl"])]
    for lab, kind, col in items:
        sym(d, kind, x + 6, y + 7, col)
        d.text((x + 16, y), lab, font=F, fill=C["text"])
        x += 30 + d.textlength(lab, font=F)
    x, y = 10, 62
    for lab, col in (("place strip: rope", C["rope"]), ("air", C["air"]), ("standing", C["stand"]),
                     ("unknown (name tag hidden)", C["unk"])):
        d.rectangle([x, y + 2, x + 22, y + 12], fill=col, outline=(120, 120, 120))
        d.text((x + 27, y), lab, font=F, fill=C["text"])
        x += 40 + d.textlength(lab, font=F)
    d.rectangle([x, y + 1, x + 22, y + 13], fill=C["rest"] + (70,), outline=C["rest"])
    d.text((x + 27, y), "rest: no play key held for 2 s or more (label = its length; menu keys and potions do not end it)",
           font=F, fill=C["text"])
    y = 84
    d.rectangle([10, y + 4, 32, y + 9], fill=C["pause"])
    d.text((37, y), "pause of 0.5-2 s (no play key held), unlabelled", font=F, fill=C["text"])
    d.text((10, 104), "Tracks in each row, top to bottom: rests' labels / casts / EXP steps / potions / buffs / place. "
                      "Grid lines every 30 s; the row's start time on the left (min:s).", font=F, fill=C["text"])
    tracks = {"cast": 18, "exp": 32, "pot": 46, "buff": 60, "place": 74}
    for r in range(nrow):
        t0 = r * row_s
        y0 = TOP + r * RH
        X = lambda t: L + (t - t0) * sc  # noqa: E731
        d.text((8, y0 + 34), f"{int(t0 // 60)}:{int(t0 % 60):02d}", font=FB, fill=C["text"])
        for nm, yy in tracks.items():
            d.text((58, y0 + yy - 1), nm, font=FS, fill=(110, 110, 110))
        # place strip
        g0, g1 = int(t0 / DT), min(len(e.grid), int((t0 + row_s) / DT))
        if g0 >= g1:
            continue
        pl = e.place[g0:g1]
        k = 0
        while k < len(pl):
            j = k
            while j < len(pl) and pl[j] == pl[k]:
                j += 1
            d.rectangle([X(e.grid[g0 + k]), y0 + tracks["place"], X(e.grid[g0 + j - 1] + DT), y0 + tracks["place"] + 12],
                        fill=place_col(e, pl[k]))
            k = j
        d.rectangle([L, y0 + tracks["place"], L + min(pw, (e.dur - t0) * sc), y0 + tracks["place"] + 12],
                    outline=(150, 150, 150))
        for s in range(0, int(row_s) + 1, 30):
            if t0 + s <= e.dur:
                d.line([X(t0 + s), y0 + 14, X(t0 + s), y0 + 86], fill=C["grid"])
                if s % 60 == 0:
                    d.text((X(t0 + s) - 8, y0 + 88), f"{int((t0 + s) // 60)}m", font=FS, fill=(120, 120, 120))
        # rests and pauses
        for a, b, _ in e.rest_runs:
            if b < t0 or a > t0 + row_s:
                continue
            if b - a >= 2:
                d.rectangle([X(max(a, t0)), y0 + 14, X(min(b, t0 + row_s)), y0 + 86], fill=C["rest"] + (60,),
                            outline=C["rest"])
                if a >= t0:
                    d.text((X(a) + 2, y0 + 1), f"{b - a:.1f} s", font=FB, fill=(190, 40, 20))
                else:
                    d.text((X(t0) + 2, y0 + 1), f"(cont., {b - a:.0f} s in all)", font=F, fill=(190, 40, 20))
            elif b - a >= 0.5:
                d.rectangle([X(a), y0 + 9, X(b) + 1, y0 + 13], fill=C["pause"])
        inr = lambda t: t0 <= t < t0 + row_s  # noqa: E731
        for t in e.casts:
            if inr(t):
                d.line([X(t), y0 + tracks["cast"], X(t), y0 + tracks["cast"] + 10], fill=C["cast"])
        for t, _ in e.exp_steps:
            if inr(t):
                d.line([X(t), y0 + tracks["exp"], X(t), y0 + tracks["exp"] + 10], fill=C["exp"])
        for t in e.hp_pr:
            if inr(t):
                sym(d, "tri", X(t), y0 + tracks["pot"] + 5, C["hp"])
        for t in e.mp_pr:
            if inr(t):
                sym(d, "tri", X(t), y0 + tracks["pot"] + 5, C["mp"])
        for t, k in e.buffs:
            if inr(t):
                sym(d, "dia", X(t), y0 + tracks["buff"] + 5, C["haste"] if k == "1" else C["booster"])
        for t in e.levelups:
            if inr(t):
                d.line([X(t), y0 + 12, X(t), y0 + 88], fill=C["lvl"], width=3)
                d.text((X(t) + 4, y0 + 14), "LEVEL UP", font=FB, fill=C["lvl"])
    p = OUT / f"timeline_{name}.png"
    img.save(p)
    return p


def sym(d, kind, x, y, col):
    if kind == "tick":
        d.line([x, y - 6, x, y + 6], fill=col, width=2)
    elif kind == "tri":
        d.polygon([(x - 4, y + 4), (x + 4, y + 4), (x, y - 5)], fill=col)
    elif kind == "dia":
        d.polygon([(x, y - 5), (x + 5, y), (x, y + 5), (x - 5, y)], fill=col)
    elif kind == "line":
        d.line([x, y - 7, x, y + 7], fill=col, width=3)


KEY_ORDER = ["left", "right", "up", "down", "shift", "space", "z", "1", "2", "delete", "end", "home"]


def closeup(e, r, name, pad=30.0):
    t0, t1 = r["t"], r["t"] + r["len"]
    a, b = max(0.0, t0 - pad), min(e.dur, t1 + pad)
    L, W = 110, 1920
    pw = W - L - 20
    sc = pw / (b - a)
    X = lambda t: L + (t - a) * sc  # noqa: E731
    keys = [k for k in KEY_ORDER if any(x0 < b and (x1 or b) > a for x0, x1 in e.pr.get(k, []))]
    keys += sorted(k for k, v in e.pr.items() if k not in KEY_ORDER and any(a <= x0 < b for x0, _ in v))
    KH = 18
    TOP = 92
    ky = TOP
    curve_y = ky + len(keys) * KH + 14
    CH = 130
    strip_y = curve_y + CH + 16
    mob_y = strip_y + 40
    MH = 80
    H = mob_y + MH + 40
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img, "RGBA")
    ttl = (f"{name} rest at {t0:.1f} s ({int(t0 // 60)}:{int(t0 % 60):02d}), {r['len']:.1f} s, {r.get('where')} "
           f"node {r.get('node')} at {r.get('pos')} ({r.get('pos_from')})" + (f" - {r['edge']}" if r.get("edge") else ""))
    d.text((10, 6), ttl, font=FT, fill=C["text"])
    sub = (f"before: last cast {r.get('since_cast')} s, last EXP step {r.get('since_exp')} s; HP {r.get('hp_s')} -> "
           f"{r.get('hp_s_end')}, MP {r.get('mp_s')} -> {r.get('mp_s_end')}; live mobs within 400 px {r.get('n400')}, "
           f"nearest {r.get('near')} px; HP lost in it {r.get('hp_lost')}; potions in it {r.get('pots_in')}; menu keys "
           f"{r.get('menu_in')}; ended by '{r.get('end_key')}'; buffs within 10 s (s from the start) {r.get('buff_near')}")
    d.text((10, 30), sub[:260], font=F, fill=C["text"])
    if len(sub) > 260:
        d.text((10, 46), sub[260:520], font=F, fill=C["text"])
    d.text((10, 66), "rows: key presses (bar = held); curves: HP share (red), MP share (blue); place strip; nearest live "
                     "mob (px, 0-800, dashed line = 400 px). Ticks: black = cast, green = EXP step.", font=F, fill=(90, 90, 90))
    # rest span
    d.rectangle([X(t0), TOP - 4, X(t1), mob_y + MH], fill=C["rest"] + (40,), outline=C["rest"])
    # time grid
    step = 5 if b - a <= 120 else 15 if b - a <= 300 else 30
    for s in np.arange(np.ceil(a / step) * step, b, step):
        d.line([X(s), TOP - 4, X(s), mob_y + MH], fill=C["grid"])
        d.text((X(s) - 12, mob_y + MH + 4), f"{s:.0f}", font=FS, fill=(110, 110, 110))
    d.text((W - 160, mob_y + MH + 20), "seconds in the capture", font=FS, fill=(110, 110, 110))
    for i, k in enumerate(keys):
        y = ky + i * KH
        d.text((10, y + 2), k, font=F, fill=C["text"])
        d.line([L, y + KH - 2, L + pw, y + KH - 2], fill=(235, 235, 235))
        col = C["hp"] if k == "delete" else C["mp"] if k in ("end", "home") else C["haste"] if k == "1" else \
            C["booster"] if k == "2" else (60, 60, 60)
        for x0, x1 in e.pr.get(k, []):
            x1 = x1 if x1 is not None else e.dur
            if x1 < a or x0 > b:
                continue
            d.rectangle([X(max(x0, a)), y + 3, max(X(min(x1, b)), X(max(x0, a)) + 2), y + KH - 4], fill=col)
    for t in e.casts:
        if a <= t <= b:
            d.line([X(t), curve_y - 10, X(t), curve_y - 2], fill=C["cast"], width=2)
    for t, _ in e.exp_steps:
        if a <= t <= b:
            d.line([X(t), curve_y - 10, X(t), curve_y - 2], fill=C["exp"], width=2)
    # curves
    g0, g1 = int(a / DT), min(len(e.grid), int(b / DT))
    gs = np.arange(g0, g1)
    d.rectangle([L, curve_y, L + pw, curve_y + CH], outline=(160, 160, 160))
    d.text((10, curve_y + 4), "HP / MP share", font=F, fill=C["text"])
    for frac in (0.25, 0.5, 0.75):
        yy = curve_y + CH * (1 - frac)
        d.line([L, yy, L + pw, yy], fill=(235, 235, 235))
        d.text((L - 28, yy - 6), f"{frac:.2f}", font=FS, fill=(120, 120, 120))
    for arr, col in ((e.hps, C["hp"]), (e.mps, C["mp"])):
        pts = [(X(e.grid[g]), curve_y + CH * (1 - min(1, max(0, arr[g])))) for g in gs if not np.isnan(arr[g])]
        if len(pts) > 1:
            d.line(pts, fill=col, width=2)
    # place strip
    d.text((10, strip_y + 2), "place", font=F, fill=C["text"])
    k = 0
    pl = e.place[g0:g1]
    last_node = None
    while k < len(pl):
        j = k
        while j < len(pl) and pl[j] == pl[k]:
            j += 1
        d.rectangle([X(e.grid[g0 + k]), strip_y, X(e.grid[g0 + j - 1] + DT), strip_y + 16], fill=place_col(e, pl[k]))
        nd = int(e.node[g0 + k])
        if pl[k] >= 0 and nd != last_node and X(e.grid[g0 + j - 1]) - X(e.grid[g0 + k]) > 25:
            d.text((X(e.grid[g0 + k]) + 2, strip_y + 18), str(nd), font=FS, fill=(80, 80, 80))
            last_node = nd
        k = j
    d.rectangle([L, strip_y, L + pw, strip_y + 16], outline=(150, 150, 150))
    # nearest live mob
    d.text((10, mob_y + 4), "nearest live", font=F, fill=C["text"])
    d.text((10, mob_y + 18), "mob (px)", font=F, fill=C["text"])
    d.rectangle([L, mob_y, L + pw, mob_y + MH], outline=(160, 160, 160))
    yy = mob_y + MH * (1 - 400 / 800)
    for xx in range(L, L + pw, 12):
        d.line([xx, yy, xx + 6, yy], fill=(200, 120, 120))
    pts = [(X(e.grid[g]), mob_y + MH * (1 - min(800, e.near[g]) / 800)) for g in gs if not np.isnan(e.near[g])]
    for p in pts:
        d.point(p, fill=(60, 60, 60))
    p = OUT / f"closeup_{name}_{int(round(t0)):04d}.png"
    img.save(p)
    return p


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "REF"
    e = load(name)
    print(timeline(e, name))
    rests = json.loads((OUT / f"rests_{name}.json").read_text(encoding="utf-8"))["rests"]
    for r in rests:
        if r["len"] >= 5:
            print(closeup(e, r, name))


if __name__ == "__main__":
    main()
