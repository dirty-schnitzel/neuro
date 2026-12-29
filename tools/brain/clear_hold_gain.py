"""WHAT LONGER HOLDS WOULD GIVE: the chains as they are, and with the key's end asked in time (1), and with the habit that knows the finger is down as well (2). Arithmetic on the rows of clear_hold_lib.py:
a chain ends its n-th held cast with a mob in reach with the chance r (as seen), then goes on with the chance g; the held casts a chain = 1 / (1 - r g). s saved a held cast: clear_hold_worth.py's 0.10
(old claw), 0.13 (new) simulated; live the simulated figure of the same claw (too few ends to have their own: their gaps are printed beside it). THE CEILING: the user's share of held casts (12.4 %) whatever starts the chains.

    python tools/brain/clear_hold_gain.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_hold_lib as H  # noqa: E402
import clear_hold_worth as W  # noqa: E402
import numpy as np  # noqa: E402

P_NOW = {"sim:1-40": 0.70, "new:1-40": 0.62, "H7,H4,H3": 0.64, "N3,N1,N2": 0.51}      # clear_hold_why.py: had the hold always been on offer
SAVED = {"sim:1-40": (0.10, 0.05, 0.15), "new:1-40": (0.127, 0.0, 0.287)}
SAVED |= {"H7,H4,H3": SAVED["sim:1-40"], "N3,N1,N2": SAVED["new:1-40"]}
USER = 0.124                                                                          # clear_hold_table.py
FIRST = 0.36 / 0.49                                                                   # clear_hold_refit.py: how much rarer a first plant gets


def main():
    for spec in ("sim:1-40", "new:1-40", "H7,H4,H3", "N3,N1,N2"):
        hunts = H.load(spec)
        R = [r for h in hunts for r in H.rows(h) if r["play"]]
        casts = sum(H._play(h, c["t"]) for h in hunts for c in h.casts)
        dt = [np.diff(h.old.t, append=h.old.t[-1]) for h in hunts]
        secs = sum(float(np.minimum(d, 0.25)[h.old.play].sum()) for h, d in zip(hunts, dt))
        kills = sum(sum(H._play(h, k) for k in h.kills) for h in hunts)
        held = [r for r in R if r["n"]]
        chains = sum(r["n"] == 1 for r in R)
        reach = [r for r in held if r["tgt"] and not r["hit"]]
        r_, g = len(reach) / len(held), np.mean([r["on"] for r in reach])
        early = [r["q"]["t"] - r["e"] for r in reach if r["n"] == 1 and r["q"] and W.ups(r) < 0.33]
        late = [r["q"]["t"] - r["e"] for r in reach if r["n"] == 1 and r["q"] and W.ups(r) > 0.43]
        sv = SAVED[spec]
        print(f"{spec}: {secs / 60:.0f} min, casts {casts}, kills {kills}, held {len(held)} = {100 * len(held) / casts:.1f} %, chains {chains} ({100 * chains / casts:.1f} % of the casts), held casts a chain {len(held) / chains:.2f}; a mob in reach at {100 * r_:.0f} % of the ends, goes on there {g:.2f}"
              f"; the first gap after a second cast, key up early: mean {np.mean(early):.3f} n {len(early)}, key still down: {np.mean(late):.3f} n {len(late)}; s saved a held cast {sv[0]:.2f} [{sv[1]:.2f}, {sv[2]:.2f}]")
        for name, go, first in (("(1) asked in time", P_NOW[spec], 1.0), ("(1) + (2) the habit knows", 0.91, FIRST), ("the user's 0.90, as many chains as now", 0.90, 1.0), ("the ceiling: 12.4 % of all casts", None, 1.0)):
            n = USER * casts if go is None else chains * first / (1 - r_ * go)
            per = n / chains / first
            more = n - len(held)
            print(f"   {name:40s} held casts a chain {per:.2f}, held share {100 * n / casts:.1f} %; {more / (secs / 3600):+.0f} held casts an hour, {more * sv[0] / kills:+.4f} s a kill [{more * sv[1] / kills:+.4f}, {more * sv[2] / kills:+.4f}] of {secs / kills:.2f}, time {100 * more * sv[0] / secs:+.2f} % [{100 * more * sv[1] / secs:+.2f}, {100 * more * sv[2] / secs:+.2f}]")


if __name__ == "__main__":
    main()
