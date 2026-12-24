"""Movement plan, G2: a trial, correction f: a jump key pressed in the LAST 20 ms of a swing counts (mv_g2_free.py: taken 12 of 14 on N5).

    python tools/nav/mv_g2_swingfix.py [N5 REF K1 K2 K3 K4 M1 M2 M3 JJ2]      -> G2/swingfix.json

none, abce, abce + f in all three copies of the body, abce + f2 = in the EARLY copy only (the copies then disagree there, the flag takes the nearest:
"unsure"). False flags a minute at 30 looks, throws in sight and hidden still flagged, jump keys ignored in a swing still flagged (the model
believing them, first wave's test, 60 cases at most).
"""
import bisect

import mv_g2_better
from mv_g2_lib import V, args, save, track

M = V.M
LAST = 0.020


def add(only_early):
    old = M.Body.step

    def step(self, t, h, pin):
        q = self.jumpq
        if q is not None and (not only_early or self.lag < self.tr.lag - 0.005):
            k = bisect.bisect_right(self.tr.pin0, q) - 1
            if k >= 0 and 0 < self.tr.pins[k][1] - q <= LAST:
                self.jumpq = -1e9
        old(self, t, h, pin)
    M.Body.step = step


def main():
    for s in args(("N5", "REF", "K1", "K2", "K3", "K4", "M1", "M2", "M3", "JJ2")):
        tr, e = track(s)
        out = {}
        for name in ("none", "abce", "abce f", "abce f2"):
            mv_g2_better.apply("" if name == "none" else "abce")
            if "f" in name:
                add(name.endswith("2"))
            fa, m, lags, hid = V.judge(tr, e, V.look(tr, "30", limit=10.0, runs=2))
            z = [k for k in e["ignored"] if k["kind"] == "jump" and k["why"] == "swing"][:60]
            v = [V.first_flag(tr, "30", k["t"], k["t"], q, naive=k["t"] - 0.03) for q, k in enumerate(z)]
            ig = [sum(x not in (None, "blind") for x in v), sum(x != "blind" for x in v)]
            out[name] = dict(false_min=round(fa, 2), flags=round(fa * m), minutes=round(m, 1), throws=V.say(lags), hidden=V.say(hid), ignored=ig)
            print(f"{s} {name:8s} {fa:.2f} a minute ({fa * m:.0f} in {m:.1f} min); throws {V.say(lags)}; hidden {V.say(hid)}; ignored jump keys {ig}", flush=True)
        mv_g2_better.reset()
        save("swingfix", s, out)


if __name__ == "__main__":
    main()
