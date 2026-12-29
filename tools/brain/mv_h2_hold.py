"""PLAN-movement, measurement H, wave 2: does the user's HOLDING THE GROUND on a map with many blows a kill reach into the
old bot's stop-and-go? (after mv_h2_features.py on every capture named)

    python tools/brain/mv_h2_hold.py K3 K1 K2 [K4]     the first name = the map looked at -> <H2>/hold_<name>.json

  1  every feature: REF, the card captures, M3 (and M1, M2), v2; for the looked-at capture also its windows with under
     15 % of their time on a half-blind floor (mv_h2_features.BLIND)
  2  the deciding features: the user's most stopping end (one-sided 2.5 / 97.5 %, and the extreme window) against v2's
     least stopping end; the share of v2's windows beyond the user's limit, by family; the smallest false alarm + miss
  3  the same-map range: the looked-at capture's own odd / even blocks of 5 windows judge each other and v2 (all, claw)
  4  classifier: against each other card capture, REF and M1-M3; what carries it
  5  the looked-at capture's most holding third of windows (least walk key) against v2 and against the other captures' range
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_lib as H  # noqa: E402
import mv_h_test as T  # noqa: E402
import mv_h2_test as M  # noqa: E402

EXTRA = ["_off_p50", "_off_p90", "_off_share"]
DECIDE = {"walk_share": -1, "nowalk_p90": 1, "nowalk_p50": 1, "_off_p90": 1, "_off_p50": 1, "_off_share": 1, "go": 1, "go_iqr": 1,
          "atk_moving": -1, "atk_air": -1, "jumps": -1, "air_share": -1, "move_share": -1, "kill_leave": 1, "pauses": 1, "lrl_k": -1,
          "turns_k": -1, "jump_run": 1, "speed_cv": 1, "hop_chain": -1}
CLAW = ["v2CLa", "v2CLb", "v2CLc"]


def main():
    look, card = sys.argv[1], sys.argv[1:]
    out = {}
    M.use(60)
    T.X = np.c_[T.X, np.array([[r[f] if r[f] is not None else np.nan for f in EXTRA] for r in T.ROWS], float)]
    T.NAMES = T.NAMES + EXTRA
    blind = np.array([r["_blind"] for r in T.ROWS])
    miss = np.array([r["_missing"] for r in T.ROWS])
    src = T.SRC.copy()
    m = (src == look) & (blind < 0.15)
    print("windows", look, int((src == look).sum()), "under 15 % on the blind floor", int(m.sum()), "missing position a window p50 / max",
          M.r2(np.median(miss[src == look])), M.r2(miss[src == look].max()))
    users = ["REF"] + sorted(card) + ["M1", "M2", "M3"]
    q3 = lambda v: [M.r2(a) for a in np.percentile(v, [50, 2.5, 97.5])] if len(v) else None  # noqa: E731
    col = lambda ss, f: np.concatenate([M.col(s, f) for s in ss])  # noqa: E731
    seen = lambda f: (lambda v: v[np.isfinite(v)])(T.X[m, T.NAMES.index(f)])  # noqa: E731
    print("\n1. median [2.5, 97.5]")
    for f in T.NAMES:
        r = {s: q3(M.col(s, f)) for s in users} | {look + " seen": q3(seen(f)), "v2": q3(col(M.V2, f)), "v2 claw": q3(col(CLAW, f)),
                                                   "auc v2|" + look: M.r2(H.auc(col(M.V2, f), M.col(look, f))),
                                                   "auc v2 claw|" + look: M.r2(H.auc(col(CLAW, f), M.col(look, f)))}
        out[f] = r
        print(f"{f:14s} " + " | ".join(f"{k} {v[0]} [{v[1]}, {v[2]}]" if isinstance(v, list) else f"{k} {v}" for k, v in r.items()
                                       if k not in ("M1", "M2")))
    print("\n2. the user's stopping end against v2's (limit = the user's 2.5 or 97.5 %, extreme window)")
    out["2"] = {}
    six = ["REF"] + sorted(card) + ["M1", "M2", "M3"]
    for f, way in DECIDE.items():
        p = 97.5 if way > 0 else 2.5
        lim = {s: float(np.percentile(M.col(s, f), p)) for s in six if len(M.col(s, f))}
        ext = {s: float(M.col(s, f).max() if way > 0 else M.col(s, f).min()) for s in lim}
        far = max(lim.values()) if way > 0 else min(lim.values())
        old = {s: v for s, v in lim.items() if s != look}
        far0 = max(old.values()) if way > 0 else min(old.values())
        beyond = lambda v, a: M.r2((v > a if way > 0 else v < a).mean()) if len(v) else None  # noqa: E731,B023
        b, c, u = col(M.V2, f), col(CLAW, f), M.col(look, f)
        th = np.unique(np.r_[b, u])
        err = min(((np.mean(u > t) + np.mean(b <= t)) if way > 0 else (np.mean(u < t) + np.mean(b >= t)), t) for t in th)
        out["2"][f] = dict(limit={s: M.r2(v) for s, v in lim.items()}, extreme={s: M.r2(v) for s, v in ext.items()},
                           v2_beyond_without=beyond(b, far0), v2_beyond_with=beyond(b, far), v2claw_beyond_with=beyond(c, far),
                           v2_beyond_same_map=beyond(b, lim[look]), v2claw_beyond_same_map=beyond(c, lim[look]),
                           v2=q3(b), best_cut=[M.r2(err[0] / 2), M.r2(err[1])],
                           user_beyond_v2_median=beyond(u, float(np.median(b))))
        d = out["2"][f]
        print(f"{f:11s} {'high' if way > 0 else 'low '} limit {d['limit']} extreme {look} {d['extreme'][look]} | v2 {d['v2']} beyond: "
              f"without {look} {d['v2_beyond_without']}, with {d['v2_beyond_with']} (claw {d['v2claw_beyond_with']}), {look} alone "
              f"{d['v2_beyond_same_map']} (claw {d['v2claw_beyond_same_map']}) | {look}'s windows beyond v2's median "
              f"{d['user_beyond_v2_median']} | best cut, mean error {d['best_cut']}")
    print("\n3. the same-map range: a capture's odd / even blocks of 5 windows judge each other")
    out["3"] = {}
    for s in ["REF"] + sorted(card):
        T.SRC = src.copy().astype("U12")
        i = np.flatnonzero(src == s)
        odd = (np.arange(len(i)) // 5) % 2 == 1
        T.SRC[i[odd]], T.SRC[i[~odd]] = "odd", "even"
        for nm, fs in (("all", T.ALL), ("the 8", M.SMALL)):
            save, M.MIN = getattr(M, "MIN", 20), 8
            u = np.concatenate([M.outside(["odd"], "even", fs), M.outside(["even"], "odd", fs)])
            f2 = lambda ss: np.concatenate([(M.outside(["odd"], b, fs) + M.outside(["even"], b, fs)) / 2 for b in ss])  # noqa: E731,B023
            v, c, t = f2(M.V2), f2(CLAW), f2(M.UT)
            M.MIN = save
            th = np.quantile(u, 0.95)
            out["3"][f"{s} {nm}"] = d = dict(user=H.q(u, 3), v2=H.q(v, 3), claw=H.q(c, 3), utility=H.q(t, 3), auc_v2=M.r2(H.auc(v, u)),
                                             auc_claw=M.r2(H.auc(c, u)), thr5=M.r2(th), v2_at5=M.r2((v > th).mean()), claw_at5=M.r2((c > th).mean()))
            print(f"{s} [{nm}]", d)
    T.SRC = src
    print("\n4. the classifier")
    out["4"] = {}
    for o in [c for c in sorted(card) if c != look] + ["REF", "M1", "M2", "M3"]:
        out["4"][o] = {g: M.two(o, look, fs, (4, 5, 6) if o.startswith("M") else (4, 5, 6, 7)) for g, fs in M.GROUPS.items()}
        print(f"{o}|{look}", out["4"][o])
        if not o.startswith("M"):
            tag = T.SRC
            T.SRC = src.copy().astype("U12")
            T.SRC[m] = "seen"
            print("    on the windows seen well:", {g: M.two(o, "seen", fs) for g, fs in M.GROUPS.items()})
            T.SRC = tag
    names, T.NAMES, X = T.NAMES, T.NAMES[:-3], T.X
    for o in [c for c in sorted(card) if c != look] + ["M3"]:
        one = sorted(((M.r2(H.sep(M.col(look, f), M.col(o, f))), f, M.r2(np.median(M.col(o, f))), M.r2(np.median(M.col(look, f))))
                      for f in T.ALL if len(M.col(o, f)) > 4 and len(M.col(look, f)) > 4), reverse=True)[:9]
        out["4"]["carry " + o] = one
        print(f"-- tells {look} from {o}:", one)
    T.NAMES = names
    print("\n5. the most holding third")
    ws = T.X[:, T.NAMES.index("walk_share")]
    i = np.flatnonzero(src == look)
    hold = i[np.argsort(ws[i])[:len(i) // 3]]
    T.SRC = src.copy().astype("U12")
    T.SRC[hold] = "hold"
    others = [s for s in six if s != look]
    h = M.outside(others, "hold", T.ALL)
    v = np.concatenate([M.outside(others, b, T.ALL) for b in M.V2])
    c = np.concatenate([M.outside(others, b, T.ALL) for b in CLAW])
    out["5"] = dict(n=len(hold), walk_share=H.q(ws[hold], 2), outside=H.q(h, 3), v2=H.q(v, 3), claw=H.q(c, 3), auc_v2=M.r2(H.auc(v, h)),
                    features={f: [M.r2(np.nanmedian(T.X[hold, T.NAMES.index(f)])), q3(col(M.V2, f))] for f in DECIDE})
    T.SRC = src
    print(out["5"])
    (M.OUT / f"hold_{look}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
