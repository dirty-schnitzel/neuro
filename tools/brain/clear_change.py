"""THE USER'S CHANGES OF KEY AT THE END OF A STEP AWAY (the clearing loop's round 2: docs/plans/movement/clear-loop.md): how long after the walk key away from a mob comes up the one toward it goes
down (under 0: both are down for a moment), read off their two card recordings on The Murky Swamp II, CF (20261226_233516_card#0) and K3 (20261222_205124_card#0), and written into the brain's style.

    python tools/brain/clear_change.py [--dry]        -> styles/user.brain.json, combat.changes {"step", "whole", "fitted"}; printed

A step away = clear_gaps_cases.py's case `step back`: a mob could be shot at at the swing's end, and they walked 12 px or more away from the side of the next shot before it, no hit in between. The keys
as clear_gaps_hand.py reads them: the last press of the walk key toward the mob before the shot, the last end of the other one after the cast before. Left out: the backward shots
(their change of keys is in the air, the gesture's own) and a shot whose attack key came before that press.
`whole`: the walk key away up -> the attack key of the same shots. With `--bot N3,N1,N2` the bot's hunts beside them.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_cases as C  # noqa: E402
import clear_gaps_lib as G  # noqa: E402

FROM = {"CF": "20261226_233516_card#0", "K3": "20261222_205124_card#0"}


def changes(h) -> list:
    """[(the key away up -> the key toward the mob, that one -> the attack key)] of a hunt's steps away, s."""
    out = []
    for g in G.gaps(h):
        if g["what"] == "hit" or C.case(g) != "step back" or g["q"]["kind"] == "back":
            continue
        q = g["q"]
        to, off = ("right", "left") if q["side"] > 0 else ("left", "right")
        d = [a for a, _ in h.keys.get(to, []) if g["e"] - 0.1 < a <= q["t"] + 0.01]
        u = [b for a, b in h.keys.get(off, []) if g["p"]["t"] < b <= q["t"] + 0.05 and a < q["t"]]
        if d and u and q["t"] >= d[-1]:
            out.append((d[-1] - u[-1], q["t"] - d[-1]))
    return out


def told(name: str, v: list) -> None:
    for what, x in (("the change of keys", [a for a, _ in v]), ("the key toward it -> the attack key", [b for _, b in v]), ("the key away up -> the attack key", [a + b for a, b in v])):
        print(f"  {name:6s} {what:38s} n {len(x):3d}  p10 25 50 75 90  " + " ".join(f"{k:6.3f}" for k in np.percentile(x, [10, 25, 50, 75, 90])) + f"   {min(x):.3f} .. {max(x):.3f}")


def main():
    got = {s: changes(G.live(s)) for s in FROM}
    for s, v in got.items():
        told(s, v)
    told("both", [x for v in got.values() for x in v])
    if "--bot" in sys.argv:
        told("bot", [x for n in sys.argv[sys.argv.index("--bot") + 1].split(",") for x in changes(G.live(n))])
    out = {"step": sorted(round(float(a), 3) for v in got.values() for a, _ in v), "whole": sorted(round(float(a + b), 3) for v in got.values() for a, b in v),
           "fitted": {"by": "tools/brain/clear_change.py", "unit": "s, the walk key away from the mob up -> the one toward it down (step), -> the attack key (whole)", "on": {FROM[s]: len(v) for s, v in got.items()}}}
    if "--dry" not in sys.argv:
        p = Path(__file__).resolve().parents[2] / "styles" / "user.brain.json"
        was = p.read_bytes()
        d = json.loads(was.decode("utf-8"))
        d["combat"]["changes"] = out
        p.write_bytes((json.dumps(d, indent=1) + "\n").replace("\n", "\r\n" if b"\r\n" in was else "\n").encode("utf-8"))        # (the file's own line ends)


if __name__ == "__main__":
    main()
