"""PLAN-movement, measurement H, wave 2: NEURALZ (N5, 9 windows) - what is the character's and what the player's, and what so
small a human recording can gate (after mv_h2_features.py K1 K2 K3 K4 N5).

    python tools/brain/mv_h2_n5.py      -> <H2>/n5.json

  1  every feature: N5 beside the five Beeperz captures, JJ2, the spearman, the utility brain, v2; `out` = the share of a character's
     windows outside the pooled range of the Beeperz captures (REF, K1-K4, M1-M3)
  2  the run measures on N5; N5's own windows against each other (leave one out), the bots against N5's range; the same for JJ2,
     where the utility brain is the SAME character and map
  3  how much recording a same-map range needs: blocks of n windows in a row of one long capture as the whole range; the human =
     the next 10 windows of the same capture (a gap of 2) and another day's (REF <-> K1); per-window false alarm and power at the
     block's own limit (its leave-one-out maximum), and the 10-window run mean against the bots' runs
  6  a range over all of Beeperz's maps for another character: PORT, ten features that stay in it on N5, JJ2 and the spearman
  4  the run measures' chances for a 10-minute run (binomial / resampled 10-window blocks)
"""
import json
import sys
from math import comb
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_lib as H  # noqa: E402
import mv_h_test as T  # noqa: E402
import mv_h2_ant as A  # noqa: E402
import mv_h2_features as F2  # noqa: E402
import mv_h2_test as M  # noqa: E402

A.CARD = CARD = ["K1", "K2", "K3", "K4", "N5"]
BZ = ["REF", "K1", "K2", "K3", "K4", "M1", "M2", "M3"]
SPEAR = ["SP", "SP2", "SPC", "PL1", "PA1", "PA2", "PA3", "PA4", "PA5"]
V2C = ["v2CLa", "v2CLb", "v2CLc"]
PORT = ["turns_k", "lrl_k", "walk_share", "move_share", "nowalk_p50", "nowalk_p90", "pauses", "kill_leave", "go", "kill_change"]
r2 = M.r2


def limits(ref, fs):
    """{feature: (low, high)} of a list of row indices, min-max like for small sets (2.5-97.5 % by rank)"""
    b = {}
    for f in fs:
        v = T.X[ref, T.NAMES.index(f)]
        v = v[np.isfinite(v)]
        if len(v) >= max(4, len(ref) // 2):
            b[f] = tuple(np.percentile(v, [2.5, 97.5], method="nearest"))
    return b


def share(ix, b):
    """the share of the judged features outside, per row"""
    n, c = np.zeros(len(ix)), np.zeros(len(ix))
    for f, (lo, hi) in b.items():
        v = T.X[ix, T.NAMES.index(f)]
        ok = np.isfinite(v)
        n += ok & ((v < lo - 1e-9) | (v > hi + 1e-9))
        c += ok
    return n / np.maximum(c, 1)


def loo(ix, fs):
    return np.array([share(np.array([i]), limits(np.array([j for j in ix if j != i]), fs))[0] for i in ix])


def rows(ss):
    return np.flatnonzero(np.isin(T.SRC, ss))


def ten(v):
    """run means of 10 windows in a row (all of them when there are fewer)"""
    return np.array([v[k:k + 10].mean() for k in range(max(1, len(v) - 9))])


def main():
    out = {}
    M.use(60)
    print("1. median [min, max for N5 and JJ2; 2.5, 97.5 the others] | out of Beeperz's pooled range: N5, JJ2, the spearman, utility, v2")
    out["1"] = {}
    for f in T.NAMES:
        c = lambda ss: np.concatenate([M.col(s, f) for s in ss])  # noqa: E731,B023
        n5, jj = c(["N5"]), c(["JJ2"])
        if len(n5) < 3:
            continue
        lo, hi = M.bounds(BZ, f)
        o = lambda v: r2(((v < lo - 1e-9) | (v > hi + 1e-9)).mean()) if len(v) else None  # noqa: E731,B023
        med = {s: r2(np.median(M.col(s, f))) if len(M.col(s, f)) else None for s in ["REF", "K1", "K2", "K3", "K4"]}
        far = min((H.sep(n5, M.col(s, f)), s) for s in ["REF", "K1", "K2", "K3", "K4"] if len(M.col(s, f)) >= 5) if len(n5) >= 5 else (np.nan, "")
        d = dict(N5=[r2(np.median(n5)), r2(n5.min()), r2(n5.max()), len(n5)], beeperz=med, range=[r2(lo), r2(hi)],
                 JJ2=[r2(np.median(jj)), r2(jj.min()), r2(jj.max()), len(jj)] if len(jj) else None,
                 utility=[r2(q) for q in np.percentile(c(M.UT), [50, 2.5, 97.5])] if len(c(M.UT)) else None, v2=r2(np.median(c(M.V2))), v2claw=r2(np.median(c(V2C))),
                 out=dict(N5=o(n5), JJ2=o(jj), spear=o(c(SPEAR)), utility=o(c(M.UT)), v2=o(c(M.V2)), v2claw=o(c(V2C))),
                 nearest=[far[1], r2(far[0])], n5_jj2=r2(H.sep(n5, jj)), ut_n5=r2(H.auc(c(M.UT), n5)), ut_jj2=r2(H.auc(c(M.UT), jj)), v2_n5=r2(H.auc(c(M.V2), n5)))
        out["1"][f] = d
        print(f"{f:14s} N5 {d['N5']} BZ {list(med.values())} range {d['range']} JJ2 {d['JJ2']} ut {d['utility']} v2 {d['v2']} claw {d['v2claw']} | out "
              f"{d['out']} | nearest {d['nearest']} N5|JJ2 {d['n5_jj2']} | auc ut|N5 {d['ut_n5']} ut|JJ2 {d['ut_jj2']} v2|N5 {d['v2_n5']}")

    print("\n2. run measures")
    out["2"] = {}
    for g, ss in {"N5": ["N5"], "JJ2": ["JJ2"], "utility": M.UT, "v2 claw": V2C, "v2 all": M.V2, "Beeperz": BZ}.items():
        e = A.goes(ss)
        v = np.array([x[0] for x in e])
        s_min = sum(F2.stream(s, CARD, True).play.sum() for s in ss) * H.DT / 60
        w = np.concatenate([M.col(s, "pauses") for s in ss])
        out["2"][g] = d = dict(n=len(v), already=r2((v == 0).mean()), over1=r2((v > 1).mean()), p50=r2(np.median(v)), p90=r2(np.percentile(v, 90)),
                               play_min=r2(s_min), cases_per_10_play_min=r2(10 * len(v) / s_min), pauses=[r2(w.mean()), r2(w.min()), r2(w.max())],
                               fill=A.fill(ss))
        print(f"  {g:8s}", d)
    for nm, fs in (("all", T.ALL), ("the 8", M.SMALL)):
        for c, bots in (("N5", {"utility": M.UT, "v2 claw": V2C, "v2 all": M.V2, "JJ2 (human)": ["JJ2"], "Beeperz (human)": BZ}),
                        ("JJ2", {"utility": M.UT, "v2 claw": V2C, "v2 all": M.V2, "N5 (human)": ["N5"]})):
            ix = rows([c])
            u, b = loo(ix, fs), limits(ix, fs)
            d = dict(features=len(b), own=H.q(u, 3))
            for k, ss in bots.items():
                v = share(rows(ss), b)
                rm = [share(rows([s]), b).mean() for s in ss]
                d[k] = dict(H.q(v, 3), auc=r2(H.auc(v, u)), beyond_own_max=r2((v > u.max()).mean()), run_means=[r2(min(rm)), r2(np.median(rm)), r2(max(rm))],
                            runs_beyond_own_max_mean=None)
            out["2"][f"{c} range | {nm}"] = d
            print(f"  range = {c}'s {len(ix)} windows [{nm}, {len(b)} features judged]; own windows, leave one out {d['own']}")
            for k in bots:
                print(f"      {k:16s}", d[k])

    print("\n3. how many windows a same-map range needs")
    out["3"] = {}
    rng = np.random.default_rng(0)
    caps = ["REF", "K1", "K2", "K3", "K4"]
    ut, vc, va = rows(M.UT), rows(V2C), rows(M.V2)
    utr = [rows([s]) for s in M.UT]
    for nm, fs in (("all", T.ALL), ("the 8", M.SMALL)):
        for n in (5, 9, 14, 20, 24, 30, 40, 50):
            z = {k: [] for k in ("fa", "ut", "vc", "va", "run", "run2", "utrun", "vcrun", "lim", "lim_run")}
            by = {}
            for c in caps:
                ix = rows([c])
                last = len(ix) - n
                if last < 10:
                    continue
                for a in (range(last + 1) if last < 12 else sorted(rng.choice(last + 1, 12, replace=False))):
                    blk = ix[a:a + n]
                    rest = np.array([i for i in ix if i < blk[0] - 2 or i > blk[-1] + 2])
                    if len(rest) < 8:
                        continue
                    b = limits(blk, fs)
                    own = loo(blk, fs)
                    lim, lr = own.max(), max(ten(own))
                    h = share(rest, b)
                    fa = (h > lim).mean()
                    by.setdefault(c, []).append((fa, h.mean()))
                    z["fa"].append(fa)
                    z["lim"].append(lim)
                    z["ut"].append((share(ut, b) > lim).mean())
                    z["vc"].append((share(vc, b) > lim).mean())
                    z["va"].append((share(va, b) > lim).mean())
                    z["run"] += list(ten(h))
                    z["utrun"] += [share(i, b).mean() for i in utr if len(i) >= 3]
                    z["vcrun"] += [share(rows([s]), b).mean() for s in V2C]
                    if c in ("REF", "K1"):
                        z["run2"] += list(ten(share(rows(["K1" if c == "REF" else "REF"]), b)))
            if not z["fa"]:
                continue
            q = lambda v: [r2(x) for x in np.percentile(v, [10, 50, 90, 95])] if len(v) else None  # noqa: E731
            hr = np.array(z["run"])
            t = np.quantile(hr, 0.95)
            d = dict(blocks=len(z["fa"]), captures={c: [len(v), r2(np.mean([x[0] for x in v])), r2(np.mean([x[1] for x in v]))] for c, v in by.items()},
                     window_false_alarm=[r2(np.mean(z["fa"])), r2(np.max(z["fa"]))], window_power_utility=r2(np.mean(z["ut"])),
                     window_power_v2claw=r2(np.mean(z["vc"])), window_power_v2=r2(np.mean(z["va"])), human_run=q(hr), human_other_day_run=q(z["run2"]),
                     utility_run=q(z["utrun"]), v2claw_run=q(z["vcrun"]), run_limit_5pc=r2(t), run_power_utility=r2((np.array(z["utrun"]) > t).mean()),
                     run_power_v2claw=r2((np.array(z["vcrun"]) > t).mean()), other_day_beyond=r2((np.array(z["run2"]) > t).mean()) if z["run2"] else None)
            out["3"][f"{nm} | {n}"] = d
            print(f"  [{nm}] range of {n} windows, {d['blocks']} blocks: window false alarm mean {d['window_false_alarm'][0]} worst "
                  f"{d['window_false_alarm'][1]}, power utility {d['window_power_utility']} v2 claw {d['window_power_v2claw']} v2 {d['window_power_v2']} | "
                  f"10-window run mean p10/50/90/95: human {d['human_run']}, another day {d['human_other_day_run']}, utility {d['utility_run']}, v2 claw "
                  f"{d['v2claw_run']}; limit {d['run_limit_5pc']}: utility {d['run_power_utility']} v2 claw {d['run_power_v2claw']}, another day beyond "
                  f"{d['other_day_beyond']} | by capture [blocks, false alarm, mean outside] {d['captures']}")

    print("\n4. already walking: a run of n cases, fails with fewer than limit x n")
    e = np.array([x[0] for x in A.goes(["N5"])])
    k, n = int((e == 0).sum()), len(e)
    cdf = lambda k, n, p: sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))  # noqa: E731
    g = np.arange(0.001, 1, 0.001)                          # the exact interval: 5 % each side
    ci = [float(min([p for p in g if 1 - cdf(k - 1, n, p) >= 0.05] or [0])), float(max(p for p in g if cdf(k, n, p) >= 0.05))]
    print(f"   N5 {k}/{n}, 90 % interval {ci[0]:.2f}-{ci[1]:.2f}")
    out["4"] = dict(N5=[k, n, *[r2(x) for x in ci]])
    for m in (8, 12, 16, 20, 25, 30, 40, 50):
        for lim in (0.15, 0.20, 0.25):
            kk = int(np.ceil(lim * m)) - 1
            d = dict(at_N5=r2(cdf(kk, m, k / n)), at_N5_low=r2(cdf(kk, m, ci[0])), at_K4=r2(cdf(kk, m, 0.43)), utility=r2(cdf(kk, m, 0.07)), v2=r2(cdf(kk, m, 0.03)))
            out["4"][f"{m} | {lim}"] = d
            print(f"   {m} cases, at least {lim}: the human fails {d['at_N5']} (at N5's low end {d['at_N5_low']}, at K4's 43 % {d['at_K4']}); caught: utility "
                  f"{d['utility']}, v2 {d['v2']}")
    # pauses and the other run means: 10-window blocks of every human capture and every bot
    print("5. run means of 10 windows in a row, against N5's own mean")
    out["5"] = {}
    for f in ("pauses", "walk_share", "nowalk_p50", "nowalk_p90", "lrl_k", "turns_k", "jumps", "air_share", "atk_moving", "jump_run", "kill_leave", "move_share"):
        g = lambda ss: np.concatenate([ten(M.col(s, f)) for s in ss if len(M.col(s, f)) >= 3])  # noqa: E731,B023
        d = {k: [r2(v.min()), r2(np.median(v)), r2(v.max()), len(v)] for k, v in
             {"N5": g(["N5"]), "JJ2": g(["JJ2"]), "Beeperz": g(BZ), "spearman": g(SPEAR), "utility": g(M.UT), "v2 claw": g(V2C), "v2 all": g(M.V2)}.items()}
        out["5"][f] = d
        print(f"  {f:11s}", d)
    print("\n6. the features that stay inside Beeperz's range on N5, JJ2 and the spearman and still catch v2 (picked on these data)")
    out["6"] = {}
    for rn, ref in {"Beeperz": BZ, "Beeperz without K3, K4": ["REF", "K1", "K2", "M1", "M2", "M3"], "Beeperz + JJ2": BZ + ["JJ2"], "Beeperz + N5": BZ + ["N5"]}.items():
        d = {}
        for k, ss in {"N5": ["N5"], "JJ2": ["JJ2"], "Beeperz (held out)": BZ, "spearman": SPEAR, "utility": M.UT, "v2 claw": V2C, "v2 all": M.V2}.items():
            v = {q: M.outside([r for r in ref if r != q], q, PORT) for q in ss}
            w = np.concatenate(list(v.values()))
            rm = np.concatenate([ten(x) for x in v.values() if len(x) >= 3])
            d[k] = dict(windows=len(w), mean=r2(w.mean()), over20=r2((w > 0.20).mean()), over30=r2((w > 0.30).mean()), run=[r2(rm.min()), r2(np.median(rm)), r2(rm.max()), len(rm)])
        out["6"][rn] = d
        print(f"  range {rn}")
        for k, v in d.items():
            print(f"      {k:20s}", v)
    (M.OUT / "n5.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
