"""PLAN-utility 2b-2, the offline pass, item `gapfall`: THE USER'S OWN MOVING JUMP-SHOTS NEAR A FLOOR'S END - does the
hand's gap (the body free -> the jump key, the walk key down) shorten when the floor's end is near, and how close to
the end do the user's own landings come?

    python tools/brain/b2_gapfall_user.py [--caps JJ2 REF] [--out FILE]

From the kept replays (capload.Cap: our place per frame, the user's keys, the map's graph): every jump key-down of
the user's with a walk key down that has been down since the body was free, on the ground at the key, after a cast
(an attack key-down within 1.5 s before it). The body's free moment = the later of the last landing seen (the first
standing frame after the air) and the last attack key-down + the recorded character's swing (`us.swing_s` with the
capture's buffs). For each: the gap, the room ahead at the free moment (the floor's end on the walk's side less our x
there), the landing (the first standing frame after the jump) and the margin left to the end there (a landing on
another floor = left the floor). Then the gaps by the room ahead.
"""
import argparse
import statistics
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
from replay_brain import cap_of  # noqa: E402

from neuro.motor import gestures as G  # noqa: E402

ACTIVE = {"JJ2": (), "REF": ("Haste", "Claw Booster"), "M1": ("Haste",), "M2": ("Haste",), "M3": ("Haste",)}


def q(v, p):
    return float(np.percentile(np.asarray(v, float), p)) if len(v) else float("nan")


def rows_of(name) -> tuple:
    cp = cap_of(name)
    f = cp.facts(active=ACTIVE.get(name, ()))
    roles = G.roles_of(cp.profile)
    jk, ak = roles["jump"], roles["attack"]
    swing, hop = float(f["us.swing_s"]), float(f["us.hop_px"])
    att = sorted(t0 for t0, _ in cp.pr.get(ak, []))
    out = []
    for t0, _ in cp.pr.get(jk, []):
        i = cp.at(t0)
        if cp.place[i] != cp.STAND or np.isnan(cp.me[i, 0]):
            continue
        sides = [s for s, k in ((-1, "left"), (1, "right")) if cp.held(t0, k)]
        if len(sides) != 1:
            continue
        side = sides[0]
        k = np.searchsorted(att, t0) - 1
        if k < 0 or t0 - att[k] > 1.5:
            continue
        # the last landing before the key: the last air -> stand change
        j = i
        while j > 0 and cp.T[i] - cp.T[j] < 2.0 and not (cp.place[j] == cp.STAND and cp.place[j - 1] == cp.AIR):
            j -= 1
        land_prev = cp.T[j] if (j > 0 and cp.place[j] == cp.STAND and cp.place[j - 1] == cp.AIR) else -np.inf
        free = max(land_prev, att[k] + swing)
        gap = t0 - free
        if not -0.1 <= gap <= 1.5:
            continue
        key = "left" if side < 0 else "right"
        if not any(a <= free + 0.02 and (b is None or b >= t0) for a, b in cp.pr.get(key, [])):
            continue                                    # the walk key was not down through the gap
        node = int(cp.node[i])
        kk = cp.g.index.get(node)
        if kk is None:
            continue
        end = float(cp.g.right[kk]) if side > 0 else float(cp.g.left[kk])
        fi = cp.at(free)
        if np.isnan(cp.me[fi, 0]):
            continue
        room_free = (end - float(cp.me[fi, 0])) * side
        # the landing: the first standing frame after the air that follows the key
        m = i
        while m < cp.n - 1 and cp.T[m] - t0 < 0.3 and cp.place[m] != cp.AIR:
            m += 1
        if cp.place[m] != cp.AIR:
            continue
        while m < cp.n - 1 and cp.T[m] - t0 < 2.5 and cp.place[m] != cp.STAND:
            m += 1
        if cp.place[m] != cp.STAND or np.isnan(cp.me[m, 0]):
            continue
        same = int(cp.node[m]) == node
        out.append({"cap": name, "t": round(float(t0), 3), "side": side, "gap": round(float(gap), 4),
                    "room_free": round(room_free, 1), "room_key": round((end - float(cp.me[i, 0])) * side, 1),
                    "margin": round((end - float(cp.me[m, 0])) * side, 1) if same else None, "same": same})
    return out, swing, hop, float(f["us.walk_speed"])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--caps", nargs="+", default=["JJ2", "REF"])
    ap.add_argument("--out")
    a = ap.parse_args()
    lines = []

    def say(x=""):
        lines.append(x)
        print(x)

    for name in a.caps:
        rows, swing, hop, v = rows_of(name)
        say(f"[{name}] swing_s {swing:g}, hop_px {hop:g}, walk_speed {v:g}; the user's moving jump-shots after a cast, "
            f"the walk key down through the gap: n {len(rows)}")
        if not rows:
            continue
        g = sorted(r["gap"] for r in rows)
        say(f"   gaps: min {g[0]:.3f} median {statistics.median(g):.3f} p90 {q(g, 90):.3f} p99 {q(g, 99):.3f} max {g[-1]:.3f}")
        same = [r for r in rows if r["same"]]
        mg = sorted(r["margin"] for r in same)
        say(f"   landed on the same floor {len(same)}, on another {len(rows) - len(same)}; the margin to the end at the "
            f"landing: min {mg[0]:.1f} p1 {q(mg, 1):.1f} p5 {q(mg, 5):.1f} median {statistics.median(mg):.1f}; within 20 px "
            f"{sum(1 for x in mg if x < 20)}")
        for lo, hi in ((-1e9, hop + 60), (hop + 60, hop + 150), (hop + 150, 1e9)):
            sub = [r["gap"] for r in rows if lo <= r["room_free"] < hi]
            if sub:
                say(f"   the room ahead at the free moment {max(lo, -999):7.0f}..{min(hi, 9999):5.0f} px: n {len(sub):4d}, gaps median "
                    f"{statistics.median(sub):.3f} p90 {q(sub, 90):.3f} max {max(sub):.3f}")
        off = [r for r in rows if not r["same"]]
        if off:
            say("   left the floor: " + "; ".join(f"{r['t']} s gap {r['gap']:.3f} room at free {r['room_free']:.0f}" for r in off[:12]))
        long = sorted(rows, key=lambda r: -r["gap"])[:8]
        say("   the longest gaps: " + "; ".join(f"{r['gap']:.3f} s room at free {r['room_free']:.0f} margin {r['margin']}" for r in long))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
