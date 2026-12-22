"""PLAN-movement, measurement H, wave 2: controls beside mv_h2_test.py.

    python tools/brain/mv_h2_more.py K1 K2 [K3 K4]     -> <H2>/more.json

  1  the claw range (REF + the card captures; + M1-M3) laid on the user's OWN OTHER CHARACTERS (spearman, JJ2): v2 is
     mostly a spearman, so what the range flags there is the character, not the player
  2  whole runs: the mean share of features outside over a run's windows, the user's captures (each against the others)
     and every hunt; and over 5 windows in a row
  3  the user against themselves at 60 / 30 / 15 s by the blocks classifier, beside each against v2 (Line 1; the claw)
  4  the five decisive features over every capture of the user: median and 2.5-97.5 %
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_lib as H  # noqa: E402
import mv_h_test as T  # noqa: E402
import mv_h2_test as M  # noqa: E402


def main():
    card = sys.argv[1:]
    out = {}
    M.use(60)
    refs = {"REF + card": ["REF"] + card, "claw, same character": ["REF"] + card + ["M1", "M2", "M3"]}
    other = ["SP", "SP2", "SPC"] + list(H.PLAY)
    v2sp = T.BOTS["v2spear"]
    for rn, ref in refs.items():
        for fn, fs in (("all", T.ALL), ("the 8", M.SMALL)):
            f = lambda ss: np.concatenate([M.outside(ref, s, fs) for s in ss])  # noqa: E731,B023
            own = np.concatenate([M.outside([r for r in ref if r != s], s, fs) for s in ref])
            g = {"own (held out)": own, "user's spearman Line 1": f(T.MELEE_L1), "user's spearman, all": f(other), "user's JJ2": f(["JJ2"]),
                 "v2 spear Line 1": f(v2sp), "v2 claw": f(["v2CLa", "v2CLb", "v2CLc"]), "utility": f(M.UT)}
            out[f"1 {rn} | {fn}"] = {k: dict(H.q(v, 3), over20=M.r2((v > .2).mean()), over30=M.r2((v > .3).mean())) for k, v in g.items()} | {
                "auc v2 spear | user's spearman Line 1": M.r2(H.auc(g["v2 spear Line 1"], g["user's spearman Line 1"])),
                "auc v2 claw | own": M.r2(H.auc(g["v2 claw"], own)), "auc v2 claw | JJ2": M.r2(H.auc(g["v2 claw"], g["user's JJ2"])),
                "auc utility | JJ2": M.r2(H.auc(g["utility"], g["user's JJ2"]))}
            print(f"1 range from {rn}, {fn}")
            for k, v in out[f"1 {rn} | {fn}"].items():
                print("    ", k, v)
    ref = refs["claw, same character"]
    runs = {s: M.outside([r for r in ref if r != s], s, T.ALL) for s in ref}
    runs |= {s: M.outside(ref, s, T.ALL) for s in M.V2 + M.UT}
    five = {s: [float(v[i:i + 5].mean()) for i in range(len(v) - 4)] for s, v in runs.items()}
    out["2 runs"] = {s: dict(mean=M.r2(v.mean()), n=len(v), five=H.q(five[s], 3)) for s, v in runs.items()}
    print("2 a run's mean share outside (range: the claw's captures, same character):", {s: d["mean"] for s, d in out["2 runs"].items()})
    a = lambda ss: [x for s in ss for x in five[s]]  # noqa: E731
    out["2 five windows"] = dict(user=H.q(a(ref), 3), v2=H.q(a(M.V2), 3), utility=H.q([d["mean"] for s, d in out["2 runs"].items() if s in M.UT], 3))
    print("  5 windows in a row:", out["2 five windows"])
    l1 = "v2L1c"
    prs = [("REF", c) for c in card] + [(c, d) for i, c in enumerate(card) for d in card[i + 1:]] + \
        [(M.THIRDS[0], M.THIRDS[2]), ("K1", l1), ("REF", l1), ("K1", ["v2CLa", "v2CLb", "v2CLc"]), ("K1", M.UT)]
    out["3"] = {}
    for win in (60, 30, 15):
        M.use(win)
        for a_, b_ in prs:
            k = f"{a_ if isinstance(a_, str) else 'REF 1st third'}|{b_ if isinstance(b_, str) else 'REF 3rd third' if isinstance(b_, tuple) else 'v2 claw' if b_ != M.UT else 'utility'}"
            out["3"].setdefault(k, {})[win] = M.two(a_, b_, T.ALL)
    print("3 blocks classifier, all features, AUC p50 [min, max] at 60 / 30 / 15 s")
    for k, v in out["3"].items():
        print("    ", k, v)
    M.use(60)
    out["4"] = {f: {s: [M.r2(q) for q in np.percentile(M.col(s, f), [50, 2.5, 97.5])] + [len(M.col(s, f))]
                    for s in ["REF"] + card + ["M1", "M2", "M3", "JJ2", "SP", "PL1", "v2L1c", "v2CLc"] if len(M.col(s, f))}
                for f in M.FIVE + ["atk_moving", "jumps", "kill_leave", "nowalk_p50", "pauses", "hop_chain", "jump_travel"]}
    print("4")
    for f, v in out["4"].items():
        print("    ", f, v)
    (M.OUT / "more.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
