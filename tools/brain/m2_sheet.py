"""PLAN-motor.md step M2: THE PICTURE SHEETS for the step's decisions - the cases a number alone does not show.

    python tools/brain/m2_sheet.py            # -> F:\\dev\\maple-corpus\\work\\motor\\m2\\sheets\\

  chord_holds_<STRETCH>.png   a chord's two holds, one dot a chord (jump hold across, attack hold up, log scales): the
                              user's graded stretch, the user's fitted stretches of that state, the bot on seeds 1-3
                              - the row `chord.corr_holds` (JJ2-2: the user's 0.58 against the bot's 0.17)
  rhythm_<STRETCH>.png        the gaps from one attack key-down to the next (0.4-1.4 s), the user's stretch over the
                              bot's three seeds; the gate's window (the swing + 0.07 .. + 0.33 s) and each median

Nothing is tuned: the same synth() and the same statistics as the gate (resynth.py, likeness.py). cv2 only (the
headless build: PNG files).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.append(str(HERE))
import amend_hands as AH  # noqa: E402
import likeness as L  # noqa: E402
import resynth as R  # noqa: E402
from style_fit import GRADE  # noqa: E402

OUT = R.OUT / "sheets"
SEEDS = (1, 2, 3)
INK, GREY, USER, BOT = (30, 30, 30), (170, 170, 170), (160, 90, 20), (40, 60, 200)      # BGR
FONT = cv2.FONT_HERSHEY_SIMPLEX


def text(img, s, x, y, scale=0.5, col=INK, bold=False):
    cv2.putText(img, s, (int(x), int(y)), FONT, scale, col, 2 if bold else 1, cv2.LINE_AA)


def scatter(pairs, title, col, lo=0.04, hi=0.45, size=360):
    """One panel: log(jump hold) across, log(attack hold) up."""
    pad_l, pad_b, pad_t = 52, 40, 46
    img = np.full((size + pad_t + pad_b, size + pad_l + 16, 3), 255, np.uint8)
    f = lambda v: (math.log(v) - math.log(lo)) / (math.log(hi) - math.log(lo))      # noqa: E731
    for v in (0.05, 0.1, 0.2, 0.4):
        x = pad_l + int(f(v) * size)
        y = pad_t + size - int(f(v) * size)
        cv2.line(img, (x, pad_t), (x, pad_t + size), (225, 225, 225), 1)
        cv2.line(img, (pad_l, y), (pad_l + size, y), (225, 225, 225), 1)
        text(img, f"{v:g}", x - 12, pad_t + size + 16, 0.4)
        text(img, f"{v:g}", 8, y + 4, 0.4)
    cv2.rectangle(img, (pad_l, pad_t), (pad_l + size, pad_t + size), INK, 1)
    for a, b in pairs:                                       # logs of the two holds
        x = pad_l + (a - math.log(lo)) / (math.log(hi) - math.log(lo)) * size
        y = pad_t + size - (b - math.log(lo)) / (math.log(hi) - math.log(lo)) * size
        if pad_l <= x <= pad_l + size and pad_t <= y <= pad_t + size:
            cv2.circle(img, (int(x), int(y)), 3, col, -1, cv2.LINE_AA)
    r = AH.corr(pairs)
    text(img, title, pad_l, 18, 0.5, INK, True)
    text(img, f"r {r:.2f}   n {len(pairs)}" if r is not None else f"n {len(pairs)}", pad_l, 38, 0.5, col, True)
    text(img, "jump hold, s", pad_l + size - 100, pad_t + size + 34, 0.42)
    return img


def chord_sheet(name, style):
    s = R.stretch(name)
    kr = s["key_role"]
    panels = [scatter(L.stats(s["keys"], s["iv"], kr, L.BANK_GRID)["chord.corr_holds"][1],
                      f"the user, {name}", USER)]
    S_fit = None
    for f in GRADE[name]:
        fs = R.stretch(f)
        st = L.stats(fs["keys"], fs["iv"], fs["key_role"], L.BANK_GRID)
        S_fit = st if S_fit is None else L.merge(S_fit, st)
    panels.append(scatter(S_fit["chord.corr_holds"][1], "the user, fitted: " + ", ".join(GRADE[name]), USER))
    for seed in SEEDS:
        bot = R.synth(name, style, seed)
        panels.append(scatter(L.stats(bot["keys"], s["iv"], kr, L.BANK_GRID)["chord.corr_holds"][1],
                              f"the bot, seed {seed}", BOT))
    head = np.full((40, sum(p.shape[1] for p in panels), 3), 255, np.uint8)
    text(head, f"{name}: a chord's two holds, one dot a chord (attack hold up, jump hold across; log scales, seconds)."
               f" The gate's row chord.corr_holds = the difference of r", 10, 26, 0.55, INK, True)
    img = np.vstack([head, np.hstack(panels)])
    OUT.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(OUT / f"chord_holds_{name}.png"), img)
    print(OUT / f"chord_holds_{name}.png")


def gaps(keys, s):
    ak = s["roles"]["attack"]
    a = [e["t"] for e in L.clip(keys, s["iv"]) if e["key"] == ak and e["down"]]
    return [(x, y - x) for x, y in zip(a, a[1:])]


def rhythm_sheet(name, style):
    s = R.stretch(name)
    swing_at = lambda t: s["state"].at(t)[0]                  # noqa: E731
    rows = [("the user", USER, gaps(s["keys"], s))]
    for seed in SEEDS:
        rows.append((f"the bot, seed {seed}", BOT, gaps(R.synth(name, style, seed)["keys"], s)))
    lo, hi, step, W, H, pad = 0.40, 1.40, 0.02, 1000, 150, 60
    sw = float(np.median([swing_at(t) for t, _ in rows[0][2]]))
    img = np.full((50 + len(rows) * (H + 40) + 30, W + 2 * pad, 3), 255, np.uint8)
    text(img, f"{name}: attack key-down -> the next one, s (bars of 0.02 s). Shaded: the gate's window, the swing "
              f"{sw:.2f} + 0.07 .. + 0.33 s; the line: the median inside it", 10, 26, 0.55, INK, True)
    X = lambda v: int(pad + (v - lo) / (hi - lo) * W)         # noqa: E731
    for n, (label, col, g) in enumerate(rows):
        y0 = 50 + n * (H + 40)
        cv2.rectangle(img, (X(sw + 0.07), y0), (X(sw + 0.33), y0 + H), (235, 240, 235), -1)
        v = np.array([d for _, d in g])
        cnt, edges = np.histogram(v, np.arange(lo, hi + 1e-9, step))
        top = max(cnt.max(), 1)
        for c, e in zip(cnt, edges):
            cv2.rectangle(img, (X(e) + 1, y0 + H - int(c / top * (H - 8))), (X(e + step) - 1, y0 + H), col, -1)
        inside = [d for t, d in g if swing_at(t) + 0.07 <= d <= swing_at(t) + 0.33]
        med = float(np.median(inside)) if inside else None
        if med is not None:
            cv2.line(img, (X(med), y0 - 4), (X(med), y0 + H), INK, 2)
        cv2.line(img, (pad, y0 + H), (pad + W, y0 + H), INK, 1)
        text(img, f"{label}: median {med:.4f} s, n {len(inside)} of {len(g)} gaps" if med else label, pad, y0 + H + 18,
             0.5, col, True)
        for tick in np.arange(lo, hi + 1e-9, 0.1):
            cv2.line(img, (X(tick), y0 + H), (X(tick), y0 + H + 4), INK, 1)
            if n == len(rows) - 1:
                text(img, f"{tick:.1f}", X(tick) - 10, y0 + H + 34, 0.4)
    cv2.imwrite(str(OUT / f"rhythm_{name}.png"), img)
    print(OUT / f"rhythm_{name}.png")


def main():
    style = json.loads(R.STYLE.read_text(encoding="utf-8"))
    for name in ("JJ2-2", "REF6"):
        chord_sheet(name, style)
    for name in ("REF3", "JJ2-2"):
        rhythm_sheet(name, style)


if __name__ == "__main__":
    main()
