"""DOES THE HABIT KNOW THAT THE FINGER IS DOWN? The brain's habit of the kind of shot (tools/brain/shot_habit.py, its form L3) has one input "after a ground shot" for the cast after a first ground shot and
for the one after a held cast. Fitted again on the same records with one input more, "after a held cast"; each recording's family left out in turn. Nothing is written into a style.

    python tools/brain/clear_hold_refit.py

Rows: the user's choices with the hold on offer and a cast from the ground before; "goes on" = they held. What the brain's whole rule (value, touches, habit) gives as the hold's probability there."""
import ctypes
import sys
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [r"F:\dev\maple-corpus\work\movement-plan\clear\sides\df117c2d31c6", str(HERE)]
import clear_hold_lib as H  # noqa: E402,F401
import mv4_c_fit as F  # noqa: E402
import numpy as np  # noqa: E402

base = F.lx


def lx_more(o, blow):
    return base(o, blow) + [float(o["after_held"])]


def main():
    D = {s: F.load(s) for s in F.S}
    for s in F.S:
        for r in D[s]:
            h = r["pv"] is not None and r["pv"]["kind"] == "held"
            for o in r["shots"]:
                o["after_held"] = h and o["c"][0] == "g"
    touch = 4.8
    P = {}
    LL = {}
    for form, lx in (("today", base), ("with it", lx_more)):
        F.lx = lx
        for fam in sorted(set(F.FAMILY.values())):
            hab, b = F.fit(D, [s for s in F.S if F.FAMILY[s] != fam], "L3")
            use = b.copy()
            use[1] = touch * b[0]                                  # (the price of a touch is the user's decision, as shot_habit.py has it)
            for s in [s for s in F.S if F.FAMILY[s] == fam]:
                for i, r in enumerate(D[s]):
                    if not r["shots"]:
                        continue
                    p = F.probs(r, hab, use, None, None)
                    if r["y"] is not None:
                        LL.setdefault(form, {}).setdefault(s, []).append(float(np.log(max(p[r["y"]], 1e-9))))
                    j = next((k for k, o in enumerate(r["shots"]) if o["row"] == "single.hold"), None)
                    if j is not None:
                        P.setdefault((s, i), {})[form] = float(p[j])
        F.lx = lx
        hab, b = F.fit(D, F.S, "L3")
        print(f"{form}: tau_s {1 / b[0]:.2f}, kappa {b[2]:.2f}; the hold's weights beside the moving jump-shot's: after a ground shot {hab.B[1][3] - hab.B[1][0]:+.2f}" + (f", after a held cast more: ground {hab.B[-1][2] - hab.B[-1][0]:+.2f}, hold {hab.B[-1][3] - hab.B[-1][0]:+.2f}, place {hab.B[-1][1] - hab.B[-1][0]:+.2f}" if form != "today" else ""))
    print("\nlog likelihood a choice, the family left out: " + "; ".join(f"{s} {np.mean(LL['today'][s]):.3f} -> {np.mean(LL['with it'][s]):.3f} (n {len(LL['today'][s])})" for s in F.S))
    print(f"\n{'the hold on offer':12s} after a FIRST ground shot: the user, today's, with it | after a HELD cast: the user, today's, with it")
    tot = {False: [], True: []}
    for s in F.S:
        o = []
        for after in (False, True):
            v = [(r["kind"] == "held", P[s, i]["today"], P[s, i]["with it"]) for i, r in enumerate(D[s]) if (s, i) in P and next(q for q in r["shots"] if q["row"] == "single.hold")["after_held"] == after]
            tot[after] += v
            o.append(f"{H.wilson(sum(x[0] for x in v), len(v)):26s} {np.mean([x[1] for x in v]) if v else 0:.2f} {np.mean([x[2] for x in v]) if v else 0:.2f}")
        print(f"  {s:4s} " + " | ".join(o))
    print("  all  " + " | ".join(f"{H.wilson(sum(x[0] for x in v), len(v)):26s} {np.mean([x[1] for x in v]):.2f} {np.mean([x[2] for x in v]):.2f}" for v in tot.values()))


if __name__ == "__main__":
    main()
