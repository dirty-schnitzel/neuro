"""A run's SCORES OVER TIME (PLAN-utility.md B13), drawn from the utility brain's decision log: "it drank at 39 % at
2:10" has a picture. One PNG, small panels over one time axis (cv2 is headless here: no window - a file).

    python tools/brain/scores.py RUN_OR_LOG [--t0 S] [--t1 S] [--out FILE.png]

RUN_OR_LOG: a hunt's folder (its ticks.jsonl: the log is each tick's `timings.u`) or a decision log as
tools/brain/replay_brain.py writes it (one JSON line a tick). --t0 / --t1: the stretch to draw (default: all).

  HP, MP     the share of the max as the HUD showed it; the line drawn for the episode (a step line: it changes when a
             potion's HUD step ended the episode); the critical line; a mark on the share at every tap the goal asked
             for (filled: urgent)
  scores     G of every goal (EXP; a gap where it had no option) - one line a goal, the goals in the log's own order
  goal       the foreground goal that owned the body (a band; empty: none), and where the brain stopped
The colours are the dataviz skill's reference palette, its categorical slots in their fixed order (its own validated
instance; the validator script needs Node, which this machine lacks - not re-run here); text is never in a series
colour; the critical line is the reserved status red, named on the chart. A static picture: no hover layer.
"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
CRITICAL, INK, INK2, GRID, AXIS, SURFACE = "#dc3c3d", "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
SS = 2                              # drawn at twice the size, then reduced: smooth lines
W, LEFT, RIGHT, TOP = 1600, 70, 150, 56


def font(px, bold=False):
    for name in (("segoeuib.ttf",) if bold else ()) + ("segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, px * SS)
        except OSError:
            continue
    return ImageFont.load_default()


def load(src: Path) -> list:
    """The decision log's rows, in time order."""
    f = src / "ticks.jsonl" if src.is_dir() else src
    rows = []
    with open(f, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            u = (r.get("timings") or {}).get("u") if "timings" in r else r
            if u and "t" in u:
                rows.append(u)
    return rows


class Panel:
    def __init__(self, d, y0, h, t0, t1, lo, hi, title, unit=""):
        self.d, self.y0, self.h, self.t0, self.t1, self.lo, self.hi = d, y0, h, t0, t1, lo, hi
        d.text((LEFT * SS, (y0 - 22) * SS), title, fill=INK, font=font(13, True))
        for k in range(5):                               # hairline grid, the values in the secondary ink
            v = lo + (hi - lo) * k / 4
            y = self.y(v)
            d.line([(LEFT * SS, y), ((W - RIGHT) * SS, y)], fill=AXIS if k == 0 else GRID, width=SS)
            d.text(((LEFT - 8) * SS, y), f"{v:.2f}{unit}" if hi <= 2 else f"{v:,.0f}{unit}", fill=INK2, font=font(11),
                   anchor="rm")

    def x(self, t):
        return (LEFT + (W - LEFT - RIGHT) * (t - self.t0) / max(self.t1 - self.t0, 1e-9)) * SS

    def y(self, v):
        v = min(max(v, self.lo), self.hi)
        return (self.y0 + self.h - self.h * (v - self.lo) / max(self.hi - self.lo, 1e-9)) * SS

    def line(self, pts, color, width=2, step=False):
        """A polyline through (t, v); a None value breaks it. `step`: the value holds until the next point."""
        run = []
        for t, v in pts + [(None, None)]:
            if v is None:
                if len(run) > 1:
                    self.d.line(run, fill=color, width=width * SS, joint="curve")
                elif run:                                # one tick alone (a goal that fired and waits): a dot
                    (cx, cy), k = run[0], 2.5 * SS
                    self.d.ellipse([cx - k, cy - k, cx + k, cy + k], fill=color)
                run = []
                continue
            if step and run:
                run.append((self.x(t), run[-1][1]))
            run.append((self.x(t), self.y(v)))

    def label(self, v, text, color):
        """A series named at its right end: a swatch in its colour, the name in ink."""
        y = self.y(v)
        x = (W - RIGHT + 8) * SS
        self.d.line([(x, y), (x + 14 * SS, y)], fill=color, width=2 * SS)
        self.d.text((x + 20 * SS, y), text, fill=INK, font=font(11), anchor="lm")


def spread(labels, gap):
    """[(y value in px, ...)] moved apart so that end labels do not sit on each other."""
    out = sorted(labels, key=lambda r: r[0])
    for i in range(1, len(out)):
        if out[i][0] - out[i - 1][0] < gap:
            out[i] = (out[i - 1][0] + gap, *out[i][1:])
    return out


def draw(rows, out: Path, t0=None, t1=None, title="") -> Path:
    rows = [r for r in rows if (t0 is None or r["t"] >= t0) and (t1 is None or r["t"] <= t1)]
    if not rows:
        raise SystemExit("no decision log rows in that stretch")
    t0, t1 = rows[0]["t"], rows[-1]["t"]
    goals = list(dict.fromkeys(g for r in rows for g in r.get("goals") or {}))
    pots = [g for g in goals if g.startswith("potion.")]
    H = TOP + 150 * len(pots) + 190 + 70 + 40
    im = Image.new("RGB", (W * SS, H * SS), SURFACE)
    d = ImageDraw.Draw(im)
    d.text((LEFT * SS, 14 * SS), title or "The utility brain's scores over time", fill=INK, font=font(16, True))
    d.text((LEFT * SS, 36 * SS), f"{t0:.1f} s .. {t1:.1f} s of the run, {len(rows)} ticks", fill=INK2, font=font(11))
    y = TOP + 30
    for g in pots:                                       # ---- one panel a potion goal: the share against its lines
        use = g.split(".", 1)[1].upper()
        p = Panel(d, y, 100, t0, t1, 0.0, 1.0, f"{use}: the share of its max, and the line drawn for the episode")
        term = lambda r, k: ((r.get("goals") or {}).get(g) or {}).get("terms", {}).get(k)     # noqa: E731
        crit = next((term(r, "critical") for r in rows if term(r, "critical") is not None), None)
        if crit is not None:
            for a in range(LEFT, W - RIGHT, 12):         # the critical line: dashed, in the reserved status red
                d.line([(a * SS, p.y(crit)), ((a + 6) * SS, p.y(crit))], fill=CRITICAL, width=SS)
        p.line([(r["t"], term(r, "line")) for r in rows], SERIES[1], 2, step=True)
        p.line([(r["t"], term(r, "share")) for r in rows], SERIES[0], 2)
        for r in rows:                                   # the taps: a mark on the share, ringed in the surface colour
            for a in r.get("acts") or ():
                if a.get("goal") == g and term(r, "share") is not None:
                    cx, cy, k = p.x(r["t"]), p.y(term(r, "share")), 5 * SS
                    d.ellipse([cx - k - SS, cy - k - SS, cx + k + SS, cy + k + SS], fill=SURFACE)
                    d.ellipse([cx - k, cy - k, cx + k, cy + k], fill=INK if a.get("urgent") else SURFACE,
                              outline=INK, width=2 * SS)
        last = rows[-1]
        ends = [(p.y(term(last, "share") or 0) / SS, f"{use} share", SERIES[0]),
                (p.y(term(last, "line") or 0) / SS, "the drawn line", SERIES[1])]
        if crit is not None:
            ends.append((p.y(crit) / SS, f"critical {crit:.2f}", CRITICAL))
        for yy, text, color in spread(ends, 15):
            x = (W - RIGHT + 8) * SS
            d.line([(x, yy * SS), (x + 14 * SS, yy * SS)], fill=color, width=2 * SS)
            d.text((x + 20 * SS, yy * SS), text, fill=INK, font=font(11), anchor="lm")
        y += 150
    # ---- every goal's score
    gs = [v["G"] for r in rows for v in (r.get("goals") or {}).values() if v.get("G") is not None]
    lo, hi = min(gs + [0.0]), max(gs + [1.0])
    p = Panel(d, y, 130, t0, t1, lo, hi, "Every goal's score G, EXP (a gap: it had no option)")
    ends = []
    for k, g in enumerate(goals):
        pts = [(r["t"], ((r.get("goals") or {}).get(g) or {}).get("G")) for r in rows]
        p.line(pts, SERIES[k % len(SERIES)], 2)
        ends.append((y + 12 + 16 * k, g, SERIES[k % len(SERIES)]))
    for yy, text, color in ends:                         # a legend: the goals in the log's order
        x = (W - RIGHT + 8) * SS
        d.line([(x, yy * SS), (x + 14 * SS, yy * SS)], fill=color, width=2 * SS)
        d.text((x + 20 * SS, yy * SS), text, fill=INK, font=font(11), anchor="lm")
    y += 190
    # ---- the foreground goal, the stops, the time axis
    d.text((LEFT * SS, (y - 22) * SS), "The foreground goal (empty: none owned the body); a tick mark: a tap asked",
           fill=INK, font=font(13, True))
    names = list(dict.fromkeys(r["fg"] for r in rows if r.get("fg")))
    px = lambda t: (LEFT + (W - LEFT - RIGHT) * (t - t0) / max(t1 - t0, 1e-9)) * SS      # noqa: E731
    d.rectangle([LEFT * SS, y * SS, (W - RIGHT) * SS, (y + 18) * SS], outline=AXIS, width=SS)
    for a, b in zip(rows, rows[1:]):
        if a.get("fg"):
            d.rectangle([px(a["t"]), (y + 1) * SS, px(b["t"]), (y + 17) * SS],
                        fill=SERIES[(len(goals) + names.index(a["fg"])) % len(SERIES)])
        if a.get("acts"):
            d.line([(px(a["t"]), (y + 20) * SS), (px(a["t"]), (y + 28) * SS)], fill=INK, width=SS)
        if a.get("stop"):
            d.text((px(a["t"]), (y + 30) * SS), "stop: " + a["stop"], fill=INK, font=font(11))
    for k, n in enumerate(names):
        d.rectangle([(W - RIGHT + 8) * SS, (y + 16 * k) * SS, (W - RIGHT + 22) * SS, (y + 16 * k + 10) * SS],
                    fill=SERIES[(len(goals) + k) % len(SERIES)])
        d.text(((W - RIGHT + 28) * SS, (y + 16 * k + 5) * SS), n, fill=INK, font=font(11), anchor="lm")
    span = t1 - t0
    step = next(s for s in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800) if span / s <= 16)
    t = (int(t0 / step) + 1) * step
    while t <= t1:
        d.line([(px(t), (y + 40) * SS), (px(t), (y + 45) * SS)], fill=AXIS, width=SS)
        d.text((px(t), (y + 48) * SS), f"{t:.0f} s" if step < 60 else f"{t / 60:.0f} min", fill=INK2, font=font(11),
               anchor="mt")
        t += step
    out.parent.mkdir(parents=True, exist_ok=True)
    im.resize((W, H), Image.LANCZOS).save(out)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src", type=Path)
    ap.add_argument("--t0", type=float, default=None)
    ap.add_argument("--t1", type=float, default=None)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    rows = load(a.src)
    out = a.out or (a.src / "scores.png" if a.src.is_dir() else a.src.with_suffix(".png"))
    print(draw(rows, out, a.t0, a.t1, f"The utility brain's scores over time - {a.src.name}"))


if __name__ == "__main__":
    sys.exit(main())
