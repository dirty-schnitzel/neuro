"""PLAN-damage: HOW LONG THE USER'S FORWARD HOP IS, what makes it short, and whether it follows the mob's distance.
Reads the kept replays and keys only (capload); no GPU.

    python tools/brain/damage_hop.py     -> F:/dev/maple-corpus/work/utility-plan/damage/hop/hop.txt, hop.json

A forward hop = a jump key-down made standing with one walk key down at it or pressed within 0.15 s after it, that takes
off within 0.2 s. HOP = our x at the landing less our x at the take-off's frame, toward that key. V0 = our speed over
the 0.05 s around the take-off. LEAD = the walk key's down before the jump key. STILL = how fast we moved in the 0.1 s
before the walk key's down (a walk going on has a long lead). UP = the walk key's up after the take-off, s (None: past
the landing). A SHOT = an attack key-down between the jump key and the landing. MOB = the nearest seen live mob ahead at
the jump key within 60 px of our height, by its body's near edge.
"""
import bisect
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_brain as rb  # noqa: E402
from capload import LIVE  # noqa: E402
from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "damage" / "hop"


def hops(name):
    cp = rb.cap_of(name)
    f = cp.facts(active=("Haste", "Claw Booster") if name in ("REF",) else ())
    T, me, place = cp.T, cp.me, cp.place
    roles = cp.profile.roles()
    half = {}
    W = cp.walk_presses()
    att = sorted(x[0] for x in cp.pr.get(roles["attack"], []))
    out = []
    for td, _ in sorted((x[0], x[1]) for x in cp.pr.get(roles["jump"], [])):
        i = cp.at(td)
        if place[i] != cp.STAND or np.isnan(me[i, 0]):
            continue
        a = i
        while a < cp.n - 1 and place[a] == cp.STAND and T[a] - td < 0.2:
            a += 1
        if place[a] in (cp.STAND, cp.ROPE) or place[a] < 0:
            continue
        b = a
        while b < cp.n - 1 and place[b] not in (cp.STAND, cp.ROPE) and T[b] - td < 1.2:
            b += 1
        if place[b] != cp.STAND or np.isnan(me[b, 0]) or abs(me[b, 1] - me[i, 1]) > 12:
            continue
        ks = [w for w in W if w[0] <= td + 0.15 and (w[1] is None or w[1] >= td)]
        if len(ks) != 1:
            continue
        w = ks[0]
        sd = 1 if w[2] == "right" else -1
        if not np.isfinite(me[[a, b, max(a - 2, 0), min(a + 2, cp.n - 1)], 0]).all():
            continue
        v0 = (me[min(a + 2, cp.n - 1), 0] - me[a - 1, 0]) * sd / max(T[min(a + 2, cp.n - 1)] - T[a - 1], 1e-3)
        k = bisect.bisect_left(att, td)
        shot = k < len(att) and att[k] <= T[b]
        gap = None
        for m in cp.mobs[i]:
            if m[5] in LIVE and abs(m[3] - me[i, 1]) <= 60 and (m[2] - me[i, 0]) * sd > 0:
                h = half.get(m[1])
                if h is None:
                    bx = f.get(f"mob.{int(m[1])}.body_box") or [-25, 0, 25, 0]
                    h = half[m[1]] = max(-bx[0], bx[2])
                g = (m[2] - me[i, 0]) * sd - h
                gap = g if gap is None or g < gap else gap
        out.append({"cap": name, "t": float(td), "hop": float((me[b, 0] - me[a, 0]) * sd), "v0": float(v0), "lead": float(td - w[0]),
                    "up": None if w[1] is None or w[1] > T[b] else float(w[1] - T[a]), "shot": bool(shot), "gap": None if gap is None else float(gap)})
    return out, float(f["us.walk_speed"]), float(f["us.air_s"])


def q(v):
    return "-" if not len(v) else " / ".join(f"{x:.2f}" if abs(x) < 3 else f"{x:.0f}" for x in np.percentile(v, [10, 50, 90])) + f" (n {len(v)})"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lines, al = [], []
    say = lambda s: (lines.append(s), print(s, flush=True))     # noqa: E731
    for name in ("JJ2", "M1", "M2", "M3", "REF"):
        rows, v, air = hops(name)
        al += rows
        rows = [r for r in rows if r["shot"]]
        say(f"== {name}: forward hops with a shot {len(rows)}; the walk speed {v:g} x the air time {air:.3f} = {v * air:.0f} px; p10 / p50 / p90")
        say(f"  hop {q([r['hop'] for r in rows])}; v0 {q([r['v0'] for r in rows])}; lead {q([r['lead'] for r in rows])}")
        for lab, lo, hi in (("pressed after the jump key", -1, 0), ("lead 0-0.05", 0, .05), ("0.05-0.1", .05, .1), ("0.1-0.2", .1, .2), ("0.2-0.5", .2, .5), ("0.5+", .5, 99)):
            r = [x for x in rows if lo <= x["lead"] < hi]
            say(f"    {lab:27} hop {q([x['hop'] for x in r])}; v0 {q([x['v0'] for x in r])}")
        say("  by the nearest mob ahead, its body's edge at the jump key:")
        for lo, hi in ((0, 60), (60, 100), (100, 150), (150, 200), (200, 300), (300, 9e9)):
            r = [x for x in rows if x["gap"] is not None and lo <= x["gap"] < hi]
            say(f"    {lo:4}-{min(hi, 999):<4} hop {q([x['hop'] for x in r])}; lead {q([x['lead'] for x in r])}; hop under half a full one "
                f"{sum(x['hop'] < 0.5 * v * air for x in r)} of {len(r)}; key let go in the air before half of it {sum(x['up'] is not None and x['up'] < air / 2 for x in r)}")
    (OUT / "hop.json").write_text(json.dumps(al), encoding="utf-8")
    (OUT / "hop.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
