"""amend_rate helper: the live bot's key events against the phase of its own ticks (run 20261210_000713_2): the
histogram of the phase, its mean, and what the Motor's rule predicts - a verb called at the end of a tick's brain step,
the key-down due a uniform 5-30 ms later (config Humanize.react_min_s / react_max_s), "sent" = write + 5.3 ms - on the
run's real ticks and on an even 33.33 ms train (the 30 a second bot; arithmetic, not a measurement).

    python tools/brain/amend_rate_botphase.py   -> rate\\botphase.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_rate import LINK_S, LIVE, OUT, lag_table, ticks_of  # noqa: E402


def R(fr):
    ph = 2 * np.pi * fr[~np.isnan(fr)]
    c, s = np.cos(ph).mean(), np.sin(ph).mean()
    return round(float(np.hypot(c, s)), 4), round(float((np.arctan2(s, c) / (2 * np.pi)) % 1), 3)


def main():
    rng = np.random.default_rng(11)
    tk = ticks_of(LIVE / "ticks.jsonl")
    start = tk[:, 0] - tk[:, 1] / 1000.0
    bend = start + tk[:, 4] / 1000.0
    ev = [json.loads(x) for x in (LIVE / "keys.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    kt = np.array([e["t"] for e in ev])
    res = {}
    for lab, sel in (("all", np.ones(len(ev), bool)), ("downs", np.array([e["down"] for e in ev])),
                     ("ups", np.array([not e["down"] for e in ev]))):
        _, fr, _ = lag_table(None, start, kt[sel])
        res[lab] = {"n": int(sel.sum()), "R_meanphase": R(fr),
                    "hist_10_bins": np.histogram(fr[~np.isnan(fr)], bins=np.linspace(0, 1, 11))[0].tolist()}
    # the null: the same n of events at random times over the run, against the same ticks (2,000 draws)
    nul = []
    for _ in range(2000):
        _, fr, _ = lag_table(None, start, rng.uniform(start[0], start[-1], len(kt)))
        nul.append(R(fr)[0])
    res["null_R_same_n"] = {"p50": round(float(np.median(nul)), 4), "p95": round(float(np.percentile(nul, 95)), 4),
                            "p99": round(float(np.percentile(nul, 99)), 4)}
    # the model on the real ticks: a key-down due U(5, 30) ms after a random tick's brain end, + the link
    model = {}
    for name, (lo, hi) in {"react_5_30": (0.005, 0.030), "react_5_30+link": (0.0103, 0.0353)}.items():
        i = rng.integers(0, len(bend) - 2, 20000)
        t = bend[i] + rng.uniform(lo, hi, len(i))
        _, fr, _ = lag_table(None, start, t)
        model[name] = R(fr)
    # an even train: period P, the delay U(lo, hi) after a tick: R = |sinc(width / P)| (closed form) and simulated
    for P in (0.02142, 1 / 30):
        for lo, hi in ((0.005, 0.030), (0.0103, 0.0353)):
            w = (hi - lo) / P
            model[f"even_{1000 * P:.2f}ms_delay_{1000 * lo:.1f}-{1000 * hi:.1f}"] = round(abs(np.sinc(w)), 4)
    res["model"] = model
    # the period scan's maximum (10-50 ms) for the same n at random times over the run: is the bot's 0.156 a peak?
    from amend_rate import scan
    Ps = np.round(np.arange(10.0, 50.0001, 0.01), 3)
    mx = [float(scan(rng.uniform(kt.min(), kt.max(), len(kt)) * 1000, Ps).max()) for _ in range(100)]
    res["null_scan_max_same_n"] = {"p50": round(float(np.median(mx)), 4), "p95": round(float(np.percentile(mx, 95)), 4)}
    print(json.dumps(res, indent=1))
    (OUT / "botphase.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
