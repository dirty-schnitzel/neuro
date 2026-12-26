"""PLAN-simulator STEP 5: OF SEVERAL MOBS IN THE BAND, WHICH ONE DOES A THROW TAKE? On the recordings: the casts whose target is known by its reaction, with two mobs or more in the star's band
when the game took the key (one an earlier cast has killed is left out: s5_doomed.py); how often each order would have named it. Kept replays only: no game, no GPU; idle priority.

    python tools/sim/s5_which.py [CAPTURE ...]        default K2 K3 M3: none of the nine tapes of gate (a)

centre   the mob's x from ours (today's rule)              edge   the near edge of its body, not under the band's start (65 px)
steps    the 20 px step (docs/meowdb.md 5b) its near edge is in, then the centre       flat   the straight line to its body's middle"""
import collections
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import c_windows as W  # noqa: E402
from neuro.sim import rules as R  # noqa: E402
from s5_doomed import REACH, kind  # noqa: E402

ORDERS = {"centre": lambda d, lo, dy, top: abs(d), "edge": lambda d, lo, dy, top: (max(lo, 65.0), abs(d)), "steps": lambda d, lo, dy, top: (int(max(lo - 65.0, 0) // 20), abs(d)),
          "flat": lambda d, lo, dy, top: math.hypot(d, dy + top / 2 + 28)}


def casts(cap: str) -> list:
    """[(the target, {mob: (d, near edge, feet, top)})]"""
    tape, out = W.Tape(cap), []
    r, T, band = tape.r, tape.T, (65.0, REACH.get(cap, 400.0), 28.0, 12.25, 0.25)
    killed = {k["mob"]: tape.casts[k["cast"]]["t"] for k in tape.kills if k["mob"] is not None and k["cast"] is not None}
    for c in tape.casts:
        if c["how"] not in ("kill", "react") or c["tg"] is None:
            continue
        i = min(int(np.searchsorted(T, c["t"] + r.lag, "right")) - 1, len(T) - 1)
        if r.place[i] < 0 or not np.isfinite(r.x[i]):
            continue
        ux, uy, f, inside = float(r.x[i]), float(r.y[i] - r.off), c["f"], {}
        for m in tape.cp.mobs[i]:
            k = tape.rid(m[0])
            if k in tape.tr and m[5] in ("live", "hit") and not killed.get(k, 1e18) < c["t"] - 0.05:
                box, d, dy = kind(tape.tr[k].kind).box, (m[2] - ux) * f, m[3] - uy
                if R.in_band(d, box, dy, f, band):
                    inside[k] = (d, d + box[0] if f > 0 else d - box[2], dy, box[1])
        if len(inside) > 1 and c["tg"] in inside:
            out.append((c["tg"], inside))
    return out


def main():
    W.k_.SetPriorityClass(W.ctypes.c_void_p(W.k_.GetCurrentProcess()), 0x40)
    total, against = collections.Counter(), collections.Counter()
    for cap in sys.argv[1:] or ("K2", "K3", "M3"):
        q, n = casts(cap), collections.Counter()
        for tg, inside in q:
            says = {k: min(inside, key=lambda m: o(*inside[m])) for k, o in ORDERS.items()}
            n["casts"] += 1
            for k, m in says.items():
                n[k] += m == tg
                if m != says["centre"]:
                    against[k, "it" if m == tg else "the centre" if says["centre"] == tg else "neither"] += 1
        total += n
        print(cap, dict(n), flush=True)
    print("all", {k: f"{v} ({v / total['casts']:.3f})" for k, v in total.items()})
    print("where an order names another mob than the centre's, who was right:", dict(against))


if __name__ == "__main__":
    main()
