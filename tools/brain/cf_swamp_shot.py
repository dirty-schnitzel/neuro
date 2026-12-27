"""MV-4'S SHOTS AGAINST THE CAREFUL PLAY: does the style's formula (shot_habit.py) foretell CFt's kinds of shot and staying, and what would (after `cf_swamp_plan.py casts`).

    python tools/brain/cf_swamp_shot.py      -> careful/swamp/shot.json, prints

Rows, graded by shot_habit's own measures (kind = half the sum of |expected - the user's| over moving + backward / in place / ground / held; spot = the next cast from the same 30 px):
  shipped     the style file as it is (fitted on all ten captures, K3 among them)
  no Swamp    the same fit with K3 and M3 left out (the gate's way)
  CF in       K3t and CFt in the place of K3, M3 left in; `CF for K3` CFt alone in its place; the other captures graded with it: what it costs them
  care C      the shipped style and ONE number: a moving jump-shot's score less C (C x 1 in log odds), found on CFt's first half so that the moving share is the user's; graded on its second,
              and the other way round
  price P     the shipped style with the touch at P seconds instead of 1.38
"""
import json

import cf_swamp_plan as PL
import numpy as np

W = PL.W
import mv4_c_fit as F  # noqa: E402
import mv4_c_tables as T  # noqa: E402
import shot_habit as H  # noqa: E402
from neuro.brain.utility import style as styles  # noqa: E402


def load(s):
    was, F.OUT = F.OUT, PL.SW / "c" if s in W.BASE else F.OUT
    try:
        return F.load(s)
    finally:
        F.OUT = was


def main():
    for k in ("K3t", "CFt"):
        F.FAMILY[k] = 4
    D = {s: load(s) for s in (*F.S, "K3t", "CFt")}
    base = json.loads(styles.path_of("user").read_text(encoding="utf-8"))
    out = {}
    st0 = styles.parse(json.loads(json.dumps(base)))
    c = st0.choice["combat"]
    use0 = np.array([1 / c["tau_s"], st0.combat["touch_s"] / c["tau_s"], c["kappa"]])
    F.S = [*F.S, "K3t", "CFt"]
    cal = {f: T.cal(D, f) for f in set(F.FAMILY.values())}

    def grade(name, s, st, use, R=None, care=0.0):
        R = [r for r in (R or D[s]) if r["shots"]]
        hab = H.Brains(st)

        def p(r):
            q = F.probs(r, hab, use, None, None)
            if care:
                q = q * np.exp([-care * (o["ri"] == 0) for o in r["shots"]])
                q = q / q.sum()
            return q
        m = T.measures(R, [p(r) for r in R], cal[F.FAMILY[s]])
        z = dict(n=m["n"], kind=m["miss4"], expected=m["mix"], user=m["real"], spot=m["spot"], own_spot=m["free"]["spot"], hop=m["hop"], loss=m["loss"], blows=m["by_blows"])
        out[f"{name} | {s}"] = z
        f = lambda v: "/".join(f"{x:.0f}" for x in v)  # noqa: E731
        print(f"{name:16} {s:4} n {z['n']:4} kind {z['kind']:.3f}  jump/place/ground/held/back expected {f(z['expected']):>16} the user {f(z['user']):>16}  spot user {z['spot'][0]:.0f} -> {z['spot'][1]:.0f}, own {z['own_spot'][0]:.0f} -> {z['own_spot'][1]:.0f}  "
              f"hops onto a survivor {z['hop'][1]} -> {z['hop'][2]:.0f} of {z['hop'][0]}  loss {z['loss']:.3f}")
        return m

    def fitted(on):
        hab, b = F.fit(D, on, "L3")
        s = styles.parse(H.into(json.loads(json.dumps(base)), hab, b))
        cc = s.choice["combat"]
        print("   fit:", "tau", cc["tau_s"], "touch_s", s.combat["touch_s"], "kappa", cc["kappa"], "keep", s.combat["keep"])
        return s, np.array([1 / cc["tau_s"], s.combat["touch_s"] / cc["tau_s"], cc["kappa"]])
    ten = [s for s in F.S if s not in ("K3t", "CFt")]
    for s in ("CFt", "K3t"):
        grade("shipped", s, st0, use0)
    a = fitted([s for s in ten if F.FAMILY[s] != 4])
    for s in ("CFt", "K3t"):
        grade("no Swamp", s, *a)
    for nm, on in (("CF in", [*[s for s in ten if s != "K3"], "K3t", "CFt"]), ("CF for K3", [*[s for s in ten if s != "K3"], "CFt"]), ("CF alone", ["CFt"]), ("K3 alone", ["K3t"])):
        b = fitted(on)
        for s in ("CFt", "K3t", "K1", "K2", "K4", "N5"):
            grade(nm, s, *b)
    print()
    R = [r for r in D["CFt"] if r["shots"]]
    mid = R[len(R) // 2]["t"]
    halves = [[r for r in D["CFt"] if r["t"] < mid], [r for r in D["CFt"] if r["t"] >= mid]]

    def find(rows):
        lo, hi = 0.0, 3.0
        u = np.mean([r["kind"] == "jump" for r in rows if r["shots"]])
        hab = H.Brains(st0)
        P = [(F.probs(r, hab, use0, None, None), np.array([o["ri"] == 0 for o in r["shots"]])) for r in rows if r["shots"]]
        for _ in range(30):
            c_ = (lo + hi) / 2
            v = np.mean([(q * np.exp(-c_ * j))[j].sum() / (q * np.exp(-c_ * j)).sum() for q, j in P])
            lo, hi = (c_, hi) if v > u else (lo, c_)
        return c_
    for i in (0, 1):
        c_ = find(halves[i])
        grade(f"care {c_:.2f} (half {i + 1})", "CFt", st0, use0, halves[1 - i], c_)
    c_ = find(D["CFt"])
    out["care"] = c_
    grade(f"care {c_:.2f}", "CFt", st0, use0, None, c_)
    print("care on K3t's own, halves apart from it:", round(find(D["K3t"]), 2))
    print()
    for pr in (1.3762, 3.0, 4.8, 7.0, 10.0):
        for s in ("CFt", "K3t"):
            grade(f"price {pr:.1f}", s, st0, np.array([use0[0], pr * use0[0], use0[2]]))
    (PL.SW / "shot.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
