"""WHAT THE USER SEES COMING, ANSWERED: how long after a moment known before it comes their attack key goes down (PLAN-movement MV-4f), read by the pauses' reader (stall_lib.py) off their two card
recordings on The Murky Swamp II, K3 (20261222_205124_card#0) and CF (20261226_233516_card#0), and written into the brain's style.

    python tools/brain/stall_answers.py [--dry]        -> styles/user.brain.json, combat.answers {"turn", "top", "fitted"}; printed

turn   the later of the swing's end and the landing -> the next cast's key, the next shot to the other side, in a run of casts (stall_cycles.py's group `run`)
top    the last look on a rope left at its top -> the next cast's key, a mob to shoot there (stall_moments.py's moment `rope's top`; a punch is no cast)
Seconds of the hand, 0.02 to 0.6: a key before the moment (the game drops it, or it was the swing before's) is no answer to it, and a slower one had another reason.
"""
import json
import sys
from pathlib import Path

import numpy as np

import stall_lib as Z
import stall_moments as M
from stall_cycles import gaps

LO, HI = 0.02, 0.6
FROM = {"K3": "20261222_205124_card#0", "CF": "20261226_233516_card#0"}


def answers(z) -> dict:
    turn = [q["cyc"] - max(q["sw"], q["land"] or 0) for q in gaps(z) if q["k"] == "run" and not q["side"]]
    top = [t for t, _ in M.events(z)["rope's top"] if M.answer(z, t)["shoot"]]
    top = [z.ct[i] - t for t, i in zip(top, np.searchsorted(z.ct, top)) if i < len(z.ct)]
    return {"turn": turn, "top": top}


def main():
    got = {s: answers(Z.load(s)) for s in FROM}
    out = {k: sorted(round(float(v), 3) for s in got for v in got[s][k] if LO <= v <= HI) for k in ("turn", "top")}
    n = {k: {FROM[s]: [int(sum(LO <= v <= HI for v in got[s][k])), len(got[s][k])] for s in got} for k in out}
    out["fitted"] = {"by": "tools/brain/stall_answers.py", "unit": "s, the moment -> the attack key", "on": n, "kept": [LO, HI]}
    for k in ("turn", "top"):
        v = out[k]
        print(k, len(v), "of", {s: tuple(x) for s, x in n[k].items()}, "p10 / p50 / p90", [v[round(q * (len(v) - 1))] for q in (0.1, 0.5, 0.9)])
    if "--dry" not in sys.argv:
        p = Path(__file__).resolve().parents[2] / "styles" / "user.brain.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        d["combat"]["answers"] = out
        p.write_bytes((json.dumps(d, indent=1) + "\n").replace("\n", "\r\n").encode("utf-8"))       # (the file's own line ends)


if __name__ == "__main__":
    main()
