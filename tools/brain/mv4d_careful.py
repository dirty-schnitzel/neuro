"""PLAN-movement MV-4d h (the user, 2026-12-28: "Go with 1"): THE KIND OF SHOT AFTER THE CAREFUL RECORDING. Two styles for the simulator, each graded on every recording by shot_habit.py's own
measures. No game, no replay (cf_swamp_plan.py casts' records).

    python tools/brain/mv4d_careful.py [OUTDIR]        prints; with OUTDIR also writes h1.brain.json and h2.brain.json there (a side's styles folder: player.options.style)

h1   shot_habit.py's fit with CF (careful) in the place of K3 (normal), M3 and the others as they are; tau and kappa of that fit
h2   the style as it is, a moving jump-shot's score less CARE in log odds: found on CF so that its share there is the user's (cf_swamp_shot.py `care`)
THE GATE'S 0.12 is on K3, K4, N5 (`kind`: half the sum of |expected - the user's|). The left-out grading is for h1 the family's own refit; h2 has one number, from CF alone."""
import json
import sys
from pathlib import Path

import cf_swamp_shot as W
import numpy as np

F, H, T, styles = W.F, W.H, W.T, W.styles
CARE = 0.62


def cared(d: dict) -> dict:
    d = json.loads(json.dumps(d))
    h = d["combat"]["habit"]
    h["weights"]["one"] = [round(x + (0.0 if r == "single.jump.moving" else CARE), 4) for r, x in zip(h["rows"], h["weights"]["one"])]
    return d


def main():
    for k in ("K3t", "CFt"):
        F.FAMILY[k] = 4
    ten = list(F.S)
    D = {s: W.load(s) for s in (*ten, "K3t", "CFt")}
    base = json.loads(styles.path_of("user").read_text(encoding="utf-8"))
    on = [*[s for s in ten if s != "K3"], "CFt"]
    F.S = [*ten, "K3t", "CFt"]
    cal = {f: T.cal(D, f) for f in set(F.FAMILY.values())}
    f = lambda v: "/".join(f"{x:.0f}" for x in v)                                                   # noqa: E731

    def grade(s, d):
        st = styles.parse(json.loads(json.dumps(d)))
        c, R = st.choice["combat"], [r for r in D[s] if r["shots"]]
        use = np.array([1 / c["tau_s"], st.combat["touch_s"] / c["tau_s"], c["kappa"]])
        return T.measures(R, [F.probs(r, H.Brains(st), use, None, None) for r in R], cal[F.FAMILY[s]])
    h1 = H.into(json.loads(json.dumps(base)), *F.fit(D, on, "L3"))
    out = {"today": base, "h1": h1, "h2": cared(base)}
    for name, d in out.items():
        print(f"== {name}: tau {d['choice']['combat']['tau_s']}, kappa {d['choice']['combat']['kappa']}, keep {d['combat']['keep']}")
        for s in ("CFt", "K3t", "K4", "N5", "K1", "K2"):
            m = grade(s, d)
            fam = ""
            if name == "h1":
                left = H.into(json.loads(json.dumps(base)), *F.fit(D, [x for x in on if F.FAMILY[x] != F.FAMILY[s]], "L3"))
                fam = f"; its map left out of the fit {grade(s, left)['miss4']:.3f}"
            print(f"   {s:4s} kind {m['miss4']:.3f}{fam}   moving/place/ground/held/back expected {f(m['mix'])}, the user {f(m['real'])}")
    if len(sys.argv) > 1:
        for name in ("h1", "h2"):
            (Path(sys.argv[1]) / f"{name}.brain.json").write_text(json.dumps(out[name], indent=1) + "\n", encoding="utf-8")
        print("->", sys.argv[1])


if __name__ == "__main__":
    main()
