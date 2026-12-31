"""Movement plan, G2: how many of the false flags go when the causes found are put right, one after another (trials on copies in memory; the
first wave's files are untouched).

    python tools/nav/mv_g2_fix.py [REF K1 K2 ...]      -> G2/fix.json

  a rejump   a landing jumps again only when the jump key has been down >= 0.4 s (mv_g2_rejump.py)
  b seat     the body is put into the air only from 4 looks that are ALL in the air (the first wave asked it of the last 2: a speed fitted
             across the take-off)
  c top      after climbing out at a rope's top the feet stand 0.033 s before the walk key works (REF: the model 5 px ahead; mv_g2_top.py)
  d rshift   the right-shift jumps given back (card captures)
"""
import inspect
import sys

import numpy as np

from mv_g2_lib import V, args, save, track
import mv_g2_rejump

M = V.M


def main():
    caps = args()
    src = inspect.getsource(M.observe)
    assert src.count("for z in hh[-2:]}") == 1
    ns = dict(M.__dict__)
    exec(src.replace("for z in hh[-2:]}", "for z in hh}"), ns)
    old_obs, old_step, old_ground, old_air = V.observe, M.Body.step, M.Body._ground, M.Body._air

    def step(self, t, h, pin):
        self.t = t
        old_step(self, t, h, pin)

    def ground(self, h, d, walk):
        old_ground(self, h, 0 if self.t - self.tout < 0.033 else d, walk)

    out = {s: {} for s in caps}
    for name in ("the first wave's", "+ a rejump", "+ b seat", "+ c top", "+ d rshift"):
        if "a" == name[2]:
            mv_g2_rejump.rule()
        if "b" == name[2]:
            V.observe = ns["observe"]
        if "c" == name[2]:
            M.Body.step, M.Body._ground = step, ground
        if "d" == name[2]:
            sys.argv.append("--rshift")
        for s in caps:
            tr, e = track(s)
            for way in ("30", "30late"):
                r = V.look(tr, way, limit=10.0, runs=2)
                fa, m, lags, hid = V.judge(tr, e, r)
                half = V.judge(tr, e, V.look(tr, way, 0.5, 1, limit=10.0, runs=2))[0] if s == "REF" else None
                out[s][f"{name} {way}"] = dict(false_min=round(fa, 2), throws=V.say(lags), hidden=V.say(hid), second_half=half)
                print(f"{s} {name:18s} {way:7s} false {fa:.2f} a minute; throws {V.say(lags)}; hidden {V.say(hid)}", flush=True)
    for s in caps:
        save("fix", s, out[s])


if __name__ == "__main__":
    main()
