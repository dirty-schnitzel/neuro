"""PLAN-movement, measurement H, wave 2: WHICH MEASURE CAN GATE "passes as human", over the four key recordings (after
mv_h2_features.py K1 K2 K3 K4).

    python tools/brain/mv_h2_gate.py      -> <H2>/gate.json

Human = the claw's captures REF, K1-K4, M1-M3 (the spearman's and JJ2 only shown beside: another character). Bots: v2 claw, v2 spear and
pole and sword, v2 on Ant Tunnel IV (hold, roam), the utility brain.
  A  per window (60 s): the share of features outside a range, the range = the SAME map's captures (K1: REF + K1's own other blocks ...):
     the limit = the 95 % quantile of that map's own held-out windows; false alarm on them, power on each bot
  B  per run (blocks of 10 windows, a capture's rest of 5 or more too; short hunts of one family put end to end): run means. The limit
     for a capture = the worst run block of the user's OTHER captures (no margin); false alarm = its blocks beyond it; power = the
     bots' blocks beyond the worst block of all the user's
  C  "already walking at the last kill": how many cases a run needs (binomial: the user's lowest capture against the bots' highest)
"""
import json
import sys
from math import comb
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_test as T  # noqa: E402
import mv_h2_ant as A  # noqa: E402
import mv_h2_test as M  # noqa: E402

CLAW = ["REF", "K1", "K2", "K3", "K4", "M1", "M2", "M3"]
SIDE = {"spearman": [["SP", "SP2"], ["SPC"], ["PL1"], ["PA1"], ["PA2", "PA3", "PA4", "PA5"]], "JJ2": [["JJ2"]]}
BOTS = {"v2 claw": ["v2CLa", "v2CLb", "v2CLc"], "v2 spear L1": T.BOTS["v2spear"], "v2 sword": T.BOTS["v2sword"], "v2 Ant hold": A.HOLD,
        "v2 Ant roam": A.ROAM, "utility": M.UT}
MAP = {"K1 (roam)": ["K1", "REF"], "K2 (roam)": ["K2"], "K3 (holding)": ["K3", "M3"], "K4 (platform mode)": ["K4"]}
RUN = {"already": -1, "over1": 1, "pauses": 1, "walk_share": -1, "nowalk_p90": 1, "nowalk_p50": 1, "lrl_k": -1, "turns_k": -1, "jumps": -1,
       "atk_moving": -1, "speed_cv": 1, "jump_run": 1, "kill_leave": 1, "go": 1}


def main():
    out = {"A": {}, "B": {}, "C": {}}
    M.use(60)
    src = T.SRC.copy()
    print("A. per window, the same map's range")
    for nm, fs in (("all features", T.ALL), ("the 8", M.SMALL)):
        for mp, caps in MAP.items():
            T.SRC = src.copy().astype("U12")
            parts = []
            for c in caps:
                i = np.flatnonzero(src == c)
                if len(i) < 12:
                    parts.append(c)
                    continue
                odd = (np.arange(len(i)) // 5) % 2 == 1
                T.SRC[i[odd]], T.SRC[i[~odd]] = c + "o", c + "e"
                parts += [c + "o", c + "e"]
            M.MIN = 8
            own = [p for p in parts if p.startswith(caps[0])]
            u = np.concatenate([M.outside([q for q in parts if q != p], p, fs) for p in own])
            th = np.quantile(u, 0.95)
            r = dict(n=len(u), limit=M.r2(th), user_mean=M.r2(u.mean()), user_over20=M.r2((u > 0.2).mean()))
            for b, ss in BOTS.items():
                v = np.concatenate([np.mean([M.outside([q for q in parts if q != p], s, fs) for p in own], 0) for s in ss])
                r[b] = M.r2((v > th).mean())
            M.MIN = 20
            T.SRC = src
            out["A"][f"{mp} | {nm}"] = r
            print(f"  {mp} [{nm}] {r}")
    print("B. per run")
    es = {}

    def blocks(ss):
        w = [(s, k) for s in ss for k in T.K[src == s]]
        b = [w[i:i + 10] for i in range(0, len(w), 10)]
        if len(b) > 1 and len(b[-1]) < 5:
            rest = b.pop()
            b[-1] = b[-1] + rest
        return b

    def vals(b):
        r = {}
        ix = [np.flatnonzero((src == s) & (T.K == k))[0] for s, k in b]
        g = []
        for s in {s for s, _ in b}:
            if s not in es:
                es[s] = A.goes([s])
            ks = {k for q, k in b if q == s}
            g += [e[0] for e in es[s] if e[2] in ks]
        g = np.array(g)
        r["n_go"] = len(g)
        r["already"], r["over1"] = (float((g == 0).mean()), float((g > 1).mean())) if len(g) >= 8 else (np.nan, np.nan)
        for f in RUN:
            if f not in r:
                r[f] = float(np.nanmean(T.X[ix, T.NAMES.index(f)])) if np.isfinite(T.X[ix, T.NAMES.index(f)]).any() else np.nan
        return r
    hum = {c: [vals(b) for b in blocks([c])] for c in CLAW}
    side = {k: [vals(b) for g in v for b in blocks(g)] for k, v in SIDE.items()}
    bots = {k: [vals(b) for b in blocks(v)] for k, v in BOTS.items()}
    print("   blocks", {k: len(v) for k, v in {**hum, **side, **bots}.items()})
    for f, way in RUN.items():
        g = lambda bs: np.array([b[f] for b in bs if np.isfinite(b[f])])  # noqa: E731,B023
        worst = lambda v: (v.max() if way > 0 else v.min())  # noqa: E731,B023
        bey = lambda v, a: (v > a + 1e-9) if way > 0 else (v < a - 1e-9)  # noqa: E731,B023
        fa = {}
        for c in CLAW:
            o = np.concatenate([g(hum[d]) for d in CLAW if d != c])
            v = g(hum[c])
            fa[c] = f"{int(bey(v, worst(o)).sum())}/{len(v)}"
        allu = np.concatenate([g(hum[c]) for c in CLAW])
        a = worst(allu)
        r = dict(limit=M.r2(a), by_capture={c: M.r2(worst(g(hum[c]))) if len(g(hum[c])) else None for c in CLAW}, false_alarm=fa,
                 power={k: f"{int(bey(g(v), a).sum())}/{len(g(v))}" for k, v in bots.items()},
                 bots_nearest={k: M.r2(g(v).min() if way > 0 else g(v).max()) if len(g(v)) else None for k, v in bots.items()},
                 other_characters={k: f"{int(bey(g(v), a).sum())}/{len(g(v))}" for k, v in side.items()})
        out["B"][f] = r
        print(f"  {f:11s} {'at most' if way > 0 else 'at least'} {r['limit']} | worst block {r['by_capture']} | beyond the others' {fa}\n"
              f"              power {r['power']} nearest {r['bots_nearest']} | other characters beyond {r['other_characters']}")
    print("C. already walking at the last kill, whole captures; cases a run needs")
    tot = {}
    for k, ss in {**{c: [c] for c in CLAW}, "JJ2": ["JJ2"], "SP+PL1": ["SP", "SP2", "PL1"], "PA1": ["PA1"], **BOTS}.items():
        v = np.array([x[0] for x in A.goes(ss)])
        tot[k] = [int((v == 0).sum()), len(v)]
    print("  ", {k: f"{a}/{n} = {a / n:.2f}" for k, (a, n) in tot.items()})
    out["C"]["shares"] = tot
    cdf = lambda k, n, p: sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))  # noqa: E731
    for n in (20, 30, 40, 50, 70, 100):
        for lim in (0.15, 0.20, 0.25):
            k = int(np.ceil(lim * n)) - 1               # fails with k or fewer already walking
            r = dict(claw_fails_at_043=round(cdf(k, n, 0.43), 4), spearman_held_fails_at_025=round(cdf(k, n, 0.25), 3),
                     utility_caught_at_007=round(cdf(k, n, 0.07), 3), v2_caught_at_003=round(cdf(k, n, 0.03), 3))
            out["C"][f"n {n} limit {lim}"] = r
            print(f"   n {n}, at least {lim}: {r}")
    (M.OUT / "gate.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
