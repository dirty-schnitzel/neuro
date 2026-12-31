"""The game's own UI colours for the dashboard (PLAN-dashboard, the look; the user, 2026-12-14: "white as the base: the
same white as the game's hotkey buttons; colourful buttons from the menu bar's colours"). Every colour is read from
native 1366x768 frames of the bank (look\\frames\\, tools\\dash\\look\\extract.py: 12 frames each of 4 captures on 4
maps) and checked against the client's own pictures: the status bar's (UI.wz StatusBar.img, exported by
tools\\dash\\look\\export_statusbar.ps1 into look\\export\\) composited the way the client draws them, and the quickslot
panel's (cw-data\\export\\Slots\\ui\\png\\QuickSlot, the picture tools\\cwdata\\export_slots.ps1 exports).

    .venv\\Scripts\\python tools\\dash\\look\\palette.py
        -> look\\palette.json, look\\palette_sheet.png, look\\hud_strip.png  (look = F:\\dev\\maple-corpus\\work\\dashboard-plan\\look)

Per entry (ENTRIES below: a name, a rect (x0, y0, x1, y1), end exclusive, a kind):
  flat    one colour: the mode of every pixel of the rect in every frame (in the gauge's state, if one is named)
  vgrad   a gradient by row: the mode / spread of each row, over the rect's columns and the frames
  hgrad   a gradient by column (the MP / EXP fill, which change along the bar)
  colors  the distinct colours of a text or an icon: the most common values of the rect's constant pixels
A gauge's state is read per frame and per column on the gauge's middle row (y 756): `fill` (a saturated colour),
`empty` (grey), `alert` (the 1 px border at y 749 is pure red: the client's low HP / MP warning, alertHP / alertMP).
"constant" = every pixel of the rect is the same in every frame that shows that state (opaque UI); the export
check composites the client's pictures with plain alpha, rounded (c*a + d*(255-a) + 127) // 255 (slots.py's rule),
and counts the rect's pixels equal to the frame's.
"""
import json
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

LOOK = Path(r"F:\dev\maple-corpus\work\dashboard-plan\look")
EXP = LOOK / "export" / "StatusBar.img"
QS = Path(r"C:\Users\Yoav\dev\cw-data\export\Slots\ui\png")
STRIP_FRAME = "20261210_103325_2_0_230413.png"
GAUGES = {"hp": (503, 608), "mp": (611, 716), "exp": (724, 839)}
MID_Y, BORDER_Y = 756, 749

# name, rect, kind, gauge state (None | (gauge, state)), export layer set ('bar' | 'bar_empty' | 'qs' | None), note
ENTRIES = [
    # ---- the quickslot panel (QuickSlot.img layer:backgrnd at frame (933, 588))
    ("qs.key_face", (944, 679, 968, 690), "flat", None, "qs", "the keycap's face: the empty Ctrl key below its label"),
    ("qs.key_face_bevel_bottom", (944, 690, 969, 693), "vgrad", None, "qs", "the keycap's bottom bevel, 3 rows"),
    ("qs.key_label", (942, 665, 966, 676), "colors", None, "qs", "the key's name ('Ctrl'): fill, outline"),
    ("qs.panel_frame_top", (960, 622, 1060, 630), "vgrad", None, "qs",
     "the panel's top edge down to the gap between keycaps: white line, slate frame (alpha 230 / 253), gap"),
    ("qs.key_gap", (972, 664, 975, 690), "flat", None, "qs", "the dark gap between two keycaps"),
    ("qs.jump_action", (942, 630, 970, 660), "colors", None, "qs",
     "Shift's content: KeyBindings.img icon 53 'JUMP' (the user's binding, not the bar's own chrome)"),
    ("qs.item_amount_digits", (941, 649, 1072, 660), "colors", None, "ItemNo",
     "an item's amount digits (Basic.img ItemNo): counted as the digit pictures' colours found in the top row's "
     "digit rows"),
    # ---- the status bar: frame lines and the chat row
    ("sb.top_edge_black", (290, 700, 1078, 701), "flat", None, "bar", "the bar's top line"),
    ("sb.top_edge_white", (290, 701, 1078, 702), "flat", None, "bar", "the white line under it"),
    ("sb.chat_bg", (290, 703, 800, 728), "flat", None, "bar", "the chat line's grey (constant pixels: the text left out)"),
    ("sb.chat_frame", (300, 702, 800, 703), "flat", None, "bar", "the chat field's top line"),
    ("sb.divider", (300, 728, 480, 734), "vgrad", None, "bar", "the bevel between the chat row and the status row"),
    ("sb.button_tray", (884, 703, 898, 728), "vgrad", None, "bar", "the light tray behind the six small buttons"),
    ("sb.chat_plus_button", (818, 709, 830, 721), "colors", None, "bar", "button_ChatLogMax (the blue '+')"),
    ("sb.chat_scroll", (832, 704, 848, 727), "colors", None, "bar", "the chat's scroll arrows"),
    ("sb.mail_button", (857, 706, 879, 725), "colors", None, "bar", "button_Mailbox"),
    ("sb.alert_dot", (1012, 703, 1020, 711), "colors", ("when", (1015, 707)), "bar",
     "alertAPSP: the red dot over the Skill button (frames where it shows)"),
    ("sb.cashshop_button", (857, 733, 930, 767), "colors", None, "bar", "button_CashShop normal"),
    ("sb.cashshop_face", (860, 734, 863, 767), "vgrad", None, "bar", "Cash Shop's face left of its picture, by row"),
    ("sb.menu_button", (931, 733, 1004, 767), "colors", None, "bar", "button_Menu normal"),
    ("sb.menu_face", (934, 734, 937, 767), "vgrad", None, "bar", "Menu's face by row (Short Cut's is the same)"),
    ("sb.shortcut_button", (1005, 733, 1078, 767), "colors", None, "bar", "button_Shortcut normal"),
    ("sb.small_blue_button", (900, 705, 928, 725), "colors", None, "bar", "button_Equip (Inven, Stat, Skill alike)"),
    ("sb.small_blue_face", (902, 705, 904, 725), "vgrad", None, "bar", "a small blue button's edge + face by row"),
    ("sb.small_red_button", (1020, 705, 1048, 725), "colors", None, "bar", "button_Key (QuickSlotD alike)"),
    ("sb.small_red_face", (1022, 705, 1024, 725), "vgrad", None, "bar", "a small red button's edge + face by row"),
    ("sb.bar_right_end", (1078, 733, 1083, 767), "colors", None, "bar", "the bar's right end"),
    # ---- the status row
    ("sb.status_gloss", (466, 733, 492, 748), "vgrad", None, "bar", "the status row's top: grey gloss down to slate"),
    ("sb.status_bg", (466, 748, 492, 767), "flat", None, "bar", "the status row's slate"),
    ("sb.bottom_line", (466, 767, 492, 768), "flat", None, "bar", "the bar's last row"),
    ("sb.level_plate", (356, 735, 363, 766), "vgrad", None, "bar", "the dark plate behind LV. and the level"),
    ("sb.lv_text", (298, 744, 325, 760), "colors", None, "bar", "'LV.'"),
    ("sb.level_digits", (328, 743, 354, 758), "colors", None, "lvNumber", "the level digits (Basic.img LevelNo)"),
    ("sb.job_name_text", (366, 738, 462, 766), "colors", None, None, "the job and the character's name"),
    ("sb.separator", (494, 738, 496, 762), "colors", None, "bar", "the light vertical bar left of HP"),
    ("sb.gauge_label", (505, 736, 530, 749), "colors", None, "bar", "'HP' / 'MP' / 'EXP.' (canvas:gaugeLabel)"),
    ("sb.gauge_numbers", (530, 738, 610, 748), "colors", None, "number",
     "'[1232/1232]': brackets and digits (StatusBar.img gauge/number)"),
    # ---- the gauges (layer:gaugeHp / Mp / Exp under layer:gaugeCover)
    ("gauge.hp_fill", (512, 750, 532, 766), "vgrad", ("hp", "fill"), "bar", "HP's red, white frame rows included"),
    ("gauge.mp_fill_left", (615, 750, 625, 766), "vgrad", ("mp", "fill"), "bar", "MP's blue at its left end"),
    ("gauge.mp_fill_right", (685, 750, 695, 766), "vgrad", ("mp", "fill"), "bar", "MP's blue at 3/4 (deepest)"),
    ("gauge.exp_fill_left", (728, 750, 738, 766), "vgrad", ("exp", "fill"), "bar", "EXP's yellow-green, left end"),
    ("gauge.exp_fill_right", (800, 750, 810, 766), "vgrad", ("exp", "fill"), "bar", "EXP's green at 2/3 (deepest)"),
    ("gauge.mp_along", (611, 756, 716, 757), "hgrad", ("mp", "fill"), "bar", "MP along the bar, middle row"),
    ("gauge.exp_along", (724, 756, 839, 757), "hgrad", ("exp", "fill"), "bar", "EXP along the bar, middle row"),
    ("gauge.trough", (575, 750, 594, 766), "vgrad", ("hp", "empty"), "bar_empty", "an empty gauge's grey"),
    ("gauge.alert_border", (611, 749, 716, 750), "flat", ("mp", "alert"), None, "the low-MP warning's border"),
]


PICS = {"ItemNo": lambda: sorted((QS / "ItemNo").glob("*.png")),
        "lvNumber": lambda: sorted((EXP / "lvNumber").glob("*.png")),
        "number": lambda: sorted((EXP / "gauge" / "number").glob("*.png"))}


def hx(b):
    return "#%02x%02x%02x" % (int(b[2]), int(b[1]), int(b[0]))


def load_frames():
    fs = sorted((LOOK / "frames").glob("*.png"))
    return [f.name for f in fs], np.stack([cv2.imread(str(f)) for f in fs])


def states(st):
    """(frame, column) -> 'fill' / 'empty' / 'alert' / '' for each gauge's columns."""
    out = {}
    for g, (x0, x1) in GAUGES.items():
        mid = st[:, MID_Y, x0:x1].astype(int)
        border = st[:, BORDER_Y, x0:x1]
        alert = (border[..., 2] == 255) & (border[..., 1] == 0) & (border[..., 0] == 0)
        sat = mid.max(2) - mid.min(2)
        s = np.full(mid.shape[:2], "", object)
        s[sat > 60] = "fill"
        s[sat < 10] = "empty"
        s[alert] = "alert"
        out[g] = (x0, s)
    return out


def comp(dst, known, a, x, y):
    """Lay picture `a` (BGRA) over dst at (x, y) the client's way; `known` = dst holds the UI, not the world."""
    h, w = a.shape[:2]
    d = dst[y:y + h, x:x + w]
    k = known[y:y + h, x:x + w]
    al = a[..., 3:4].astype(np.uint32)
    mix = ((a[..., :3].astype(np.uint32) * al + d.astype(np.uint32) * (255 - al) + 127) // 255).astype(np.uint8)
    has = a[..., 3] > 0
    d[has] = mix[has]
    k[:] = np.where(a[..., 3] == 255, True, np.where(has, k, k))


def png(p):
    return cv2.imread(str(p), cv2.IMREAD_UNCHANGED)


def export_composites():
    """The client's pictures laid together: 'bar' (gauges full), 'bar_empty' (gauges empty), 'qs' (the panel)."""
    loc = json.loads((LOOK / "locate.json").read_text(encoding="utf-8"))
    out = {}
    for name, full in (("bar", True), ("bar_empty", False)):
        c = np.zeros((768, 1366, 3), np.uint8)
        k = np.zeros((768, 1366), bool)
        # placements measured: the most frame pixels equal (backgrnd2 at the bar's origin (279, 695), which the
        # gauges' and the cover's `origin` also point to; StatusBar.img's `backgrnd` does not fit the top lines)
        comp(c, k, png(EXP / "backgrnd2.png"), 279, 695)
        comp(c, k, png(EXP / "canvas_backgrnd1.png"), 286, 704)
        comp(c, k, png(EXP / "chat" / "canvas_chatbackgrnd2.png"), 286, 703)
        for key, v in loc.items():
            if key.startswith("StatusBar.img/button_") or key in ("StatusBar.img/canvas_gaugeLabel.png",
                                                                   "StatusBar.img/alertAPSP/0.png"):
                comp(c, k, png(LOOK / "export" / key), *v["xy"])
        if full:
            for g, x in (("Hp", 503), ("Mp", 611), ("Exp", 724)):
                comp(c, k, png(EXP / "gauge" / f"layer_gauge{g}.png"), x, 751)
        else:
            back = png(EXP / "gauge" / "canvas_gaugeBack.png")            # 1 px wide, 16 tall: tiled
            for x in range(502, 840):
                comp(c, k, back, x, 750)
        comp(c, k, png(EXP / "layer_gaugeCover.png"), 502, 750)
        out[name] = (c, k)
    c = np.zeros((768, 1366, 3), np.uint8)
    k = np.zeros((768, 1366), bool)
    comp(c, k, png(QS / "QuickSlot" / "layer_backgrnd.png"), 933, 588)
    comp(c, k, png(QS / "action" / "53.png"), 940, 629)                # Shift's content: JUMP (cell origin)
    comp(c, k, png(QS / "QuickSlot" / "key" / "42.png"), 942, 631)      # the labels at the cell's (2, 2)
    comp(c, k, png(QS / "QuickSlot" / "key" / "29.png"), 942, 665)
    out["qs"] = (c, k)
    return out


def pixel_set(st, names, st_map, rect, gstate):
    """The (frames x h x w x 3) values of the rect and a (frames x h x w) mask of the ones that count."""
    x0, y0, x1, y1 = rect
    v = st[:, y0:y1, x0:x1]
    m = np.ones(v.shape[:3], bool)
    if gstate and gstate[0] == "when":                                   # frames where (x, y) is saturated red
        wx, wy = gstate[1]
        px = st[:, wy, wx].astype(int)
        m &= ((px[:, 2] > 180) & (px[:, 1] < 80) & (px[:, 0] < 80))[:, None, None]
    elif gstate:
        g, s = gstate
        gx0, sm = st_map[g]
        cols = sm[:, x0 - gx0:x1 - gx0] == s                           # frames x w
        m &= cols[:, None, :]
    return v, m


def mode_img(v, m):
    """Per pixel: the most common value over the frames that count, its share, and the frame count."""
    F, H, W, _ = v.shape
    mode = np.zeros((H, W, 3), np.uint8)
    share = np.zeros((H, W))
    n = np.zeros((H, W), int)
    for y in range(H):
        for x in range(W):
            sel = v[m[:, y, x], y, x]
            if len(sel) == 0:
                continue
            c = Counter(map(tuple, sel))
            val, cnt = c.most_common(1)[0]
            mode[y, x] = val
            share[y, x] = cnt / len(sel)
            n[y, x] = len(sel)
    return mode, share, n


def spread(vals):
    vals = np.asarray(vals).reshape(-1, 3)
    if len(vals) == 0:
        return None
    c = Counter(map(tuple, vals))
    val, cnt = c.most_common(1)[0]
    return {"hex": hx(val), "n": int(len(vals)), "mode_share": round(cnt / len(vals), 4), "distinct": len(c),
            "min_rgb": [int(vals[:, 2].min()), int(vals[:, 1].min()), int(vals[:, 0].min())],
            "max_rgb": [int(vals[:, 2].max()), int(vals[:, 1].max()), int(vals[:, 0].max())],
            "others": [[hx(k), n] for k, n in c.most_common(4)[1:]]}


def main():
    names, st = load_frames()
    caps = sorted({n.rsplit("_", 1)[0] for n in names})
    st_map = states(st)
    comps = export_composites()
    pal = {}
    for name, rect, kind, gstate, layer, note in ENTRIES:
        x0, y0, x1, y1 = rect
        v, m = pixel_set(st, names, st_map, rect, gstate)
        mode, share, n = mode_img(v, m)
        used = m.reshape(m.shape[0], -1).any(1)
        e = {"note": note, "kind": kind, "rect": list(rect), "state": str(gstate[1]) if gstate else None,
             "frames": int(used.sum()), "captures": sorted({names[i].rsplit("_", 1)[0] for i in np.flatnonzero(used)}),
             "constant_px_share": round(float((share[n > 0] == 1).mean()), 4) if (n > 0).any() else None}
        const = (share == 1) & (n > 0)
        if kind == "flat":
            sel = v[m & const[None]] if const.any() else v[m]
            e.update(spread(sel))
            e["n_all"] = int(m.sum())
            e["all_pixels"] = spread(v[m])
        elif kind in ("vgrad", "hgrad"):
            stops = []
            rng = range(y1 - y0) if kind == "vgrad" else range(x1 - x0)
            for i in rng:
                if kind == "vgrad":
                    vv, mm = v[:, i], m[:, i]
                else:
                    vv, mm = v[:, :, i], m[:, :, i]
                s = spread(vv[mm])
                if s:
                    s["at"] = (y0 + i) if kind == "vgrad" else (x0 + i)
                    stops.append(s)
            e["stops"] = stops
            e["hex"] = stops[len(stops) // 2]["hex"] if stops else None
        else:
            sel = v[m & const[None]]
            c = Counter(map(tuple, sel.reshape(-1, 3)))
            tot = sum(c.values())
            e["colors"] = [[hx(k), cnt, round(cnt / tot, 4)] for k, cnt in c.most_common(8)]
            e["hex"] = e["colors"][0][0] if c else None
            e["n"] = int(tot)
        if layer in PICS:
            pc = Counter()
            for p in PICS[layer]():
                a = png(p)
                for px in a.reshape(-1, 4):
                    if px[3] == 255:
                        pc[hx(px)] += 1
            sel = v[m & const[None]].reshape(-1, 3)
            fc = Counter(hx(t) for t in sel)
            e["export"] = {"pictures": layer, "colours": [[h, n, fc.get(h, 0)] for h, n in pc.most_common(10)],
                           "note": "[hex, opaque px in the pictures, px of that hex in the frames' rect]"}
        elif layer:
            ci, ki = comps[layer]
            cr, kr = ci[y0:y1, x0:x1], ki[y0:y1, x0:x1]
            ok = kr & const
            d = np.abs(cr.astype(int) - mode.astype(int)).max(2)
            e["export"] = {"layers": layer, "compared_px": int(ok.sum()),
                           "equal_px": int((d[ok] == 0).sum()), "max_abs_diff": int(d[ok].max()) if ok.any() else None,
                           "export_mode_hex": hx(Counter(map(tuple, cr[ok])).most_common(1)[0][0]) if ok.any() else None}
        e["_mode"] = mode
        pal[name] = e
    sheet(pal, st, names)
    strip(pal, st, names)
    for e in pal.values():
        del e["_mode"]
    meta = {"frames": names, "captures": caps, "n_frames": len(names)}
    (LOOK / "palette.json").write_text(json.dumps({"_meta": meta, **pal}, indent=1), encoding="utf-8")
    for k, e in pal.items():
        ex = e.get("export", {})
        print(f"{k:28s} {e.get('hex')} fr={e['frames']:2d} const={e['constant_px_share']} "
              f"exp={ex.get('equal_px')}/{ex.get('compared_px')} d={ex.get('max_abs_diff')}")


def sheet(pal, st, names):
    K = 6
    rows = []
    img = st[names.index(STRIP_FRAME)]
    for i, (k, e) in enumerate(pal.items()):
        x0, y0, x1, y1 = e["rect"]
        mode = e["_mode"]
        crop = cv2.resize(mode, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
        if crop.shape[1] > 700:
            crop = cv2.resize(mode, (700, max(6, int(mode.shape[0] * 700 / mode.shape[1]))),
                              interpolation=cv2.INTER_NEAREST)
        crop = crop[:240]
        if e["kind"] == "flat":
            sw = [e["hex"]]
        elif e["kind"] in ("vgrad", "hgrad"):
            st_ = e["stops"]
            step = max(1, len(st_) // 16)
            sw = [s["hex"] for s in st_[::step]][:16]
        else:
            sw = [c[0] for c in e["colors"][:6]]
        h = max(crop.shape[0], 70) + 30
        R = np.full((h, 1500, 3), 255, np.uint8)
        R[22:22 + crop.shape[0], 10:10 + crop.shape[1]] = crop
        cv2.putText(R, f"{i + 1}. {k}  rect {e['rect']}  frames {e['frames']}  const {e['constant_px_share']}",
                    (10, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
        for j, s in enumerate(sw):
            b = tuple(int(s[t:t + 2], 16) for t in (5, 3, 1))
            px = 730 + j * 48
            cv2.rectangle(R, (px, 22), (px + 44, 62), b, -1)
            cv2.rectangle(R, (px, 22), (px + 44, 62), (128, 128, 128), 1)
            cv2.putText(R, s[1:], (px, 76 + (j % 2) * 11), cv2.FONT_HERSHEY_PLAIN, 0.75, (0, 0, 0), 1)
        rows.append(R)
    cv2.imwrite(str(LOOK / "palette_sheet.png"), np.vstack(rows))


def strip(pal, st, names):
    K = 3
    X0, Y0, X1, Y1 = 280, 580, 1090, 768
    img = st[names.index(STRIP_FRAME)][Y0:Y1, X0:X1]
    big = cv2.resize(img, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
    cols = [(0, 255, 255), (255, 0, 255), (0, 255, 0), (255, 255, 0), (0, 128, 255)]
    for i, (k, e) in enumerate(pal.items()):
        x0, y0, x1, y1 = e["rect"]
        c = cols[i % len(cols)]
        p0 = ((x0 - X0) * K, (y0 - Y0) * K)
        p1 = ((x1 - X0) * K - 1, (y1 - Y0) * K - 1)
        cv2.rectangle(big, p0, p1, c, 1)
        cv2.putText(big, str(i + 1), (p0[0] + 1, p0[1] + 10), cv2.FONT_HERSHEY_PLAIN, 0.8, (0, 0, 0), 2)
        cv2.putText(big, str(i + 1), (p0[0] + 1, p0[1] + 10), cv2.FONT_HERSHEY_PLAIN, 0.8, c, 1)
    cv2.imwrite(str(LOOK / "hud_strip.png"), big)


if __name__ == "__main__":
    main()
