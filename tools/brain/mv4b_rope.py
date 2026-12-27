"""PLAN-movement MV-4b part 4: THE WAIT UNDER A ROPE'S TOP - the user's own stops for the style, and the built rule played on the user's climbs.

    python tools/brain/mv4b_rope.py fit        the style's `exit` (styles/user.move.json): `under` = every stop of theirs under an exit with a mob near it, px under the top; `wait` =
                                               how long they waited there in all, s, a climb each; on CF and K3 (cf_rope_climbs.py's rope_climbs.json)
    python tools/brain/mv4b_rope.py play       THE BUILT RULE (mover.at_exit, the stops and caps drawn as the mover draws them) on the climbs of CF and K3 on the mobs' real tracks;
                                               prints, -> mv4b/rope.txt

A PLAY (cf_rope_path.py's, its contact test): from the first frame under 150 px, 30 looks a second, a decision acts one look later; the mobs do not care what we do. At the cap we leap off
and are back at 150 px under the top BACK_S later (the user: 1.9-4.9 s), a new stop and a new cap drawn; never on up into it. CONTACT = a body over the rope's x while our feet are from 52 px
under the top to the exit + 0.3 s. WAITING = the seconds hung, a share of the play; the leaps' own time beside it. 40 draws of every climb. Beside it: every climb with the other
recording's stops and waits (none of them its own).
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import mv4b_lib as L  # noqa: E402

CLIMBS = Path(r"F:\dev\maple-corpus\work\movement-plan\careful\rope_climbs.json")
BACK_S, V, OUT = 2.6, 128.0, []


def pr(*a):
    print(*a, flush=True)
    OUT.append(" ".join(map(str, a)))


def pool(caps) -> dict:
    d = json.loads(CLIMBS.read_text(encoding="utf-8"))
    v = [z for s in caps for z in d[s] if z["held"] and z["near"] and not z["rest"] and z["end"] == "top"]
    return {"under": sorted(round(float(q[2]), 1) for z in v for q in z["stops"] if 60 <= q[2] <= 150), "wait": sorted(round(float(z["wait"]), 2) for z in v)}


def fit():
    from tools.nav.replay_links import write_style
    p = pool(("CF", "K3"))
    print({k: (len(v), np.round(np.percentile(v, (10, 50, 90)), 2).tolist()) for k, v in p.items()})
    print(write_style({**p, "fitted": {"by": "tools/brain/mv4b_rope.py fit", "on": ["CF (20261226_233516_card#0)", "K3 (20261222_205124_card#0)"]}}, part="exit"))


def play(w, c, i, u, takes, px):
    """-> (contact, seconds hung, leaps, seconds the leaps took)"""
    from neuro.brain.utility.mover import AGAIN_S, GO_PX, at_exit
    n, hung, leaps, back, g, texit = len(w.T), 0.0, 0, 0.0, 999.0, None
    stop, cap = takes.exit()
    cap *= CAP
    on, had, go = False, 0.0, -1.0
    while i < n - 2:
        t = float(w.T[i])
        if texit is None and u <= 0:
            texit = t
        if texit is not None and t - texit > 0.30:
            break
        if u <= 52:
            g = min(g, w.gap(i, c["rx"], c["top"]))
        dt = float(w.T[i + 2] - t)
        mobs = []
        for k, m in w.at_frame[i]:
            z = w.mobs[k]
            if abs(z.y[m] - c["top"]) < 40.0 and z.seen[m]:
                v, x = w.v(k, m), float(z.x[m])
                lo, hi = w.ends.get(int(z.floor[m]), (x - 1e6, x + 1e6))
                mobs.append((x, H[z.kind], v if abs(v) >= 15.0 else 0.0, min(lo, x), max(hi, x)))
        there = u > GO_PX and u <= stop + V * dt and at_exit(mobs, c["rx"], u, V, dt, px)
        if on:
            hung, had = hung + dt, had + dt
            if there and had >= cap:                    # off, and up again
                leaps, back = leaps + 1, back + BACK_S
                i, u, on, had = min(n - 3, int(np.searchsorted(w.T, t + BACK_S))), 150.0, False, 0.0
                stop, cap = takes.exit()
                cap *= CAP
                continue
            on = there or had < 0.3
            go = t + AGAIN_S if not on else go
        else:
            u -= V * dt if u > 0 else 0.0
            on = there and t >= go
        i += 2
    return g <= 0, hung, leaps, back


def graded():
    import cf_rope_climbs as RC
    import cf_rope_lib as R
    from neuro.brain.utility.mover import Takes
    from neuro.config import Config
    from neuro.humanize import Humanizer
    H.update(R.HALF)
    global CAP
    px, CAP = Config().utility.rope_wait_px, Config().utility.rope_cap
    for s, need, other in (("CF", 8, "K3"), ("K3", 6, "CF")):
        w = R.W(s)
        C = []
        for c in w.climbs:
            z = RC.one(w, c)
            u = w.y[c["i0"]:c["i1"]] - c["top"]
            k = np.flatnonzero(u <= 150.0)
            if z["end"] != "top" or z["rest"] or not len(k):
                continue
            C.append((z, c["i0"] + int(k[0]), float(u[k[0]])))
        for name, caps in (("the style's stops and waits", ("CF", "K3")), (f"{other}'s alone", (other,))):
            rows = []
            for seed in range(40):
                takes = Takes({"exit": pool(caps)}, Humanizer(0.25, seed))
                rows.append(np.sum([play(w, z, i, u, takes, px) for z, i, u in C], axis=0))
            m, lo, hi = np.mean(rows, axis=0), np.min(rows, axis=0), np.max(rows, axis=0)
            share = 100 * m[1] / (3600 * w.play_h)
            pr(f"{s}, {len(C)} climbs to the top, {name}: contacts {m[0]:.1f} [{lo[0]:.0f}-{hi[0]:.0f}] (needed {need}); hung {m[1]:.0f} s = {share:.1f} % of play (needed 7.5); leaps off {m[2]:.1f}, "
               f"their time {m[3]:.0f} s = {100 * m[3] / (3600 * w.play_h):.1f} %; straight on: contacts "
               f"{sum(play(w, z, i, u, takes, -1e9)[0] for z, i, u in C)}")
    (L.OUT / "rope.txt").write_text("\n".join(OUT), encoding="utf-8")


H: dict = {}
CAP = 1.0

if __name__ == "__main__":
    fit() if sys.argv[1:] == ["fit"] else graded()
