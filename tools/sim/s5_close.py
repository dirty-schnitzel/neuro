"""PLAN-simulator STEP 5: WHEN IS A CAST FROM THE GROUND AT A MOB CLOSE BY A PUNCH? On the recordings: every press of the attack key made on the ground with no swing running and a mob near in
front, and whether Lucky Seven's MP fell after it (a throw) or not (a punch). Kept replays only: no game, no GPU; idle priority.

    python tools/sim/s5_close.py [CAPTURE ...] [--list]     -> by the mob's middle in front of us, by the gap to its body, and by its height; simulator-plan/s5/close.json

near: a mob seen alive whose body reaches rules.PUNCH_HAND's height at the moment the game takes the key, its middle -40 to 130 px in front; one an earlier cast had killed is left out.
A press is left out when the swing before it may still run (a throw or a punch less than its swing + 0.1 s ago), when a throw follows a later press first, or our place is not known."""
import bisect
import collections
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import c_windows as W  # noqa: E402
from neuro.sim import rules as R  # noqa: E402
from s5_doomed import kind  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s5")


def presses(cap: str) -> list:
    """[(middle in front, gap, feet, threw, the mob's kind, t)]"""
    tape = W.Tape(cap)
    r, T, out = tape.r, tape.T, []
    downs, jumps = [a for a, _ in tape.c.pr.get("space", [])], sorted(e[0] for e in tape.keys if e[1] == "jump" and e[2])
    falls = sorted(c["fall"] for c in tape.casts)
    killed = {k["mob"]: tape.casts[k["cast"]]["t"] for k in tape.kills if k["mob"] is not None and k["cast"] is not None}
    busy = -9.0
    low, high = R.PUNCH_HAND
    for n, t in enumerate(downs):
        if t < busy:
            continue
        swing = tape.c.swing(t)
        i = min(int(np.searchsorted(T, t + r.lag, "right")) - 1, len(T) - 1)
        k = bisect.bisect_left(falls, t + 0.02)
        fall = falls[k] - t if k < len(falls) else 9.0
        busy = t + swing + 0.1
        if r.place[i] != 0 or not np.isfinite(r.x[i]) or 0.36 < fall < swing:                       # (0.36 .. the swing: a throw, but whose?)
            continue
        q = bisect.bisect_right(jumps, t + 0.01)
        if q and t - jumps[q - 1] < 0.3 or np.any(r.place[i:i + 4] != 0):                           # (a jump-shot, though the picture has him on the ground yet)
            continue
        ux, uy = float(r.x[i]), float(r.y[i] - r.off)
        walk = next((q[1] for q in reversed(tape.keys[max(0, bisect.bisect_left(tape.kt, t + 0.001) - 60):bisect.bisect_left(tape.kt, t + 0.001)]) if q[2] and q[1] in ("left", "right")), None)
        if walk is None:
            continue
        f, near = 1 if walk == "right" else -1, []
        for m in tape.cp.mobs[i]:
            j = tape.rid(m[0])
            if j in tape.tr and m[5] in ("live", "hit") and not killed.get(j, 1e18) < t - 0.05:
                box, d, y = kind(tape.tr[j].kind).box, (m[2] - ux) * f, m[3] - uy
                if -40 <= d <= 130 and y + box[1] <= high and y >= low:
                    lo, hi = (d + box[0], d + box[2]) if f > 0 else (d - box[2], d - box[0])
                    near.append((abs(d), round(d), round(max(0.0, lo)), round(y), fall <= 0.36, tape.tr[j].kind, round(t, 2)))
        if near:
            out.append(min(near)[1:])
    return out


def main():
    W.k_.SetPriorityClass(W.ctypes.c_void_p(W.k_.GetCurrentProcess()), 0x40)
    args, J = [a for a in sys.argv[1:] if not a.startswith("-")], {}
    for cap in args or ("K1", "K2", "K3", "K4", "REF", "M1", "M2", "N5", "H2", "JJ2"):
        q = J[cap] = presses(cap)
        by = collections.defaultdict(lambda: [0, 0])
        for d, gap, y, threw, *_ in q:
            by["middle", 10 * (d // 10)][threw] += 1
        print(cap, len(q), "presses; by the middle, px: punched / threw:", {k[1]: tuple(v) for k, v in sorted(by.items())}, flush=True)
        if "--list" in sys.argv:
            print("   ", [x for x in q if x[0] <= 90][:40])
    a = sum(J.values(), [])
    for name, i in (("middle", 0), ("gap", 1)):
        by = collections.defaultdict(lambda: [0, 0])
        for x in a:
            by[10 * (x[i] // 10)][x[3]] += 1
        print("all, by", name, {k: tuple(v) for k, v in sorted(by.items())})
    (OUT / "close.json").write_text(json.dumps(J, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
