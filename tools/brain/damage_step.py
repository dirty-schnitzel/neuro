"""PLAN-damage step D-3's own rows: THE STEP AWAY (Combat's `step`). Reads only; no game, no GPU, nothing pressed.

    python tools/brain/damage_step.py swing     -> .../damage/d3/swing.txt
    python tools/brain/damage_step.py moments   -> .../damage/d3/moments.txt

swing  DOES A WALK KEY THAT GOES DOWN INSIDE A SWING, HELD THROUGH ITS END, WALK US FROM THAT END? The user's own steps away
       on JenkinsJob2 (damage/spacing's q3d rows, 41). The walk's BEGIN is read off our tracked x: the first frame since the
       key-down (or the landing, when that is later) from which we go WALK_PX or more the step's way in each of the next two
       STRIDE_S - a walk speeds up, the slide after a landing slows down (two of the steps have one) -, then the first
       BEGIN_PX of it less the time the game's walk force needs for them. Beside it: the swing's end (the cast's attack
       key-down + the swing) and the key-down.
       Both on the recording's clock: the keys sit up to 0.035 s before their picture in that capture.
moments  THE ELEVEN SLOPE MOMENTS of the baseline run (utility_step2b1b_2) at which the bot waited beside a mob on a slope
       (damage_bot_replay.py's LOOK; that tool runs only from a copy of 0bf444a): the run's record and keys through today's
       brain in open loop (damage_fitted.py's `bot_run`), and what is on offer there. The gate: a step away or a jump over the
       mob at every one. Of each jump: where it lands, by how much its arc clears the mob's body.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tests"), str(ROOT)]
from neuro.config import corpus_root  # noqa: E402

DAMAGE = corpus_root() / "work" / "utility-plan" / "damage"
OUT = DAMAGE / "d3"
RUN = "utility_step2b1b_2"
LOOK = (137.5, 139.0, 141.5, 143.0, 144.5, 154.5, 155.5, 555.7, 556.0, 556.5, 557.0)
BEGIN_PX, WALK_PX, STRIDE_S = 3.0, 2.0, 0.067


def steps(who=None, group=None) -> list:
    """The user's recorded steps away (damage_spacing_q3.py), by their key-down."""
    rows = json.loads((DAMAGE / "spacing" / "v3" / "q3d.json").read_text(encoding="utf-8"))
    return [r for r in rows if r["cls"] == "step away" and r["group"] != "bot" and who in (None, r["who"])
            and group in (None, r["group"])]


def pct(v) -> str:
    return "none" if not len(v) else " / ".join(f"{x:+.3f}" for x in np.percentile(v, [0, 10, 50, 90, 100]))


def swing(a) -> list:
    import damage_spacing_lib as L
    lines, inside, after = [], [], []
    for r in steps("JJ2"):
        s = L.src(r["spec"])
        down, up = r["press"]
        prev = next((c for c in reversed(s.casts) if c["t"] < down and c["t"] < r["t"] - 0.01), None)
        side, force = -r["f"], float(s.reg["game.walk_force"])
        end = prev["t"] + s.swing if prev else -math.inf
        land = prev["t_free"] if prev and prev["t_free"] > end + 1e-6 else None
        i = s.at(down)
        while i < s.n - 1 and s.place[i] != "stand" and s.T[i] - down < 1.5:    # still in the air: from the landing
            i += 1
        t0, begin = float(s.T[i]), None
        while i < s.n - 1 and s.T[i] <= up + 0.5:
            at = [L.seen_x(s, s.at(float(s.T[i]) + n * STRIDE_S)) for n in range(3)]
            if None not in at and (at[1] - at[0]) * side >= WALK_PX and (at[2] - at[1]) * side > (at[1] - at[0]) * side:
                break
            i += 1
        x0 = L.seen_x(s, i)
        for k in range(i, s.n):
            if s.T[k] > up + 0.5:
                break
            if not np.isnan(s.me[k, 0]) and (s.me[k, 0] - x0) * side >= BEGIN_PX:
                begin = float(s.T[k]) - math.sqrt(2 * BEGIN_PX / force)
                break
        kind = "inside the swing" if down < end else "after it"
        if begin is not None:
            (inside if down < end else after).append((begin - max(end, t0 if land else end), begin - down) if down < end
                                                     else (begin - down, begin - down))
        lines.append(f"{r['spec']:6} {r['t']:8.2f}  key down {down - end:+7.3f} s from the swing's end, held {r['hold']:.3f}; walks from "
                     + ("never" if begin is None else f"{begin - end:+7.3f} s from it, {begin - down:+.3f} from the key") + f"  ({kind})")
    ins = np.array([x[0] for x in inside])
    lines += [f"key down inside the swing: {len(ins)} steps; the walk begins, from the swing's end (min / p10 / p50 / p90 / max): {pct(ins)}",
              f"   before the swing's end by more than 0.05 s: {int((ins < -0.05).sum())}; within 0.10 s after it: "
              f"{int(((ins >= -0.05) & (ins <= 0.10)).sum())}; later: {int((ins > 0.10).sum())}",
              f"key down after it: {len(after)} steps; the walk begins, from the key-down: {pct([x[0] for x in after])}"]
    return lines


def moments(a) -> list:
    from damage_fitted import bot_run
    lines, left, good = [], list(LOOK), 0
    for t, _, c, s in bot_run(RUN):
        if not left:
            break
        if t < left[0]:
            continue
        at = left.pop(0)
        near = [(int(s.mob_id[j]), round(float(s.mob_x[j]) - s.x), round(float(s.mob_y[j]) - s.floor_y), c._left(s, j)) for j in s.level
                if abs(float(s.mob_x[j]) - s.x) < 250]
        moves = [o for o in c.opts if o.data["do"] in ("step", "cross")]
        good += bool(moves)
        say = lambda o: (f"{o.name} ({o.data['need']:.0f} px)" if o.data["do"] == "step" else       # noqa: E731
                         f"{o.name} (lands {o.data['land'] - s.x:+.0f} px, clears {o.data['clear']:+.0f} px, touches {o.data['touch']})")
        lines.append(f"{at:6.1f} x {s.x:.0f} y {s.y:.0f} {s.place}, free {s.free_at - s.t:+.2f} s, walk key {s.walk}, floor {s.floor_lo:.0f}.."
                     f"{s.floor_hi:.0f}; mobs (id, dx, dy, casts) {near}: {', '.join(map(say, moves)) or 'NO STEP, NO JUMP'}; the rest: "
                     f"{', '.join(o.name for o in c.opts if o not in moves) or 'nothing'}")
    lines.append(f"A STEP OR A JUMP OVER THE MOB ON OFFER: {good} of {len(LOOK)}  {'MET' if good == len(LOOK) else 'MISSED'}")
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="do", required=True)
    sub.add_parser("swing")
    sub.add_parser("moments")
    a = ap.parse_args()
    lines = {"swing": swing, "moments": moments}[a.do](a)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.do}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
