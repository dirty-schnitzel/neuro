"""THE USER'S MOMENTS AT THE END OF A STEP AWAY (the clearing loop's round 2: docs/plans/movement/clear-loop.md): the walk key away from a mob comes up, the one toward it goes down, the attack key. Read
off their two card recordings on The Murky Swamp II, CF (20261226_233516_card#0) and K3 (20261222_205124_card#0), and written into the brain's style.

    python tools/brain/clear_change.py [--dry] [--bot N3,N1,N2]        -> styles/user.brain.json, combat.changes {"step", "fitted"}; printed, the bot's live hunts beside them

A STEP AWAY = clear_gaps_cases.py's case `step back`: a mob could be shot at at the swing's end, and they moved 12 px or more away from the side of the next shot before it, no hit in between. The keys
as clear_gaps_hand.py reads them: the last press of the walk key toward the mob before the shot, the last end of the other one after the cast before. Left out: the backward shots (their change of keys
is in the air, the gesture's own) and a shot whose attack key came before that press.
A MOMENT = [the key away up -> the one toward it down, -> the attack key, how long the one toward it is down (null: longer than TAP_S, it was kept down)], s, of ONE step.
ON THE GROUND OR IN THE AIR: by the first look at or after the moment the key away comes up (both on the picture's clock): the place the reader has us in on it ("a": in the air). ONLY THE ONES ON THE
GROUND ARE KEPT: the bot's step is walked to its end. In the air the user has hopped away: they tap the key toward the mob in flight and the shot waits for the landing. How many a look sooner or later would file
otherwise, and what it moves, is printed ("a look sooner", "a look later").
THIS REFERENCE WAS CHOSEN AFTER the first comparison, with all of them, had failed (2026-12-29): the table of all is printed beside it."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_cases as C  # noqa: E402
import clear_gaps_lib as G  # noqa: E402

FROM = {"CF": "20261226_233516_card#0", "K3": "20261222_205124_card#0"}
TAP_S = 0.25                            # their taps toward the mob are 0.07-0.18 s, the keys kept down 0.31 s and more
P = (10, 25, 50, 75, 90)


def moments(h) -> list:
    """[{"change", "whole", "hold", "place": where we are on the look at the key away's end and the ones beside it}] of a hunt's steps away."""
    out = []
    for g in G.gaps(h):
        q = g["q"]
        if g["what"] == "hit" or C.case(g) != "step back" or q["kind"] == "back":
            continue
        to, off = ("right", "left") if q["side"] > 0 else ("left", "right")
        d = [(a, b) for a, b in h.keys.get(to, []) if g["e"] - 0.1 < a <= q["t"] + 0.01]
        u = [b for a, b in h.keys.get(off, []) if g["p"]["t"] < b <= q["t"] + 0.05 and a < q["t"]]
        if d and u and q["t"] >= d[-1][0]:
            (a, b), end = d[-1], u[-1]
            i = G.at(h, end)
            out.append({"change": a - end, "whole": q["t"] - end, "hold": b - a, "place": [str(h.place[k]) for k in (max(0, i - 1), i, min(len(h.t) - 1, i + 1))]})
    return out


def spread(v, n: int | None = None) -> np.ndarray:
    """The 95 % of its percentiles P when it is drawn again, (2, 5)."""
    v = np.asarray(v, float)
    return np.percentile(np.percentile(np.random.default_rng(1).choice(v, (4000, n or len(v))), P, axis=1), [2.5, 97.5], axis=1)


def told(name: str, v: list) -> None:
    for what in ("change", "whole"):
        x = [q[what] for q in v]
        print(f"  {name:22s} {what:7s} n {len(x):3d}  p10 25 50 75 90 " + " ".join(f"{k:6.3f}" for k in np.percentile(x, P)) + "   95 % " + " ".join(f"[{a:.3f} {b:.3f}]" for a, b in zip(*spread(x))))


def main():
    got = {s: moments(G.live(s)) for s in FROM}
    every = [q for v in got.values() for q in v]
    ground = lambda v, k=1: [q for q in v if q["place"][k] != "a"]                      # noqa: E731
    told("all", every)
    told("in the air", [q for q in every if q["place"][1] == "a"])
    told("ON THE GROUND", ground(every))
    for w, k in (("a look sooner", 0), ("a look later", 2)):
        print(f"{w}: {sum((q['place'][k] == 'a') != (q['place'][1] == 'a') for q in every)} are filed otherwise")
        told(f"on the ground, {w}", ground(every, k))
    if "--bot" in sys.argv:
        told("the bot, on the ground", [q for n in sys.argv[sys.argv.index("--bot") + 1].split(",") for q in ground(moments(G.live(n)))])
    keep = sorted(([round(float(q["change"]), 3), round(float(q["whole"]), 3), round(float(q["hold"]), 3) if q["hold"] <= TAP_S else None] for q in ground(every)), key=lambda q: q[1])
    out = {"step": keep, "fitted": {"by": "tools/brain/clear_change.py", "unit": "s from the walk key away from the mob up: the one toward it down, the attack key; how long the one toward it is down (null: kept down)",
                                    "on": {FROM[s]: [len(ground(v)), len(v)] for s, v in got.items()},
                                    "note": "only the steps whose end is on the ground (on: of so many); this reference was chosen on 2026-12-29 after the first comparison, against all 62, had failed"}}
    print(json.dumps(keep))
    if "--dry" not in sys.argv:
        p = Path(__file__).resolve().parents[2] / "styles" / "user.brain.json"
        was = p.read_bytes()
        d = json.loads(was.decode("utf-8"))
        d["combat"]["changes"] = out
        p.write_bytes((json.dumps(d, indent=1) + "\n").replace("\n", "\r\n" if b"\r\n" in was else "\n").encode("utf-8"))        # (the file's own line ends)


if __name__ == "__main__":
    main()
