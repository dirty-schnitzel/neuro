"""Movement plan, G2: does a jump key held through a landing jump again? By how long it had been down at the landing (the first wave: "it jumps
again only when held through a LANDING, 11 of 11" - those were held from the take-off on; the model re-jumps at any landing with the key down).

    python tools/nav/mv_g2_rejump.py [REF K1 K2 JJ2 M1 M2 M3 ...]     -> G2/rejump.json, and the false flags with the rule put right

A landing = >= 8 air frames, then a floor for this frame; the jump key down from before it until >= 0.05 s after it, no swing at the landing,
no other jump key-down until 0.12 s after. Again = air within 0.12 s of the landing.
"""
import numpy as np

from mv_g2_lib import A, S, V, args, pc, save, track, txt

BINS = (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 9)


def rule(least=0.4):
    """the trial: a landing jumps again only when the key has been down `least` s"""
    old = V.M.Body._air

    def air(self, t, h, pin):
        old(self, t, h, pin)
        if self.fresh:
            k = np.searchsorted(self.tr.shift0, t - self.lag) - 1
            if k < 0 or t - self.lag - self.tr.shift0[k] < least:
                self.fresh = False
    V.M.Body._air = air
    return old


def main():
    tot = {}
    for s in args(("REF", "K1", "K2", "JJ2", "M1", "M2", "M3")):
        tr, e = track(s)
        T, pl, c = tr.T, tr.place, tr.c
        rows = []
        for i in range(10, tr.n - 12):
            if not (pl[i] == S and (pl[i - 8:i] == A).all()):
                continue
            tk = T[i] - tr.lag
            p = next(((a, b) for a, b in c.pr["shift"] if a < tk - 0.01 and b > tk + 0.05), None)
            if p is None or tr.pinned(tk) or any(tk - 0.01 <= a < tk + 0.12 for a, _ in c.pr["shift"]) or c.held(tk, "down"):
                continue
            rows.append((round(tk - p[0], 3), bool((pl[i:i + 8] == A).any()), round(float(T[i]), 2), round(p[1] - tk, 2)))
        tab = {}
        for a, b in zip(BINS, BINS[1:]):
            z = [r[1] for r in rows if a <= r[0] < b]
            tab[f"{a}-{b}"] = [sum(z), len(z)]
            tot.setdefault(f"{a}-{b}", [0, 0])
            tot[f"{a}-{b}"][0] += sum(z)
            tot[f"{a}-{b}"][1] += len(z)
        out = dict(table=tab, rows=rows)
        r0 = V.judge(tr, e, V.look(tr, "30late", limit=10.0, runs=2))
        r1 = V.judge(tr, e, V.look(tr, "30", limit=10.0, runs=2))
        old = rule()
        n0 = V.judge(tr, e, V.look(tr, "30late", limit=10.0, runs=2))
        n1 = V.judge(tr, e, V.look(tr, "30", limit=10.0, runs=2))
        V.M.Body._air = old
        out["false flags a minute"] = {"30late": [r0[0], n0[0]], "30": [r1[0], n1[0]], "throws": [V.say(r0[2]), V.say(n0[2])]}
        print(f"== {s}: jumped again / landings, by s the key was down at the landing: {tab}\n   the false flags a minute, the model -> the rule put right: "
              f"30late {r0[0]:.2f} -> {n0[0]:.2f}, 30 {r1[0]:.2f} -> {n1[0]:.2f}; throws {V.say(r0[2])} -> {V.say(n0[2])}", flush=True)
        save("rejump", s, out)
    print("== all", tot)


if __name__ == "__main__":
    main()
