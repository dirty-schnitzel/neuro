"""PLAN-utility 2b-2 offline, item 10 (`punch`): THE PICTURE SHEET of the punch zone against the game - for the user.
cv2 only (the venv has no matplotlib). Reads user_casts.json and bot_casts.json (b2_punch_user.py, b2_punch_bot.py).

    python tools/brain/b2_punch_sheet.py      -> OUT/punch_sheet.png, OUT/punch_sheet_<kind>.png

TOP, a side view to scale (4 screen px a game px both ways): our body (+-15 px, the tools' assumption; 60 px tall) facing right, and the zones as
outlines - today's fact (a mob's CENTRE from 11 behind to 87 in front; the brain adds 15 px at both ends), the rule
found here (the centre no more than 10 px behind AND the body's near edge within 64 px in front), meowdb's bare-hands
punch box (27-64 px out).
BELOW, one row a cast from the ground, at the attack key-down: a dot at the NEAREST mob's centre (|dy| <= 60), a thin
bar over its body's extent; orange = punched (no MP), blue = threw (MP spent); a circle = the user's recordings, a
diamond = the bot's live runs (labelled run and time); a black ring = the found rule predicts it wrongly.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from b2_punch_user import OUT  # noqa: E402
import b2_punch_rules as R  # noqa: E402

X0, X1, S = -80, 165, 4                  # game px shown, screen px a game px
LM, RM = 120, 170                        # left / right margins
W = LM + (X1 - X0) * S + RM
ROW = 13
PUNCH, THROW = (48, 114, 244), (224, 125, 37)          # BGR of #f47230 (orange) and #257de0 (blue)
PUNCH_L, THROW_L = (170, 200, 250), (240, 205, 170)
INK, GREY, LIGHT = (30, 30, 30), (120, 120, 120), (232, 232, 232)
FONT = cv2.FONT_HERSHEY_SIMPLEX
KINDS = ("Stump", "Dark Stump", "Red Snail", "Snail", "Blue Snail")
RULE = R.rule("F", 64, 10)
SHORT = {"utility_step2a": "2a", "utility_step2b": "2b", "utility_step2b1": "2b1", "damage_d4": "d4",
         "damage_d6": "d6"}


def sx(x):
    return int(round(LM + (x - X0) * S))


def text(img, s, x, y, sc=0.42, col=INK, th=1):
    cv2.putText(img, s, (int(x), int(y)), FONT, sc, col, th, cv2.LINE_AA)


def cases(kind=None):
    us, _ = R.cases("key")
    bots = R.bot_cases("key")
    out = []
    for src, rows in (("user", us), ("bot", bots)):
        for r in rows:
            ms = [m for m in r["ms"] if abs(m["dy"]) <= 60 and X0 <= m["cx"] <= X1 - 25]
            if not ms:
                continue
            m = min(ms, key=lambda z: abs(z["cx"]))
            if kind and m["kind"] != kind:
                continue
            wrong = R.predict(r, RULE, 40) != r["y"]
            out.append({"src": src, "r": r, "m": m, "wrong": wrong})
    out.sort(key=lambda c: (KINDS.index(c["m"]["kind"]) if c["m"]["kind"] in KINDS else 9, c["m"]["cx"]))
    return out


def side_view(img, top):
    """The side view, to scale; ground at y = top + 210."""
    g = top + 300
    cv2.line(img, (sx(X0), g), (sx(X1), g), GREY, 1)
    # our body
    cv2.rectangle(img, (sx(-15), g - 60 * S), (sx(15), g), (90, 90, 90), 2)
    cv2.arrowedLine(img, (sx(-8), g - 120), (sx(30), g - 120), (90, 90, 90), 2, tipLength=0.25)
    text(img, "us: +-15 px wide,", sx(-78), g - 220, 0.45, (90, 90, 90))
    text(img, "60 tall, facing right", sx(-78), g - 200, 0.45, (90, 90, 90))
    # zones as outlines, stacked under the ground line's level for room
    zs = [(-11, 87, g - 262, PUNCH, 1, "today's fact: a mob CENTRE from 11 px behind to 87 in front"),
          (-26, 102, g - 284, GREY, 1, "the brain's check: the same + 15 px each end (-26..+102)"),
          (-10, 64, g - 22, INK, 2, "found: centre >= -10 AND the body's near edge <= 64"),
          (27, 64, g - 8, (0, 140, 0), 1, "meowdb bare-hands punch: 27-64 px out")]
    for a, b, y, col, th, lab in zs:
        cv2.line(img, (sx(a), y), (sx(b), y), col, th + 1)
        cv2.line(img, (sx(a), y - 5), (sx(a), y + 5), col, th + 1)
        cv2.line(img, (sx(b), y - 5), (sx(b), y + 5), col, th + 1)
    for a, b, y, col, th, lab in zs:
        text(img, lab, sx(b) + 8, y + 5, 0.42, col if col != GREY else (90, 90, 90))
    # an example: a Stump (62 px wide) and a Red Snail (35 px) at the found front limit
    for w, h, lab, yy in ((62, 51, "a Stump at its punch limit (centre 95)", 0), (35, 34, "a Red Snail at its limit "
                                                                                      "(centre 80)", 1)):
        c = 64 + w / 2
        col = (150, 150, 150) if yy == 0 else (110, 110, 200)
        cv2.rectangle(img, (sx(c - w / 2), g - h * S), (sx(c + w / 2), g), col, 1)
        text(img, lab, sx(c + w / 2) + 6, g - h * S + 12, 0.38, col)
    return g


def axis(img, y, label=True):
    for v in range(-80, X1 + 1, 20):
        cv2.line(img, (sx(v), y), (sx(v), y + 5), GREY, 1)
        if label:
            text(img, f"{v:+d}" if v else "0", sx(v) - 12, y + 18, 0.4, (80, 80, 80))


def sheet(kind=None, path=None):
    cs = cases(kind)
    head = 60 + 300 + 45
    H = head + 70 + len(cs) * ROW + 130
    img = np.full((H, W, 3), 255, np.uint8)
    title = ("THE PUNCH ZONE against the game - casts from the ground at the attack key-down" +
             (f" - {kind} only" if kind else " - all mob kinds"))
    text(img, title, 12, 24, 0.62, INK, 2)
    text(img, "x = px in front of our x (+ the way we face). Each row below: one cast; dot = the NEAREST mob's centre, "
              "bar = its body's extent (registry box).", 12, 46, 0.45)
    text(img, "orange = PUNCHED (no MP, a fist; 0.36 s number)   blue = THREW (MP spent)   circle = the user's "
              "recordings   diamond = the bot's live runs   black ring = the found rule gets it wrong", 12, 66, 0.45)
    g = side_view(img, 80)
    axis(img, g + 4)
    text(img, "px in front of our x", sx(X1) - 150, g + 36, 0.42, (80, 80, 80))
    y0 = head + 50
    top, bot = y0 - 8, y0 + len(cs) * ROW
    # our body band, the limits
    cv2.rectangle(img, (sx(-15), top), (sx(15), bot), LIGHT, -1)
    cv2.line(img, (sx(0), top), (sx(0), bot), (200, 200, 200), 1)
    for v, col, th, dash in ((-11, PUNCH, 1, True), (87, PUNCH, 1, True), (-10, INK, 2, False), (64, INK, 2, False)):
        if dash:
            for yy in range(top, bot, 8):
                cv2.line(img, (sx(v), yy), (sx(v), min(yy + 4, bot)), col, th)
        else:
            cv2.line(img, (sx(v), top), (sx(v), bot), col, th)
    text(img, "centre -11 / +87 (today, dashed)", sx(87) + 4, top - 6, 0.38, PUNCH)
    text(img, "centre -10 (found)", sx(-10) - 135, top - 6, 0.38, INK)
    text(img, "near edge 64 (found)", sx(64) - 150, top - 6, 0.38, INK)
    last = None
    for k, c in enumerate(cs):
        y = y0 + k * ROW
        m, r = c["m"], c["r"]
        if m["kind"] != last:
            cv2.line(img, (8, y - 6), (W - 8, y - 6), (215, 215, 215), 1)
            text(img, m["kind"], 10, y + 4, 0.45, INK, 1)
            last = m["kind"]
        p = r["y"]
        cv2.line(img, (sx(max(m["near"], X0)), y), (sx(min(m["far"], X1)), y), PUNCH_L if p else THROW_L, 3)
        col = PUNCH if p else THROW
        cx = sx(m["cx"])
        if c["src"] == "user":
            cv2.circle(img, (cx, y), 4, col, -1, cv2.LINE_AA)
        else:
            pts = np.array([(cx, y - 6), (cx + 6, y), (cx, y + 6), (cx - 6, y)], np.int32)
            cv2.fillPoly(img, [pts], col, cv2.LINE_AA)
        if c["wrong"]:
            cv2.circle(img, (cx, y), 9, INK, 1, cv2.LINE_AA)
        lab = []
        if c["src"] == "bot":
            lab.append(f"{SHORT.get(r['run'], r['run'])} {r['t']:.2f}")
        elif c["wrong"]:
            lab.append(f"{'U13' if r['cap'].startswith('20261213') else 'JJ2'} {r['t']:.2f}")
        if abs(m["dy"]) > 15:
            lab.append(f"dy {m['dy']:+.0f}")
        if lab:
            text(img, "  ".join(lab), sx(X1) + 6, y + 4, 0.36, INK)
    axis(img, bot + 2)
    nP = sum(c["r"]["y"] for c in cs)
    nW = sum(c["wrong"] for c in cs)
    nb = sum(c["src"] == "bot" for c in cs)
    text(img, f"{len(cs)} casts with a mob within the frame ({nP} punched, {len(cs) - nP} threw; {nb} of them the "
              f"bot's); the found rule wrong on {nW} (ringed).", 12, bot + 44, 0.45)
    text(img, "The found rule is judged on ALL mobs within 40 px of height, the row shows only the nearest one. "
              "dy = the mob's feet below (+) ours.", 12, bot + 66, 0.42, (80, 80, 80))
    text(img, "Sources: 20261213_101643_2#0 (the close-cast recording; outcomes read off the frames by 2b-1), "
              "20261210_001917_1#0 (JJ2 farming; MP steps); bot: utility_step2a/2b/2b1, damage_d4/d6.", 12, bot + 88,
         0.42, (80, 80, 80))
    p = path or OUT / (f"punch_sheet_{kind.replace(' ', '_')}.png" if kind else "punch_sheet.png")
    cv2.imwrite(str(p), img)
    print(p, img.shape, len(cs), "cases")


def main():
    sheet()
    for k in KINDS[:4]:
        sheet(k)


if __name__ == "__main__":
    main()
