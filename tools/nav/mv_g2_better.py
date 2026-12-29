"""Movement plan, G2: the forward model with the corrections, applied in memory (nothing of the first wave's is edited).

    import mv_g2_better as B;  B.apply("abc")  or  B.apply("abce")
  a re-jump at a landing only with the key down >= 0.4 s   b into the air only from 4 looks all in the air
  c 0.033 s standing at a rope's top    e a swing or buff cast on a rope holds the climb while it runs (seen on K3: 10 casts, median 5 % of the climb)
(d, key 133, is `--rshift` of mv_g2_lib.track)

    python tools/nav/mv_g2_better.py REF K1 K2 K3       false flags a minute with none / a / b / c / e alone and all -> G2/better.json
"""
import inspect

from mv_g2_lib import V, args, save, track
import mv_g2_rejump
from mv_g_model import R

M = V.M
_OLD = (V.observe, M.Body.step, M.Body._ground, M.Body._air)


def reset():
    V.observe, M.Body.step, M.Body._ground, M.Body._air = _OLD


def apply(which):
    reset()
    if "a" in which:
        mv_g2_rejump.rule()
    if "b" in which:
        src = inspect.getsource(_OLD[0])
        ns = dict(M.__dict__)
        exec(src.replace("for z in hh[-2:]}", "for z in hh}"), ns)
        V.observe = ns["observe"]
    c, e = "c" in which, "e" in which
    step0, ground0 = _OLD[1], _OLD[2]

    def step(self, t, h, pin):
        self.t = t
        if e and pin and self.mode == R:
            v = {k for k in ("up", "down") if k in self.held}
            self.held -= v
            step0(self, t, h, pin)
            self.held |= v
            return
        step0(self, t, h, pin)

    def ground(self, h, d, walk):
        ground0(self, h, 0 if c and self.t - self.tout < 0.033 else d, walk)
    if c or e:
        M.Body.step, M.Body._ground = step, ground


def main():
    for s in args(("REF", "K1", "K2", "K3")):
        tr, ev = track(s)
        out = {}
        for w in ("", "a", "b", "c", "e", "abc", "abce"):
            apply(w)
            for way in ("30", "30late"):
                fa, m, lags, hid = V.judge(tr, ev, V.look(tr, way, limit=10.0, runs=2))
                out[f"{w or 'none'} {way}"] = dict(false_min=round(fa, 2), throws=V.say(lags), hidden=V.say(hid))
                print(f"{s} {w or 'none':5s} {way:7s} {fa:.2f} a minute; throws {V.say(lags)}; hidden {V.say(hid)}", flush=True)
        reset()
        save("better", s, out)


if __name__ == "__main__":
    main()
