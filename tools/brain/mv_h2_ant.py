"""PLAN-movement, measurement H, wave 2: ANT TUNNEL IV - K4, the human reference of platform mode, and the old bot on the SAME
map (after mv_h2_features.py K1 K2 K3 K4, and the same with --short).

    python tools/brain/mv_h2_ant.py [--short]      -> <H2>/ant[_short].json

Groups: K4 (claw, two platforms); M1+M2 (claw, roaming, November); PA1 (the user as the spearman, on two platforms: 97 % on 477 and
468); PA2-5 (the spearman roaming); v2 hold (AH*, "platform mode": marked platforms, AH1 AH2 AH5 AH7 hold K4's own two among
others); v2 roam (AR*).
  1  every feature, the groups, and v2's AUC against K4 and against PA1 (the clean pair: one class, one map, both held)
  2  K4 by 5-minute block
  3  what fills the no-walk stretches of 1.5 s or more
  4  the last mob dead -> the walk (pooled), pauses a minute, by group and by hunt
  5  same-map ranges: K4's own odd / even blocks; K4 + M1 + M2; the spearman's PA1-5; v2 caught per window and by 5 windows in a row
     (the hunts of a group put end to end: most are shorter than 5 windows)
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_lib as H  # noqa: E402
import mv_h_test as T  # noqa: E402
import mv_h2_features as F2  # noqa: E402
import mv_h2_test as M  # noqa: E402

CARD = ["K1", "K2", "K3", "K4"]
HOLD = [k for k in F2.ANT if k[1] == "H"]
ROAM = [k for k in F2.ANT if k[1] == "R"]
G = {"K4": ["K4"], "REF": ["REF"], "K1": ["K1"], "K2": ["K2"], "K3": ["K3"], "M1+M2": ["M1", "M2"], "PA1": ["PA1"],
     "PA2-5": ["PA2", "PA3", "PA4", "PA5"], "v2 hold": HOLD, "v2 roam": ROAM}
SHOW = ["walk_share", "nowalk_p90", "nowalk_p50", "go", "pauses", "jumps", "air_share", "turns_k", "lrl_k", "atk_moving", "atk_air",
        "move_share", "kill_leave", "jump_run", "hop_chain", "speed_cv", "visits", "casts_kill", "kills"]


def goes(ss):
    """[(seconds, stream, window)] of the last-mob cases"""
    out = []
    for n in ss:
        s = F2.stream(n, CARD, True)
        out += [(6.0 if np.isnan(e[1]) else float(e[1]), n, int(s.win[e[0]]), float(s.t[e[0]])) for e in F2.events(s)["go"]]
    return out


def fill(ss):
    n, d = 0, dict(shooting=0, air=0, rope=0, nothing=0)
    mins = 0
    for g in ss:
        s = F2.stream(g, CARD, True)
        at = H.near_times(s.t, s.atk, 0, 0.8)
        mins += s.play.sum() * H.DT / 60
        for a, b in H.runs_of(~s.walk & s.play):
            if (b - a) * H.DT < 1.5:
                continue
            n += 1
            p, k = s.place[a:b], at[a:b]
            d["rope"] += (p == "r").sum()
            d["shooting"] += (k & (p != "r")).sum()
            d["air"] += ((p == "a") & ~k).sum()
            d["nothing"] += ((p != "a") & (p != "r") & ~k).sum()
    tot = sum(d.values())
    return dict(n=n, per_min=M.r2(n / mins), share_of_play=M.r2(tot * H.DT / 60 / mins), **{k: M.r2(v / max(1, tot)) for k, v in d.items()})


def main():
    out = {}
    M.use(60, "aligned" + ("_short" if F2.SHORT else ""))
    src = T.SRC.copy()
    c = lambda g, f: np.concatenate([M.col(s, f) for s in G[g]])  # noqa: E731
    print("windows", {g: int(np.isin(src, ss).sum()) for g, ss in G.items()})
    print("\n1. medians [2.5, 97.5] | v2's AUC against K4 (hold, roam), against PA1 (hold)")
    out["1"] = {}
    for f in T.NAMES:
        r = {g: [M.r2(q) for q in np.percentile(c(g, f), [50, 2.5, 97.5])] if len(c(g, f)) else None for g in G}
        r["auc"] = [M.r2(H.auc(c("v2 hold", f), c("K4", f))), M.r2(H.auc(c("v2 roam", f), c("K4", f))), M.r2(H.auc(c("v2 hold", f), c("PA1", f))),
                    M.r2(H.auc(c("PA1", f), c("K4", f)))]
        lo, hi = np.percentile(c("K4", f), [2.5, 97.5]) if len(c("K4", f)) else (np.nan, np.nan)
        v = c("v2 hold", f)
        r["v2 hold outside K4"] = M.r2(((v < lo - 1e-9) | (v > hi + 1e-9)).mean()) if len(v) else None
        out["1"][f] = r
        print(f"{f:14s} " + " | ".join(f"{g} {v[0]}" + (f" [{v[1]}, {v[2]}]" if g in ("K4", "PA1", "v2 hold") else "") for g, v in r.items()
                                       if g in G and v) + f" | auc {r['auc']} out {r['v2 hold outside K4']}")
    print("\n2. K4 by 5-minute block")
    t = np.array([r["_t"] for r in T.ROWS])
    b = (t // 300).astype(int)
    out["2"] = {}
    for f in SHOW + []:
        j = T.NAMES.index(f)
        out["2"][f] = [M.r2(np.nanmedian(T.X[(src == "K4") & (b == k), j])) for k in range(6)]
        print(f"{f:12s}", out["2"][f])
    print("windows a block", [int(((src == "K4") & (b == k)).sum()) for k in range(6)])
    print("\n3. no-walk stretches of 1.5 s or more")
    out["3"] = {g: fill(ss) for g, ss in G.items()}
    for g, v in out["3"].items():
        print(f"{g:8s}", v)
    print("\n4. last mob dead -> the walk")
    out["4"] = {}
    for g, ss in G.items():
        e = goes(ss)
        v = np.array([x[0] for x in e])
        pa = c(g, "pauses")
        out["4"][g] = d = dict(n=len(v), already=M.r2((v == 0).mean()), over1=M.r2((v > 1).mean()), p50=M.r2(np.median(v)), p90=M.r2(np.percentile(v, 90)),
                               pauses_mean=M.r2(pa.mean()), by_run={s: [sum(x[1] == s for x in e), M.r2(np.mean([x[0] == 0 for x in e if x[1] == s] or [np.nan])),
                                                                        M.r2(M.col(s, "pauses").mean())] for s in ss})
        if g == "K4":
            d["by_block"] = [[sum(300 * k <= x[3] < 300 * k + 300 for x in e), M.r2(np.mean([x[0] == 0 for x in e if 300 * k <= x[3] < 300 * k + 300] or [np.nan]))]
                             for k in range(6)]
        print(f"{g:8s}", d)
    print("\n5. same-map ranges")
    out["5"] = {}
    i = np.flatnonzero(src == "K4")
    odd = (np.arange(len(i)) // 5) % 2 == 1

    def five(v):
        return np.array([v[k:k + 5].mean() for k in range(len(v) - 4)])

    for nm, fs in (("all", T.ALL), ("the 8", M.SMALL)):
        for rn in ("K4's own halves", "K4 + M1 + M2", "K4 + M1 + M2 + PA1-5", "the spearman's PA1-5"):
            T.SRC = src.copy().astype("U12")
            M.MIN = 8
            if rn.startswith("K4's"):
                T.SRC[i[odd]], T.SRC[i[~odd]] = "odd", "even"
                refs = {"even": ["odd"], "odd": ["even"]}
            elif rn == "K4 + M1 + M2":
                T.SRC[i[odd]], T.SRC[i[~odd]] = "odd", "even"
                a = ["odd", "even", "M1", "M2"]
                refs = {s: [q for q in a if q != s] for s in a}
            else:
                a = (["odd", "even", "M1", "M2"] if rn.startswith("K4") else []) + ["PA1", "PA2", "PA3", "PA4", "PA5"]
                T.SRC[i[odd]], T.SRC[i[~odd]] = "odd", "even"
                refs = {s: [q for q in a if q != s] for s in a}
            u = {s: M.outside(r, s, fs) for s, r in refs.items()}
            bots = {g: np.concatenate([np.mean([M.outside(r, s, fs) for r in refs.values()], 0) for s in ss])
                    for g, ss in (("v2 hold", HOLD), ("v2 roam", ROAM), ("utility", M.UT))}
            uu = np.concatenate(list(u.values()))
            th = np.quantile(uu, 0.95)
            uf = np.concatenate([five(v) for v in u.values() if len(v) >= 5])
            T.SRC = src
            M.MIN = 20
            d = dict(user={s: M.r2(v.mean()) for s, v in u.items()}, thr5=M.r2(th), user_five_max=M.r2(uf.max()),
                     **{g: dict(auc=M.r2(H.auc(v, uu)), at5=M.r2((v > th).mean()), mean=M.r2(v.mean()), five_min=M.r2(five(v).min()),
                                five_over_user_max=M.r2((five(v) > uf.max()).mean())) for g, v in bots.items()})
            out["5"][f"{nm} | {rn}"] = d
            print(f"[{nm}] {rn}:", d)
    (M.OUT / f"ant{'_short' if F2.SHORT else ''}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
