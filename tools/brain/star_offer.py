"""PLAN-utility 2b-0, the build, part e (offline, as 2b-1's part c): THE BOT'S CLOSE CASTS AGAINST THE BAND - of
close_bot.py's rows (step2b1/bot_casts.json: every cast of four live runs with a mob within 150 px), how many would
no longer be offered as they were cast, now that the brain is offered shots by the star's band (the registry's
`us.throw_band`) in place of the rectangle. Reads only; no GPU.

    python tools/brain/star_offer.py        -> a table a run, OUT/build/offer_2b0.json, offer_2b0.txt

A cast is NO LONGER OFFERED AS CAST when
  the band        NO seen live mob's body box overlaps the band on the side cast to, with its centre not behind our x
                  (2b-1's near end, kept): the band from our x and feet at the key-down + MOMENT - the moment "2b-0,
                  measured" graded the bot's runs at (0.017 s), from star_build.py's snapshots (step2b0/cases.pkl,
                  joined on the run and the cast's time). "The target out" (beside it): the row's own target is not in
                  the band, whatever else is.
  the punch zone  2b-1's rule, unchanged, as close_offer.py counts it at the release: a cast from the ground with a
                  mob at the floor's height whose centre is inside the zone + the style's margin.
"2b-1" = close_offer.py's own count for the same rows (the centre behind us at the release, or the punch zone): what
2b-1's two rules alone took. A count beside the measurement, not a replay of the brain (its `x_cast`, its decision
0.25-0.6 s before the key).
"""
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_lib as L  # noqa: E402
import star_lib as S  # noqa: E402

from neuro.brain.utility import style as styles  # noqa: E402

NAMES = ("utility_step2", "utility_step2b", "utility_step2a", "20261213_013450_1")
MOMENT = 0.017
BAND = dict(S.MEOW, near=True)


def in_band(case, moment=MOMENT):
    """(ids of the seen live mobs inside the band on the cast's side, was our place known) at the moment."""
    sn = case["snap"].get(moment)
    if sn is None:
        return None
    x, y, ms = sn
    if not ms:
        return set()
    recs = [dict(S.rel(mx, my, kind, x, y, case["f"]), R=case["R"]) for _, kind, mx, my in ms]
    ok = S.shape_b(S.arrays(recs), BAND)
    return {ms[k][0] for k in np.flatnonzero(ok)}


def main():
    reg = L.registry()
    front, back = float(reg["game.punch_px"]), float(reg["game.punch_back_px"])
    _, R, ylo, yhi = reg["us.throw_box"]
    m = float(styles.load("user").combat["punch_px"])
    rows = json.loads((S.STEP2B1 / "bot_casts.json").read_text(encoding="utf-8"))["casts"]
    with open(S.OUT / "cases.pkl", "rb") as fh:
        cases = {(c["cap"], round(c["t"], 3)): c for c in pickle.load(fh)["bot"]}
    lines = [f"the band {S.MEOW['x0']:g} px .. R ahead, its centre {S.MEOW['c']:g} px up, half height {S.MEOW['h0']:g} "
             f"+ {S.MEOW['k']:g} a px, the near end kept; our feet at the key-down + {MOMENT} s; the punch zone "
             f"{-back:g}..{front:g} px + {m:g}"]
    out = {}
    for dry in (True, False):
        cols = ("n", "2b-1: no longer offered", "the band: no mob in it", "the target out", "ground in the zone",
                "no longer offered", "not judged")
        lines.append(f"\nclose casts, {'no reaction' if dry else 'reacted'}: " + " | ".join(cols))
        for name in NAMES:
            T = Counter()
            for r in rows:
                if r["run"] != name or bool(r["reacted"]) == dry:
                    continue
                T["n"] += 1
                g = r["target"]
                level = [z for z in r["mobs"] if ylo <= z["feet_dy"] <= yhi]
                zone = r["kind"] in ("ground", "held") and any(-back - m <= z["cx"] <= front + m for z in level)
                T["2b-1: no longer offered"] += g["cx"] < 0 or zone
                T["ground in the zone"] += zone
                c = cases.get((name, round(r["t"], 3)))
                ins = None if c is None else in_band(c)
                if ins is None:
                    T["not judged"] += 1
                    T["no longer offered"] += g["cx"] < 0 or zone
                    continue
                T["the band: no mob in it"] += not ins
                T["the target out"] += g["id"] not in ins
                gone = not ins or zone
                T["no longer offered"] += gone
                if dry and not gone:
                    T[f"left: {r.get('class')}" + ("" if g["id"] in ins else " (another mob in the band)")] += 1
            out[f"{name} {'no reaction' if dry else 'reacted'}"] = dict(T)
            lines.append(f"  {name:<20} " + " | ".join(f"{T.get(c, 0):>3}" for c in cols)
                         + ("   left: " + ", ".join(f"{k[6:]} {v}" for k, v in sorted(T.items())
                                                    if k.startswith("left: ") and v) if dry else ""))
        tot = Counter()
        for name in NAMES:
            tot.update({k: v for k, v in out[f"{name} {'no reaction' if dry else 'reacted'}"].items()
                        if not k.startswith("left")})
        lines.append(f"  {'all four':<20} " + " | ".join(f"{tot.get(c, 0):>3}" for c in cols))
    d = S.OUT / "build"
    d.mkdir(parents=True, exist_ok=True)
    (d / "offer_2b0.txt").write_text("\n".join(lines), encoding="utf-8")
    (d / "offer_2b0.json").write_text(json.dumps({"moment": MOMENT, "band": BAND, "runs": out}, indent=1),
                                      encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
