"""PLAN-utility 2b-1, part c: THE BOT'S CLOSE CASTS AGAINST THE TWO RULES BUILT - of close_bot.py's rows (OUT/
bot_casts.json: every cast of four live runs with a mob within 150 px, its geometry at the release), how many would
no longer be offered as they were cast. Reads only; no GPU.

    python tools/brain/close_offer.py        -> a table a run, OUT/offer_2b1.json

THE RULES, as neuro/brain/utility builds them (the numbers: the facts registry and the style file, read here):
  the near end    the target's centre behind our x at the release (cx < 0): no target of a throw to that side.
                  "another in front" = one of the row's three nearest mobs has its centre in front, its body inside
                  the reach and its feet inside the throw's band: a cast to that side may still be offered, at it.
  the punch zone  a cast from the ground - `ground`, `held` - with one of the three nearest mobs at the floor's
                  height (its feet inside the throw's band) whose centre is from `game.punch_back_px` behind our x to
                  `game.punch_px` in front, + the style's margin at both ends. "the zone before" = the rule this
                  step replaced: a ground shot (not the held key) with a mob of that side's box - its body reaching
                  in front - within 65 px + the margin by its centre.
A `chord` (a jump-shot's chord the Motor sent attack key first: a cast from the ground) is no ground shot the brain
offers: counted on its own line, by the same zone.
The geometry is the release's (the tracker's places at the key-down + 0.125 s), not the brain's at its decision
(`x_cast`): a count beside the measurement, not a replay of the brain.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_lib as L  # noqa: E402

from neuro.brain.utility import style as styles  # noqa: E402

NAMES = ("utility_step2", "utility_step2b", "utility_step2a", "20261213_013450_1")
OLD_PX = 65.0


def main():
    reg = L.registry()
    front, back = float(reg["game.punch_px"]), float(reg["game.punch_back_px"])
    lo_, R, ylo, yhi = reg["us.throw_box"]
    m = float(styles.load("user").combat["punch_px"])
    rows = json.loads((L.OUT / "bot_casts.json").read_text(encoding="utf-8"))["casts"]
    print(f"the punch zone: a centre {-back:g}..{front:g} px, the style's margin {m:g} at both ends; the reach {R:g}, "
          f"the band {ylo:g}..{yhi:g}")
    out = {}
    for name in NAMES:
        for dry in (True, False):
            T = Counter()
            for r in rows:
                if r["run"] != name or bool(r["reacted"]) == dry:
                    continue
                g = r["target"]
                level = [z for z in r["mobs"] if ylo <= z["feet_dy"] <= yhi]
                behind = g["cx"] < 0
                ground = r["kind"] in ("ground", "held")
                zone = any(-back - m <= z["cx"] <= front + m for z in level)
                old = r["kind"] == "ground" and any(
                    abs(z["cx"]) <= OLD_PX + m and z["cx"] >= -L.body(reg, z["kid"])[2] for z in level)
                T["n"] += 1
                T["behind"] += behind
                T["behind, another in front"] += behind and any(
                    z["cx"] >= 0 and z["gap"] <= R for z in level if z["id"] != g["id"])
                T["ground"] += ground
                T["ground in the zone"] += ground and zone
                T["ground in the zone before"] += old
                T["ground in the zone, not behind"] += ground and zone and not behind
                T["chord"] += r["kind"] == "chord"
                T["chord in the zone"] += r["kind"] == "chord" and zone
                T["no longer offered"] += behind or (ground and zone)
                if dry:
                    T[f"left: {r.get('class')}"] += not (behind or (ground and zone))
            out[f"{name} {'no reaction' if dry else 'reacted'}"] = dict(T)
    cols = ("n", "behind", "behind, another in front", "ground", "ground in the zone", "ground in the zone before",
            "ground in the zone, not behind", "chord", "chord in the zone", "no longer offered")
    for dry in ("no reaction", "reacted"):
        print(f"\nclose casts, {dry}: " + " | ".join(cols))
        for name in NAMES:
            T = out[f"{name} {dry}"]
            print(f"  {name:<20} " + " | ".join(f"{T.get(c, 0):>3}" for c in cols)
                  + ("   left: " + ", ".join(f"{k[6:]} {v}" for k, v in sorted(T.items()) if k.startswith("left: ") and v)
                     if dry == "no reaction" else ""))
    (L.OUT / "offer_2b1.json").write_text(json.dumps(
        {"punch_px": front, "punch_back_px": back, "margin": m, "reach": R, "runs": out}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
