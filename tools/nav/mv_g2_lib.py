"""Movement plan, measurement G2 (wave 2): shared pieces. The first wave's forward model (mv_g_model / mv_g_eval / mv_g_events)
on card captures through mv_i0_card.register (keys moved later by the card's own delay, so nothing is refitted). Import only.

    caps = args(default=["REF", "K1", "K2"])     the capture names of the command line, registered
    tr, e = track(s)                              the Track1 and its events (I0/lib_aligned/G/events_<s>.json)
    part(s)                                       (0.5, 1) for REF (the first wave's grading half), (0, 1) otherwise
    extra(s, t)                                   the seconds `register` added to a key time (aligned t) - 0 for host captures
    save(name, s, obj)                            G2/<name>.json, one entry a capture, merged into what is there
A flight's truth and its prediction: `flights(tr)`, `predict(tr, body, t)`.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "brain"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_i0_card as I  # noqa: E402

I.register()                                      # patches the output folders before mv_g_eval reads them
import mv_g_eval as V  # noqa: E402
from mv_g_model import A, R, S  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\G2")
NAMES = {S: "floor", A: "air", R: "rope", -1: "hidden"}


def args(default=("REF", "K1", "K2")):
    caps = [a for a in sys.argv[1:] if not a.startswith("-")] or list(default)
    I.register(*[c for c in caps if c in I.CARD])
    return caps


def track(s):
    """V.track; with --rshift on the command line the int key code 133 (the board's right shift: the user jumps with it too, and
    the adapter drops it) is given back to the model as a jump key"""
    tr, e = V.track(s)
    if "--rshift" in sys.argv and not hasattr(tr, "g2_133"):
        down, add = None, []
        for k in getattr(tr.cap, "odd_keys", []):
            if k["key"] == 133:
                if k["down"]:
                    down = k["t"] if down is None else down
                elif down is not None:
                    add.append([down, k["t"]])
                    down = None
        tr.g2_133 = len(add)
        c = tr.c
        c.pr["shift"] = sorted(c.pr["shift"] + add)
        c.heldarr["shift"] = c._held("shift")
        tr.ev = sorted(tr.ev + [x for a, b in add for x in ((a, "shift", True), (b, "shift", False))])
        tr.shift0 = [a for a, _ in c.pr["shift"]]
        print(s, "right-shift jumps given back:", len(add))
    return tr, e


def part(s):
    return (0.5, 1.0) if s == "REF" else (0.0, 1.0)


def window(tr, s):
    a, b = part(s)
    d = tr.T[-1] - tr.T[0]
    return tr.T[0] + a * d, tr.T[0] + b * d + 1e-3


def extra(s, t):
    """what register() added to the key now at aligned time t"""
    if s not in I.CARD:
        return 0.0
    z = I.delay(s)
    v = z[0][1]
    for t0, d in z[1:]:
        if t - d >= t0 - 1e-6:
            v = d
    return v


def save(name, s, obj):
    f = OUT / f"{name}.json"
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    d[s] = obj
    f.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8")


def pc(v, nd=3):
    v = np.asarray([x for x in v if x is not None], float)
    if not len(v):
        return dict(n=0)
    p = np.percentile(v, [0, 10, 50, 90, 100])
    return dict(n=len(v), **{k: round(float(x), nd) for k, x in zip(("min", "p10", "p50", "p90", "max"), p)})


def txt(d):
    return "n 0" if not d["n"] else f"n {d['n']}: " + " / ".join(str(d[k]) for k in ("min", "p10", "p50", "p90", "max"))


def same_end(body, tr, k):
    """the first wave's rule: the same rope, or the same floor, or a floor at the height we landed on"""
    return (body.mode == R) == (tr.place[k] == R) and (body.node == tr.node[k] or tr.place[k] != R and
                                                       abs(body.y - tr.me[k, 1] + tr.off) <= 5)


def fly(body, t, most=2.0):
    """run a body on with the true keys until its flight ends -> (body, the time)"""
    t0 = t
    while body.mode == A and t < t0 + most:
        body.run(t, t + 1 / 60)
        t += 1 / 60
    return body, t


def reach_behind(px=19.0):
    """a trial, not the first wave's model: in the air a rope already BEHIND the flight is caught only within `px` (24 ahead as
    before; mv_g2_reach.py's table). `--behind` of mv_g2_ends.py."""
    old = V.M.Body._grab

    def grab(self, t):
        if self.mode == A and self.vx:
            near = [r for r in self.tr.ropes if abs(r[0] - self.x) <= V.M.GRAB_AIR and (r[0] - self.x) * self.vx < 0
                    and abs(r[0] - self.x) > px]
            if near:
                return False
        return old(self, t)
    V.M.Body._grab = grab
