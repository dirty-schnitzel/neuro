"""Movement plan, measurement C: how long two live runs must be for a difference in EXP an hour to show, from REF's own
play (rests cut out, the EXP steps put on the clock of the time played).

    python tools/brain/mv_c_length.py      -> OUT/C/length.json

Windows of `b` played minutes; two runs of L minutes are made of windows drawn with replacement (a circular block
bootstrap), one run's EXP x (1 + d); the test = Welch's t on the 5-minute windows, two-sided 5 %. Power = the share of
4,000 pairs in which it says "different" with the right sign. Beside it: the formula from the long-run spread, and the
spread the simulator gives for runs of that length.
"""
import json
import math

import numpy as np

from mv_a_lib import A
from mv_c_body import OUT


def play_series(a, bin_s=60.):
    """EXP by bin of played time"""
    keep = a.cl != "rest"
    pt = np.cumsum(np.where(keep, a.dt, 0))
    n = int(pt[-1] // bin_s)
    e = np.zeros(n + 1)
    for k in a.kills:
        e[min(n, int(pt[a.ix(k["t"])] // bin_s))] += k["exp"]
    return e[:n]


T975 = lambda v: 1.96 + 2.4 / v + 2.0 / v ** 2                       # the t quantile, good to 0.02 from v = 4 on


def main():
    out = {}
    rng = np.random.default_rng(0)
    a = A("REF")
    e = play_series(a)
    mu = e.mean()
    print("REF: played minutes", len(e), "EXP a minute", round(mu, 1), "sd", round(e.std(ddof=1), 1), "autocorrelation 1..6 min",
          [round(float(np.corrcoef(e[:-k], e[k:])[0, 1]), 2) for k in range(1, 7)])
    out["minute"] = dict(n=len(e), mean=mu, sd=e.std(ddof=1), values=e.tolist())
    for b in (1, 2, 3, 5, 10):
        w = e[:len(e) // b * b].reshape(-1, b).mean(1) * 60
        s = w.std(ddof=1)
        lr = s / w.mean() * math.sqrt(b)                              # relative spread of ONE minute, long run
        need = {d: 2 * ((1.96 + .84) * lr / d) ** 2 for d in (.05, .1, .2)}
        out[f"block {b}"] = dict(windows=len(w), values=w.tolist(), cv=s / w.mean(), long_run_minute=lr, minutes_each=need)
        print(f"  windows of {b:2d} min: n {len(w)}, EXP/h min {w.min():.0f} p10 {np.percentile(w, 10):.0f} p50 {np.median(w):.0f} p90 {np.percentile(w, 90):.0f} max {w.max():.0f}, spread {s / w.mean():.1%};"
              f" minutes a run for 80 % power at 5 / 10 / 20 %: " + " / ".join(f"{need[d]:.0f}" for d in need))
    w5 = np.array([e[np.arange(i, i + 5) % len(e)].mean() for i in range(len(e))])
    for d in (.1, .2):
        row = {}
        for L in (15, 20, 30, 40, 60, 90, 120, 180, 240):
            k = L // 5
            X, Y = w5[rng.integers(len(w5), size=(4000, k))], w5[rng.integers(len(w5), size=(4000, k))] * (1 + d)
            se = np.sqrt((X.var(1, ddof=1) + Y.var(1, ddof=1)) / k)
            t = (Y.mean(1) - X.mean(1)) / se
            row[L] = round(float(np.mean(t > T975(2 * k - 2))), 3)
        out[f"power {d}"] = row
        print(f"  a true difference of {d:.0%}: power by minutes a run", row)
    row = {}
    for L in (15, 30, 60, 90, 120):
        k = L // 5
        z = w5[rng.integers(len(w5), size=(4000, k))].mean(1) / w5.mean() - 1
        z2 = w5[rng.integers(len(w5), size=(4000, k))].mean(1) / w5.mean() - 1
        row[L] = [round(float(q), 3) for q in np.percentile(z2 - z, [2.5, 97.5])]
    out["null"] = row
    print("  two runs of the SAME play differ by (95 %)", row)
    half = [e[:len(e) // 2].mean() * 60, e[len(e) // 2:].mean() * 60]
    print("  halves of the played time:", np.round(half))
    from mv_b_data import load
    ev = [q["t"] for q in load("REF")["deaths"] if q["by"] == "another"]
    pt = np.cumsum(np.where(a.cl != "rest", a.dt, 0))
    n = len(e)
    o = np.bincount([min(n, int(pt[a.ix(t)] // 60)) for t in ev if a.cl[a.ix(t)] != "rest"], minlength=n + 1)[:n]
    q5, o5 = e[:n // 5 * 5].reshape(-1, 5).sum(1), o[:n // 5 * 5].reshape(-1, 5).sum(1)
    out["others"] = dict(corr=float(np.corrcoef(q5, o5)[0, 1]), others=o5.tolist())
    print("  5-minute windows: our EXP against the mobs others killed in view, correlation", round(out["others"]["corr"], 2), o5.tolist())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "length.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
